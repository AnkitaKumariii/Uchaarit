"""Practising pronunciation: hear a sentence, say it, and find out if one sound was swapped for another.

People pick a pair of sounds, sentences from everyday life, or type their own. It is off unless AZURE_SPEECH_KEY and
AZURE_SPEECH_REGION are set. Sarvam's voice says the sentences, and Azure listens. The voice is kept in memory, so each sentence
and word costs Sarvam credits only once. No recording is kept.
"""

import asyncio
import logging
import os
import re
import secrets
from collections import OrderedDict
from collections.abc import AsyncIterator
from dataclasses import dataclass, replace
from functools import cached_property
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sarvamai import AsyncSarvamAI

from .azure import Azure, Busy, Ear, Said, UsedUp
from .chatlog import note
from .config import SPEEDS, Settings
from .pronunciation_list import PAIRS, SETS, SoundSet
from .questions import reason
from .registration import same_site
from .swaps import places, plain, swaps
from .voice import speak

log = logging.getLogger(__name__)

SHORTEST = 0.3  # Seconds of sound.
TRY_AGAIN = "That could not be checked. Please try again."
BUSY = "Many people are practising right now. Please try again in a minute."
USED_UP = "That's all the pronunciation practice for today. Please come back tomorrow!"
NO_VOICE = "The coach's voice did not load. Please try again."
ONLY_WORDS = "Please use English words only, and write numbers as words."
MOST_VOICES = 400  # Kept in memory. A sentence takes about 150 kB, and a word 40 kB.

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
        """Empty if it is about every word."""
        return [place for place, word in enumerate(self.marked.split()) if word.startswith("*")]


SENTENCES = {name: [Sentence(marked) for marked in one.sentences] for name, one in SETS.items()}


def judge(sentence: Sentence, said: list[Said], about: SoundSet, lead: float = 0.0) -> dict:
    """At most one word to work on, of those that the sentence is about: one that is missing, or else the clearest swap.

    The lead only counts in a sentence that is about every word, where more could be called wrong by mistake. See swaps.py."""
    found = places(sentence.words, said)
    heard = [place for place, one in found.items() if not one.missed]
    if len(heard) * 2 < len(sentence.words):
        return UNHEARD
    about_words = sentence.targets or range(len(sentence.words))
    for place in about_words:
        if place in found and found[place].missed:
            return {"heard": True, "word": place, "swap": None}
    clearest = next(iter(swaps(found, about.pairs, about_words, 0.0 if sentence.targets else lead)), None)
    return {
        "heard": True,
        "word": clearest.place if clearest else None,
        "swap": clearest.as_dict() if clearest else None,
    }


def own_sentence(text: str) -> str:
    """What they typed, so that Azure's words can be matched with it. Empty if there is something else than words in it."""
    text = " ".join(text.replace("’", "'").replace("-", " ").split())
    return text if re.fullmatch(r"[A-Za-z' ,.!?;:\"()]+", text) and all(map(plain, text.split())) else ""


class Own(BaseModel):
    texts: Annotated[list[Annotated[str, Field(max_length=1000)]], Field(min_length=1)]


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


def as_page_wants(name: str, one: SoundSet, sentences: list[Sentence]) -> dict:
    return {
        "id": name,
        "name": one.name,
        "tip": one.tip,
        "sentences": [{"text": s.text, "targets": s.targets} for s in sentences],
    }


def routes(client: AsyncSarvamAI, settings: Settings, ear: Ear | None) -> APIRouter:
    router = APIRouter(prefix="/pronunciation")

    @router.get("")
    async def sets() -> list[dict]:
        """Empty when it is off, and then the page does not offer it."""
        return [as_page_wants(name, one, SENTENCES[name]) for name, one in SETS.items()] if ear else []

    if not ear:
        return router

    voices: OrderedDict[tuple[str, str], asyncio.Task[bytes]] = OrderedDict()
    own: OrderedDict[str, list[Sentence]] = OrderedDict()  # What people typed. Nothing says who did.

    def find(name: str, number: int) -> Sentence:
        sentences = SENTENCES.get(name) or own.get(name) or []
        if not 0 <= number < len(sentences):
            raise HTTPException(404, "Those sentences are gone. Please choose them again.")
        return sentences[number]

    async def say(text: str, pace: float) -> bytes:
        async def pieces() -> AsyncIterator[str]:
            yield text

        return b"".join([sound async for sound in speak(client, replace(settings, voice_pace=pace), pieces())])

    @router.post("/own")
    async def keep_own(theirs: Own, request: Request) -> dict:
        """Their own words or sentences, to practise like any others."""
        if not same_site(request):
            raise HTTPException(403)
        texts = list(dict.fromkeys(map(own_sentence, theirs.texts)))
        if not all(texts):
            raise HTTPException(422, ONLY_WORDS)
        if len(texts) > settings.most_own or any(len(text) > settings.longest_own for text in texts):
            raise HTTPException(422, f"Please use at most {settings.most_own} sentences, and keep each one short.")
        name = f"own-{secrets.token_urlsafe(9)}"
        own[name] = [Sentence(text) for text in texts]
        while len(own) > settings.own_kept:
            own.popitem(last=False)
        return as_page_wants(name, SoundSet("Your own words", tuple(texts), PAIRS), own[name])

    @router.get("/{name}/{number}/voice")
    async def voice(name: str, number: int, word: int | None = None, speed: str = "normal") -> Response:
        """16-bit mono sound at settings.voice_rate: the sentence, or one word of it, slowly."""
        sentence = find(name, number)
        if speed not in SPEEDS or word is not None and not 0 <= word < len(sentence.words):
            raise HTTPException(404)
        paced = settings.at_speed(speed)
        text, pace = (sentence.text, paced.voice_pace) if word is None else (f"{sentence.words[word]}.", paced.slow_pace)
        which = (text, pace)
        if which not in voices:
            voices[which] = asyncio.create_task(asyncio.wait_for(say(text, pace), settings.wait_for_voice))
            if len(voices) > MOST_VOICES:
                voices.popitem(last=False)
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
        if len(audio) < SHORTEST * a_second:
            return UNHEARD
        try:
            said = await ear.hears(sentence.text, bytes(audio))
        except (Busy, UsedUp) as refused:
            raise HTTPException(503, BUSY if isinstance(refused, Busy) else USED_UP)
        except Exception as error:
            log.warning("Azure could not check a sentence (%s).", reason(error))
            raise HTTPException(503, TRY_AGAIN)
        note("SOUNDS", f"{sentence.text} " + "; ".join(map(describe, said)))
        return judge(sentence, said, SETS.get(name) or SoundSet("", (), PAIRS), settings.sure_of_swap)

    return router
