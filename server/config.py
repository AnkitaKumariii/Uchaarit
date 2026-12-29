"""Every number and model name worth tuning lives here."""

from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class Patience:
    """How long the coach waits before it speaks. All times in seconds."""

    # Chance that the answer is finished, from Sarvam Prism (0 to 1).
    finished: float = 0.7
    unfinished: float = 0.35

    # The coach's voice never starts sooner than this after the learner goes quiet, because a gap
    # of a second and a half between two sentences is normal. Very short answers don't need it.
    breath: float = 1.4
    breath_after_words: int = 3

    # Extra wait when we can't tell, and when the learner is clearly mid-thought.
    wait_if_unsure: float = 1.2
    wait_if_unfinished: float = 3.5
    wait_if_broken_off: float = 6.0  # They stopped on "and" or "um", so there is surely more.

    # When to offer a sentence starter.
    hint_mid_answer: float = 2.5
    hint_before_answer: float = 6.0

    # Give up waiting for the last piece of transcript after this long.
    wait_for_transcript: float = 3.0

    # The same for Prism's answer. Then it counts as "can't tell".
    wait_for_chance: float = 2.0


# How fast the coach speaks, which learners choose. The second number is for a sentence they are about to say themselves.
# Bulbul takes 0.5 to 2. At 1.1, this voice says about 206 words a minute.
SPEEDS = {"slow": (0.85, 0.7), "normal": (1.1, 0.8), "fast": (1.3, 0.9)}


