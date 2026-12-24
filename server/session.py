"""One live conversation: browser on one side, Sarvam on the other.

Messages to the browser are JSON, except the coach's voice, which is raw audio.
"""

import asyncio
import base64
import logging
import time
from collections.abc import AsyncIterator
from contextlib import aclosing

from fastapi import WebSocket, WebSocketDisconnect
from sarvamai import (
    AsyncSarvamAI,
    RealtimeAudioInput,
    RealtimeError,
    RealtimeTranscriptFinal,
    RealtimeTranscriptPartial,
    RealtimeVadSpeechEnd,
    RealtimeVadSpeechStart,
)
from sarvamai.core.api_error import ApiError

from .coach import Coach
from .config import Settings
from .delivery import Word, measure
from .turns import TurnTaker
from .voice import speak

log = logging.getLogger(__name__)

LISTENING, THINKING, SPEAKING = "listening", "thinking", "speaking"


class Session:
    def __init__(self, browser: WebSocket, client: AsyncSarvamAI, settings: Settings, mode: str):
        self._browser = browser
        self._client = client
        self._settings = settings
        self._coach = Coach(client, settings, mode)
        self._turns = TurnTaker(
            settings.patience,
            chance_finished=self._coach.chance_finished,
            reply=self._start_reply,
            hint=self._start_hint,
        )
        self._state = SPEAKING  # The coach talks first.
        self._answer_number = 0
        self._last_speech_end: float | None = None
        self._speech: asyncio.Task | None = None
        self._playback_ended = asyncio.Event()
        self._background: set[asyncio.Task] = set()
        self._sending = asyncio.Lock()

    async def run(self) -> None:
        s = self._settings
        try:
            async with self._client.speech_to_text_realtime_streaming.connect(
                language_code="en-IN",
                model=s.listen_model,
                mode="verbatim",
                stream_type="fast",
                timestamp_granularity="word",
                encoding="linear16",
                sample_rate=str(s.mic_rate),
                silence_duration_ms=str(s.silence_ms),
            ) as ears:
                self._speech = asyncio.create_task(self._open_conversation())
                await self._until_first_ends(
                    self._read_browser(ears), self._read_transcripts(ears), self._time_limit()
                )
        except WebSocketDisconnect:
            pass
        except Exception as error:
            log.error("Session stopped: %s", describe(error))
            await self._send(type="ended", message=friendly(error))
        finally:
            await self._close()

    # --- Browser to Sarvam -------------------------------------------------

    async def _read_browser(self, ears) -> None:
        while True:
            message = await self._browser.receive()
            if message["type"] == "websocket.disconnect":
                return
            if audio := message.get("bytes"):
                # While the coach talks we send silence, so it never hears itself
                # and Sarvam's clock keeps running for word times.
                if self._state == SPEAKING:
                    audio = bytes(len(audio))
                await ears.send_realtime_audio_input(
                    RealtimeAudioInput(audio=base64.b64encode(audio).decode())
                )
            elif message.get("text") == "done" and self._state == LISTENING:
                self._turns.done()
            elif message.get("text") == "playback_ended":
                self._playback_ended.set()

    async def _time_limit(self) -> None:
        await asyncio.sleep(self._settings.max_session_seconds)
        minutes = self._settings.max_session_seconds // 60
        await self._send(type="ended", message=f"That's {minutes} minutes. Good practice!")

    # --- Sarvam to turns ---------------------------------------------------

    async def _read_transcripts(self, ears) -> None:
        async for event in ears:
            if isinstance(event, RealtimeError):
                log.warning("Sarvam listening error %s: %s", event.code, event.message)
                if event.is_fatal:
                    raise ListeningError(event.code)
            elif self._state == SPEAKING:
                continue
            elif isinstance(event, RealtimeVadSpeechStart):
                await self._learner_carried_on()
                self._turns.speech_started()
            elif isinstance(event, RealtimeVadSpeechEnd):
                self._last_speech_end = time.monotonic()
                self._turns.speech_ended()
            elif isinstance(event, RealtimeTranscriptPartial):
                await self._send(type="you", text=join(self._turns.text, event.text), final=False)
            elif isinstance(event, RealtimeTranscriptFinal):
                words = [Word(w.text or "", w.start, w.end) for w in event.words or []]
                self._turns.heard(event.text, words)
                await self._send(type="you", text=self._turns.text, final=False)
        raise ListeningError("closed")

    async def _learner_carried_on(self) -> None:
        """They spoke again before the coach did, so the coach gives way."""
        if self._state == THINKING:
            await cancel(self._speech)
            await self._set_state(LISTENING)

    # --- The coach's turn --------------------------------------------------

    async def _open_conversation(self) -> None:
        async def opening() -> AsyncIterator[str]:
            yield self._coach.opening

        await self._say(opening(), before_first_sound=None)

    def _start_reply(self) -> None:
        if self._state == LISTENING:
            self._speech = asyncio.create_task(self._reply())

    async def _reply(self) -> None:
        await self._set_state(THINKING)
        answer, words = self._turns.text, list(self._turns.words)
        question = self._coach.last_question

        async def answer_is_over() -> None:
            self._turns.clear()
            self._coach.remember("user", answer)
            self._answer_number += 1
            delivery = measure(words)
            await self._send(
                type="you",
                text=answer,
                final=True,
                answer=self._answer_number,
                delivery=delivery.as_dict() if delivery else None,
                reply_seconds=self._seconds_since_speech(),
            )
            self._in_background(self._send_fix(self._answer_number, question, answer))

        await self._say(self._coach.reply(answer), before_first_sound=answer_is_over)

    async def _say(self, pieces: AsyncIterator[str], before_first_sound) -> None:
        spoken: list[str] = []
        shown = 0

        async def keep_text() -> AsyncIterator[str]:
            async for piece in pieces:
                spoken.append(piece)
                yield piece

        audio_bytes, started = 0, 0.0
        try:
            async with aclosing(speak(self._client, self._settings, keep_text())) as audio:
                async for chunk in audio:
                    if not started:
                        started = time.monotonic()
                        self._state = SPEAKING
                        self._playback_ended.clear()
                        if before_first_sound:
                            await before_first_sound()
                        await self._set_state(SPEAKING)
                    if len(spoken) > shown:
                        shown = len(spoken)
                        await self._send(type="coach", text="".join(spoken).strip())
                    audio_bytes += len(chunk)
                    await self._deliver(self._browser.send_bytes, chunk)
        except Exception as error:
            log.error("The coach could not speak: %s", describe(error))
            if not started:
                await self._send(type="notice", text=friendly(error))
                await self._set_state(LISTENING)
                return

        text = "".join(spoken).strip()
        self._coach.remember("assistant", text)
        await self._send(type="coach", text=text)
        await self._send(type="audio_end")
        await self._wait_for_playback(started, audio_bytes)
        await self._set_state(LISTENING)
        self._turns.invite()

    async def _wait_for_playback(self, started: float, audio_bytes: int) -> None:
        length = audio_bytes / 2 / self._settings.voice_rate
        remaining = max(0.0, started + length - time.monotonic())
        try:
            await asyncio.wait_for(self._playback_ended.wait(), remaining + 3)
        except asyncio.TimeoutError:
            log.warning("The browser never said playback ended. Carrying on.")

    # --- Quiet help --------------------------------------------------------

    async def _send_fix(self, answer_number: int, question: str, answer: str) -> None:
        fix = await self._coach.one_fix(question, answer)
        await self._send(type="fix", answer=answer_number, fix=fix.as_dict() if fix else None)

    def _start_hint(self) -> None:
        self._in_background(self._send_hint())

    async def _send_hint(self) -> None:
        answer = self._turns.text
        starter = await self._coach.starter(answer)
        if starter and self._state == LISTENING and self._turns.text == answer:
            await self._send(type="hint", text=starter)

    # --- Plumbing ----------------------------------------------------------

    def _seconds_since_speech(self) -> float | None:
        if self._last_speech_end is None:
            return None
        # Sarvam reports the end only after the silence that marks it.
        waited = time.monotonic() - self._last_speech_end + self._settings.silence_ms / 1000
        return round(waited, 1)

    def _in_background(self, work) -> None:
        async def quietly() -> None:
            try:
                await work
            except Exception as error:
                log.warning("Optional help failed: %s", describe(error))

        task = asyncio.create_task(quietly())
        self._background.add(task)
        task.add_done_callback(self._background.discard)

    async def _set_state(self, state: str) -> None:
        self._state = state
        await self._send(type="state", state=state)

    async def _send(self, **message) -> None:
        await self._deliver(self._browser.send_json, message)

    async def _deliver(self, send, content) -> None:
        async with self._sending:
            try:
                await send(content)
            except (WebSocketDisconnect, RuntimeError):
                log.debug("The browser has gone. Dropped a message.")

    async def _until_first_ends(self, *work) -> None:
        tasks = [asyncio.create_task(w) for w in work]
        try:
            finished, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in finished:
                task.result()
        finally:
            for task in tasks:
                await cancel(task)

    async def _close(self) -> None:
        self._turns.close()
        await cancel(self._speech)
        for task in list(self._background):
            await cancel(task)


class ListeningError(Exception):
    pass


def join(*parts: str) -> str:
    return " ".join(part for part in parts if part)


async def cancel(task: asyncio.Task | None) -> None:
    if task and not task.done():
        task.cancel()
        await asyncio.wait([task])


def describe(error: Exception) -> str:
    """For the log. Never print an ApiError whole: it can contain your API key."""
    if isinstance(error, ApiError):
        return f"Sarvam said {error.status_code}: {error.body}"
    return f"{type(error).__name__}: {error}"


def friendly(error: Exception) -> str:
    status = getattr(error, "status_code", None)
    if status in (401, 403) or "invalid_subscription_key" in str(error):
        return "Sarvam did not accept the API key. Check the .env file."
    if status == 429:
        return "Sarvam is getting too many requests, or your credits have run out."
    return "The connection to Sarvam had a problem. Try again."
