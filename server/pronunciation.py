"""Practising pronunciation: hear a sentence, say it, and find out if one sound was swapped for another.

It is off unless AZURE_SPEECH_KEY and AZURE_SPEECH_REGION are set. Sarvam's voice says the sentences, and Azure listens. The
voice is kept in memory, so each sentence and word costs Sarvam credits only once. No recording is kept.
"""

import asyncio
import logging
import os
import re
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass, replace
from datetime import date
from functools import cached_property

from fastapi import APIRouter, HTTPException, Request, Response
from sarvamai import AsyncSarvamAI

from .azure import Azure, Said, assess
from .chatlog import note
from .config import SPEEDS, Settings
from .limits import today_in_india
from .pronunciation_list import SETS, SoundSet
from .questions import reason
from .registration import same_site
from .voice import speak

log = logging.getLogger(__name__)

SHORTEST = 0.3  # Seconds of sound.
TRY_AGAIN = "That could not be checked. Please try again."
BUSY = "Many people are practising right now. Please try again in a minute."
USED_UP = "That's all the pronunciation practice for today. Please come back tomorrow!"
NO_VOICE = "The coach's voice did not come. Please try again."


UNHEARD = {"heard": False, "word": None, "swap": None}


@dataclass(frozen=True)
class Sentence:
    marked: str  # With stars around the words it is about.

    @cached_property
    def text(self) -> str:
        return self.marked.replace("*", "")

    @cached_property
    def words(self) -> list[str]:
        return [plain(word) for word in self.text.split()]

    @cached_property
    def targets(self) -> list[int]:
        return [place for place, word in enumerate(self.marked.split()) if word.startswith("*")]


SENTENCES = {name: [Sentence(marked) for marked in one.sentences] for name, one in SETS.items()}


def plain(word: str) -> str:
    return re.sub(r"[^a-z']", "", word.lower())


def places(sentence: Sentence, said: list[Said]) -> dict[int, Said]:
    """Which word of the sentence each of Azure's words is."""
    found, start = {}, 0
    for one in said:
        for place in range(start, len(sentence.words)):
            if sentence.words[place] == plain(one.word):
                found[place], start = one, place + 1
                break
    return found


def swapped(one: Said, names: dict[str, str]) -> tuple[float, str, str] | None:
    """How sure it is, the sound that was wanted and the one that was heard. Only the set's own two sounds count, so an accent
    does not matter. When both sounds are as likely, it stays silent, because Azure once gave 100 to both for a right "feel"."""
    first, second = names
    other = {first: second, second: first}
    found = []
    for sound in one.sounds:
        instead = sound.heard.get(other.get(sound.wanted, ""))
        if instead is not None and (lead := instead - sound.heard.get(sound.wanted, 0.0)) > 0:
            found.append((lead, sound.wanted, other[sound.wanted]))
    return max(found, default=None)


def judge(sentence: Sentence, said: list[Said], about: SoundSet) -> dict:
    """At most one word to work on, of those that the sentence is about: one that is missing, or else the clearest swap."""
    found = places(sentence, said)
    heard = [place for place, one in found.items() if not one.missed]
    if len(heard) * 2 < len(sentence.words):
        return UNHEARD
    targets = [place for place in sentence.targets if place in found]
    for place in targets:
        if found[place].missed:
            return {"heard": True, "word": place, "swap": None}
    swaps = [(swap, place) for place in targets if (swap := swapped(found[place], about.sounds))]
    if not swaps:
        return {"heard": True, "word": None, "swap": None}
    (_, wanted, instead), place = max(swaps)
    return {"heard": True, "word": place, "swap": {"wanted": about.sounds[wanted], "heard": about.sounds[instead]}}


def describe(one: Said) -> str:
    """For the log and the check, such as "ship s 100 ʃ 73"."""
    sounds = ", ".join(" ".join(f"{like} {score:.0f}" for like, score in list(sound.heard.items())[:3]) for sound in one.sounds)
    return f"{one.word} {'missed' if one.missed else sounds}"


def from_environment() -> Azure | None:
    key = os.getenv("AZURE_SPEECH_KEY", "").strip()
    region = os.getenv("AZURE_SPEECH_REGION", "").strip().lower().replace(" ", "")  # The portal also says "Central India".
    if not key or not region:
        return None
    if not re.fullmatch(r"[a-z0-9]+", region):
        log.error("AZURE_SPEECH_REGION is not a region, such as centralindia. Pronunciation practice is off.")
        return None
    return Azure(key, region)