@dataclass(frozen=True)
class Settings:
    listen_model: str = "saaras:v4"
    talk_model: str = "sarvam-105b-conversations"
    think_model: str = "sarvam-105b"
    judge_model: str = "sarvam-prism"
    voice_model: str = "bulbul:v4-flash"
    translate_model: str = "sarvam-translate:v1"
    rewrite_model: str = "gemma4"  # An open model that Sarvam runs. It answers without thinking first, so it is quick.
    question_model: str = "gemini-3.5-flash-lite"  # Only with a Gemini key. See questions.py.

    voice: str = "aparna_en_edtech"  # Sarvam's first pick for an English tutor.
    voice_pace: float = SPEEDS["normal"][0]
    slow_pace: float = SPEEDS["normal"][1]
    voice_starts_at: int = 30  # Letters Bulbul waits for before it speaks. The least it takes; its default is 50.

    # How sure Prism must be that a fix is needed and right before we show it (0 to 1).
    # In our tests, right fixes scored 0.85 or more.
    sure_of_fix: float = 0.8

    # The chance that an answer has a mistake at all. Below the first, no correction of it is shown. From the second, a
    # correction that was missing or not sure gets a second try. In our tests, 42 wrong answers scored 0.82 or more,
    # and 30 of 32 right ones 0.65 or less.
    surely_no_mistake: float = 0.5
    sure_of_mistake: float = 0.8

    # The same, for a fuller way to say a short answer. Lower, because it is only a suggestion.
    sure_of_fuller: float = 0.75

    # The same, that an answer said better in the report has nothing they did not say. High, because the report can do
    # without it. In our few tests, good versions scored 0.94 or more, and a subtly wrong one 0.87.
    sure_of_same_facts: float = 0.9

    # Before a sentence is shown or said for them to repeat: at least this chance that it is whole, correct and natural,
    # and that it is what they said. In our tests, 26 of 26 good sentences scored 0.75 or more, and 23 of 24 bad ones 0.70 or
    # less. Sentences that changed the facts scored 0.24 or less for the second.
    sure_of_sentence: float = 0.75
    sure_it_is_theirs: float = 0.6

    # At least this chance that a second try says what it was meant to say, in any words. In our tests,
    # 23 that did scored 0.68 or more, and 15 that did not 0.15 or less.
    sure_it_says_the_same: float = 0.4

    # The coach says a correction aloud if this many words were wrong, and at least this part of the answer. Anything smaller
    # is only shown under the chat, so that it does not stop the talk.
    big_fix_words: int = 3
    big_fix_part: float = 0.2

    # Saaras v4 sometimes writes good English when a mistake was said. If an answer seems to have none, an older Saaras listens
    # to it again. See second_hearing.py. It is only shown, and only as "if you said". With computer voices it noticed 3 of 13
    # hidden mistakes, and left all 156 good sentences alone.
    listen_again: bool = True
    listen_again_model: str = "saaras:v3"
    listen_again_after_words: int = 3
    longest_to_hear_again: float = 28.0  # Seconds. Sarvam takes less than 30 at once.
    wait_to_hear_again: float = 2.0  # Seconds. It took about 0.2.

    # At least this chance that another way to say a correct sentence is clearly more natural, and
    # it must also pass the two limits for a sentence above.
    sure_of_natural: float = 0.8

    # Answers of 2 to this many words are checked for making sense. Below this chance, the coach says
    # what they probably meant and asks if that is right. In our tests, jumbled answers scored 0.39 or less, and clear ones 0.84 or more.
    sense_check: int = 5
    sure_of_sense: float = 0.5
    sure_of_guess: float = 0.7  # At least this chance that it is what they meant. In our tests, fair guesses scored 0.72 or more.

    # How sure Prism must be that they got last time's mistake right. In our tests it never praised a wrong answer,
    # but it missed one right answer in six.
    sure_of_recall: float = 0.8

    # Ask them to put a mistake right themselves before they hear the answer. See nudge.py.
    ask_first: bool = True

    # How sure Prism must be that a reason is true before it is shown or said, and how long the coach waits to say it,
    # in seconds.
    sure_of_reason: float = 0.7
    wait_for_reason: float = 1.5

    # When an interview answer needs something that is missing: at least this chance that it is needed, and at most
    # this chance that it is there. Then the chance that they have added it, and the shortest answer to check.
    # See advice.py.
    sure_of_need: float = 0.7
    surely_missing: float = 0.5  # In our tests, what was missing scored 0.49 or less, and what was there 0.65 or more.
    sure_of_added: float = 0.7
    advise_after_words: int = 4

    # An answer of this many words or fewer also gets a fuller way to say it. Longer ones are
    # usually whole sentences already.
    short_answer: int = 3

    # How long the coach's reply waits for the correction, in seconds. It is usually ready first: in our tests it took 0.5 to 0.8,
    # and up to 1.9 for a very broken sentence, which needs the correction most.
    wait_for_fix: float = 2.5
    longest_request: int = 15  # Seconds, for one request to 105B or Prism. The library's own limit is 60.
    wait_for_first_fix: float = 3.0  # In the first win, the fix is the reply.

    # For a mock interview's questions: how long each source gets, in seconds. The learner is talking meanwhile.
    wait_for_questions: float = 8.0
    # Reading a resume for a mock interview. See resume.py. Sarvam charges Rs 1 a page.
    resume_pages: int = 2  # Only the first ones are read.
    resumes_a_day: int = 40  # For everyone together.
    resumes_at_once: int = 3
    longest_resume: int = 10 * 1024 * 1024  # Bytes.
    wait_for_upload: float = 60.0
    wait_for_resume: float = 60.0
    ask_about_resume: float = 1.5  # How often we ask Sarvam if it is ready.

    resume_seconds: int = 10 * 60  # An interview about a resume goes deeper, so it is longer than other chats online.

    # With this many seconds left, the interviewer asks the last question.
    last_question_at: float = 100.0

    # The 45-second challenge. See challenge.py. The time counts sound, so a slow connection takes nothing from it.
    challenge_seconds: int = 45
    sure_it_is_there: float = 0.5  # At least this chance that a talk has a part, such as an example.
    sure_it_is_covered: float = 0.3  # The same for a key point. Live, those covered got 0.43 or more, and others 0.16 or less.
    wait_for_topic: float = 6.0  # For each source of a topic about an area that they typed.

    # Practising pronunciation. See pronunciation.py.
    longest_try: int = 12  # Seconds. The page stops recording then.
    wait_for_azure: float = 8.0
    wait_for_voice: float = 10.0
    azure_at_once: int = 1  # All that Azure's free plan allows.
    azure_seconds_a_day: int = 60 * 60  # For everyone together. The free plan has 5 hours a month, and then refuses.
    longest_own: int = 120  # Letters in one of their own sentences.
    most_own: int = 10  # Sentences at a time.
    own_kept: int = 300  # Lists of their own sentences, for everyone together. The oldest are forgotten first.

    # The other features (beta). See extras.py. The numbers a day are for everyone together.
    extras_at_once: int = 3
    longest_message: float = 29.0  # Seconds. Dictate takes 30.
    longest_own_voice: float = 14.5  # Copying a voice takes 15. The page stops a little sooner than both.
    shortest_own_voice: float = 5.0
    messages_a_day: int = 100
    tones_a_day: int = 400
    own_voices_a_day: int = 60
    wait_for_dictate: int = 20
    wait_for_rewrite: int = 15
    wait_for_own_voice: int = 40
    guide_seconds: int = 120  # The page ends a call with the guide then. Set the same limit in Sarvam's dashboard. See guide.py.
    guide_calls_a_day: int = 20  # Sarvam's voice agents cost Rs 3.50 a minute.
    wait_for_guide: float = 10.0
    cowork_messages_a_day: int = 100  # See cowork.py.

    # Checking the pronunciation in a chat, for those who switch it on. See listen_closely.py.
    azure_seconds_in_chats: int = 45 * 60  # Of those above.
    wait_for_turn_in_chat: float = 25.0  # The learner is talking on meanwhile.
    longest_piece: float = 25.0  # Seconds. Azure takes 30 at a time.
    # How much clearer the wrong sound must be than the right one, from 0 to 100, unless a sentence is about that sound. See
    # swaps.py. In our tests with computer voices, words said right got 10 or less, and 23 of 32 said
    # wrong in free speech got 46 or more.
    sure_of_swap: float = 15.0
    # At least this chance that they meant "live" where Saaras heard "leave". In our tests, the 16 who did got 0.9 or more, and
    # the 16 who did not 0.12 or less.
    sure_they_meant: float = 0.8

    # Silence that closes one piece of speech. This is not the end of the
    # answer: turns.py decides that.
    silence_ms: int = 700

    # A voice below this part of the learner's own loudness is somebody further away, and this many seconds are let
    # through after the learner's last loud sound. See nearness.py. Chrome makes faint voices louder: one 18 dB fainter
    # than the learner's came out at 0.15 of it, and 12 dB at 0.2. A learner who drops to a quarter must still be heard.
    faint: float = 0.22
    faint_hold: float = 0.4

    # After "I'm done", how long to wait for the last words before using those on the screen, in seconds.
    wait_after_done: float = 2.5

    mic_rate: int = 16_000
    voice_rate: int = 24_000

    # Someone who talks this soon after the coach's voice starts was still answering, in seconds.
    still_answering: float = 2.0

    # Stops a forgotten tab from spending your credits.
    max_session_seconds: int = 10 * 60

    patience: Patience = field(default_factory=Patience)

    def at_speed(self, speed: str) -> "Settings":
        voice, slow = SPEEDS[speed]
        return replace(self, voice_pace=voice, slow_pace=slow)
