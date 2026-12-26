"""Practising pronunciation, against stand-ins for Azure and Sarvam."""

import asyncio
import base64
import json
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date

import httpx
import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sarvamai import AsyncSarvamAI
from sarvamai.environment import SarvamAIEnvironment

from server import pronunciation
from server.azure import Azure, Said, read
from server.main import create_app
from server.pronunciation import BUSY, SENTENCES, TRY_AGAIN, USED_UP, Sentence, judge
from server.pronunciation_list import SETS
from server.tests.fake_sarvam import create_fake
from server.tests.test_conversation import LOUD, SETTINGS, serve

SITE = "https://coach.test"
TRY = "/pronunciation/v-w/0"  # We visited the village last winter.
A_SECOND = LOUD * 10
VISITED = Sentence("We *visited* the *village* last *winter*.")


def answer(**scores) -> dict:
    """Azure's answer, in the shape its documentation shows for this address. None means that the word was left out."""
    words = [
        {"Word": word, "AccuracyScore": scores.get(word, 95.0) or 0.0, "ErrorType": "Omission" if scores.get(word, 95.0) is None else "None"}
        for word in VISITED.words
    ]
    return {"RecognitionStatus": "Success", "NBest": [{"AccuracyScore": 90.0, "Words": words}]}


@asynccontextmanager
async def practice(monkeypatch, settings=SETTINGS, on=True, origin=SITE):
    azure, sarvam = FastAPI(), create_fake([])
    azure.state.asked, azure.state.status, azure.state.answer, azure.state.delay = [], 200, answer(), 0.0

    @azure.post("/check")
    async def check(request: Request):
        azure.state.asked.append((dict(request.query_params), dict(request.headers), await request.body()))
        await asyncio.sleep(azure.state.delay)
        return JSONResponse(azure.state.answer, azure.state.status)

    async with serve(azure) as port, serve(sarvam) as sarvam_port:
        monkeypatch.setattr(Azure, "address", f"http://127.0.0.1:{port}/check")
        client = AsyncSarvamAI(
            api_subscription_key="test",
            environment=SarvamAIEnvironment(base=f"http://127.0.0.1:{sarvam_port}", creative="", production=f"ws://127.0.0.1:{sarvam_port}"),
        )
        app = create_app(client, settings, azure=Azure("secret", "centralindia") if on else None)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=SITE, headers={"Origin": origin}) as page:
            yield page, azure.state, sarvam.state


async def test_it_is_not_offered_without_a_key(monkeypatch):
    async with practice(monkeypatch, on=False) as (page, _, _):
        assert (await page.get("/pronunciation")).json() == []
        assert (await page.post(TRY, content=A_SECOND)).status_code in (404, 405)


async def test_the_page_gets_the_sentences_and_no_key(monkeypatch):
    async with practice(monkeypatch) as (page, _, _):
        sets = await page.get("/pronunciation")
        assert sets.json()[0]["sentences"][0] == {"text": "We visited the village last winter.", "targets": [1, 3, 5]}
        assert "secret" not in sets.text


async def test_azure_gets_the_sentence_and_the_sound(monkeypatch):
    async with practice(monkeypatch) as (page, azure, _):
        assert (await page.post(TRY, content=A_SECOND)).json() == {"heard": True, "word": None, "missed": False}
        [(query, headers, body)] = azure.asked
        wanted = json.loads(base64.b64decode(headers["pronunciation-assessment"]))
        assert (query["language"], headers["ocp-apim-subscription-key"]) == ("en-IN", "secret")
        assert (wanted["ReferenceText"], wanted["Granularity"]) == ("We visited the village last winter.", "Word")
        assert body[:4] == b"RIFF" and body.endswith(A_SECOND)


async def test_only_one_unclear_word_comes_back(monkeypatch):
    async with practice(monkeypatch) as (page, azure, _):
        azure.answer = answer(visited=40.0, village=30.0, last=10.0, we=0.0)
        assert (await page.post(TRY, content=A_SECOND)).json() == {"heard": True, "word": 3, "missed": False}


async def test_silence_is_not_heard(monkeypatch):
    async with practice(monkeypatch) as (page, azure, _):
        azure.answer = {"RecognitionStatus": "InitialSilenceTimeout"}
        assert (await page.post(TRY, content=A_SECOND)).json()["heard"] is False
        assert (await page.post(TRY, content=LOUD)).json()["heard"] is False  # Too short even to ask.
        assert len(azure.asked) == 1


