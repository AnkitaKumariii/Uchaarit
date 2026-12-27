"""Temporary: how often does Saaras write better English than was said, and what notices it? Only computer voices are used.

Run: python -m server.hidden OUTPUT.json [how many sentences of each kind]
"""

import asyncio
import base64
import json
import os
import sys
import time
from dataclasses import replace

import httpx
from sarvamai import RealtimeAudioInput, RealtimeEnd, RealtimeError, RealtimeTranscriptFinal, RealtimeTranscriptPartial

from .azure import to_wav
from .config import Settings
from .fixes import plain
from .main import load_client
from .samples import MISTAKES, NO_MISTAKES
from .sound import to_16k
from .voice import speak

VOICES = ("rohan_en_recovery", "neha_en_customer")
AT_ONCE = 4


async def patiently(work):
    for wait in (4, 10, 20, 40, None):
        try:
            return await asyncio.wait_for(work(), 60)
        except Exception as error:
            if wait is None:
                return f"ERROR {type(error).__name__} {str(error)[:120]}"
            await asyncio.sleep(wait)


async def live(client, model, sound):
    """Final text, last partial text, and the seconds from the last sound to the final text."""
    finals, partials = [], {}
    async with client.speech_to_text_realtime_streaming.connect(
        language_code="en-IN", model=model, mode="verbatim", stream_type="fast", encoding="linear16",
        sample_rate="16000", silence_duration_ms="700",
    ) as ears:

        async def send():
            padded = sound + bytes(64_000)
            for start in range(0, len(padded), 3200):
                await ears.send_realtime_audio_input(
                    RealtimeAudioInput(audio=base64.b64encode(padded[start : start + 3200]).decode())
                )
                await asyncio.sleep(0.09)
            await ears.send_realtime_end(RealtimeEnd())

        sender = asyncio.create_task(send())
        async for event in ears:
            if isinstance(event, RealtimeTranscriptPartial):
                partials[event.utterance_idx] = event.text
            elif isinstance(event, RealtimeTranscriptFinal):
                finals.append(event.text)
            elif isinstance(event, RealtimeError):
                raise RuntimeError(f"{event.code}: {event.message}")
            elif event.event == "session.end":
                break
        sender.cancel()
    return " ".join(finals), " ".join(partials[i] for i in sorted(partials))


async def main():
    client, settings = load_client(), Settings()
    key, region = os.getenv("AZURE_SPEECH_KEY", "").strip(), os.getenv("AZURE_SPEECH_REGION", "").strip()
    most = int(sys.argv[2]) if len(sys.argv) > 2 else 999
    cases = [(True, a) for _, a in MISTAKES[:most]] + [(False, a) for _, a in NO_MISTAKES[:most]]
    took, done, room = {}, [], asyncio.Semaphore(AT_ONCE)

    async def whole(name, sound, model, mode, language="en-IN"):
        async def ask():
            start = time.monotonic()
            answer = await client.speech_to_text.transcribe(
                file=("a.wav", to_wav(sound, 16_000), "audio/wav"), model=model, mode=mode, language_code=language
            )
            took.setdefault(name, []).append(time.monotonic() - start)
            return answer.transcript

        return await patiently(ask)

    async def azure(sound):
        async def ask():
            start = time.monotonic()
            async with httpx.AsyncClient(timeout=20) as web:
                response = await web.post(
                    f"https://{region}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1",
                    params={"language": "en-IN", "format": "detailed"},
                    headers={
                        "Ocp-Apim-Subscription-Key": key,
                        "Content-Type": "audio/wav; codecs=audio/pcm; samplerate=16000",
                        "Accept": "application/json",
                    },
                    content=to_wav(sound, 16_000),
                )
                response.raise_for_status()
            took.setdefault("azure", []).append(time.monotonic() - start)
            best = (response.json().get("NBest") or [{}])[0]
            return best.get("Lexical", "")

        return await patiently(ask)

    async def one(wrong, said, voice):
        async with room:

            async def words():
                yield said + "."

            async def make():
                mine = replace(settings, voice=voice, voice_pace=1.0)
                return b"".join([piece async for piece in speak(client, mine, words())])

            audio = await patiently(make)
            if isinstance(audio, str):
                done.append({"wrong": wrong, "said": said, "voice": voice, "failed": audio})
                return
            sound = to_16k(audio)
            now, old, v4, v3, v4_plain, v4_hindi = await asyncio.gather(
                patiently(lambda: live(client, "saaras:v4", sound)),
                patiently(lambda: live(client, "saaras:v3-realtime", sound)),
                whole("v4", sound, "saaras:v4", "verbatim"),
                whole("v3", sound, "saaras:v3", "verbatim"),
                whole("v4_plain", sound, "saaras:v4", "transcribe"),
                whole("v4_hindi", sound, "saaras:v4", "translit", "hi-IN"),
            )
            row = {"wrong": wrong, "said": said, "voice": voice, "v4": v4, "v3": v3, "v4_plain": v4_plain, "v4_hindi": v4_hindi}
            row["live"], row["partial"] = now if isinstance(now, tuple) else (now, now)
            row["old"], row["old_partial"] = old if isinstance(old, tuple) else (old, old)
            if key and region:
                row["azure"] = await azure(sound)
            done.append(row)
            print(f"{len(done)} of {len(cases) * len(VOICES)}", file=sys.stderr, flush=True)

    await asyncio.gather(*(one(wrong, said, voice) for voice in VOICES for wrong, said in cases))
    with open(sys.argv[1], "w") as file:
        json.dump(done, file)
    ways = [w for w in ("live", "partial", "old", "old_partial", "v4", "v3", "v4_plain", "v4_hindi", "azure") if any(w in d for d in done)]
    print("SECONDS (middle)", {name: round(sorted(times)[len(times) // 2], 2) for name, times in took.items()})
    for wrong in (True, False):
        rows = [d for d in done if d["wrong"] is wrong and "live" in d]
        print("WRONG ENGLISH" if wrong else "RIGHT ENGLISH", len(rows), "clips. Written exactly as said:")
        print({way: sum(plain(d[way]) == plain(d["said"]) for d in rows if way in d) for way in ways})
    print("Every clip that the live text did not write exactly, or where the partial or Azure did not:")
    for d in done:
        if "failed" in d:
            print("FAILED", d)
        elif any(plain(d[w]) != plain(d["said"]) for w in ("live", "partial", "azure") if w in d):
            print(f"\n{'W' if d['wrong'] else 'R'} {d['voice'][:5]} said: {d['said']}")
            print("\n".join(f"  {way}: {d[way]}" for way in ways if way in d and plain(d[way]) != plain(d["said"])))


asyncio.run(main())
