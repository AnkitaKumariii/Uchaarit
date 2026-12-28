"""Decides when the learner has finished, so the coach never cuts them off.

Sarvam closes a piece of speech after a short silence. A learner who stops to
think produces several pieces, so we join them and ask "is this finished?"
before replying.
"""

import asyncio
import logging
from collections.abc import Awaitable, Callable

from .chatlog import note
from .config import Patience
from .delivery import Word, is_filler
from .fixes import without_fillers

log = logging.getLogger(__name__)

# Nobody ends an answer on these. "To", "is" and "so" are missing because of "I want to" and "I think so".
UNFINISHED_ENDINGS = {"and", "but", "because", "or", "the", "an", "of", "my", "your", "our", "their", "if", "than"}

SHORT_ANSWER_CHANCE = 0.5  # See at_least().


def breaks_off(text: str) -> bool:
    if text.lower().rstrip(" .,").endswith("and then"):
        return True
    last = (text.lower().split() or [""])[-1]
    return last.strip(".,?!") in UNFINISHED_ENDINGS or is_filler(last)


def at_least(text: str, chance: float) -> float:
    """Very short answers are nearly always whole, and Prism is often unsure of them."""
    words = len(text.split())
    if words == 1:
        return 1.0
    return max(chance, SHORT_ANSWER_CHANCE) if words <= 3 else chance


class TurnTaker:
    def __init__(
        self,
        patience: Patience,
        chance_finished: Callable[[str], Awaitable[float]],
        reply: Callable[[], None],
        hint: Callable[[], None],
    ):
        self._patience = patience
        self._chance_finished = chance_finished
        self._reply = reply
        self._hint = hint

        self._texts: list[str] = []
        self.words: list[Word] = []
        self._speaking = False
        self._transcript_due = False
        self._done_pressed = False
        self._timer: asyncio.Task | None = None

    @property
    def text(self) -> str:
        return " ".join(self._texts)

    def invite(self) -> None:
        """The coach has stopped talking. It is the learner's turn."""
        self._set_timer(self._hint_if_silent())

    def still_reading(self) -> None:
        """They asked for help on the screen, so give them the whole wait again before the coach helps."""
        if not (self._speaking or self._transcript_due or self.text):
            self.invite()

    def speech_started(self) -> None:
        self._speaking = True
        self._stop_timer()

    def speech_ended(self) -> None:
        self._speaking = False
        self._transcript_due = True
        self._set_timer(self._give_up_on_transcript())

    def heard(self, text: str, words: list[Word], afresh: bool = False) -> None:
        """Afresh means that they have started again, so what came before is forgotten."""
        self._transcript_due = False
        if afresh:
            self._texts.clear()
            self.words = []
            self._done_pressed = self._done_pressed and bool(text)
        if text.strip():
            self._texts.append(text.strip())
            self.words.extend(words)
        if self._speaking:
            return
        if not without_fillers(self.text):  # "Um", a laugh or a cough is not an answer.
            self.invite()
        elif self._done_pressed:
            self._finish()
        else:
            self._set_timer(self._reply_when_finished())

    def done(self) -> None:
        """The learner pressed "I'm done", so skip the waiting."""
        if self._speaking or self._transcript_due:
            self._done_pressed = True
        elif self.text:
            self._finish()

    def finish_with(self, text: str, afresh: bool) -> None:
        """They pressed "I'm done" a while ago. Finish with this text, without waiting for Saaras."""
        self._speaking = self._transcript_due = False
        self._done_pressed = True
        self.heard(text, [], afresh and bool(text))
        self._done_pressed = False

    def take_back(self, text: str, words: list[Word]) -> None:
        """The answer was not over after all. What comes next is added to it."""
        self._texts = [text]
        self.words = list(words)

    def restart(self) -> None:
        """Forget what they said. It is still their turn."""
        self.clear()
        if not self._speaking:
            self.invite()

    def clear(self) -> None:
        self._stop_timer()
        self._texts.clear()
        self.words = []
        self._done_pressed = False

    def close(self) -> None:
        self._stop_timer()

    def _finish(self) -> None:
        self._stop_timer()
        self._done_pressed = False
        self._reply()

    async def _reply_when_finished(self) -> None:
        p = self._patience
        broken_off = breaks_off(self.text)
        wait = p.wait_if_broken_off if broken_off else p.wait_if_unfinished
        try:
            chance = 0.0 if broken_off else at_least(self.text, await self._chance_in_time())
        except Exception as error:
            log.warning("Finished-check failed (%s). Using the unsure wait.", type(error).__name__)
            chance = (p.finished + p.unfinished) / 2
        note("WAIT", f"chance you finished: {chance:.2f}. {self._plan(chance, wait)}")

        if chance < p.unfinished:
            # Saaras ends every piece with a full stop, even mid-sentence.
            self._texts[-1] = self._texts[-1].rstrip(".")
            await asyncio.sleep(p.hint_mid_answer)
            self._hint()
            await asyncio.sleep(wait - p.hint_mid_answer)
        elif chance < p.finished:
            await asyncio.sleep(p.wait_if_unsure)
        self._reply()

    async def _chance_in_time(self) -> float:
        return await asyncio.wait_for(self._chance_finished(self.text), self._patience.wait_for_chance)

    def _plan(self, chance: float, wait: float) -> str:
        p = self._patience
        if chance < p.unfinished:
            return f"Waiting up to {wait}s more"
        return f"Waiting {p.wait_if_unsure}s more" if chance < p.finished else "Replying now"

    async def _hint_if_silent(self) -> None:
        await asyncio.sleep(self._patience.hint_before_answer)
        self._hint()

    async def _give_up_on_transcript(self) -> None:
        await asyncio.sleep(self._patience.wait_for_transcript)
        self._transcript_due = False
        note("WAIT", f"no words came within {self._patience.wait_for_transcript}s of you stopping")
        if without_fillers(self.text):
            self._reply()
        else:
            self._done_pressed = False
            await self._hint_if_silent()

    def _set_timer(self, work) -> None:
        self._stop_timer()
        self._timer = asyncio.create_task(work)

    def _stop_timer(self) -> None:
        if self._timer:
            self._timer.cancel()
            self._timer = None