@pytest.mark.parametrize("status, message", [(429, BUSY), (401, TRY_AGAIN), (500, TRY_AGAIN)])
async def test_azure_can_fail(monkeypatch, status, message):
    async with practice(monkeypatch) as (page, azure, _):
        azure.status = status
        failed = await page.post(TRY, content=A_SECOND)
        assert (failed.status_code, failed.json()["detail"]) == (503, message)
        azure.status = 200
        assert (await page.post(TRY, content=A_SECOND)).status_code == 200  # The next person gets a turn.


async def test_one_at_a_time(monkeypatch):
    async with practice(monkeypatch, replace(SETTINGS, wait_for_azure=0.3)) as (page, azure, _):
        azure.delay = 0.2
        first, second = await asyncio.gather(*(page.post(TRY, content=A_SECOND) for _ in range(2)))
        assert (first.status_code, second.status_code) == (200, 200)
        azure.delay = 5
        slow, waiting = await asyncio.gather(*(page.post(TRY, content=A_SECOND) for _ in range(2)))
        assert {slow.json()["detail"], waiting.json()["detail"]} <= {TRY_AGAIN, BUSY}


async def test_the_daily_limit(monkeypatch):
    day = [date(2026, 12, 26)]
    app = FastAPI()
    app.include_router(pronunciation.routes(None, replace(SETTINGS, azure_seconds_a_day=2), Azure("k", "r"), lambda: day[0]))

    async def assess(*_):
        return [Said(word, 90.0) for word in VISITED.words]

    monkeypatch.setattr(pronunciation, "assess", assess)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=SITE, headers={"Origin": SITE}) as page:
        answers = [await page.post(TRY, content=A_SECOND) for _ in range(3)]
        assert [a.status_code for a in answers] == [200, 200, 503]
        assert answers[2].json()["detail"] == USED_UP
        day[0] = date(2026, 12, 27)
        assert (await page.post(TRY, content=A_SECOND)).status_code == 200


async def test_what_is_refused(monkeypatch):
    async with practice(monkeypatch) as (page, azure, _):
        assert (await page.post(TRY, content=A_SECOND * 14)).status_code == 413
        assert (await page.post("/pronunciation/v-w/99", content=A_SECOND)).status_code == 404
        assert (await page.get(f"{TRY}/voice", params={"word": 99})).status_code == 404
        assert not azure.asked
    async with practice(monkeypatch, origin="https://evil.test") as (page, _, _):
        assert (await page.post(TRY, content=A_SECOND)).status_code == 403


async def test_the_voice_is_made_only_once(monkeypatch):
    async with practice(monkeypatch) as (page, _, sarvam):
        whole, again = await asyncio.gather(*(page.get(f"{TRY}/voice") for _ in range(2)))
        assert whole.content == again.content and len(whole.content) % 2 == 0 and whole.content
        await page.get(f"{TRY}/voice", params={"word": 3})
        assert sarvam.speech == ["We visited the village last winter.", "village."]


def test_a_word_that_was_left_out_comes_first():
    said = [Said("we", 90), Said("visited", 20), Said("the", 90), Said("village", 0, missed=True), Said("last", 90), Said("winter", 90)]
    assert judge(VISITED, said, 60) == {"heard": True, "word": 3, "missed": True}
    assert judge(VISITED, [replace(one, missed=True) for one in said], 60)["heard"] is False


def test_the_other_shape_and_extra_words():
    words = [
        {"Word": "um", "PronunciationAssessment": {"AccuracyScore": 0.0, "ErrorType": "Insertion"}},
        {"Word": "we", "PronunciationAssessment": {"AccuracyScore": 81.0, "ErrorType": "None"}},
    ]
    assert read({"RecognitionStatus": "Success", "NBest": [{"Words": words}]}) == [Said("we", 81.0)]


def test_the_region_is_read_as_the_portal_shows_it(monkeypatch):
    monkeypatch.setenv("AZURE_SPEECH_KEY", "k")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "Central India")
    assert pronunciation.from_environment() == Azure("k", "centralindia")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "https://evil.test/")
    assert pronunciation.from_environment() is None


def test_every_sentence_can_be_matched():
    for name, one in SETS.items():
        assert len(one.sentences) == 5
        for sentence in SENTENCES[name]:
            assert sentence.targets, sentence.text
            assert sentence.marked.count("*") == 2 * len(sentence.targets)
            assert sentence.text.replace(" ", "")[:-1].isalpha(), sentence.text
