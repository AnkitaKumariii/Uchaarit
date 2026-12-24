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
from .samples import NEW, SEEN
from .session import describe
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

    async def judging() -> str:
        whole = await coach.chance_finished(coach.opening, "I went to college and met my friends.")
        part = await coach.chance_finished(coach.opening, "I went to college and then")
        return f"finished answer {whole:.2f}, unfinished answer {part:.2f} (first should be higher)"

    async def fixing() -> str:
        samples = SEEN + NEW
        started = time.monotonic()
        fixes = await asyncio.gather(*(coach.one_fix(coach.opening, answer) for answer, _ in samples))
        lines, wrong = [f"{len(samples)} answers in {time.monotonic() - started:.1f}s"], 0
        for (answer, wanted), fix in zip(samples, fixes):
            if fix and wanted:
                right = bool(re.search(wanted, fix.better, re.IGNORECASE))
            else:
                right = not fix and not wanted
            wrong += not right
            result = f"{fix.said} -> {fix.better} ({fix.why})" if fix else "nothing to fix"
            lines.append(f"{'good ' if right else 'WRONG'} {answer}\n            {result}")
        report = "\n      ".join(lines)
        if wrong:
            raise RuntimeError(f"{wrong} of {len(samples)} were wrong.\n      {report}")
        return report

    checks = {
        "Voice (Bulbul)": voice,
        "Listening (Saaras)": listening,
        "Talking (105B Conversations)": talking,
        "Is it finished? (Prism)": judging,
        "One fix (105B)": fixing,
    }
    report = Report("check")
    for name, check in checks.items():
        try:
            report.add(f"OK    {name}\n      {await check()}")
        except Exception as error:
            report.add(f"FAIL  {name}\n      {describe(error)}")
    report.saved()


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


def to_16k(audio: bytes) -> bytes:
    """24 kHz to 16 kHz by averaging. Good enough for a check."""
    samples = memoryview(audio).cast("h")
    out = bytearray()
    for i in range(0, len(samples) - 2, 3):
        a, b, c = samples[i], samples[i + 1], samples[i + 2]
        out += ((2 * a + b) // 3).to_bytes(2, "little", signed=True)
        out += ((b + 2 * c) // 3).to_bytes(2, "little", signed=True)
    return bytes(out)


if __name__ == "__main__":
    asyncio.run(main())
