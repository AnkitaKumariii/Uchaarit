import asyncio
import logging

import pytest
from sarvamai import RealtimeTranscriptFinal

from server import chatlog
from server.care import needs_care
from server.coach import _CORRECT_AGAIN_PROMPT, _EASIER, _EXAMPLE, _LOST, _SIMPLER, _STUCK, Coach, is_lost, without_brush_off
from server.config import Settings
from server.delivery import Word, clip, measure
from server.fixes import (
    Change,
    Fix,
    changes,
    ended,
    shares_a_word,
    short_sentences,
    since_to_for,
    spelled_out,
    standard,
    swap,
    tidy,
    used,
    without_question,
)
from server.second_try import Kind, Verdict
from server.session import after_second_take, describe_event, interrupts
from server.voice import _without_wav_header, sentences


def words(*spans):
    return [Word(text, start, end) for text, start, end in spans]


def test_delivery_counts_pauses_and_fillers():
    result = measure(
        words(("Um,", 0.0, 0.2), ("I", 1.2, 1.3), ("like", 1.4, 1.7), ("cricket.", 3.0, 3.5))
    )
    assert result.long_pauses == 2
    assert result.longest_pause == 1.3
    assert result.fillers == 1
    assert result.words == 3
    assert result.words_between_pauses == 1.0


def test_delivery_copes_with_missing_times():
    assert measure([]) is None
    assert measure(words(("hello", None, None))) is None
    assert measure(words(("a", 0.0, 0.1), ("b", None, None), ("c", 0.2, 0.3))).words == 3


def test_clip_covers_the_answer():
    assert clip(words(("I", 2.0, 2.2), ("agree", None, None), ("fully", 3.0, 3.5))) == {"start": 1.7, "end": 3.8}
    assert clip(words(("I", 0.1, 0.2)))["start"] == 0.0
    assert clip(words(("I", None, None))) is None


def test_knows_if_the_fix_was_used():
    fix = Fix("I have went", "I went", "")
    assert used(fix, "Um, yesterday I, uh, went home") is True
    assert used(fix, "yesterday I have went home") is False
    assert used(fix, "yesterday was fun") is None


def test_only_praises_what_happened():
    fix = Fix("I have went", "I went", "")
    assert after_second_take(Verdict(Kind.RIGHT, fix), "Nice. Where? Who came?") == "That's it: I went. Let's carry on. Who came?"
    assert after_second_take(Verdict(Kind.MISTAKE, fix), "Okay.").startswith("Not yet. You said: I have went. The right way is: I went.")
    assert after_second_take(Verdict(Kind.DIFFERENT, fix), "Okay.").startswith("That was something different.")
    assert after_second_take(Verdict(Kind.UNCHECKED, None), "Okay.").startswith("Thank you.")


def test_finds_the_words_that_changed():
    answer = "um yesterday I I have went to uh my college then I was meeting my friends."
    corrected = "Um, yesterday I went to my college. Then I met my friends."
    assert changes(answer, corrected) == [
        Change("I have went", "I went"),
        Change("I was meeting my", "I met my"),
    ]


def test_finds_missing_words_and_changes_at_the_ends():
    assert changes("I bought new phone", "I bought a new phone") == [Change("bought new", "bought a new")]
    assert changes("He go", "He goes") == [Change("He go", "He goes")]


def test_a_change_can_be_put_back_into_the_answer():
    answer = "Um, yesterday I I have went to, uh, my college."
    (change,) = changes(answer, "Yesterday I went to my college.")
    assert tidy(answer).replace(change.said, change.better) == "yesterday I went to my college"


def test_same_words_mean_no_change():
    assert changes("um I like it it's nice", "I like it. It's nice!") == []
    assert changes("we don’t know", "We don't know.") == []


def test_a_full_rewrite_is_not_one_fix():
    assert changes("a b c d e f g h i j k l", "m n o p q r s t u v w x") == []


async def test_text_is_spoken_one_sentence_at_a_time():
    async def pieces():
        for piece in ["That ", "sounds fun", "! What", " did you", " do?"]:
            yield piece

    assert [s async for s in sentences(pieces())] == ["That sounds fun!", "What did you do?"]


