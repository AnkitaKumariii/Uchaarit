"""How a chat starts: never twice the same, and always with something they can answer."""

import re

import pytest

from server.bring_back import WELCOMES
from server.chat_report import asked_in
from server.coach import OPENINGS
from server.first_win import EASY_QUESTIONS, HELLOS, first_question
from server.opening_list import EVERYDAY, GETTING_QUESTIONS, INTRODUCE_YOURSELF
from server.openings import HOW_MANY_OTHERS, Deck, new_subjects, opening, read_deck
from server.tests.test_conversation import DECK, conversation


def test_every_question_has_its_turn_before_one_comes_back():
    asked = [Deck(7, used).deal(EVERYDAY) for used in range(len(EVERYDAY) + 1)]
    assert set(asked[:-1]) == set(EVERYDAY) and asked[-1] == asked[0]
    assert asked[:5] != [Deck(8, used).deal(EVERYDAY) for used in range(5)]


@pytest.mark.parametrize("mode", ["everyday", "interview"])
def test_two_chats_in_a_row_never_start_the_same_way(mode):
    said = [opening(mode, Deck(3, used)) for used in range(60)]
    assert len(set(said)) == len(said)
    assert all(a.split(".")[0] != b.split(".")[0] for a, b in zip(said, said[1:]) if mode == "interview")


def test_the_questions_suit_anyone_and_are_easy_to_hear():
    assert len(EVERYDAY) >= 200 and len(set(EVERYDAY)) == len(EVERYDAY)
    for question in (*EVERYDAY, *(easy.question for easy in EASY_QUESTIONS)):
        assert 4 <= len(question.split()) <= 17, question
        assert question.count("?") + question.count(".") == 1, question
        assert not re.match(r"(do|did|does|have|has|are|is it true|can|will)\b", question, re.IGNORECASE), question


def test_the_question_is_found_after_any_greeting():
    """The page and the report show the question alone."""
    for used in range(300):
        deck = Deck(1, used)
        assert asked_in(opening("everyday", deck)) == deck.deal(EVERYDAY)
        assert deck.deal(INTRODUCE_YOURSELF) in asked_in(opening("interview", deck, getting_questions=True))
        first = first_question("everyday", deck)
        assert asked_in(first.opening) == first.question
    assert not any("?" in text for text in (*WELCOMES, *HELLOS))


def test_an_interview_for_a_job_says_that_the_questions_are_coming():
    said = opening("interview", DECK, getting_questions=True)
    assert DECK.deal(GETTING_QUESTIONS) in said and DECK.deal(GETTING_QUESTIONS) not in opening("interview", DECK)


def test_what_the_page_sends():
    assert read_deck("4821.17") == Deck(4821, 17)
    for wrong in ("", "hello", "1", "1.", "-1.2", "1.2.3", "9999999.1", "٣.٤"):
        assert read_deck(wrong).used == 0


def test_new_subjects_are_not_the_one_they_started_with():
    for used in range(50):
        about = new_subjects(Deck(2, used))
        offered = [question for question in EVERYDAY if question in about]
        assert len(offered) == HOW_MANY_OTHERS and Deck(2, used).deal(EVERYDAY) not in offered


@pytest.mark.parametrize("mode", ["everyday", "interview"])
async def test_the_coach_opens_with_it_and_knows_other_subjects(mode):
    async with conversation(["We played cricket near the lake."], mode=mode) as (browser, sarvam):
        await browser.until(type="coach", text=opening(mode, DECK))
        assert opening(mode, DECK) != OPENINGS[mode]
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="answer", number=1)
        told = next(chat for chat in sarvam.chats if chat.get("stream"))["messages"][0]["content"]
        assert ("move on to one of these" in told.replace("\n", " ")) == (mode == "everyday")
