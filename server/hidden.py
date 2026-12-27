"""Temporary: does listening a second time notice mistakes that Saaras tidied away, without inventing any?

Run: python -m server.hidden OUTPUT.json FIRST_RUN.json [how many pairs]
"""

import asyncio
import json
import random
import sys
import time
from array import array
from dataclasses import replace
from difflib import SequenceMatcher
from itertools import combinations

from .azure import to_wav
from .config import Settings
from .fixes import plain
from .main import load_client
from .sound import to_16k
from .voice import speak

# Each pair sounds nearly the same. The right one shows whether a second listener invents mistakes.
PAIRS = [
    ("I am very interesting in this job", "I am very interested in this job"),
    ("we eated pizza after the match", "we ate pizza after the match"),
    ("I didn't slept well last night", "I didn't sleep well last night"),
    ("there was many people at the station", "there were many people at the station"),
    ("the teachers was very kind to us", "the teachers were very kind to us"),
    ("they help each others a lot", "they help each other a lot"),
    ("I goed home early", "I went home early"),
    ("now I am search a new job", "now I am searching for a new job"),
    ("the bus is not came yet", "the bus has not come yet"),
    ("he go to office by bus every day", "he goes to the office by bus every day"),
    ("she don't like tea", "she doesn't like tea"),
    ("my father work in a bank", "my father works in a bank"),
    ("yesterday I cook dinner for my family", "yesterday I cooked dinner for my family"),
    ("last year I join a new college", "last year I joined a new college"),
    ("I have went there two times", "I have been there twice"),
    ("I buyed a new phone last month", "I bought a new phone last month"),
    ("he teached me how to drive", "he taught me how to drive"),
    ("I am agree with you", "I agree with you"),
    ("I bought two book and one pen", "I bought two books and one pen"),
    ("I have three brother", "I have three brothers"),
    ("my friends is waiting outside", "my friends are waiting outside"),
    ("I am boring in the class", "I am bored in the class"),
    ("I was so exciting to see her", "I was so excited to see her"),
    ("he runned very fast", "he ran very fast"),
    ("I am working here since two years", "I have been working here for two years"),
    ("she give me some advices", "she gave me some advice"),
    ("I want to learn driving a car", "I want to learn to drive a car"),
    ("the childrens are playing in the park", "the children are playing in the park"),
    ("I like to watching cricket", "I like watching cricket"),
    ("he is more better than me", "he is better than me"),
    ("I can speaks three languages", "I can speak three languages"),
    ("we must to finish it today", "we must finish it today"),
    ("I am living with my parent", "I live with my parents"),
    ("it depend on the weather", "it depends on the weather"),
    ("I forgetted my wallet at home", "I forgot my wallet at home"),
    ("he said me that he is busy", "he told me that he is busy"),
    ("one of my friend is a doctor", "one of my friends is a doctor"),
    ("I used to played football in school", "I used to play football in school"),
    ("the work was very tired", "the work was very tiring"),
    ("I finish my homework and then I sleeped", "I finished my homework and then I slept"),
]
VOICES = (("dev_en_conversational", 0.0), ("ishita_en_social", 0.04))  # The second one has a noisy microphone.
WAYS = {
    "v4_hi_translit": ("saaras:v4", "translit", "hi-IN"),
    "v3_hi_translit": ("saaras:v3", "translit", "hi-IN"),
    "v4_en_translit": ("saaras:v4", "translit", "en-IN"),
    "v4_hi_codemix": ("saaras:v4", "codemix", "hi-IN"),
    "v3_en_translit": ("saaras:v3", "translit", "en-IN"),
}


async def patiently(work):
    for wait in (4, 10, 20, 40, None):
        try:
            return await asyncio.wait_for(work(), 60)
        except Exception as error:
            if wait is None:
                return f"ERROR {type(error).__name__} {str(error)[:120]}"
            await asyncio.sleep(wait)


def with_noise(sound: bytes, part: float) -> bytes:
    if not part:
        return sound
    samples, chance = array("h", sound), random.Random(1)
    loudest = max(map(abs, samples))
    return array("h", (max(-32768, min(32767, int(s + chance.gauss(0, part * loudest)))) for s in samples)).tobytes()