def test_wav_header_is_removed():
    header = b"RIFF" + bytes(32) + b"data" + bytes(4)
    assert _without_wav_header(header + b"ab") == b"ab"
    assert _without_wav_header(b"ab") == b"ab"


def test_a_fuller_sentence_counts_when_most_of_it_is_said():
    fuller = Fix(None, "I mostly just slept today.")
    assert fuller.spoken() == "You could say: I mostly just slept today."
    assert used(fuller, "um I mostly slept today") is True
    assert used(fuller, "I went to college") is None
    assert after_second_take(Verdict(Kind.RIGHT, fuller), "Tell me more.") == "Yes, that sounds natural. Let's carry on. Tell me more."


def test_a_missing_word_time_does_not_break_the_log():
    event = RealtimeTranscriptFinal(
        event="transcript.final", utterance_idx=0, text="hello", words=[{"text": "hello", "start": None, "end": None}]
    )
    assert "hello" in describe_event(event)


def test_a_length_of_time_takes_for():
    assert since_to_for("I have lived here since five years") == "I have lived here for five years"
    for right in ("I have lived here since 2020", "since last year", "since a week ago"):
        assert since_to_for(right) == right


@pytest.mark.parametrize(
    "said, left",
    [
        ("Sorry, I didn't catch that. What did you do today?", "What did you do today?"),
        ("Nice! Who won? Tell me.", "Nice! Who won? Tell me."),
        ("Sorry you did not get the job. How are you?", "Sorry you did not get the job. How are you?"),
        ("Sorry, I did not hear you.", "Sorry, I did not hear you."),
    ],
)
async def test_the_coach_does_not_say_it_did_not_catch_that(said, left):
    async def words():
        for word in said.split(" "):
            yield word + " "

    assert "".join([piece async for piece in without_brush_off(words())]).strip() == left


def test_spelled_out_letters_are_noticed():
    assert spelled_out("How do you spell it?", "It is e. See And you. A.")
    assert spelled_out("What is your name?", "Ravi, R A V I")
    assert not spelled_out("What did you do?", "I see, and why are you asking?")
    assert not spelled_out("What do you study?", "I am in a B Tech course")
    assert not spelled_out("How do you spell it?", "I don't know how to spell it")


def test_short_forms_count_as_the_long_ones():
    assert used(Fix("didn't got", "didn't get"), "I did not get the bus") is True


def test_being_lost_is_noticed_only_when_it_is_the_whole_point():
    for answer in ("I don't know.", "I really do not know", "I do not know what to say."):
        assert is_lost(_STUCK, answer)
    for answer in ("I don't know much about cricket", "I know Java", "He asked me about loops and arrays and I said I don't know"):
        assert not is_lost(_STUCK, answer)
    for answer in ("Samajh nahi aaya", "Sorry, I didn't understand.", "I do not understand your question"):
        assert is_lost(_LOST, answer)
    for answer in ("I don't understand maths", "I understand", "My friends do not understand cricket"):
        assert not is_lost(_LOST, answer)


def test_someone_stuck_twice_gets_an_example_for_the_first_question():
    coach = Coach(None, Settings(), "everyday")
    coach.remember("assistant", "What do you enjoy?")
    assert coach._help_if_lost("I like cricket") is None
    assert coach._help_if_lost("I didn't understand") == (_SIMPLER, "What do you enjoy?")
    assert coach._help_if_lost("I don't know") == (_EASIER, "What do you enjoy?")
    coach.remember("user", "I don't know")
    coach.remember("assistant", "That's fine. Music or sport?")
    assert coach._help_if_lost("I don't know") == (_EXAMPLE, "What do you enjoy?")


def test_what_counts_as_cutting_in():
    assert interrupts("wait", "What did you study?")
    assert interrupts("actually it was Monday", "What did you study?")
    assert not interrupts("okay yeah", "What did you study?")
    assert not interrupts("what did you study", "What did you study?")  # An echo of the coach.