def routes(
    client: AsyncSarvamAI, settings: Settings, azure: Azure | None, today: Callable[[], date] = today_in_india
) -> APIRouter:
    router = APIRouter(prefix="/pronunciation")

    @router.get("")
    async def sets() -> list[dict]:
        """Empty when it is off, and then the page does not offer it."""
        if not azure:
            return []
        return [
            {
                "id": name,
                "name": one.name,
                "tip": one.tip,
                "sentences": [{"text": s.text, "targets": s.targets} for s in SENTENCES[name]],
            }
            for name, one in SETS.items()
        ]

    if not azure:
        return router

    voices: dict[tuple[str, int, int | None, str], asyncio.Task[bytes]] = {}
    turn = asyncio.Semaphore(settings.azure_at_once)
    used: dict[date, float] = {}  # Seconds of sound sent to Azure today.

    def find(name: str, number: int) -> Sentence:
        if name not in SENTENCES or not 0 <= number < len(SENTENCES[name]):
            raise HTTPException(404)
        return SENTENCES[name][number]

    async def say(text: str, pace: float) -> bytes:
        async def pieces() -> AsyncIterator[str]:
            yield text

        return b"".join([sound async for sound in speak(client, replace(settings, voice_pace=pace), pieces())])

    @router.get("/{name}/{number}/voice")
    async def voice(name: str, number: int, word: int | None = None, speed: str = "normal") -> Response:
        """16-bit mono sound at settings.voice_rate: the sentence, or one word of it, slowly."""
        sentence = find(name, number)
        if speed not in SPEEDS or word is not None and not 0 <= word < len(sentence.words):
            raise HTTPException(404)
        which = (name, number, word, speed)
        paced = settings.at_speed(speed)
        if which not in voices:
            text, pace = (sentence.text, paced.voice_pace) if word is None else (f"{sentence.words[word]}.", paced.slow_pace)
            voices[which] = asyncio.create_task(asyncio.wait_for(say(text, pace), settings.wait_for_voice))
        making = voices[which]
        try:
            # Shielded, because someone else may be waiting for the same sound when this person leaves.
            sound = await asyncio.shield(making)
        except Exception as error:
            if voices.get(which) is making:
                del voices[which]
            log.warning("No voice for a sentence (%s).", reason(error))
            raise HTTPException(503, NO_VOICE)
        return Response(sound, media_type="application/octet-stream", headers={"Cache-Control": "public, max-age=86400"})

    @router.post("/{name}/{number}")
    async def check(name: str, number: int, request: Request) -> dict:
        """The body is one recording from the microphone, 16-bit mono at settings.mic_rate."""
        if not same_site(request):
            raise HTTPException(403)
        sentence = find(name, number)
        a_second = settings.mic_rate * 2
        audio = bytearray()
        async for piece in request.stream():
            audio += piece
            if len(audio) > (settings.longest_try + 1) * a_second:
                raise HTTPException(413)
        seconds = len(audio) / a_second
        if seconds < SHORTEST:
            return UNHEARD

        try:
            await asyncio.wait_for(turn.acquire(), settings.wait_for_azure)
        except asyncio.TimeoutError:
            raise HTTPException(503, BUSY)
        try:
            day = today()
            so_far = used.get(day, 0.0)
            if so_far + seconds > settings.azure_seconds_a_day:
                raise HTTPException(503, USED_UP)
            used.clear()
            used[day] = so_far + seconds
            said = await assess(azure, sentence.text, bytes(audio[: len(audio) // 2 * 2]), settings.mic_rate, settings.wait_for_azure)
        except HTTPException:
            raise
        except Exception as error:
            log.warning("Azure could not check a sentence (%s).", reason(error))
            busy = getattr(getattr(error, "response", None), "status_code", None) == 429
            raise HTTPException(503, BUSY if busy else TRY_AGAIN)
        finally:
            turn.release()
        note("SOUNDS", f"{sentence.text} " + "; ".join(map(describe, said)))
        return judge(sentence, said, SETS[name])

    return router
