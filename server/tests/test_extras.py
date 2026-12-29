"""The other features (beta), against a stand-in for Sarvam."""

import base64
from contextlib import asynccontextmanager
from dataclasses import replace

import httpx
import pytest
from sarvamai import AsyncSarvamAI
from sarvamai.environment import SarvamAIEnvironment

from server import extras
from server.main import create_app
from server.tests.fake_sarvam import create_fake
from server.tests.test_conversation import LOUD, SETTINGS, serve

SITE = "https://coach.test"
A_SECOND = LOUD * 10
FLUENT = "/extras/fluent?agreed=true"


@asynccontextmanager
async def site(settings=SETTINGS, origin=SITE):
    sarvam = create_fake([])
    async with serve(sarvam) as port:
        base = f"http://127.0.0.1:{port}"
        client = AsyncSarvamAI(api_subscription_key="test", environment=SarvamAIEnvironment(base=base, creative="", production=""))
        app = create_app(client, settings)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=SITE, headers={"Origin": origin}) as page:
            yield page, sarvam.state


async def test_a_spoken_message_is_made_ready_to_send():
    async with site() as (page, sarvam):
        answer = await page.post("/extras/message", content=A_SECOND * 3)
        assert answer.json() == {"said": "Yesterday I have went to Pune.", "better": "Yesterday I went to Pune."}
        sent, = sarvam.recordings
        assert b"RIFF" in sent and b"auto" in sent and b"into English" in sent
        assert sarvam.rewrites[0]["model"] == "gemma4"
        assert not sarvam.copied


@pytest.mark.parametrize("tone", extras.TONES)
async def test_another_tone(tone):
    async with site() as (page, sarvam):
        answer = await page.post("/extras/tone", json={"text": "I went home.", "tone": tone})
        assert answer.json() == {"better": "I went home."}
        assert extras.TONES[tone] in sarvam.rewrites[0]["messages"][0]["content"]


async def test_tones_and_texts_it_does_not_take():
    async with site() as (page, sarvam):
        for sent in ({"text": "Hi", "tone": "rude"}, {"text": ""}, {"text": "a" * 2000}):
            assert (await page.post("/extras/tone", json=sent)).status_code == 422
        assert not sarvam.rewrites


async def test_their_own_voice_says_the_better_version():
    async with site() as (page, sarvam):
        answer = (await page.post(FLUENT, content=A_SECOND * 10)).json()
        assert answer["better"] == "Yesterday I went to Pune."
        assert base64.b64decode(answer["audio"]) == b"an MP3"
        sent, = sarvam.copied
        assert b"Yesterday I went to Pune." in sent and b"RIFF" in sent
        assert b"voice_id" not in sent  # No voice is saved.


async def test_no_voice_is_copied_unless_they_agree():
    async with site() as (page, sarvam):
        answer = await page.post("/extras/fluent", content=A_SECOND * 10)
        assert (answer.status_code, answer.json()["detail"]) == (422, extras.AGREE_FIRST)
        assert not sarvam.recordings and not sarvam.copied


@pytest.mark.parametrize(
    "path, seconds, status",
    [("/extras/message", 0, 422), ("/extras/message", 31, 413), (FLUENT, 3, 422), (FLUENT, 16, 413)],
)
async def test_recordings_that_cost_nothing(path, seconds, status):
    async with site() as (page, sarvam):
        assert (await page.post(path, content=A_SECOND * seconds)).status_code == status
        assert not sarvam.recordings


async def test_silence():
    async with site() as (page, sarvam):
        sarvam.dictated = ""
        for path in ("/extras/message", FLUENT):
            assert (await page.post(path, content=A_SECOND * 6)).json()["detail"] == extras.NOT_HEARD
        assert not sarvam.rewrites and not sarvam.copied


async def test_when_the_voice_cannot_be_copied():
    async with site() as (page, sarvam):
        sarvam.fail_copy = True
        answer = await page.post(FLUENT, content=A_SECOND * 6)
        assert (answer.status_code, answer.json()["detail"]) == (503, extras.TRY_AGAIN)


async def test_only_so_many_a_day():
    async with site(replace(SETTINGS, own_voices_a_day=1)) as (page, sarvam):
        assert (await page.post(FLUENT, content=A_SECOND * 6)).status_code == 200
        assert (await page.post(FLUENT, content=A_SECOND * 6)).json()["detail"] == extras.USED_UP
        assert (await page.post("/extras/message", content=A_SECOND * 6)).status_code == 200  # Each has its own number.
        assert len(sarvam.copied) == 1


async def test_only_a_few_at_once():
    async with site(replace(SETTINGS, extras_at_once=0)) as (page, sarvam):
        assert (await page.post("/extras/message", content=A_SECOND)).json()["detail"] == extras.BUSY


async def test_other_websites_cannot_use_it():
    async with site(origin="https://example.com") as (page, sarvam):
        for path in ("/extras/message", FLUENT):
            assert (await page.post(path, content=A_SECOND * 6)).status_code == 403
        assert (await page.post("/extras/tone", json={"text": "Hi"})).status_code == 403
        assert not sarvam.recordings and not sarvam.rewrites
