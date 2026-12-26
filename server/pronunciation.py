"""Practising pronunciation: hear a sentence, say it, and find out about at most one word that was not clear.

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
from .config import Settings
from .limits import today_in_india
from .pronunciation_list import SETS
from .questions import reason
from .registration import same_site
from .voice import speak

log = logging.getLogger(__name__)

SHORTEST = 0.3  # Seconds of sound.
SMALL_WORD = 3  # Letters. People rightly say words like "the" and "to" weakly, so these are never picked.
TRY_AGAIN = "That could not be checked. Please try again."
BUSY = "Many people are practising right now. Please try again in a minute."
USED_UP = "That's all the pronunciation practice for today. Please come back tomorrow!"
NO_VOICE = "The coach's voice did not come. Please try again."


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


def judge(sentence: Sentence, said: list[Said], clear: float) -> dict:
    """At most one word to work on: one that the sentence is about if possible, and of those the least clear."""
    found = places(sentence, said)
    heard = [place for place, one in found.items() if not one.missed]
    if len(heard) * 2 < len(sentence.words):
        return {"heard": False, "word": None, "missed": False}
    unclear = [
        place
        for place, one in found.items()
        if (one.missed or one.score < clear) and (place in sentence.targets or len(sentence.words[place]) > SMALL_WORD)
    ]
    word = min(unclear, key=lambda p: (p not in sentence.targets, not found[p].missed, found[p].score), default=None)
    return {"heard": True, "word": word, "missed": word is not None and found[word].missed}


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

    voices: dict[tuple[str, int, int | None], asyncio.Task[bytes]] = {}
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
    async def voice(name: str, number: int, word: int | None = None) -> Response:
        """16-bit mono sound at settings.voice_rate: the sentence, or one word of it, slowly."""
        sentence = find(name, number)
        if word is not None and not 0 <= word < len(sentence.words):
            raise HTTPException(404)
        which = (name, number, word)
        if which not in voices:
            text, pace = (sentence.text, settings.voice_pace) if word is None else (f"{sentence.words[word]}.", settings.slow_pace)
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
            return {"heard": False, "word": None, "missed": False}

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
        note("SOUNDS", f"{sentence.text} " + ", ".join(f"{one.word} {'missed' if one.missed else round(one.score)}" for one in said))
        return judge(sentence, said, settings.clear_word)

    return router
