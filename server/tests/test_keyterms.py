"""The words that Saaras is told to listen out for."""

import json
from types import SimpleNamespace

from server.interview import ROLES
from server.keyterms import LONGEST, MOST, TERMS, keyterms, short_forms
from server.tests.test_challenge import FIRST, challenge
from server.tests.test_conversation import conversation


class People:
    """Someone called Asha is signed in."""

    accounts = None

    async def for_chat(self, _):
        return SimpleNamespace(name="Asha K Rao", chats_left=3)

    async def count_chat(self, _):
        pass

    async def recent_reports(self, _):
        return []

    async def keep_report(self, *_):
        return True


def test_names_and_job_words_come_once_and_within_sarvams_limits():
    assert json.loads(keyterms("Asha K Rao", "data", ["SQL", "UPSC"])) == ["Asha", "Rao", *TERMS["data"], "UPSC"]
    assert keyterms() is None
    assert keyterms("x" * (LONGEST + 1)) is None
    assert len(json.loads(keyterms(others=[f"A{n}" for n in range(MOST + 5)]))) == MOST
    assert set(TERMS) <= set(ROLES)


def test_only_short_forms_are_taken_from_a_topic():
    assert short_forms("UPSC exam: How would you explain GST to a friend? I like Marketing") == ["UPSC", "GST"]


async def test_an_interview_listens_for_the_words_of_the_job():
    async with conversation([], mode="interview", role="bank") as (browser, sarvam):
        await browser.until(type="state", state="listening")
        assert json.loads(sarvam.listen_options["keyterms"]) == list(TERMS["bank"])
        assert sarvam.voice_options["min_buffer_size"] == 30


async def test_an_everyday_chat_listens_only_for_the_name():
    async with conversation([], people=People()) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        assert json.loads(sarvam.listen_options["keyterms"]) == ["Asha", "Rao"]


async def test_nothing_is_sent_for_a_visitor_in_an_everyday_chat():
    async with conversation([]) as (browser, sarvam):
        await browser.until(type="state", state="listening")
        assert "keyterms" not in sarvam.listen_options


async def test_a_challenge_listens_for_the_words_of_its_area():
    async with challenge([FIRST]) as (page, sarvam):
        await page.take()
        await page.until(type="report")
        assert json.loads(sarvam.listen_options["keyterms"]) == list(TERMS["sales"])
