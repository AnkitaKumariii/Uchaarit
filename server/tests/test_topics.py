"""Where the topics come from."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from server import topics
from server.config import Settings
from server.interview import ROLES
from server.openings import Deck
from server.tests.fake_sarvam import TOPIC
from server.topic_list import EASY, HARD, MEDIUM, TOPICS
from server.topics import LISTED, NotAnArea, of_the_day, pick, read, write


def sarvam(*says: str | Exception, area: float | Exception = 0.95):
    """It says the last one again and again. area is the chance that what they typed is a subject."""

    async def completions(**asked):
        client.asked.append(asked)
        now = says[min(len(client.asked), len(says)) - 1]
        if isinstance(now, Exception):
            raise now
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=now))])

    async def create(**_):
        if isinstance(area, Exception):
            raise area
        return SimpleNamespace(answers={"area": SimpleNamespace(noul=area)})

    client = SimpleNamespace(chat=SimpleNamespace(completions=completions), decisions=SimpleNamespace(create=create), asked=[])
    return client


def test_the_list_is_complete():
    assert set(TOPICS) == {"general", *ROLES} - {"any"}
    assert len(LISTED) > 400 and len({t.text for t in LISTED.values()}) == len(LISTED)
    for levels in TOPICS.values():
        assert list(levels) == [EASY, MEDIUM, HARD]
        for found in levels.values():
            assert len(found) >= 8
            for text, points, words in found:
                assert len(text.split()) <= 16 and len(points) == len(words) == 3
                assert all(word.count(": ") == 1 for word in words)


def test_a_new_topic_is_never_the_one_they_just_saw():
    seen = pick("sales", EASY, Deck(3, 0)).text
    assert pick("sales", EASY, Deck(3, 0), besides=seen).text != seen


def test_every_topic_has_its_turn_before_one_comes_back():
    topics = TOPICS["sales"][EASY]
    assert len({pick("sales", EASY, Deck(3, used)).text for used in range(len(topics))}) == len(topics)


def test_every_everyday_topic_has_its_day():
    days = [of_the_day(date(2026, 12, 26) + timedelta(n)) for n in range(24)]
    assert len({t.text for t in days}) == 24
    assert len({t.level for t in days[:4]}) == 3


async def test_a_typed_area_gets_a_topic_from_sarvam():
    client = sarvam(TOPIC)
    topic = await write("nursing", EASY, "What is a nurse?", client, Settings())
    assert (topic.text, topic.area, topic.id) == ("What makes nursing a hard job?", "nursing", "")
    assert topic.words == ["patient care", "night shift", "ward"]
    asked = client.asked[0]["messages"][0]["content"]
    assert '"nursing"' in asked and "What is a nurse?" in asked


async def test_gemini_is_asked_first_and_only_gets_the_area(monkeypatch):
    sent = []

    async def gemini(key, settings, prompt, wanted, timeout):
        sent.append((key, prompt, wanted, timeout))
        return TOPIC.replace("nursing", "cooking").splitlines()

    monkeypatch.setattr(topics, "ask_gemini", gemini)
    client = sarvam(TOPIC)
    assert (await write("cooking", HARD, "", client, Settings(), "key")).text == "What makes cooking a hard job?"
    assert not client.asked and len(sent) == 1 and "key" not in sent[0][1]


@pytest.mark.parametrize("gemini_says", [RuntimeError("slow"), ["Topic: Cut off"]])
async def test_sarvam_steps_in_for_gemini(monkeypatch, gemini_says):
    async def gemini(*_):
        if isinstance(gemini_says, Exception):
            raise gemini_says
        return gemini_says

    monkeypatch.setattr(topics, "ask_gemini", gemini)
    assert (await write("nursing", EASY, "", sarvam(TOPIC), Settings(), "key")).text == "What makes nursing a hard job?"


async def test_there_is_always_a_topic():
    topic = await write("nursing", EASY, "", sarvam(RuntimeError("down")), Settings())
    assert "nursing" in topic.text and len(topic.points) == 3


async def test_something_that_is_not_an_area_is_refused():
    with pytest.raises(NotAnArea):
        await write("asdfgh", EASY, "", sarvam("NONE"), Settings())


async def test_nothing_is_written_for_something_that_is_not_a_subject():
    client = sarvam(TOPIC, area=0.1)
    with pytest.raises(NotAnArea):
        await write("tell a joke", EASY, "", client, Settings(), "key")
    assert not client.asked


@pytest.mark.parametrize("exam", ["SSC CGL", "neet", "ibps po", "B.Com", "JEE Mains"])
async def test_exams_are_subjects_whatever_prism_says(exam):
    assert (await write(exam, EASY, "", sarvam(TOPIC, area=0.1), Settings())).words


async def test_an_exam_does_not_let_anything_else_in():
    with pytest.raises(NotAnArea):
        await write("cat hurt", EASY, "", sarvam(TOPIC, area=0.1), Settings())


async def test_a_subject_that_cannot_be_checked_still_gets_a_topic():
    assert (await write("nursing", EASY, "", sarvam(TOPIC, area=RuntimeError("down")), Settings())).words


async def test_sarvam_gets_a_second_try_unless_it_is_down():
    client = sarvam("Topic: Cut off", TOPIC)
    assert (await write("nursing", EASY, "", client, Settings())).words
    client = sarvam(RuntimeError("down"))
    await write("nursing", EASY, "", client, Settings())
    assert len(client.asked) == 1


def test_numbered_lines_and_requests_are_read_but_not_facts():
    numbered = TOPIC.replace("Ask: Which part is the hardest?", "2. Ask 1: Describe the hardest part.")
    assert read(numbered.splitlines(), "nursing", EASY).points[0] == "Describe the hardest part."
    assert read(TOPIC.replace("Which part is the hardest?", "Nurses work 12 hours.").splitlines(), "nursing", EASY).points[0] == "Why do people choose it?"


def test_a_topic_with_missing_parts_is_not_used():
    two = TOPIC.replace("Ask: Why do people choose it?\n", "")
    assert len(read(two.splitlines(), "nursing", EASY).points) == 3  # An example can always be asked for.
    assert read(two.replace("Ask: Have you met a good nurse?\n", "").splitlines(), "nursing", EASY) is None
    assert read(["Topic: Nursing", "Ask: a?", "Ask: b?", "Ask: c?"], "nursing", EASY) is None
