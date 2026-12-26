"""Turns streamed text into streamed speech with Bulbul."""

import asyncio
import base64
import re
from collections.abc import AsyncIterator, Awaitable
from contextlib import asynccontextmanager

from sarvamai import AsyncSarvamAI, AudioOutput, ErrorResponse, EventResponse

from .config import Settings


class VoiceError(Exception):
    pass


@asynccontextmanager
async def ahead(pieces: AsyncIterator[str]) -> AsyncIterator[AsyncIterator[str]]:
    """Start fetching text now, so it is ready once something else has been said."""
    ready: asyncio.Queue[str | Exception | None] = asyncio.Queue()

    async def fetch() -> None:
        try:
            async for piece in pieces:
                ready.put_nowait(piece)
            ready.put_nowait(None)
        except Exception as error:
            ready.put_nowait(error)

    async def fetched() -> AsyncIterator[str]:
        while (item := await ready.get()) is not None:
            if isinstance(item, Exception):
                raise item
            yield item

    task = asyncio.create_task(fetch())
    try:
        yield fetched()
    finally:
        task.cancel()


async def sentences(pieces: AsyncIterator[str]) -> AsyncIterator[str]:
    """Group streamed text into sentences, so speech can start early."""
    buffer = ""
    async for piece in pieces:
        buffer += piece
        while match := re.search(r"[.!?…]+[\"')]*\s+", buffer):
            yield buffer[: match.end()].strip()
            buffer = buffer[match.end() :]
    if buffer.strip():
        yield buffer.strip()


async def speak(
    client: AsyncSarvamAI, settings: Settings, text: AsyncIterator[str], language: str = "en-IN"
) -> AsyncIterator[bytes]:
    """Yield 16-bit mono audio at settings.voice_rate."""
    async with client.text_to_speech_streaming.connect(
        model=settings.voice_model, send_completion_event="true"
    ) as socket:
        await socket.configure(
            target_language_code=language,
            speaker=settings.voice,
            pace=settings.voice_pace,
            speech_sample_rate=settings.voice_rate,
            output_audio_codec="linear16",
            min_buffer_size=settings.voice_starts_at,
        )

        ready: asyncio.Queue[bytes | Exception | None] = asyncio.Queue()

        async def send_text() -> None:
            sent = False
            async for sentence in sentences(text):
                await socket.convert(sentence + " ")
                sent = True
            if not sent:
                raise VoiceError("There was nothing to say.")
            await socket.flush()

        async def receive_audio() -> None:
            async for message in socket:
                if isinstance(message, AudioOutput):
                    await ready.put(_without_wav_header(base64.b64decode(message.data.audio)))
                elif isinstance(message, ErrorResponse):
                    raise VoiceError(message.data.message)
                elif isinstance(message, EventResponse) and message.data.event_type == "final":
                    break
            await ready.put(None)

        async def pass_on_errors(work: Awaitable[None]) -> None:
            try:
                await work
            except Exception as error:
                await ready.put(error)

        tasks = [
            asyncio.create_task(pass_on_errors(send_text())),
            asyncio.create_task(pass_on_errors(receive_audio())),
        ]
        try:
            half_sample = b""
            while (item := await ready.get()) is not None:
                if isinstance(item, Exception):
                    raise item
                audio = half_sample + item
                whole = len(audio) - len(audio) % 2
                half_sample = audio[whole:]
                if whole:
                    yield audio[:whole]
        finally:
            for task in tasks:
                task.cancel()


def _without_wav_header(audio: bytes) -> bytes:
    if not audio.startswith(b"RIFF"):
        return audio
    data = audio.find(b"data")
    return audio[data + 8 :] if data != -1 else audio
