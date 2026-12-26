"""Where the topics come from."""

from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from server import topics
from server.config import Settings
from server.interview import ROLES
from server.tests.fake_sarvam import TOPIC
from server.topic_list import EASY, HARD, MEDIUM, TOPICS
from server.topics import LISTED, NotAnArea, of_the_day, pick, read, write


def sarvam(says: str | Exception):
    async def completions(**asked):
        if isinstance(says, Exception):
            raise says
        client.asked.append(asked)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=says))])

    client = SimpleNamespace(chat=SimpleNamespace(completions=completions), asked=[])
    return client


def test_the_list_is_complete():
    assert set(TOPICS) == {"general", *ROLES} - {"any"}
    assert len(LISTED) > 100 and len({t.text for t in LISTED.values()}) == len(LISTED)
    for levels in TOPICS.values():
        assert list(levels) == [EASY, MEDIUM, HARD]
        for found in levels.values():
            assert len(found) >= 3
            for text, points, words in found:
                assert len(text.split()) <= 16 and len(points) == len(words) == 3
                assert all(word.count(": ") == 1 for word in words)


def test_a_new_topic_is_never_the_one_they_just_saw():
    seen = pick("sales", EASY).text
    assert all(pick("sales", EASY, seen).text != seen for _ in range(50))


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


def test_a_topic_with_missing_parts_is_not_used():
    assert read(TOPIC.replace("Ask: Why do people choose it?\n", "").splitlines(), "nursing", EASY) is None
    assert read(["Topic: Nursing", "Ask: a?", "Ask: b?", "Ask: c?"], "nursing", EASY) is None
