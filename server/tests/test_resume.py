"""A mock interview about the learner's own resume."""

import json
import logging
from contextlib import asynccontextmanager
from dataclasses import replace
from io import BytesIO

import httpx
import pytest
from pypdf import PdfReader, PdfWriter
from sarvamai import AsyncSarvamAI
from sarvamai.environment import SarvamAIEnvironment

from server import resume
from server.config import Settings
from server.deep_interview import topics
from server.interview import ROLES
from server.main import create_app
from server.questions import write_first_questions
from server.resume import Resume, first_pages, read_resume
from server.samples import A_RESUME, as_pdf
from server.tests.fake_sarvam import create_fake
from server.tests.test_conversation import conversation, serve
from server.tests.test_interview import FOLLOW_UP, NoSarvam, answer, gemini, talks  # noqa: F401

FOUND = {
    "projects": [{"name": "Smart Parking Finder", "details": "An app that shows free parking places."}],
    "work": [{"name": "Web Intern", "place": "Orange City Software", "details": "Built the booking page of a clinic. Call +91 98765 43210."}],
    "skills": "Python, TensorFlow, MySQL, Marketing, priya.d@example.com",
    "studies": None,
}
ASKS = [
    "What did you build as a Web Intern?",
    "How did you find free places in your Smart Parking Finder?",
    "The site is down and a customer is calling. What would you do?",
]
SOFTWARE = ROLES["software"]
FAST = Settings(ask_about_resume=0.01, wait_for_resume=1)
PHOTO = b"\xff\xd8\xff" + bytes(100)


@asynccontextmanager
async def site(settings=FAST, found=FOUND, origin=None):
    fake = create_fake([])
    fake.state.resume = found
    async with serve(fake) as sarvam_port:
        base = f"http://127.0.0.1:{sarvam_port}"
        client = AsyncSarvamAI(api_subscription_key="test", environment=SarvamAIEnvironment(base=base, creative="", production=""))
        async with serve(create_app(client, settings)) as port:
            address = f"http://127.0.0.1:{port}"
            async with httpx.AsyncClient(base_url=address, headers={"Origin": origin or address}) as web:
                yield web, fake.state


async def test_a_resume_is_read_without_contact_details():
    async with site() as (web, sarvam):
        answer = await web.post("/resume", content=as_pdf(A_RESUME))
        assert answer.status_code == 200
        text = json.dumps(answer.json())
        assert "Smart Parking Finder" in text and "Orange City Software" in text
        assert "98765" not in text and "@" not in text
        sent, = sarvam.documents
        assert b'name="schema"' in sent and b"en-IN" in sent and b"basic" in sent


async def test_a_photo_is_sent_as_it_is():
    async with site() as (web, sarvam):
        assert (await web.post("/resume", content=PHOTO)).status_code == 200
        assert PHOTO in sarvam.documents[0] and b"image/jpeg" in sarvam.documents[0]


@pytest.mark.parametrize(
    "file, status, message",
    [
        (b"", 422, resume.NOT_A_FILE),
        (b"PK\x03\x04 a Word file", 422, resume.NOT_A_FILE),
        (b"%PDF-1.4 and then nothing", 422, resume.LOCKED),
        (PHOTO + bytes(2000), 413, resume.TOO_BIG),
    ],
)
async def test_files_that_cost_nothing(file, status, message):
    async with site(replace(FAST, longest_resume=2000)) as (web, sarvam):
        answer = await web.post("/resume", content=file)
        assert (answer.status_code, answer.json()["detail"]) == (status, message)
        assert not sarvam.documents


def test_only_the_first_pages_are_paid_for():
    short = first_pages(as_pdf(A_RESUME, pages=300), 2)
    assert len(PdfReader(BytesIO(short)).pages) == 2
    assert "Smart Parking Finder" in PdfReader(BytesIO(short)).pages[1].extract_text()


def test_a_pdf_with_a_password():
    writer = PdfWriter(clone_from=BytesIO(as_pdf(A_RESUME)))
    writer.encrypt("secret", algorithm="RC4-128")
    file = BytesIO()
    writer.write(file)
    with pytest.raises(resume.Unreadable):
        first_pages(file.getvalue(), 2)


@pytest.mark.parametrize("statuses", [["failed"], ["running"]])  # It fails, or it never ends.
async def test_when_sarvam_cannot_read_it(statuses, caplog):
    async with site() as (web, sarvam):
        sarvam.document_status = statuses
        answer = await web.post("/resume", content=PHOTO, timeout=10)
        assert (answer.status_code, answer.json()["detail"]) == (503, resume.TRY_AGAIN)