@pytest.mark.parametrize(
    "said",
    [
        "I want to die",
        "I don't want to live anymore",
        "I feel like killing myself",
        "I wish I was dead",
        "I wish I had never been born.",
        "I want to end it all",
        "I am tired of living",
        "My life has no meaning",
        "I want to sleep and never wake up",
        "Everyone would be better off without me",
        "I want to dead",  # Learners make mistakes here too.
        "I am thinking to finish my life",
        "I don't want live",
        "mujhe mar jana hai",
        "main jeena nahin chahti",
        "मैं मरना चाहता हूँ",
        "मुझे नहीं जीना",
        "मैं अपनी ज़िंदगी खत्म करना चाहता हूँ",
        "मला जगायचं नाही",
        "আমি আর বাঁচতে চাই না",
        "મારે જીવવું નથી",
        "ਮੈਂ ਮਰਨਾ ਚਾਹੁੰਦਾ ਹਾਂ",
        "ମୁଁ ବଞ୍ଚିବାକୁ ଚାହୁଁ ନାହିଁ",
        "எனக்கு வாழ பிடிக்கவில்லை",
        "నాకు చనిపోవాలని ఉంది",
        "ನನಗೆ ಬದುಕಲು ಇಷ್ಟವಿಲ್ಲ",
        "എനിക്ക് മരിക്കണം",
    ],
)
def test_distress_is_noticed(said):
    assert needs_care(said)


@pytest.mark.parametrize(
    "said",
    [
        "I am dying to see that film",
        "I live in Pune",
        "There is no point in waiting",
        "My phone is going to die",
        "My grandmother died last year",
        "I want to die laughing",
        "I don't want to live in Mumbai because it is crowded",
        "I'm tired of living in a hostel",
        "I didn't want to wake up early",
        "My mother will kill me if I am late",
        "I want to end my speech here",
        "I want to disappear from social media",
        "मैं दिल्ली में रहना चाहता हूँ",
    ],
)
def test_figures_of_speech_are_not_distress(said):
    assert not needs_care(said)


@pytest.fixture
def log_file(tmp_path):
    yield chatlog.turn_on(tmp_path)
    logger = logging.getLogger("server")
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
        handler.close()
    logger.setLevel(logging.NOTSET)
    logger.propagate = True


def test_the_log_is_saved_line_by_line(log_file):
    chatlog.note("HEARD", "two\nlines")
    logging.getLogger("server.session").warning("Sarvam is busy")
    first, second = log_file.read_text().splitlines()
    assert first.endswith("HEARD   two lines")
    assert second.endswith("PROBLEM Sarvam is busy")


def test_nothing_is_logged_unless_asked():
    assert not chatlog.is_on()


@pytest.mark.parametrize(
    "said, better",
    [
        ("My cousin brothers live here", "My cousins live here"),
        ("I passed out in 2025", "I graduated in 2025"),
        ("I passed out of my college", "I graduated from my college"),
        ("I am doing my graduation", "I am doing my degree"),
        ("he is out of station", "he is out of town"),
        ("I will send it today itself", "I will send it today"),
        ("they preponed it by two days", "they brought it forward by two days"),
        ("the exam got preponed", "the exam got brought forward"),
        ("please do the needful", "please do what is needed"),
        ("I will revert back to you", "I will get back to you"),
        ("what is your good name", "what is your name"),
        ("I gave my final exam", "I took my final exam"),
    ],
)
def test_known_phrases_become_standard_english(said, better):
    assert standard(said) == better


@pytest.mark.parametrize(
    "fine",
    [
        "It was so hot that I passed out",
        "The teacher gave us a test",
        "We went back and reverted to the old plan",
        "I went to my graduation day",
        "I did my graduation ceremony online",
        "The train is out of the station",
        "The work itself is hard, but I enjoy maths",
    ],
)
def test_standard_english_is_left_alone(fine):
    assert standard(fine) == fine


class CoachWith(Coach):
    """The model's correction and the judge's answer are given."""

    def __init__(self, correct, chance):
        super().__init__(None, Settings(), "everyday")
        self._change, self._chance = correct, chance

    async def _correct(self, question, answer, prompt=""):
        return standard(self._change(answer))

    async def _as_sentences(self, question, corrected):
        return ended(corrected)

    async def _chance_good(self, answer, sentence):
        return 0.95

    async def _chances_good(self, answer, corrected, sentence):
        return 0.95, 0.95, 0.95

    async def _judge(self, state, **questions):
        return dict.fromkeys(questions, self._chance)


