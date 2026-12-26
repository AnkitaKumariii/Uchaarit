"""Asks Azure which sounds it heard when someone said a sentence. Sarvam has nothing like it.

Azure also scores each word, but those scores are no use here: in our test, "poto" for "photo" got 94 of 100. What does work is
its list of the sounds that each sound of the sentence resembled. Only its American setting gives that list, so
pronunciation.py takes nothing else from it. Otherwise people would be marked down for not having an American accent.
"""

import base64
import io
import json
import wave
from dataclasses import dataclass

import httpx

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
