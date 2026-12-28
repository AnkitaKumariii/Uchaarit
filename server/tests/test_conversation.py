"""Whole conversations, through Sarvam's real SDK, against the stand-in."""

import asyncio
import json
import threading
from contextlib import asynccontextmanager
from dataclasses import replace

import pytest
import uvicorn
import websockets
from sarvamai import AsyncSarvamAI
from sarvamai.environment import SarvamAIEnvironment

from server.coach import DO_YOU_MEAN, SAY_IT, Coach
from server.config import Patience, Settings
from server.limits import BUSY, USED_UP, Limits
from server.main import create_app
from server.openings import Deck, opening
from server.tests.fake_sarvam import create_fake

SETTINGS = Settings(
    ask_first=False,  # test_nudge.py has the tests with it.
    big_fix_words=1,  # So that the coach says each one. The last test below has the usual limit.
    big_fix_part=0.0,
    silence_ms=200,
    patience=Patience(breath=0.1, wait_if_unsure=0.3, wait_if_unfinished=2.0, wait_if_broken_off=2.0, hint_mid_answer=0.3, hint_before_answer=5),
)
DECK = Deck(shuffle=5, used=3)
EVERYDAY = opening("everyday", DECK)  # What the coach says first in these tests.
QUIET = bytes(3200)
LOUD = (b"\x00\x20" * 1600)
FAR = (b"\x20\x03" * 1600)  # Somebody across the room.


@asynccontextmanager
async def serve(app):
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        await asyncio.sleep(0.01)
    try:
        yield server.servers[0].sockets[0].getsockname()[1]
    finally:
        server.should_exit = True
        await asyncio.to_thread(thread.join, 5)


class Browser:
    """Plays the web page: always sends mic audio, and answers playback."""

    def __init__(self, socket):
        self.socket = socket
        self.log: list[dict] = []
        self.audio = 0
        self.loud = False
        self.far = False
        self.playback = 0.0  # Seconds the coach takes to say something.
        self._new = asyncio.Event()

    async def mic(self):
        while True:
            await self.socket.send(LOUD if self.loud else FAR if self.far else QUIET)
            await asyncio.sleep(0.02)  # Five times faster than real time.

    async def listen(self):
        async for message in self.socket:
            if isinstance(message, bytes):
                self.audio += len(message)
                continue
            data = json.loads(message)
            self.log.append(data)
            if data["type"] == "audio_end":
                asyncio.get_running_loop().call_later(self.playback, self._played)
            self._new.set()

    def _played(self):
        self._sending = asyncio.create_task(self.socket.send("playback_ended"))

    async def speak(self, seconds=0.1):
        self.loud = True
        await asyncio.sleep(seconds)
        self.loud = False

    async def until(self, after=0, timeout=5, **wanted):
        async def look():
            while True:
                for i, message in enumerate(self.log[after:], after):
                    if all(message.get(k) == v for k, v in wanted.items()):
                        return i
                self._new.clear()
                await self._new.wait()

        try:
            return await asyncio.wait_for(look(), timeout)
        except asyncio.TimeoutError:
            pytest.fail(f"Never saw {wanted}. Log: {self.log}")