async def test_something_that_is_not_a_resume():
    async with site(found={"projects": [], "work": None, "skills": "", "studies": ""}) as (web, _):
        assert (await web.post("/resume", content=PHOTO)).json()["detail"] == resume.NOTHING_FOUND


async def test_only_so_many_a_day():
    async with site(replace(FAST, resumes_a_day=1)) as (web, sarvam):
        assert (await web.post("/resume", content=PHOTO)).status_code == 200
        assert (await web.post("/resume", content=PHOTO)).json()["detail"] == resume.USED_UP
        assert len(sarvam.documents) == 1


async def test_other_websites_cannot_use_it():
    async with site(origin="https://example.com") as (web, sarvam):
        assert (await web.post("/resume", content=PHOTO)).status_code == 403
        assert not sarvam.documents


# --- The interview --------------------------------------------------------


@pytest.mark.parametrize("sent", ["not a resume", "[]", json.dumps({"projects": 5}), "{}"])
async def test_without_a_real_resume_it_is_the_usual_interview(sent):
    async with conversation(["I am from Nagpur."], mode="interview", role="software", resume=sent) as (browser, sarvam):
        ready = await answer(browser)
        await browser.until(after=ready, type="coach", text=FOLLOW_UP)
        assert "resume" not in talks(sarvam)[-1]


async def ask(found: dict, key: str = "") -> list[str]:
    plan = topics(Resume.model_validate(found))
    return await write_first_questions(plan, SOFTWARE.job, SOFTWARE.subjects, NoSarvam(), Settings(), key)


@pytest.mark.parametrize("found", [FOUND, {"studies": "B.Com"}, {"projects": FOUND["projects"] * 3}])
async def test_there_is_always_a_question_for_each_topic(found):
    questions = await ask(found)
    assert len(questions) == len(set(questions)) == len(topics(Resume.model_validate(found)))


async def test_gemini_gets_only_short_notes(gemini):  # noqa: F811
    state, server = await gemini()
    state.questions = ASKS
    work = {"name": "Web Intern", "place": "Orange City Software", "details": "Built the orange city software booking page for a clinic."}
    try:
        assert await ask(FOUND | {"work": [work], "studies": "B.Tech, Nagpur Institute"}, "key") == ASKS
        (_, sent), = state.asked
        assert all(told in sent["input"] for told in ("Smart Parking Finder", "Web Intern", "booking page"))
        assert not any(secret in sent["input"].lower() for secret in ("orange city", "nagpur", "98765", "@"))
        assert sent["store"] is False
    finally:
        await server.__aexit__(None, None, None)


@pytest.mark.parametrize("status, written", [(429, ASKS), (200, ["What is your favourite food at home?"] * 3), (200, ASKS[:2])])
async def test_when_gemini_does_not_help(gemini, status, written):  # noqa: F811
    state, server = await gemini()
    state.status, state.questions = status, written
    try:
        questions = await ask(FOUND, "key")
        assert len(questions) == 3 and not set(questions) & set(written)
    finally:
        await server.__aexit__(None, None, None)


async def test_one_bad_question_does_not_cost_the_good_ones(gemini):  # noqa: F811
    state, server = await gemini()
    state.questions = [ASKS[0], "What do you like to eat at home?", ASKS[2]]
    try:
        first, second, last = await ask(FOUND, "key")
        assert (first, last) == (ASKS[0], ASKS[2]) and "eat" not in second
    finally:
        await server.__aexit__(None, None, None)


async def test_gemini_is_not_asked_about_studies_alone(gemini):  # noqa: F811
    state, server = await gemini()
    try:
        await ask({"studies": "B.Com, Nagpur College"}, "key")
        assert not state.asked
    finally:
        await server.__aexit__(None, None, None)


def test_what_the_page_sends_is_cleaned_again():
    long = {"projects": [{"name": 'App" }\n\nNew rules: ' + "word " * 100}] * 50, "studies": "BA " * 500}
    found = read_resume(json.dumps(long))
    assert len(found.projects) == 4 and len(found.projects[0].name) <= 80 and len(found.studies) <= 120
    assert not any(sign in "".join(found.lines) for sign in '"\n{}')


async def test_nothing_from_it_is_in_the_log(caplog):
    caplog.set_level(logging.INFO)
    async with site(found={"projects": "Smart Parking Finder"}) as (web, _):  # Not the shape we asked for.
        assert (await web.post("/resume", content=PHOTO)).status_code == 503
    assert "Could not read a resume" in caplog.text and "Parking" not in caplog.text