def edits(heard: str, again: str) -> list[tuple]:
    before, after = plain(heard).split(), plain(again).split()
    steps = SequenceMatcher(None, before, after, autojunk=False).get_opcodes()
    return [(i, j, " ".join(after[k:m])) for kind, i, j, k, m in steps if kind != "equal"]


def nearness(text: str, said: str) -> float:
    return SequenceMatcher(None, text.split(), plain(said).split(), autojunk=False).ratio()


def put_in(heard: str, edit: tuple) -> str:
    words = plain(heard).split()
    return " ".join([*words[: edit[0]], *edit[2].split(), *words[edit[1] :]])


async def main():
    client, settings = load_client(), Settings()
    pairs = PAIRS[: int(sys.argv[3])] if len(sys.argv) > 3 else PAIRS
    cases = [(kind == 0, said) for pair in pairs for kind, said in enumerate(pair)]
    took, done, room = {}, [], asyncio.Semaphore(4)

    async def one(wrong, said, voice, noise):
        async with room:

            async def words():
                yield said + "."

            async def make():
                mine = replace(settings, voice=voice, voice_pace=1.0)
                return b"".join([piece async for piece in speak(client, mine, words())])

            audio = await patiently(make)
            if isinstance(audio, str):
                print("FAILED", said, audio)
                return
            wav = to_wav(with_noise(to_16k(audio), noise), 16_000)

            async def hear(name, model, mode, language):
                async def ask():
                    start = time.monotonic()
                    answer = await client.speech_to_text.transcribe(
                        file=("a.wav", wav, "audio/wav"), model=model, mode=mode, language_code=language
                    )
                    took.setdefault(name, []).append(time.monotonic() - start)
                    return answer.transcript

                return name, await patiently(ask)

            # The first run showed that this writes the same as the live one.
            heard = await asyncio.gather(
                hear("live", "saaras:v4", "verbatim", "en-IN"), *(hear(name, *way) for name, way in WAYS.items())
            )
            done.append({"wrong": wrong, "said": said, "voice": voice, **dict(heard)})
            print(len(done), file=sys.stderr, flush=True)

    await asyncio.gather(*(one(wrong, said, *voice) for voice in VOICES for wrong, said in cases))
    with open(sys.argv[1], "w") as file:
        json.dump(done, file)

    print("SECONDS (middle, slowest)", {n: (round(sorted(t)[len(t) // 2], 2), round(max(t), 2)) for n, t in took.items()})
    for wrong in (True, False):
        rows = [d for d in done if d["wrong"] is wrong]
        print("WRONG ENGLISH" if wrong else "RIGHT ENGLISH", len(rows), "clips. Written exactly as said:")
        print({way: sum(plain(d[way]) == plain(d["said"]) for d in rows) for way in ("live", *WAYS)})
        for size in (1, 2, 3):
            for group in combinations(WAYS, size):
                nearer = further = 0
                for d in rows:
                    for edit in set.intersection(*(set(edits(d["live"], d[way])) for way in group)):
                        better = nearness(put_in(d["live"], edit), d["said"]) - nearness(plain(d["live"]), d["said"])
                        nearer, further = nearer + (better > 0), further + (better <= 0)
                print(f"  {' + '.join(group)}: {nearer} changes nearer to what was said, {further} not")
    print("Every clip where one of them differs from what was said:")
    for d in done:
        if any(plain(d[w]) != plain(d["said"]) for w in ("live", *WAYS)):
            print(f"{'W' if d['wrong'] else 'R'} {d['voice'][:3]} said: {d['said']}")
            print("\n".join(f"  {way}: {d[way]}" for way in ("live", *WAYS) if plain(d[way]) != plain(d["said"])))
    print("From the first run, every clip where v4_hindi differs from live:")
    for d in json.load(open(sys.argv[2])):
        if "live" in d and plain(d["live"]) != plain(d["v4_hindi"]):
            print(f"{'W' if d['wrong'] else 'R'} said: {d['said']}\n  live: {d['live']}\n  v4_hindi: {d['v4_hindi']}")


asyncio.run(main())