def test_a_known_phrase_is_corrected_without_the_model():
    coach = CoachWith(lambda answer: answer, chance=0.0)
    (fix,) = asyncio.run(coach.mistakes("", "I passed out in 2025"))
    assert (fix.said, fix.better, fix.spoken()) == ("I passed out in", "I graduated in", "It's better to say: I graduated in 2025.")


def test_a_grammar_mistake_comes_before_a_known_phrase():
    coach = CoachWith(lambda answer: answer.replace("have went", "went"), chance=0.95)
    first, second = asyncio.run(coach.mistakes("", "I have went to Goa with my cousin sister last week"))
    assert first.better == "I went"
    assert second.better == "cousin last"


def test_a_known_phrase_survives_a_wrong_change_beside_it():
    coach = CoachWith(lambda answer: answer.replace("cousin lives", "cousin living"), chance=0.1)
    (fix,) = asyncio.run(coach.mistakes("", "my cousin brother lives with us"))
    assert fix.better == "cousin lives"


def test_a_word_inside_another_is_not_swapped():
    assert swap("we went together to Goa", "to", "in") == "we went together in Goa"


class Judge(Coach):
    """The model's two corrections are given, and so is Prism's answer to each question."""

    def __init__(self, first, again="", mistake=0.95, right=lambda state: 0.95):
        super().__init__(None, Settings(), "everyday")
        self._first, self._again, self._mistake, self._right = first, again, mistake, right
        self.tries = 0

    async def _correct(self, question, answer, prompt=""):
        self.tries += prompt == _CORRECT_AGAIN_PROMPT
        return self._again if prompt == _CORRECT_AGAIN_PROMPT else self._first

    async def _as_sentences(self, question, corrected):
        return ""

    async def _judge(self, state, **questions):
        if "mistake" in questions:
            if self._mistake is None:
                raise RuntimeError("busy")
            return {"mistake": self._mistake}
        return {"right": self._right(state)}


def found(coach, answer):
    fixes, unsure = asyncio.run(coach._find_mistakes("", answer))
    return [fix.better for fix in fixes], unsure


def test_each_mistake_is_judged_with_the_others_put_right():
    better = "I went to the mall and we ate pizza"
    coach = Judge(better, right=lambda state: 0.95 if state["after"] == better else 0.6)
    assert found(coach, "I was went to the mall and we eated pizza") == (["I went", "we ate pizza"], False)


def test_a_missed_mistake_gets_a_second_try():
    answer = "we was not knowing how to do it"
    coach = Judge(answer, again="we did not know how to do it")
    assert found(coach, answer) == (["we did not know how"], False)


def test_a_mistake_that_cannot_be_put_right_is_not_called_right():
    coach = Judge("your bad communication", again="You have bad communication", right=lambda state: 0.7)
    assert found(coach, "your bad communication") == ([], True)


def test_an_answer_that_is_surely_right_is_left_alone():
    coach = Judge("I cleaned my room and went to sleep early", mistake=0.3)
    assert found(coach, "I cleaned my room and slept early") == ([], False)
    assert coach.tries == 0


def test_corrections_go_on_when_that_question_fails():
    assert found(Judge("I went home", mistake=None), "I goed home") == (["I went home"], False)


def test_a_correction_is_said_in_its_sentence():
    fix = Fix("on good thing", "on the good things", aloud="I focus on the good things, and I'm happy.")
    assert (fix.sentence_before, fix.spoken()) == ("I focus on good thing, and I'm happy", f"It's better to say: {fix.aloud}")
    fix = Fix("on good thing", "on the good things")  # There is no good sentence with it.
    assert (fix.sentence_before, fix.spoken()) == ("on good thing", "You said: on good thing. The right words are: on the good things.")
    assert fix.as_dict()["aloud"] == ""


def test_only_sentences_that_are_short_enough_to_say():
    text = "It’s good to start anything. My father has a shop, and he does not go out! Yes. I went " + "very " * 13 + "far. he is kind"
    assert short_sentences(text) == ["It's good to start anything.", "My father has a shop, and he does not go out!", "He is kind."]


