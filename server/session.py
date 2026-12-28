"""One live conversation: browser on one side, Sarvam on the other.

Messages to the browser are JSON, except the coach's voice, which is raw audio.
"""

import asyncio
import base64
import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import aclosing
from dataclasses import dataclass, field, replace

from fastapi import WebSocket, WebSocketDisconnect
from sarvamai import (
    AsyncSarvamAI,
    RealtimeAudioInput,
    RealtimeConfigUpdate,
    RealtimeError,
    RealtimeTranscriptFinal,
    RealtimeTranscriptPartial,
    RealtimeVadSpeechEnd,
    RealtimeVadSpeechStart,
)
from sarvamai.core.api_error import ApiError

from .about_english import notes
from .advice import Advice
from .azure import Ear
from .bring_back import Phrase
from .chat_report import Report, asked_in, write
from .care import MESSAGE, needs_care
from .chatlog import MicMeter, note
from .coach import UNCHECKED, Coach
from .config import SPEEDS, Settings
from .delivery import Delivery, Word, clip, measure
from .first_win import ENOUGH_WORDS, FirstQuestion, after_listening, ask_for_second_take, before_listening
from .fixes import Change, Fix, tidy
from .interview import GOODBYE, ROLES, Interview
from .listen_closely import Checked, CloseListener
from .nearness import Nearness
from .nudge import Nudge, worth_asking
from .own_language import LANGUAGES, Language, translate, translate_coach
from .retake import Cut, after_starting_again
from .scene import Person
from .second_hearing import Tape, hear_again
from .second_try import MOVE_ON, ONCE_MORE, TRIES, Verdict, judge
from .turns import TurnTaker
from .voice import ahead, speak

log = logging.getLogger(__name__)

INTERVIEW_OVER = "That was your interview. Well done!"

LISTENING, THINKING, SPEAKING = "listening", "thinking", "speaking"
REPORTING = "reporting"  # The conversation is over.
MOST_AT_ONCE = 9_600  # Bytes of sound in one message. Sarvam takes up to 16,000.
WAIT_FOR_LAST_FIX = 3  # Seconds. The last answer may still be being checked.

STOPPING = {"stop", "wait", "hello", "sorry"}
NODDING = {"okay", "ok", "yeah", "yes", "ya", "yep", "oh", "right", "good", "nice", "sure", "sir", "haan", "achha", "accha"}


@dataclass
class Answer:
    number: int
    question: str
    text: str
    fix: Fix | None = None
    recalled: bool = False  # They got the phrase from last time right.
    delivery: Delivery | None = None
    mistakes: list[Fix] = field(default_factory=list)  # Every one we are sure of. The fix is one of them.
    doubt: str = UNCHECKED  # Why "nothing to fix" may not be true. Empty once we know that it is.
    second: Delivery | None = None  # How the second take went.
    used_fix: bool | None = None  # Did the second take use the fix? None if it had neither.
    self_fixed: bool = False  # They put the mistake right before being told the answer.
    chose_fix: bool = False  # They picked the right one of two.
    advice: str = ""  # One thing about the answer itself, such as a missing example.
    explaining: asyncio.Task | None = None  # Finds the reason for the fix.
    asked: Advice | None = None  # The same advice, which the next answer may follow.
    sounds: Checked | None = None  # Its pronunciation, if that was checked. See listen_closely.py.
    stopped: bool = False  # The coach stopped to work on this answer, so it lets the next one go on.


@dataclass
class Rescue:
    """They are stuck, and are saying it in their own language. See own_language.py."""

    language: Language
    started: str  # What they had already said in English.


