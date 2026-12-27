"""Asks Azure which sounds it heard when someone said a sentence. Sarvam has nothing like it.

Azure also scores each word, but those scores are no use here: in our test, "poto" for "photo" got 94 of 100. What does work is
its list of the sounds that each sound of the sentence resembled. Only its American setting gives that list, so
swaps.py takes nothing else from it. Otherwise people would be marked down for not having an American accent.
"""

import asyncio
import base64
import io
import json
import wave
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

import httpx

from .config import Settings
from .limits import today_in_india

LANGUAGE = "en-US"
TRIES = 2  # Once in a while, Azure does not answer at all.


@dataclass(frozen=True)
class Azure:
    key: str
    region: str  # Where the Speech resource is, such as centralindia.

    @property
    def address(self) -> str:
        return f"https://{self.region}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1"


@dataclass(frozen=True)
class Sound:
    wanted: str  # In the phonetic alphabet, such as "ʃ".
    heard: dict[str, float]  # The sounds it was most like, each from 0 to 100. The wanted one may not be among them.


@dataclass(frozen=True)
class Said:
    word: str
    sounds: tuple[Sound, ...] = ()
    missed: bool = False  # Azure did not hear it at all.


class Busy(Exception):
    """Too many people are waiting."""


class UsedUp(Exception):
    """No more today."""


class Ear:
    """Azure, shared by everyone who is on the website: one recording at a time, and only so much sound a day."""

    def __init__(self, azure: Azure, settings: Settings, today: Callable[[], date] = today_in_india):
        self._azure = azure
        self._settings = settings
        self._today = today
        self._turn = asyncio.Semaphore(settings.azure_at_once)
        self._day = today()
        self._used = self._used_by_chats = 0.0  # Seconds of sound sent today.

    def used_up(self, seconds: float = 0.0, in_chat: bool = False) -> bool:
        """Chats leave some of the day's sound for the practice."""
        if self._day != self._today():
            self._day, self._used, self._used_by_chats = self._today(), 0.0, 0.0
        s = self._settings
        return self._used + seconds > s.azure_seconds_a_day or (
            in_chat and self._used_by_chats + seconds > s.azure_seconds_in_chats
        )

    async def hears(self, text: str, audio: bytes, in_chat: bool = False) -> list[Said]:
        """The words of the text, as they were said. The audio is 16-bit mono at settings.mic_rate."""
        s = self._settings
        seconds = len(audio) / 2 / s.mic_rate
        try:
            await asyncio.wait_for(self._turn.acquire(), s.wait_for_turn_in_chat if in_chat else s.wait_for_azure)
        except asyncio.TimeoutError:
            raise Busy
        try:
            if self.used_up(seconds, in_chat):
                raise UsedUp
            self._used += seconds
            self._used_by_chats += seconds if in_chat else 0.0
            return await assess(self._azure, text, audio[: len(audio) // 2 * 2], s.mic_rate, s.wait_for_azure)
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 429:
                raise Busy
            raise
        finally:
            self._turn.release()


async def assess(azure: Azure, sentence: str, audio: bytes, rate: int, timeout: float) -> list[Said]:
    """The words of the sentence, in order. Empty if no speech was heard. The audio is 16-bit mono."""
    wanted = {
        "ReferenceText": sentence,
        "GradingSystem": "HundredMark",
        "Granularity": "Phoneme",
        "Dimension": "Comprehensive",
        "EnableMiscue": True,
        "PhonemeAlphabet": "IPA",
        "NBestPhonemeCount": 5,
    }
    async with httpx.AsyncClient(timeout=timeout) as web:
        for tries_left in reversed(range(TRIES)):
            try:
                response = await web.post(
                    azure.address,
                    params={"language": LANGUAGE, "format": "detailed"},
                    headers={
                        "Ocp-Apim-Subscription-Key": azure.key,
                        "Pronunciation-Assessment": base64.b64encode(json.dumps(wanted).encode()).decode(),
                        "Content-Type": f"audio/wav; codecs=audio/pcm; samplerate={rate}",
                        "Accept": "application/json",
                    },
                    content=to_wav(audio, rate),
                )
                break
            except httpx.TimeoutException:
                if not tries_left:
                    raise
    response.raise_for_status()
    return read(response.json())


def read(answer: dict) -> list[Said]:
    if answer.get("RecognitionStatus") != "Success" or not answer.get("NBest"):
        return []
    said = []
    for word in answer["NBest"][0].get("Words", []):
        error = word.get("ErrorType", "None")
        if error == "Insertion":  # A word that is not in the sentence.
            continue
        sounds = tuple(
            Sound(one["Phoneme"], {like["Phoneme"]: like["Score"] for like in one.get("NBestPhonemes", [])})
            for one in word.get("Phonemes", [])
        )
        said.append(Said(word["Word"], sounds, error == "Omission"))
    return said


def to_wav(audio: bytes, rate: int) -> bytes:
    file = io.BytesIO()
    with wave.open(file, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(audio)
    return file.getvalue()