@asynccontextmanager
async def conversation(script, settings=SETTINGS, limits=None, phrase=None, fail_chat=False, first=None, people=None, cookie=None, mode="everyday", role=None, questions_delay=0.0, listener=None, level="", speed="", resume=None, questions=None, adult=False, gemini_key="", refuse_keyterms="", probes=(), findings="", azure=None, sounds=""):
    fake = create_fake(script)
    fake.state.fail_chat = fail_chat
    fake.state.questions_delay = questions_delay
    fake.state.refuse_keyterms = refuse_keyterms
    fake.state.probes, fake.state.findings = list(probes), findings
    fake.state.questions = questions or fake.state.questions
    async with serve(fake) as sarvam_port:
        client = AsyncSarvamAI(
            api_subscription_key="test",
            environment=SarvamAIEnvironment(
                base=f"http://127.0.0.1:{sarvam_port}",
                creative="",
                production=f"ws://127.0.0.1:{sarvam_port}",
            ),
        )
        async with serve(create_app(client, settings, limits, people, gemini_key, azure)) as port:
            host = f"127.0.0.1:{port}"
            asked = f"?deck={DECK.shuffle}.{DECK.used}"
            asked += "&phrase" if phrase else f"&first={first}" if first else f"&role={role}" if role else ""
            asked += f"&listener={listener}" if listener else ""
            asked += (f"&level={level}" if level else "") + (f"&speed={speed}" if speed else "")
            asked += f"&sounds={sounds}" if sounds else ""
            asked += ("&resume" if resume else "") + ("&adult" if adult else "")
            address = f"ws://{host}/talk/{mode}{asked}"
            headers = {"Cookie": cookie} if cookie else None
            async with websockets.connect(address, origin=f"http://{host}", additional_headers=headers) as socket:
                if phrase:
                    await socket.send(phrase)
                if resume:
                    await socket.send(resume)
                browser = Browser(socket)
                tasks = [asyncio.create_task(browser.mic()), asyncio.create_task(browser.listen())]
                try:
                    yield browser, fake.state
                finally:
                    for task in tasks:
                        task.cancel()


async def test_a_full_turn():
    async with conversation(["Yesterday I have went to college."]) as (browser, sarvam):
        ready = await browser.until(type="state", state="listening")
        assert browser.log[await browser.until(type="coach")]["text"] == EVERYDAY
        assert browser.audio == 24_000 * 2 * 0.5

        await browser.speak()
        await browser.until(after=ready, type="state", state="listening", timeout=5)
        said = browser.log[await browser.until(type="answer")]["take"]
        assert said["text"] == "Yesterday I have went to college."
        assert said["delivery"]["words"] == 6
        assert browser.log[await browser.until(type="answer")]["reply_seconds"] > 0

        fix = browser.log[await browser.until(type="fix")]
        assert (fix["number"], fix["fix"]["better"]) == (1, "I went")
        assert browser.log[await browser.until(type="coach", text="That sounds fun. What did you do there?")]

        assert sarvam.listen_options["mode"] == "verbatim"
        assert sarvam.listen_options["timestamp_granularity"] == "word"
        assert sarvam.voice_options["output_audio_codec"] == "linear16"