class Session:
    def __init__(
        self,
        browser: WebSocket,
        client: AsyncSarvamAI,
        settings: Settings,
        mode: str,
        opening: str = "",
        phrase: Phrase | None = None,
        first: FirstQuestion | None = None,
        on_first_answer: Callable[[], Awaitable[None]] | None = None,
        about: str = "",
        way: int = 0,
        keep_report: Callable[[Report], Awaitable[bool]] | None = None,
        interview: Interview | None = None,
        keyterms: str | None = None,
        level: str = "",
        speed: str = "normal",
        ear: Ear | None = None,
        sounds: str = "off",
    ):
        self._browser = browser
        self._client = client
        self._settings = settings
        self._interview = interview  # None unless they picked a job.
        self._keyterms = keyterms  # See keyterms.py.
        self._role = interview.role.name if interview and interview.role is not ROLES["any"] else ""  # For the report.
        about = join(first.about if first else "", about)
        self._coach = Coach(client, settings, mode, first.opening if first else opening, about, interview)
        self._choose("level", level)
        self._choose("speed", speed)
        self._ear = ear  # None if this website can't check pronunciation.
        self._closely: CloseListener | None = None  # None unless they switched that on.
        self._choose("sounds", sounds)
        self._turns = TurnTaker(
            settings.patience,
            chance_finished=self._chance_finished,
            reply=self._start_reply,
            hint=self._start_hint,
        )
        self._state = SPEAKING  # The coach talks first.
        self._answers: list[Answer] = []
        self._again: Answer | None = None  # The answer being said a second time.
        self._last_speech_end: float | None = None
        self._speech: asyncio.Task | None = None
        self._playback_ended = asyncio.Event()
        self._background: set[asyncio.Task] = set()
        self._sending = asyncio.Lock()
        self._mic = MicMeter()
        self._mode = mode
        self._way = way  # Any number. It moves on with each answer, so that corrections are not all worded the same.
        self._hurry = False  # They pressed "I'm done".
        self._tapped = False  # The same, until their next turn. See _deaf.
        self._near = Nearness(settings.faint, settings.faint_hold, settings.mic_rate)
        self._so_far: tuple[str, bool] = ("", False)  # The piece they are saying, and if it starts the answer again.
        self._dropped = -1  # Pieces up to this one came too late, or were not theirs.
        self._faint: tuple[str, list[Word]] | None = None  # Words from far away, which may still be theirs.
        self._speech_started_at: float | None = None  # None while they are quiet.
        self._voice_started_at = 0.0
        self._coach_words = ""  # What the coach is saying now.
        self._replying_to: tuple[Answer, list[Word]] | None = None
        self._ears = None  # The live connection to Saaras.
        self._piece = -1  # The number of the last piece of speech, as Saaras counts them.
        self._piece_words = 0  # How many words of it have come.
        self._sound = 0  # Bytes from the microphone.
        self._tape = Tape(settings.longest_to_hear_again, settings.mic_rate)
        self._cut: Cut | None = None  # Where they last pressed "Retake". See retake.py.
        self._rescue: Rescue | None = None
        self._on_screen = ""  # The coach's words there.
        self._whole = asyncio.Event()  # Set when they are all there.
        self._whole.set()
        self._in_their_words: dict[tuple[str, str], str] = {}  # What was translated, by language and text.
        self._old_pieces = -1  # Pieces up to this one were heard in the language before the last switch.
        self._has_sentence = False  # They were just given a sentence to say.
        self._phrase = phrase  # From last time, to practise again.
        self._first = first  # None once they have had their first win. See first_win.py.
        self._on_first_answer = on_first_answer  # None once it has been called.
        self._keep_report = keep_report  # Saves it, and says if that worked. None for visitors.
        self._last_words = ""  # For the page, once the chat has ended.
        self._browser_gone = False
        self._cared = False  # They were in distress, so there is no report.
        self._nudge: Nudge | None = None  # The mistake they are putting right themselves. See nudge.py.
        self._over = asyncio.Event()  # Set it to end the chat with a report.
        self._win: Answer | None = None  # The first win's answer, until the coach asks about it.
        self._aim: tuple[Fix | None, str] | None = None  # After a wrong second try: what to say now, and what they said.
        self._tries = 0  # At saying this answer again.
        self._what_changed = ""  # What the coach says once they have heard both tries.

    @property
    def answers(self) -> list[Answer]:
        return self._answers

    async def run(self) -> None:
        s = self._settings
        note("CHAT", f"started: {self._mode}")
        try:
            try:
                await self._talk(self._keyterms)
            except WebSocketDisconnect:
                raise
            except Exception as error:
                if not self._keyterms or self._piece >= 0:
                    raise
                # The words to listen out for only help, so they must never cost anyone their chat.
                log.warning("Listening stopped before any speech, trying again without keyterms: %s", describe(error))
                await self._talk(None)
        except WebSocketDisconnect:
            pass
        except Exception as error:
            log.error("Session stopped: %s", describe(error))
            self._last_words = friendly(error)
        try:
            await self._report()
            await self._send(type="ended", message=self._last_words)
        finally:
            await self._close()

    async def _talk(self, keyterms: str | None) -> None:
        """Until the chat is over. The second time, the coach may already be talking, and carries on."""
        s = self._settings
        async with self._client.speech_to_text_realtime_streaming.connect(
            language_code="en-IN",
            model=s.listen_model,
            mode="verbatim",
            stream_type="fast",
            timestamp_granularity="word",
            keyterms=keyterms,
            encoding="linear16",
            sample_rate=str(s.mic_rate),
            silence_duration_ms=str(s.silence_ms),
        ) as ears:
            note("CHAT", "connected to Sarvam listening")
            self._ears = ears
            for start in range(0, self._sound, MOST_AT_ONCE):  # Silence for what the last one got, so word times stay right.
                await self._pass_on(ears, bytes(min(MOST_AT_ONCE, self._sound - start)))
            if not self._speech:
                if self._interview:
                    self._in_background(self._interview.prepare(s.max_session_seconds))
                self._speech = asyncio.create_task(self._open_conversation())
            await self._until_first_ends(
                self._read_browser(ears), self._read_transcripts(ears), self._time_limit(), self._over.wait()
            )

    # --- Browser to Sarvam -------------------------------------------------

    async def _read_browser(self, ears) -> None:
        while True:
            message = await self._browser.receive()
            if message["type"] == "websocket.disconnect":
                self._browser_gone = True
                return
            if audio := message.get("bytes"):
                self._mic.add(audio)
                self._sound += len(audio)
                near = self._near.add(audio, self._speech_started_at is not None, self._state == LISTENING)
                if self._deaf or not near:
                    audio = bytes(len(audio))  # Silence, so that Saaras can finish and its word times stay right.
                self._tape.add(audio)
                if self._closely:
                    self._closely.add(audio, self._sound)
                await self._pass_on(ears, audio)
            elif command := message.get("text"):
                await self._obey(command)

    async def _pass_on(self, ears, audio: bytes) -> None:
        await ears.send_realtime_audio_input(RealtimeAudioInput(audio=base64.b64encode(audio).decode()))

    async def _obey(self, command: str) -> None:
        note("PAGE", command[:200])
        setting, _, choice = command.partition(":")
        if choice:
            self._choose(setting, choice)
            return
        if command == "done":
            self._hurry = True
        if command == "end":
            self._over.set()
        elif command == "playback_ended":
            self._playback_ended.set()
        elif command == "done" and self._state == LISTENING:
            await self._finish_answer()
        elif command == "retake":
            await self._retake()
        elif command == "again" and self._answers and self._state != THINKING and not self._nudge:
            await self._start_again(self._answers[-1])
        elif command == "skip" and self._win and self._state == LISTENING:
            await self._end_first_win(self._win)
        elif command == "heard_both" and self._win and not self._again and self._state == LISTENING:
            await self._end_first_win(self._win, lead=self._what_changed)
        elif command == "skip" and self._again and self._state == LISTENING:
            await self._start_again(None)
        elif command == "skip" and self._nudge and self._state == LISTENING:
            await self._start_nudge_turn(gives_up=True)
        elif command == "skip" and self._rescue and self._state == LISTENING:
            await self._end_rescue()
            self._turns.clear()
            self._turns.invite()
        elif command in LANGUAGES and self._state == LISTENING and not (self._again or self._rescue or self._win or self._nudge):
            await self._start_rescue(LANGUAGES[command])
        elif command.startswith(("translate ", "explain ")):
            wanted, _, code = command.partition(" ")
            if language := LANGUAGES.get(code):
                self._in_background(self._show_translation(language) if wanted == "translate" else self._show_explanation(language))

    @property
    def _deaf(self) -> bool:
        """After "I'm done", nobody in the room can reopen the answer. They can interrupt again once the coach has begun."""
        if self._state == SPEAKING:
            return self._tapped and time.monotonic() - self._voice_started_at < self._settings.still_answering
        return self._tapped

    async def _finish_answer(self) -> None:
        """They pressed "I'm done". Someone else may be talking, so never wait for the room to go quiet."""
        if self._tapped:
            return
        self._tapped = True
        await self._send(type="done")
        if self._faint and not self._turns.text:  # So it was them.
            (text, words), self._faint = self._faint, None
            self._turns.heard(text, words)
        self._turns.done()
        self._in_background(self._finish_without_last_words())

    async def _finish_without_last_words(self) -> None:
        """Saaras now hears silence and sends the last words. If they don't come, use what is on the screen."""
        await asyncio.sleep(self._settings.wait_after_done)
        if not self._tapped or self._state != LISTENING:
            return
        note("WAIT", "the last words did not come after you pressed done")
        self._dropped = self._piece
        self._speech_started_at = None
        text, afresh = self._so_far
        self._so_far = ("", False)
        self._turns.finish_with(text, afresh)
        await asyncio.sleep(0)  # The reply has begun by now, if there is anything to reply to.
        if self._state == LISTENING:
            await self._set_state(LISTENING)

    async def _time_limit(self) -> None:
        await asyncio.sleep(self._settings.max_session_seconds)
        minutes = self._settings.max_session_seconds // 60
        self._last_words = f"That's {minutes} minutes. Great work today!"

    async def _report(self) -> None:
        """If the page has gone, it is still written for people whose reports we keep."""
        self._turns.close()
        await cancel(self._speech)
        if not self._answers or self._cared or (self._browser_gone and not self._keep_report):
            return
        await self._set_state(REPORTING)
        if self._background:
            await asyncio.wait(self._background, timeout=WAIT_FOR_LAST_FIX)
        try:
            report = await self._write_report()
            kept = bool(self._keep_report) and await self._keep_report(report)
        except Exception as error:  # The chat itself went well, so end it as usual.
            log.error("No report: %s", describe(error))
            return
        await self._send(type="report", report=report.model_dump(mode="json"), kept=kept)

    async def _write_report(self) -> Report:
        return await write(self._coach, self._answers, self._mode, self._role, self._phrase)

    # --- Sarvam to turns ---------------------------------------------------

    async def _read_transcripts(self, ears) -> None:
        async for event in ears:
            if isinstance(event, RealtimeError):
                log.warning("Sarvam listening error %s: %s", event.code, event.message)
                if event.is_fatal:
                    raise ListeningError(event.code)
                continue
            note("HEARD", describe_event(event))
            if (piece := getattr(event, "utterance_idx", None)) is not None:
                if self._deaf and self._state != LISTENING:
                    self._dropped = max(self._dropped, piece)
                if piece <= self._dropped:
                    if isinstance(event, RealtimeVadSpeechEnd):
                        self._speech_started_at = None
                    continue
            if isinstance(event, RealtimeVadSpeechStart):
                self._speech_started_at = time.monotonic()
                self._piece, self._piece_words = event.utterance_idx, 0
                self._so_far = ("", False)
            elif isinstance(event, RealtimeVadSpeechEnd):
                self._speech_started_at = None
            elif isinstance(event, (RealtimeTranscriptPartial, RealtimeTranscriptFinal)):
                if event.utterance_idx <= self._old_pieces:
                    self._heard_before_switch(event)
                    continue
            if self._state == SPEAKING:
                text = getattr(event, "text", None)
                if not text or not interrupts(text, self._coach_words):
                    continue
                await self._interrupt()
            if isinstance(event, RealtimeVadSpeechStart):
                await self._learner_carried_on()
                self._turns.speech_started()
            elif isinstance(event, RealtimeVadSpeechEnd):
                self._last_speech_end = time.monotonic()
                self._turns.speech_ended()
            elif isinstance(event, RealtimeTranscriptPartial):
                await self._show_so_far(event)
            elif isinstance(event, RealtimeTranscriptFinal):
                words = [Word(w.text or "", w.start, w.end) for w in event.words or []]
                await self._hear(event, words)
        raise ListeningError("closed")

    async def _show_so_far(self, event: RealtimeTranscriptPartial) -> None:
        self._piece_words = len(event.text.split())
        text = self._cut.partial(event.utterance_idx, event.text) if self._cut else event.text
        again = after_starting_again(text, [])
        self._so_far = (again[0], True) if again else (text, False)
        await self._send(type="you", text=again[0] if again else join(self._turns.text, text))

    async def _hear(self, event: RealtimeTranscriptFinal, words: list[Word]) -> None:
        text, again = event.text, None
        self._so_far = ("", False)
        if not needs_care(join(self._turns.text, text)):  # Those words are never thrown away.
            if self._cut:
                text, words = self._cut.final(event.utterance_idx, text, words)
            if again := after_starting_again(text, words):
                note("RETAKE", "you said that you are starting again")
                text, words = again
                await self._send(type="retake", spoken=True)
        if self._may_be_someone_else(text, words):
            note("HEARD", "much fainter than your last answer, so the coach does not reply to it")
            before, heard = self._faint or ("", [])
            self._faint = (join(before, text), [*heard, *words])
            self._near.new_turn()
            self._turns.heard("", [])
            await self._send(type="faint", text=self._faint[0])
            return
        if text.strip():
            self._faint = None
        self._turns.heard(text, words, afresh=again is not None)
        await self._send(type="you", text=self._turns.text)

    def _may_be_someone_else(self, text: str, words: list[Word]) -> bool:
        """Only at the start of an answer. The learner sees the words, and can press "I'm done" if they were theirs."""
        if self._tapped or self._turns.text or needs_care(text):
            return False
        return self._near.far_away(words)

    async def _retake(self) -> None:
        """They pressed "Retake": forget what they said since the coach stopped, and listen on."""
        if self._state != LISTENING and not (self._state == THINKING and self._turns.text):
            return
        if needs_care(self._turns.text):  # The coach must still answer that.
            return
        if self._state == THINKING:
            await cancel(self._speech)
            await self._set_state(LISTENING)
        self._hurry = self._tapped = False
        self._faint = None
        self._cut = Cut(self._sound / 2 / self._settings.mic_rate, self._piece, self._piece_words)
        self._turns.restart()
        await self._send(type="retake", spoken=False)

    async def _interrupt(self) -> None:
        """They talk over the coach. Either they were still answering, or they want to say something."""
        started = self._speech_started_at or time.monotonic()
        answer, words = self._replying_to or (None, [])
        still_answering = answer and not self._tapped and started - self._voice_started_at < self._settings.still_answering
        note("COACH", "stopped: you were still answering" if still_answering else "stopped: you interrupted")
        await cancel(self._speech)
        self._turns.clear()
        if still_answering:
            self._answers.remove(answer)
            self._win = self._again = None
            if self._nudge:  # The coach has not kept the answer yet.
                self._nudge = None
            else:
                self._coach.forget_last_exchange()
            self._turns.take_back(answer.text, words)
        await self._send(type="interrupted", number=answer.number if still_answering else None)
        await self._set_state(LISTENING)
        if self._speech_started_at:
            self._turns.speech_started()

    async def _learner_carried_on(self) -> None:
        """They spoke again before the coach did, so the coach gives way."""
        if self._state == THINKING:
            note("COACH", "gave way, because you spoke again")
            await cancel(self._speech)
            await self._set_state(LISTENING)

    # --- The coach's turn --------------------------------------------------

    async def _open_conversation(self) -> None:
        if self._phrase:
            await self._coach.bring_back(self._phrase)

        async def opening() -> AsyncIterator[str]:
            yield self._coach.opening

        if self._first:
            await self._send(type="starters", texts=self._first.starters)
        await self._say(opening(), before_first_sound=None)

    def _start_reply(self) -> None:
        if self._state == LISTENING:
            self._near.answered()
            if self._rescue:
                turn = self._say_in_english(self._rescue)
            elif self._nudge:
                turn = self._hear_own_fix(self._nudge)
            else:
                turn = self._compare_takes() if self._again else self._reply()
            self._speech = asyncio.create_task(turn)

    @property
    def _question(self) -> str:
        """What the learner is answering now."""
        if self._nudge:
            return self._nudge.words
        return self._again.question if self._again else self._coach.last_question

    async def _reply(self, lead: str = "") -> None:
        """The lead is said before anything else."""
        await self._set_state(THINKING)
        words = list(self._turns.words)
        question = asked_in(self._question) if self._first else self._question
        answer = Answer(len(self._answers) + 1, question, self._turns.text, delivery=measure(words))
        self._win, first_win = None, False
        if needs_care(answer.text):
            await self._care(answer, words)
            return
        fixing = self._in_background(self._find_fix(answer))
        recalling = self._in_background(self._check_recall(answer, fixing))
        previous = self._answers[-1] if self._answers else None
        may_stop = not self._first and not (previous and previous.stopped)
        advising = asyncio.create_task(self._find_advice(answer) if may_stop else nothing())
        following = asyncio.create_task(self._praise_for_following(previous, answer))
        stop: Advice | Nudge | None = None

        async def correction() -> str:
            nonlocal stop
            way = self._way + answer.number
            checks = [fixing, recalling, advising, following]
            await asyncio.wait(checks, timeout=self._settings.wait_for_fix)
            praise = "Well done, you remembered the phrase from last time." if answer.recalled else ""
            praise = join(lead, praise, following.result() if following.done() else "")
            # One thing at a time. What is missing from the answer matters more than its grammar.
            if advising.done():
                stop = advising.result()
            if not stop and may_stop and self._settings.ask_first and worth_asking(answer.fix) and answer.fix.big:
                stop = Nudge(answer.fix, answer.text, answer.number, way=way)
            # A small fix is only shown. If it is a guess, the coach's reply asks about it.
            says_it = not stop and answer.fix and answer.fix.big and not answer.fix.guess
            return join(praise, answer.fix.spoken(way) if says_it else "")

        async def next_words(reply: AsyncIterator[str]) -> AsyncIterator[str]:
            if isinstance(stop, Advice):
                yield stop.asks
            elif stop:
                stop.choosing = self._coach.level.offers_choice
                yield join("Let's fix one thing." if stop.choosing else "", stop.words)
            else:
                async for piece in reply:
                    yield piece

        async def answer_is_over() -> None:
            self._turns.clear()
            self._has_sentence = False
            self._keep(answer)
            answer.stopped = bool(stop)
            if isinstance(stop, Nudge):
                self._nudge = stop  # The coach replies to the answer after it.
            else:
                self._coach.remember("user", answer.text)
            await self._send(
                type="answer",
                number=answer.number,
                take=describe_take(answer.text, words),
                reply_seconds=self._seconds_since_speech(),
            )
            self._replying_to = (answer, words)
            if isinstance(stop, Advice):
                answer.asked, answer.advice = stop, stop.note
                await self._send(type="advice", number=answer.number, text=stop.note)
            elif stop:
                await self._send(type="nudge", number=answer.number)
            self._in_background(self._show_fix(answer, fixing, words))
            self._in_background(self._show_recall(answer, recalling))
            self._in_background(self._check_sounds(answer, words))
            if first_win:
                self._win = self._again = answer
                self._aim, self._tries = None, 0
                await self._send(type="again", question=answer.question)

        async def second_take() -> AsyncIterator[str]:
            reason = await self._reason(answer)
            yield ask_for_second_take(answer.fix, answer.delivery, reason)

        try:
            first_win = self._first is not None and await self._worth_repeating(answer, fixing)
            if first_win:
                breath = self._take_a_breath(answer)
                await self._say(second_take(), before_first_sound=answer_is_over, not_before=breath)
                return
            async with ahead(self._coach.reply(answer.text, notes(self._answers, answer.text))) as reply:
                await self._say(
                    next_words(reply),
                    before_first_sound=answer_is_over,
                    say_first=correction,
                    not_before=self._take_a_breath(answer),
                )
        finally:
            if answer not in self._answers:  # They carried on, so this was not their whole answer.
                fixing.cancel()
                recalling.cancel()
            advising.cancel()
            following.cancel()

    async def _find_advice(self, answer: Answer) -> Advice | None:
        if self._mode != "interview":
            return None
        try:
            return await self._coach.advise(answer.question, answer.text)
        except Exception as error:
            log.warning("No advice on the answer (%s).", type(error).__name__)
            return None

    async def _praise_for_following(self, previous: Answer | None, answer: Answer) -> str:
        """Empty unless they were asked to add something, and have."""
        if not previous or not previous.asked:
            return ""
        try:
            return previous.asked.praise if await self._coach.added(previous.asked, answer.text) else ""
        except Exception as error:
            log.warning("Could not check for what was missing (%s).", type(error).__name__)
            return ""

    async def _care(self, answer: Answer, words: list[Word]) -> None:
        """No correction and no next question. See care.py."""
        self._cared = True

        async def message() -> AsyncIterator[str]:
            yield MESSAGE

        async def answer_is_over() -> None:
            self._turns.clear()
            self._keep(answer)
            self._coach.remember("user", answer.text)
            take = describe_take(answer.text, words)
            await self._send(type="answer", number=answer.number, take=take, reply_seconds=None)

        await self._say(message(), before_first_sound=answer_is_over)

    def _keep(self, answer: Answer) -> None:
        self._answers.append(answer)
        if self._on_first_answer:
            self._in_background(self._on_first_answer())
            self._on_first_answer = None

    def _take_a_breath(self, answer: Answer) -> float:
        """The soonest the coach may speak, on the monotonic clock."""
        hurry, self._hurry = self._hurry, False
        patience = self._settings.patience
        if hurry or not self._last_speech_end or len(answer.text.split()) < patience.breath_after_words:
            return 0.0
        return self._last_speech_end + patience.breath

    # --- Fixing it themselves ----------------------------------------------

    async def _start_nudge_turn(self, gives_up: bool = False) -> None:
        await cancel(self._speech)
        self._turns.clear()
        self._speech = asyncio.create_task(self._hear_own_fix(self._nudge, gives_up))

    async def _hear_own_fix(self, nudge: Nudge, gives_up: bool = False) -> None:
        """They tried, stayed silent or gave up. Help them once more, or go on with the conversation."""
        await self._set_state(THINKING)
        attempt = self._turns.text
        if needs_care(attempt) or nudge.talks_on(attempt):
            await self._talk_on(nudge)
            return
        self._hurry = False
        answer = self._answers[-1]
        needed_help = gives_up or nudge.choosing
        over = right = False

        async def verdict() -> str:
            nonlocal over, right
            # Those who needed help also hear why it was wrong. For the others, it is on screen.
            fixed, reason = await asyncio.gather(
                self._fixed(nudge, attempt), self._reason(answer) if needed_help else nothing()
            )
            right = fixed and not gives_up
            over = right or needed_help
            note("FIX", f'tried "{attempt}" for "{nudge.fix.better}", right: {right}')
            if not over:
                return ""
            return join(nudge.praise() if right else nudge.tell(), reason or "")

        async def next_words() -> AsyncIterator[str]:
            if over:
                async for piece in self._coach.reply(answer.text):
                    yield piece
            else:
                yield replace(nudge, choosing=True).words

        async def attempt_is_over() -> None:
            self._turns.clear()
            await self._send(type="you", text="")
            if not over:
                nudge.choosing = True
                return
            answer.self_fixed = right and not nudge.choosing
            answer.chose_fix = right and nudge.choosing
            self._nudge = None
            self._coach.remember("user", answer.text)
            await self._send(type="nudged", number=answer.number, right=answer.self_fixed)

        await self._say(next_words(), before_first_sound=attempt_is_over, say_first=verdict)

    async def _fixed(self, nudge: Nudge, attempt: str) -> bool:
        if not attempt:
            return False
        if (picked := nudge.picked(attempt)) is not None:
            return picked
        try:
            return await self._coach.got_right(Phrase(nudge.fix.said, nudge.fix.better, ""), attempt)
        except Exception as error:
            log.warning("Could not check their own fix (%s).", type(error).__name__)
            return False

    async def _talk_on(self, nudge: Nudge) -> None:
        """They went on with something new, so that is their next answer."""
        self._nudge = None
        answer = self._answers[-1]
        self._coach.remember("user", answer.text)
        self._coach.remember("assistant", answer.question)
        await self._send(type="nudged", number=answer.number, right=False)
        await self._reply(lead=nudge.tell())

    # --- The first win ----------------------------------------------------

    async def _worth_repeating(self, answer: Answer, fixing: asyncio.Task) -> bool:
        """If not, the coach chats on, and the next answer may be the first win."""
        if not await self._coach.worth_repeating(answer.text):
            return False
        await asyncio.wait([fixing], timeout=self._settings.wait_for_first_fix)
        return bool(answer.fix) or len(answer.text.split()) >= ENOUGH_WORDS

    async def _end_first_win(self, answer: Answer, lead: str = "") -> None:
        """They have heard both takes, or skipped them. The coach says the lead, then asks about what they said."""
        await cancel(self._speech)
        self._turns.clear()
        self._win = self._again = None
        await self._send(type="again", question=None)
        self._coach.forget_last_exchange()  # The answer, and "say it again". The reply below is to the answer.
        await self._set_state(THINKING)

        async def reply_begins() -> None:
            self._coach.remember("user", answer.text)

        async def what_changed() -> str:
            return lead

        self._speech = asyncio.create_task(
            self._say(self._coach.reply(answer.text), before_first_sound=reply_begins, say_first=what_changed)
        )

    # --- The second take ---------------------------------------------------

    async def _start_again(self, answer: Answer | None) -> None:
        """Say this answer again, or with None, go back to the conversation."""
        await cancel(self._speech)
        await self._end_rescue()
        self._turns.clear()
        self._again = answer
        self._aim, self._tries = None, 0
        self._has_sentence = False
        await self._send(type="again", question=answer.question if answer else None)
        await self._set_state(LISTENING)
        self._turns.invite()

    async def _compare_takes(self) -> None:
        """What they said comes first. If it was not right, they get another try before the coach moves on."""
        await self._set_state(THINKING)
        answer, text, words = self._again, self._turns.text, list(self._turns.words)
        if needs_care(text):
            self._win = self._again = None
            await self._send(type="again", question=None)
            await self._reply()
            return
        before, first_text = self._aim or (answer.fix, answer.text)
        first_win, second = self._win is not None, measure(words)
        verdict: Verdict | None = None
        once_more = False

        async def take_is_over() -> None:
            self._turns.clear()
            self._first = None
            self._tries += 1
            if verdict.right:
                answer.second = second
                answer.used_fix = bool(answer.fix)
            self._again = answer if once_more else None
            self._aim = (verdict.fix, text) if once_more else None
            self._has_sentence = once_more  # It is on screen, so they need no hint.
            await self._send(
                type="second_take",
                number=answer.number,
                take=describe_take(text, words),
                fixed=verdict.right,
                feedback=verdict.spoken(),
                waiting=first_win and not once_more,  # The coach waits while they listen to both.
            )
            if once_more:
                await self._send(type="again", question=verdict.fix.sentence)

        async def reaction() -> AsyncIterator[str]:
            nonlocal verdict, once_more
            verdict = await judge(self._coach, self._settings, answer.question, first_text, before, text)
            once_more = verdict.try_again and self._tries + 1 < TRIES
            note("FIX", f"second try: {verdict.kind.value}")
            if once_more:
                yield join(verdict.spoken(), ONCE_MORE)
            elif first_win:
                self._what_changed = after_listening(verdict, before, answer.delivery, second)
                yield before_listening(verdict.spoken(), answer.delivery, second)
            else:
                yield after_second_take(verdict, self._coach.last_question)

        await self._say(reaction(), before_first_sound=take_is_over, remember=False)

    # --- Their own language ------------------------------------------------

    async def _start_rescue(self, language: Language) -> None:
        self._rescue = Rescue(language, started=self._turns.text)
        self._has_sentence = False
        self._turns.clear()
        note("OWN", f"listening in {language.name}")
        await self._listen_in(language.listen_code, mode="codemix")  # English words stay in English letters.
        self._on_screen = self._question
        await self._send(type="own_language", language=language.code, question=self._on_screen)
        self._turns.invite()

    async def _end_rescue(self) -> None:
        if self._rescue:
            self._rescue = None
            await self._listen_in("en-IN", mode="verbatim")
            self._on_screen = self._question
            await self._send(type="own_language", language=None, question=self._on_screen)

    async def _show_translation(self, language: Language) -> None:
        """The coach's last words, in their language. Nothing else changes: it is still the same turn."""
        await self._whole.wait()
        text = self._again.question if self._again and self._state != SPEAKING else self._on_screen  # As on the page.
        translated = self._in_their_words.get((language.code, text), "")
        try:
            if not translated:
                translated = await translate_coach(self._client, self._settings, text, language)
                self._in_their_words[language.code, text] = translated
        except Exception as error:
            log.warning("No translation: %s", describe(error))
        await self._send(type="translation", of=text, language=language.code, text=translated)
        self._let_them_read()

    async def _show_explanation(self, language: Language) -> None:
        """The last correction, or the advice, in their language."""
        if not self._answers or self._nudge:  # It would give the answer away.
            return
        answer, explained = self._answers[-1], ""
        try:
            if answer.asked:
                explained = await translate_coach(self._client, self._settings, answer.advice, language)
            elif answer.fix:
                await asyncio.wait([self._explaining(answer)])
                explained = await self._coach.explain_in(language, answer.fix)
        except Exception as error:
            log.warning("No explanation: %s", describe(error))
        await self._send(type="explained", number=answer.number, language=language.code, text=explained)
        self._let_them_read()

    def _let_them_read(self) -> None:
        if self._state == LISTENING:
            self._turns.still_reading()

    async def _listen_in(self, code: str, mode: str) -> None:
        """Saaras finishes the piece it is hearing in the old language, and hears the next one in the new."""
        self._old_pieces = self._piece
        await self._ears.send_realtime_config_update(RealtimeConfigUpdate(language_code=code, mode=mode))

    def _heard_before_switch(self, event: RealtimeTranscriptPartial | RealtimeTranscriptFinal) -> None:
        if self._rescue and isinstance(event, RealtimeTranscriptFinal):
            self._rescue.started = join(self._rescue.started, event.text.strip())

    async def _chance_finished(self, text: str) -> float:
        if self._rescue:  # Prism is only tested on English. This is "we can't tell".
            return (self._settings.patience.finished + self._settings.patience.unfinished) / 2
        return await self._coach.chance_finished(self._question, text)

    async def _say_in_english(self, rescue: Rescue) -> None:
        """Give them the sentence. When they say it, it is their answer, and the conversation goes on."""
        await self._set_state(THINKING)
        self._hurry = False
        said, translation, english = self._turns.text, "", ""

        async def introduce() -> str:
            nonlocal translation, english
            care = needs_care(said)  # First, because the translation can fail.
            if not care:
                translation = await translate(self._client, self._settings, said, rescue.language)
                care = needs_care(translation)
            if not care:
                english = await self._coach.simply(self._question, rescue.started, said, translation)
                care = needs_care(english)
            if care:
                english = ""
                self._cared = True
                return ""
            return "You can say:"

        async def sentence() -> AsyncIterator[str]:
            yield english or MESSAGE

        async def sentence_is_ready() -> None:
            self._turns.clear()
            await self._end_rescue()
            if english:
                self._has_sentence = True
                await self._send(type="sentence", said=said)
            else:
                self._coach.remember("user", translation or said)
                self._coach.remember("assistant", MESSAGE)

        await self._say(
            sentence(),
            before_first_sound=sentence_is_ready,
            say_first=introduce,
            remember=False,
            pace=self._settings.slow_pace,
        )

    # --- Speaking ----------------------------------------------------------

    async def _say(
        self,
        pieces: AsyncIterator[str],
        before_first_sound: Callable[[], Awaitable[None]] | None,
        say_first: Callable[[], Awaitable[str]] | None = None,
        remember: bool = True,
        not_before: float = 0.0,
        pace: float | None = None,
        who: Person | None = None,
        then_listen: bool = True,
    ) -> bool:
        """Speak and show the pieces. What say_first returns is spoken, but not shown or remembered.
        Who is someone other than the coach. Returns whether there was any sound."""
        spoken: list[str] = []
        shown = 0
        asked = time.monotonic()
        if self._state != SPEAKING:  # Otherwise the end of what was just said may still come back as an echo.
            self._coach_words = ""
        self._replying_to = None
        name = who.name if who else ""

        async def keep_text() -> AsyncIterator[str]:
            if say_first and (line := await say_first()):
                note("COACH", f'says first: "{line}"')
                self._coach_words = line
                yield line + " "
            async for piece in pieces:
                if not spoken:
                    note("COACH", f"first words ready after {time.monotonic() - asked:.1f}s")
                spoken.append(piece)
                self._coach_words += piece
                yield piece

        settings = replace(self._settings, voice_pace=pace or self._settings.voice_pace)
        if who and who.voice:
            settings = replace(settings, voice=who.voice, voice_pace=settings.voice_pace * who.pace)
        audio_bytes, started, plays_until = 0, 0.0, 0.0
        try:
            async with aclosing(speak(self._client, settings, keep_text())) as audio:
                async for chunk in audio:
                    if not started:
                        await asyncio.sleep(max(0.0, not_before - time.monotonic()))
                        started = plays_until = self._voice_started_at = time.monotonic()
                        note("COACH", f"first sound after {started - asked:.1f}s")
                        self._state = SPEAKING
                        self._playback_ended.clear()
                        if before_first_sound:
                            await before_first_sound()
                        await self._set_state(SPEAKING)
                    if len(spoken) > shown:
                        shown = len(spoken)
                        self._whole.clear()
                        await self._show("".join(spoken).strip(), name)
                    now = time.monotonic()
                    if now - plays_until > 0.1:
                        note("COACH", f"voice stopped for {now - plays_until:.1f}s, waiting for more sound")
                    plays_until = max(plays_until, now) + len(chunk) / 2 / self._settings.voice_rate
                    audio_bytes += len(chunk)
                    await self._deliver(self._browser.send_bytes, chunk)
        except Exception as error:
            log.error("The coach could not speak: %s", describe(error))
            if not started:
                await self._send(type="notice", text=friendly(error))
                await self._set_state(LISTENING)
                return False
        finally:
            # Also when "Say it again" cuts the coach short.
            self._whole.set()
            note(name.upper() or "COACH", f'said: "{"".join(spoken).strip()}"')
            if spoken and started and remember and not self._nudge:
                self._coach.remember("assistant", "".join(spoken).strip(), name)

        await self._show("".join(spoken).strip(), name)
        await self._send(type="audio_end")
        await self._wait_for_playback(started, audio_bytes)
        if self._interview and "".join(spoken).strip().endswith(GOODBYE):
            self._last_words = INTERVIEW_OVER
            self._over.set()
        elif then_listen:
            await self._listen()
        return True

    async def _listen(self) -> None:
        """It is their turn."""
        await self._set_state(LISTENING)
        if self._speech_started_at:
            self._turns.speech_started()
        else:
            self._turns.invite()

    async def _show(self, coach_words: str, name: str = "") -> None:
        self._on_screen = coach_words
        await self._send(type="coach", text=coach_words, name=name)

    async def _wait_for_playback(self, started: float, audio_bytes: int) -> None:
        length = audio_bytes / 2 / self._settings.voice_rate
        remaining = max(0.0, started + length - time.monotonic())
        try:
            await asyncio.wait_for(self._playback_ended.wait(), remaining + 3)
        except asyncio.TimeoutError:
            log.warning("The browser never said playback ended. Carrying on.")

    # --- Quiet help --------------------------------------------------------

    async def _find_fix(self, answer: Answer) -> None:
        found = await self._coach.improve(answer.question, answer.text)
        answer.fix, answer.mistakes, answer.doubt = found.fix, found.mistakes, found.doubt

    def _explaining(self, answer: Answer) -> asyncio.Task:
        """Finds the reason once, for the screen and to say aloud."""
        if not answer.explaining:
            answer.explaining = self._in_background(self._explain(answer))
        return answer.explaining

    async def _explain(self, answer: Answer) -> None:
        if answer.fix and answer.fix.said:
            why = await self._coach.explain(answer.text, answer.fix)
            answer.fix = replace(answer.fix, why=why)

    async def _reason(self, answer: Answer) -> str:
        """Why the mistake is wrong, to say aloud. Empty if it is not ready in time."""
        await asyncio.wait([self._explaining(answer)], timeout=self._settings.wait_for_reason)
        return answer.fix.why if answer.fix else ""

    async def _show_fix(self, answer: Answer, fixing: asyncio.Task, words: list[Word]) -> None:
        await asyncio.wait([fixing])
        if answer not in self._answers or answer.asked:  # It was taken back, or there is advice instead.
            return
        _, perhaps = await asyncio.gather(asyncio.wait([self._explaining(answer)]), self._tidied_away(answer, words))
        fix = answer.fix
        note("FIX", f"shown: {fix.as_dict()}" if fix else f"nothing shown {answer.doubt}")
        await self._send(
            type="fix",
            number=answer.number,
            fix=fix.as_dict() if fix else None,
            doubt=answer.doubt,
            perhaps={"said": perhaps.said, "better": perhaps.better} if perhaps else None,
        )

    async def _tidied_away(self, answer: Answer, words: list[Word]) -> Change | None:
        """A mistake that Saaras may have written as good English. We can't be sure, so the coach never says it."""
        s = self._settings
        sure_enough = not answer.doubt and not answer.mistakes and not (answer.fix and answer.fix.guess)
        if not s.listen_again or not sure_enough or len(words) < s.listen_again_after_words:
            return None
        if not (sound := self._tape.cut(words)):
            return None
        try:
            again = await hear_again(self._client, s, sound)
            return await self._coach.tidied_away(answer.question, answer.text, again)
        except Exception as error:
            log.warning("Could not listen again (%s).", type(error).__name__)
            return None

    async def _check_recall(self, answer: Answer, fixing: asyncio.Task) -> None:
        """Checks each answer until one gets the phrase from last time right."""
        if not self._phrase or any(earlier.recalled for earlier in self._answers):
            return
        right = await self._coach.got_right(self._phrase, answer.text)
        await asyncio.wait([fixing])
        # Never praise and correct the same words.
        answer.recalled = right and not (answer.fix and (answer.fix.said or answer.fix.wrong))

    async def _show_recall(self, answer: Answer, recalling: asyncio.Task) -> None:
        await asyncio.wait([recalling])
        if answer.recalled and answer in self._answers:
            await self._send(type="recalled", number=answer.number)

    async def _check_sounds(self, answer: Answer, words: list[Word]) -> None:
        """Only if they switched it on. The coach says nothing about it, and the page shows it."""
        close = self._closely
        if not close:
            return
        await asyncio.sleep(self._settings.still_answering)
        if answer not in self._answers:  # They carried on, so all of it comes again.
            return
        problem = ""
        try:
            if not close.used_up:
                answer.sounds = await close.check(words)
        except Exception as error:
            log.warning("Could not check the pronunciation (%s).", type(error).__name__)
        if not answer.sounds:
            problem = "used_up" if close.used_up else "unchecked"
        wrong = [one.as_dict() for one in answer.sounds.wrong] if answer.sounds else []
        await self._send(type="sounds", number=answer.number, wrong=wrong, problem=problem)

    def _start_hint(self) -> None:
        if self._rescue or self._has_sentence:  # A few English words would not help here.
            return
        if self._nudge:  # Say more, instead of showing how to start.
            if not self._turns.text and self._state == LISTENING:
                self._speech = asyncio.create_task(self._hear_own_fix(self._nudge))
            return
        if self._win and not self._again:  # They are listening to their two takes.
            return
        if self._first and not self._answers and not self._turns.text:  # The starters are on screen.
            return
        self._in_background(self._send_hint())

    async def _send_hint(self) -> None:
        answer = self._turns.text
        starter = await self._coach.starter(self._question, answer)
        note("HINT", starter)
        if starter and self._state == LISTENING and self._turns.text == answer:
            await self._send(type="hint", text=starter)

    # --- Plumbing ----------------------------------------------------------

    def _seconds_since_speech(self) -> float | None:
        if self._last_speech_end is None:
            return None
        # Sarvam reports the end only after the silence that marks it.
        waited = time.monotonic() - self._last_speech_end + self._settings.silence_ms / 1000
        return round(waited, 1)

    def _choose(self, setting: str, choice: str) -> None:
        """Their level, the coach's speed or whether to check pronunciation. It counts from the next answer."""
        if setting == "level":
            self._coach.choose_level(choice)
        elif setting == "speed" and choice in SPEEDS:
            self._settings = self._settings.at_speed(choice)
        elif setting == "sounds" and self._ear:
            if choice != "on":
                self._closely = None
            elif not self._closely:
                self._closely = CloseListener(self._ear, self._settings, self._coach.chances)

    def _in_background(self, work) -> asyncio.Task:
        async def quietly() -> None:
            try:
                await work
            except Exception as error:
                log.warning("Optional help failed: %s", describe(error))

        task = asyncio.create_task(quietly())
        self._background.add(task)
        task.add_done_callback(self._background.discard)
        return task

    async def _set_state(self, state: str) -> None:
        if state == LISTENING:
            self._tapped = False
            if self._state == SPEAKING:
                self._near.new_turn()
                self._faint = None
        self._state = state
        note("TURN", state)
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
        note("CHAT", "ended")
        self._turns.close()
        await cancel(self._speech)
        for task in list(self._background):
            await cancel(task)