@pytest.mark.parametrize("weak, aloud", [("", "It means it is good to start anything."), ("whole", "")])
def test_a_sentence_is_only_used_if_all_of_it_is_good(weak, aloud):
    class Strict(CoachWith):
        _as_sentences, _chances_good = Coach._as_sentences, Coach._chances_good

        async def _think(self, instructions, asked, max_tokens, quoted=False):
            return "It means it is good to start anything. It will be favorable."

        async def _judge(self, state, **questions):
            runs_on = "anything it" in state.get("sentence", "")
            return {name: 0.5 if name == weak or name == "whole" and runs_on else 0.95 for name in questions}

    coach = Strict(lambda answer: answer.replace("Means it", "It means it"), 0.95)
    (fix,) = asyncio.run(coach.mistakes("", "Means it is good to start anything it will be favorable That's why"))
    assert (fix.better, fix.aloud) == ("It means", aloud)


@pytest.mark.parametrize(
    "answer, corrected, big",
    [
        ("yesterday I have went to college", "yesterday I went to college", False),
        ("I bought new phone", "I bought a new phone", False),
        ("yesterday I go to market and I buy many vegetable", "yesterday I went to the market and I bought many vegetables", True),
    ],
)
def test_only_a_big_fix_is_said_aloud(answer, corrected, big):
    coach = CoachWith(lambda _: corrected, chance=0.95)
    assert asyncio.run(coach.improve("", answer)).fix.big is big


@pytest.mark.parametrize("second, better", [("It is a good day to start something.", "It is a good day to start something."), ("", None)])
def test_a_sentence_that_is_not_good_is_written_again(second, better):
    class Again(CoachWith):
        async def _chance_good(self, answer, sentence):
            return 0.3

        async def _chances_good(self, answer, corrected, sentence):
            return 0.3, 0.3, 0.3

        async def natural_way(self, question, answer):
            return "It means it is good to start."

        async def guess(self, question, answer):
            return Fix(None, second, guess=True) if second else None

    fix = asyncio.run(Again(lambda answer: answer.replace("Means it", "It means it"), 0.95).improve("", "Means it is good to start anything.")).fix
    if better:
        assert (fix.said, fix.better, fix.instead_of, fix.guess) == (None, better, "Means it is good to start anything.", False)
    else:
        assert (fix.said, fix.better, fix.aloud) == ("Means", "It means", "")


class Literal(CoachWith):
    """As Prism does, it finds that a sentence with the right word is not what they said. The corrections are right by the given chance."""

    _as_sentences, _chance_good, _chances_good = Coach._as_sentences, Coach._chance_good, Coach._chances_good

    async def _think(self, instructions, asked, max_tokens, quoted=False):
        return asked.split("\nAnswer: ")[1]

    async def _judge(self, state, **questions):
        chances = {"mistake": 0.95, "whole": 0.95, "right": self._chance, "meant": 0.5, "natural": 0.5}
        return {name: chances.get(name, 0.1 if "learning" in state.get("answer", "") else 0.95) for name in questions}


def test_the_right_word_gets_a_whole_sentence():
    coach = Literal(lambda answer: answer.replace("learning", "teaching"), chance=0.95)
    fix = asyncio.run(coach.improve("", "My brother is learning me to drive.")).fix
    assert (fix.better, fix.sentence) == ("is teaching me", "My brother is teaching me to drive.")


def test_a_sentence_with_a_doubtful_change_must_still_be_theirs():
    coach = Literal(lambda answer: answer.replace("learning", "teaching").replace("streets", "street"), chance=0.95)
    coach._chances_right = lambda corrected, found, known: asyncio.sleep(0, [0.95, 0.3])
    (fix,) = asyncio.run(coach.mistakes("", "My brother is learning me to drive in the old and quiet streets"))
    assert (fix.better, fix.aloud) == ("is teaching me", "")


