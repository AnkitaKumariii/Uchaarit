"""Try each Sarvam service once, with your key. Run: bash start.sh check

Bulbul says a sentence full of "um" and pauses, then Saaras listens to it.
"""

import asyncio
import base64
import re
import time

from sarvamai import RealtimeAudioInput, RealtimeEnd, RealtimeError, RealtimeTranscriptFinal

from .coach import Coach
from .config import Settings
from .delivery import Word, measure
from .main import load_client
from .report import Report
from .samples import ABOUT_THE_COACH, NEW, SEEN, SENSE, SHORT, TURNS
from .session import describe
from .sound import to_16k
from .turns import breaks_off
from .voice import speak

SENTENCE = "Um, yesterday I have went to, uh, my college. Then I was meeting my friends."


async def main() -> None:
    client, settings = load_client(), Settings()
    coach = Coach(client, settings, "everyday")
    coach.remember("assistant", coach.opening)
    audio = b""

    async def voice() -> str:
        nonlocal audio
        async def text():
            yield SENTENCE

        started, first = time.monotonic(), None
        async for chunk in speak(client, settings, text()):
            first = first or time.monotonic() - started
            audio += chunk
        return f"first sound after {first:.2f}s"

    async def listening() -> str:
        if not audio:
            raise RuntimeError("needs the voice check to pass first")
        heard, words = await transcribe(client, settings, audio)
        return f"heard: {heard}\n      delivery: {measure(words)}"

    async def talking() -> str:
        started, first, reply = time.monotonic(), None, ""
        async for piece in coach.reply(SENTENCE):
            first = first or time.monotonic() - started
            reply += piece
        return f"first word after {first:.2f}s: {reply}"

    async def replying() -> str:
        async def reply(answer: str) -> str:
            return "".join([piece async for piece in coach.reply(answer)])

        replies = await asyncio.gather(*(reply(answer) for answer in ABOUT_THE_COACH))
        return "\n      ".join(f"{answer}\n            {said}" for answer, said in zip(ABOUT_THE_COACH, replies))

    async def judging() -> str:
        chances = await asyncio.gather(*(coach.chance_finished(asked, answer) for asked, answer, _ in TURNS))
        patience = settings.patience
        results = []
        for (_, answer, finished), chance in zip(TURNS, chances):
            chance = 0.0 if breaks_off(answer) else chance  # As in a real chat.
            right = chance >= patience.finished if finished else chance < patience.unfinished
            results.append((right, answer, f"{chance:.2f}, should be {'finished' if finished else 'unfinished'}"))
        return score(results)

    async def understanding() -> str:
        answers = await asyncio.gather(*(coach.makes_sense(asked, answer) for asked, answer, _ in SENSE))
        return score(
            [(got == wanted, answer, "makes sense" if got else "asks what it means") for (_, answer, wanted), got in zip(SENSE, answers)]
        )

    async def improving() -> str:
        samples = [(coach.opening, answer, wanted) for answer, wanted in SEEN + NEW] + SHORT
        fixes = await asyncio.gather(*(coach.improve(asked, answer) for asked, answer, _ in samples))
        results = []
        for (_, answer, wanted), fix in zip(samples, fixes):
            said = fix.better if fix else "SAME"
            right = bool(re.search(wanted, said, re.IGNORECASE)) if wanted else not fix
            results.append((right, answer, fix.spoken() if fix else "nothing to say"))
        return score(results)

    checks = {
        "Voice (Bulbul)": voice,
        "Listening (Saaras)": listening,
        "Talking (105B Conversations)": talking,
        "Talking about the coach": replying,
        "Is it finished? (Prism)": judging,
        "Does it make sense? (Prism)": understanding,
        "Something better to say (105B)": improving,
    }
    report = Report("check")
    for name, check in checks.items():
        try:
            report.add(f"OK    {name}\n      {await check()}")
        except Exception as error:
            report.add(f"FAIL  {name}\n      {describe(error)}")
    report.saved()


def score(results: list[tuple[bool, str, str]]) -> str:
    lines = [f"{'good ' if right else 'WRONG'} {asked}\n            {got}" for right, asked, got in results]
    wrong = sum(not right for right, _, _ in results)
    text = "\n      ".join([f"{len(results) - wrong} of {len(results)} right", *lines])
    if wrong:
        raise RuntimeError(text)
    return text


async def transcribe(client, settings: Settings, audio: bytes) -> tuple[str, list[Word]]:
    texts, words = [], []
    rate = 16_000
    async with client.speech_to_text_realtime_streaming.connect(
        language_code="en-IN",
        model=settings.listen_model,
        mode="verbatim",
        stream_type="fast",
        timestamp_granularity="word",
        encoding="linear16",
        sample_rate=str(rate),
        silence_duration_ms=str(settings.silence_ms),
    ) as ears:

        async def send() -> None:
            sound = to_16k(audio) + bytes(rate * 2 * 2)  # Two seconds of silence at the end.
            for start in range(0, len(sound), 3200):
                chunk = base64.b64encode(sound[start : start + 3200]).decode()
                await ears.send_realtime_audio_input(RealtimeAudioInput(audio=chunk))
                await asyncio.sleep(0.05)
            await ears.send_realtime_end(RealtimeEnd())

        sender = asyncio.create_task(send())
        async for event in ears:
            if isinstance(event, RealtimeTranscriptFinal):
                texts.append(event.text)
                words += [Word(w.text or "", w.start, w.end) for w in event.words or []]
            elif isinstance(event, RealtimeError):
                raise RuntimeError(f"{event.code}: {event.message}")
            elif event.event == "session.end":
                break
        sender.cancel()
    return " ".join(texts), words


if __name__ == "__main__":
    asyncio.run(main())