class ListeningError(Exception):
    pass


def describe_event(event) -> str:
    """For the log."""
    if isinstance(event, RealtimeVadSpeechStart):
        return "you started talking"
    if isinstance(event, RealtimeVadSpeechEnd):
        return "you went quiet"
    if isinstance(event, RealtimeTranscriptPartial):
        return f'so far: "{event.text}"'
    if isinstance(event, RealtimeTranscriptFinal):
        words = event.words or []
        times = f", {words[0].start}s to {words[-1].end}s" if words else ", no word times"  # Can be None.
        return f'final: "{event.text}"{times}'
    return type(event).__name__


def describe_take(text: str, words: list[Word]) -> dict:
    delivery = measure(words)
    return {"text": text, "delivery": delivery.as_dict() if delivery else None, "clip": clip(words)}


def after_second_take(verdict: Verdict, last_words: str) -> str:
    """A reaction, then back to the question that was waiting."""
    reaction = join(verdict.spoken(), MOVE_ON if verdict.try_again else "")
    return f"{reaction} Let's carry on. {asked_in(last_words)}".strip()


def interrupts(text: str, coach_words: str) -> bool:
    """Is this someone cutting in? Not if it is "okay", or the coach's own words coming back."""
    words = [w for w in tidy(text).lower().split() if w not in NODDING]
    if not words:
        return False
    if not STOPPING.isdisjoint(words):
        return True
    said_by_coach = set(tidy(coach_words).lower().split())
    return len(words) >= 2 and sum(w in said_by_coach for w in words) / len(words) < 0.7


async def nothing() -> None:
    return None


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
        return "The coach is not working right now. Please try again later."  # The log says why: a wrong API key.
    if status == 429:
        return "The coach is very busy right now. Please try again in a few minutes."  # Or the credits have run out.
    return "The connection to the coach had a problem. Please try again."
