"""Notices some of the mistakes that Saaras tidies away.

Saaras v4 sometimes writes "I bought a phone" when someone said "I buyed a phone". Nothing in the text shows it, so the older
Saaras v3 hears the same words again. It hears less well, but it tidies less.

Neither can be trusted alone. So this only counts when they differ in one place, and what the older one heard there is a
mistake that the newer one's words put right.
"""

from sarvamai import AsyncSarvamAI

from .azure import to_wav
from .config import Settings
from .delivery import Word
from .fixes import Change, changes, plain, sound_alike, without_fillers

ROUND_IT = 0.3  # Seconds of sound kept before the first word and after the last.
MOST_WORDS = 4  # In the one difference, with a word on each side. More is not a tidied mistake.


class Tape:
    """The last seconds of the microphone, in memory only. It is gone when the chat ends."""

    def __init__(self, seconds: float, rate: int):
        self._longest = seconds + 2 * ROUND_IT
        self._rate = rate
        self._sound = bytearray()
        self._dropped = 0  # Bytes since the start of the chat that are gone.

    def add(self, audio: bytes) -> None:
        self._sound += audio
        # Twice as long as one answer can be, because it is only heard again once the coach has begun to speak.
        if (extra := len(self._sound) - self._bytes(2 * self._longest)) > 0:
            del self._sound[:extra]
            self._dropped += extra

    def cut(self, words: list[Word]) -> bytes:
        """The sound of these words. Empty if it is too long, or no longer here."""
        times = [time for word in words for time in (word.start, word.end) if time is not None]
        if not times or max(times) - min(times) + 2 * ROUND_IT > self._longest:
            return b""
        start = self._bytes(max(0.0, min(times) - ROUND_IT)) - self._dropped
        end = self._bytes(max(times) + ROUND_IT) - self._dropped
        return bytes(self._sound[start:end]) if start >= 0 else b""

    def _bytes(self, seconds: float) -> int:
        return int(seconds * self._rate) * 2


async def hear_again(client: AsyncSarvamAI, settings: Settings, sound: bytes) -> str:
    # "translit" keeps English in English letters. In "verbatim", this one often writes it in Hindi letters.
    answer = await client.speech_to_text.transcribe(
        file=("answer.wav", to_wav(sound, settings.mic_rate), "audio/wav"),
        model=settings.listen_again_model,
        mode="translit",
        language_code="en-IN",
        request_options={"timeout_in_seconds": settings.wait_to_hear_again, "max_retries": 0},
    )
    return answer.transcript


def only_difference(heard: str, again: str) -> Change | None:
    """What they may have said, and what was written. None if it can't be a tidied mistake."""
    heard = without_fillers(heard)
    found = [change for change in changes(without_fillers(again), heard) if plain(change.said) != plain(change.better)]
    if len(found) != 1 or not found[0].said:
        return None
    change = found[0]
    said, better = change.said.split(), change.better.split()
    if max(len(said), len(better)) > MOST_WORDS or sound_alike(change.said, change.better):
        return None
    ours = {word.lower() for word in said}
    new = [word for word in better if word.lower() not in ours]
    if any(char.isdigit() for char in change.said + change.better):
        return None
    # A name that was spelled another way. The first word of the answer always has a capital letter.
    if any(word[:1].isupper() and word != "I" and not heard.startswith(word) for word in new):
        return None
    return change