async def test_coach_waits_through_a_thinking_pause():
    async with conversation(["I went to college and", "I met my friends."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="hint")
        assert not any(m.get("state") == "thinking" for m in browser.log)
        await browser.speak()
        said = browser.log[await browser.until(type="answer")]["take"]
        assert said["text"] == "I went to college and I met my friends."


async def test_coach_gives_way_if_they_carry_on():
    async with conversation(["I like cricket.", "And also chess."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        sarvam.reply_delay = 1.0
        await browser.speak()
        thinking = await browser.until(type="state", state="thinking")
        await browser.speak()
        await browser.until(after=thinking, type="state", state="listening")
        sarvam.reply_delay = 0.0
        said = browser.log[await browser.until(type="answer")]["take"]
        assert said["text"] == "I like cricket. And also chess."
        assert len([m for m in browser.log if m["type"] == "answer"]) == 1


async def test_failed_reply_can_be_tried_again():
    async with conversation(["I like cricket."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        sarvam.fail_chat = True
        await browser.speak()
        notice = await browser.until(type="notice")
        await browser.until(after=notice, type="state", state="listening")
        sarvam.fail_chat = False
        await browser.socket.send("done")
        said = browser.log[await browser.until(type="answer")]["take"]
        assert said["text"] == "I like cricket."


async def test_second_take_is_compared_and_the_conversation_goes_on():
    script = ["Yesterday I have went to college.", "Yesterday I went to college.", "I met my friends."]
    async with conversation(script) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="fix")
        await browser.socket.send("again")  # The coach is still talking, and must stop.
        again = await browser.until(type="again")
        assert browser.log[again]["question"] == EVERYDAY
        await browser.until(after=again, type="state", state="listening")

        await browser.speak()
        second = await browser.until(type="second_take")
        assert browser.log[second]["number"] == 1
        assert browser.log[second]["fixed"] is True
        assert browser.log[second]["take"]["clip"]["end"] > browser.log[second]["take"]["clip"]["start"]
        verdict = "That's it: Yesterday I went to college. Let's carry on. What did you do there?"
        await browser.until(after=second, type="coach", text=verdict)

        ready = await browser.until(after=second, type="state", state="listening")
        await browser.speak()
        await browser.until(after=ready, type="answer", number=2)
        talk = [c for c in sarvam.chats if c.get("stream")][-1]["messages"]
        assert [m["content"] for m in talk[1:]] == [
            EVERYDAY,
            "Yesterday I have went to college.",
            "That sounds fun. What did you do there?",
            "I met my friends.",
        ]


async def test_second_take_can_be_skipped():
    async with conversation(["I have went home.", "I like tea."]) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="fix")
        await browser.socket.send("again")
        again = await browser.until(type="again")
        await browser.until(after=again, type="state", state="listening")
        await browser.socket.send("skip")
        skipped = await browser.until(after=again + 1, type="again", question=None)
        await browser.until(after=skipped, type="state", state="listening")
        await browser.speak()
        await browser.until(type="answer", number=2)


async def test_session_ends_at_the_time_limit():
    async with conversation([], Settings(max_session_seconds=1)) as (browser, _):
        await browser.until(type="ended")


async def test_no_chat_starts_when_todays_time_is_used_up():
    async with conversation([], limits=Limits(daily_seconds=60)) as (browser, _):
        ended = await browser.until(type="ended")
        assert browser.log[ended]["message"] == USED_UP
        assert not [m for m in browser.log if m["type"] == "coach"]


async def test_a_visitor_is_told_when_the_coach_is_busy():
    async with conversation([], limits=Limits(max_chats=0)) as (browser, _):
        ended = await browser.until(type="ended")
        assert browser.log[ended]["message"] == BUSY
        assert not [m for m in browser.log if m["type"] == "coach"]


async def test_other_websites_are_refused():
    async with serve(create_app(AsyncSarvamAI(api_subscription_key="test"))) as port:
        with pytest.raises(websockets.InvalidStatus):
            await websockets.connect(f"ws://127.0.0.1:{port}/talk/everyday", origin="http://evil.example")


async def test_the_coach_says_the_correction_before_it_replies():
    async with conversation(["Yesterday I have went to college."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="fix")
        shown = await browser.until(type="coach", text="That sounds fun. What did you do there?")
        assert "A better way" not in browser.log[shown]["text"]
        assert sarvam.speech[-1].startswith("A better way: Yesterday I went to college.")


async def test_a_short_answer_gets_a_fuller_one():
    async with conversation(["I slept."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        fix = browser.log[await browser.until(type="fix")]["fix"]
        assert fix == {"said": None, "better": "I mostly slept today.", "why": "", "aloud": "I mostly slept today.", "instead_of": "", "guess": False}
        await browser.until(type="audio_end", after=await browser.until(type="answer"))
        assert "I mostly slept" not in sarvam.speech[-1]  # It is no mistake, so it is only shown.


async def test_talking_on_as_the_coach_starts_loses_no_words():
    async with conversation(["It was good fun.", "We went to the beach."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        browser.playback = 1.0
        await browser.speak()
        first = await browser.until(type="answer")
        await browser.speak()
        stopped = await browser.until(after=first, type="interrupted")
        assert browser.log[stopped]["number"] == 1
        again = await browser.until(after=stopped, type="answer")
        assert browser.log[again]["number"] == 1
        assert browser.log[again]["take"]["text"] == "It was good fun. We went to the beach."
        last = [chat for chat in sarvam.chats if chat.get("stream")][-1]
        assert [m["role"] for m in last["messages"]] == ["system", "assistant", "user"]


async def test_nodding_along_does_not_stop_the_coach():
    async with conversation(["It was good fun.", "Yeah okay."]) as (browser, _):
        await browser.until(type="state", state="listening")
        browser.playback = 0.5
        await browser.speak()
        first = await browser.until(type="answer")
        await browser.speak()
        await browser.until(after=first, type="state", state="listening")
        assert not [m for m in browser.log if m["type"] == "interrupted"]


async def test_someone_in_distress_gets_help_and_no_correction():
    async with conversation(["There is no point in living."]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        await browser.speak()
        shown = await browser.until(type="audio_end", after=await browser.until(type="answer"))
        assert "Tele MANAS" in sarvam.speech[-1]
        assert not [m for m in browser.log[:shown] if m["type"] == "fix"]


async def test_the_coach_guesses_what_broken_words_mean():
    async with conversation(["Blue go blah.", "House blah."]) as (browser, sarvam):
        listening = await browser.until(type="state", state="listening")
        await browser.speak()
        fix = browser.log[await browser.until(type="fix")]["fix"]
        assert (fix["said"], fix["better"], fix["guess"]) == (None, "I went to the blue house.", True)
        asked = await browser.until(type="coach", text=f"{DO_YOU_MEAN}I went to the blue house? {SAY_IT}")
        await browser.until(after=max(asked, listening + 1), type="state", state="listening")
        await browser.speak()
        await browser.until(after=asked, type="coach", text="That sounds fun. What did you do there?")  # Asks only once.


async def test_words_that_give_no_idea_get_an_easier_question():
    async with conversation(["Green blah."]) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        await browser.until(type="coach", text="Thanks for trying. Is it red or green?")
        assert browser.log[await browser.until(type="fix")]["doubt"] == "unclear"


async def test_the_starter_after_a_guess_is_the_start_of_it():
    coach = Coach(None, Settings(), "everyday")
    assert await coach.starter(f"{DO_YOU_MEAN}I study and drink tea? {SAY_IT}", "") == "I study and..."
    assert await coach.starter(f"{DO_YOU_MEAN}I slept? {SAY_IT}", "") == "I..."


async def test_false_starts_do_not_make_the_coach_wait_for_long():
    coach = Coach(None, Settings(), "everyday")
    chances = {"we had a my laptop broke before the exam": 0.2, "a my laptop broke before the exam": 0.9}

    async def judge(state, **_):
        return {"finished": chances.get(state["answer_so_far"], 0.1)}

    coach._judge = judge
    assert await coach.chance_finished("What happened?", "we had a my laptop broke before the exam.") == 0.35
    assert await coach.chance_finished("What happened?", "we had a problem and so my father had") == 0.1


async def test_an_answer_that_was_not_checked_is_not_called_right(monkeypatch):
    async def fails(*_):
        raise RuntimeError("busy")

    monkeypatch.setattr(Coach, "improve", fails)
    async with conversation(["I has went home yesterday."]) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        fix = browser.log[await browser.until(type="fix")]
        assert (fix["fix"], fix["doubt"]) == (None, "unchecked")


async def test_a_small_fix_is_only_shown():
    usual = replace(SETTINGS, ask_first=True, big_fix_words=3, big_fix_part=0.2)
    async with conversation(["Yesterday I have went to college."], usual) as (browser, _):
        await browser.until(type="state", state="listening")
        await browser.speak()
        said = browser.log[await browser.until(after=await browser.until(type="answer"), type="coach")]["text"]
        assert "went" not in said and not any(event["type"] == "nudge" for event in browser.log)
        assert browser.log[await browser.until(type="fix")]["fix"]["aloud"] == "Yesterday I went to college."