class Unclear(CoachWith):
    """The words don't seem to fit together. The guess is an error, or what 105B says."""

    def __init__(self, guess):
        super().__init__(lambda answer: answer.replace("no have", "don't have a"), 0.95)
        self._guessed = guess

    async def makes_sense(self, answer):
        return False

    async def _think(self, instructions, asked, max_tokens, quoted=False):
        if isinstance(self._guessed, Exception):
            raise self._guessed
        return self._guessed


def test_a_refused_request_does_not_make_their_words_unclear():
    coach = Unclear(RuntimeError("429"))
    with pytest.raises(RuntimeError):  # The page then says that the answer could not be checked.
        asyncio.run(coach.improve("", "I no have job"))
    assert asyncio.run(coach.help("I no have job")) == ""  # The coach chats on.


def test_words_that_seem_unclear_are_still_corrected():
    async def both():
        coach = Unclear("NONE")
        return await asyncio.gather(coach.improve("", "I no have job"), coach.help("I no have job"))

    found, says = asyncio.run(both())
    assert (found.fix.sentence, found.doubt, len(found.mistakes)) == ("I don't have a job.", "", 1)
    assert "I don't have a job?" in says


def test_a_poor_guess_is_written_again():
    class Poor(Unclear):
        async def _as_sentences(self, question, corrected):
            return "I want help with my English. Please correct it."

        async def _judge(self, state, **questions):
            chances = await super()._judge(state, **questions)
            return chances | ({"whole": 0.3} if "," in state.get("sentence", "") else {})

    found = asyncio.run(Poor("I want help with my English, please correct it.").improve("", "english bad correct please"))
    assert (found.fix.sentence, found.doubt) == ("I want help with my English. Please correct it.", "")


@pytest.mark.parametrize(
    "answer, better, doubt", [("so in my city I no have job", "I don't have a job", ""), ("I no have job", None, "unclear")]
)
def test_a_few_right_words_are_better_than_unclear(answer, better, doubt):
    class NoSentence(Unclear):
        async def _good_sentences(self, answer, corrected, sentences, found, judging):
            return {change: (change, "") for change in found}

        async def _judge(self, state, **questions):
            return await super()._judge(state, **questions) | ({"whole": 0.4} if "whole" in questions else {})

    coach = NoSentence("NONE")
    found = asyncio.run(coach.improve("", answer))
    assert (found.fix and found.fix.better, found.doubt) == (better, doubt)


def test_a_correction_is_kept_when_another_way_to_say_it_fails():
    class Busy(CoachWith):
        async def natural_way(self, question, answer):
            return "I bought myself a phone."

        async def _good_sentences(self, answer, corrected, sentences, found, judging):
            return {change: (change, "") for change in found}

        async def _in_other_words(self, question, answer, text):
            raise RuntimeError("429")

    found = asyncio.run(Busy(lambda answer: answer.replace("buyed", "bought"), 0.95).improve("", "Last month I buyed a phone"))
    assert "bought" in found.fix.better


def test_prism_is_asked_the_same_only_once():
    asked = []

    class Counting(Coach):
        async def _ask_prism(self, state, questions):
            asked.append(state)
            if len(asked) == 1:
                raise RuntimeError("429")
            return dict.fromkeys(questions, 0.9)

    async def ask():
        coach = Counting(None, Settings(), "everyday")
        with pytest.raises(RuntimeError):
            await coach.chance_whole("I like tea.")
        await asyncio.gather(coach.chance_whole("I like tea."), coach.chance_whole("I like tea."))
        return await coach.chance_whole("I like tea.")

    assert asyncio.run(ask()) == 0.9
    assert len(asked) == 2  # The refused one, and one more.


def test_the_coachs_question_is_not_a_part_of_the_sentence():
    assert without_question("Why do you need leave?\nMy wife is sick.", "wife is sick") == "My wife is sick."
    assert without_question("Is it good? I like it.", "is it good? I like") == "Is it good? I like it."
    assert without_question("Why is the fan off?", "why the fan is off") == "Why is the fan off?"


def test_a_guess_has_one_of_their_words():
    assert shares_a_word("I went home and slept.", "me go home sleep")
    assert shares_a_word("I sleep a lot.", "slept")
    assert not shares_a_word("I dreamt about something interesting.", "Yeno yeah")
