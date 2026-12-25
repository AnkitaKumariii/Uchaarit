import asyncio

import pytest

from server.config import Patience
from server.turns import TurnTaker, breaks_off

QUICK = Patience(
    wait_if_unsure=0.1,
    wait_if_unfinished=0.3,
    wait_if_broken_off=0.3,
    hint_mid_answer=0.1,
    hint_before_answer=0.1,
    wait_for_transcript=0.1,
)


class Scene:
    def __init__(self):
        self.chance = 0.95
        self.replies: list[str] = []
        self.hints = 0
        self.turns = TurnTaker(QUICK, self._judge, self._reply, self._hint)

    async def _judge(self, text):
        if isinstance(self.chance, Exception):
            raise self.chance
        return self.chance

    def _reply(self):
        self.replies.append(self.turns.text)

    def _hint(self):
        self.hints += 1

    def say(self, text):
        self.turns.speech_started()
        self.turns.speech_ended()
        self.turns.heard(text, [])


@pytest.fixture
async def scene():
    scene = Scene()
    yield scene
    scene.turns.close()


async def test_replies_at_once_to_a_finished_answer(scene):
    scene.say("I had a good day.")
    await asyncio.sleep(0.03)
    assert scene.replies == ["I had a good day."]


async def test_waits_and_hints_when_mid_thought(scene):
    scene.chance = 0.05
    scene.say("I went home and")
    await asyncio.sleep(0.2)
    assert (scene.replies, scene.hints) == ([], 1)
    await asyncio.sleep(0.2)
    assert scene.replies == ["I went home and"]


async def test_joins_pieces_split_by_a_pause(scene):
    scene.chance = 0.05
    scene.say("I went home and")
    await asyncio.sleep(0.02)
    scene.chance = 0.95
    scene.say("I slept.")
    await asyncio.sleep(0.03)
    assert scene.replies == ["I went home and I slept."]


async def test_never_replies_while_they_are_speaking(scene):
    scene.chance = 0.5
    scene.say("I think")
    scene.turns.speech_started()
    await asyncio.sleep(0.4)
    assert scene.replies == []


async def test_a_cough_does_not_lose_the_answer(scene):
    scene.chance = 0.5
    scene.say("I think so")
    scene.say("")
    await asyncio.sleep(0.15)
    assert scene.replies == ["I think so"]


async def test_missing_transcript_does_not_hang(scene):
    scene.chance = 0.5
    scene.say("I think so")
    scene.turns.speech_started()
    scene.turns.speech_ended()
    await asyncio.sleep(0.15)
    assert scene.replies == ["I think so"]


async def test_done_waits_for_the_last_words(scene):
    scene.chance = 0.05
    scene.turns.speech_started()
    scene.turns.done()
    assert scene.replies == []
    scene.turns.speech_ended()
    scene.turns.heard("My name is Asha and", [])
    assert scene.replies == ["My name is Asha and"]


async def test_done_with_nothing_said_does_nothing(scene):
    scene.turns.done()
    assert scene.replies == []


async def test_silence_after_a_question_brings_a_hint(scene):
    scene.turns.invite()
    await asyncio.sleep(0.15)
    assert (scene.replies, scene.hints) == ([], 1)


async def test_still_replies_if_the_judge_is_down(scene):
    scene.chance = RuntimeError("down")
    scene.say("Hello there")
    await asyncio.sleep(0.15)
    assert scene.replies == ["Hello there"]


def test_some_endings_always_mean_there_is_more():
    assert all(map(breaks_off, ["Keyboard and uh", "I went to college and.", "because", "It is the", "We ate and then."]))
    assert not any(map(breaks_off, ["I think so.", "Yes, I want to.", "Yes, it is.", "Writing"]))


async def test_a_laugh_is_not_an_answer(scene):
    scene.say("Ha ha ha.")
    await asyncio.sleep(0.05)
    assert scene.replies == []
    scene.say("I had a good day.")
    await asyncio.sleep(0.05)
    assert scene.replies == ["Ha ha ha. I had a good day."]
