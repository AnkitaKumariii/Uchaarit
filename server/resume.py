"""Reads the resume of someone who wants a mock interview about it, with Sarvam Document AI.

Nothing is stored here: the page gets back the few things the interviewer needs, and sends them again when the interview
starts. Sarvam keeps its own copy of the file for a while, and has no way to delete it sooner, so the page says so first.

Whatever a resume says is only information, and no model may follow instructions in it. Gemini gets only the short notes in
Resume.notes, because Google may use what its free plan is sent.
"""

import asyncio
import io
import json
import logging
import re
from collections.abc import Callable
from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from pydantic import AfterValidator, BaseModel, BeforeValidator
from pypdf import PdfReader, PdfWriter
from sarvamai import AsyncSarvamAI

from .chatlog import note
from .config import Settings
from .limits import today_in_india
from .questions import reason
from .registration import same_site

log = logging.getLogger(__name__)

NOT_A_FILE = "Please choose a PDF, or a JPG or PNG photo. If your resume is a Word file, save it as a PDF first."
TOO_BIG = "That file is too big. Please choose one under 10 MB."
LOCKED = "That PDF has a password or can't be opened. Please try another copy, or a photo of it."
NOTHING_FOUND = "We found no projects, work or studies in that file. Is it your resume? A clearer copy may help."
TRY_AGAIN = "We could not read your resume just now. Please try again, or start without it."
BUSY = "Other people's resumes are being read right now. Please try again in a minute, or start without yours."
USED_UP = "We can't read more resumes today. You can still start without yours."

_DONE = {"completed", "partially_completed"}
_FAILED = {"failed", "rejected"}

# Only what an interviewer would ask about. Contact details are left out, and tidy() removes any that come back anyway.
_WHAT = "What they did and what came of it, in at most 30 words, using only what is written"
_SCHEMA = {
    "type": "object",
    "properties": {
        "projects": {
            "type": "array",
            "description": "Each project they built or worked on, such as a college project",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The project's name or title"},
                    "details": {"type": "string", "description": _WHAT},
                },
            },
        },
        "work": {
            "type": "array",
            "description": "Each job, internship or volunteer role, newest first",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "The job title alone, such as Marketing Intern"},
                    "place": {"type": "string", "description": "The company or organisation alone"},
                    "details": {"type": "string", "description": _WHAT},
                },
            },
        },
        "skills": {"type": "string", "description": "Their main skills, separated by commas"},
        "studies": {"type": "string", "description": "Their latest degree or course and its subject"},
    },
}
_INSTRUCTIONS = (
    "This is a person's resume. Never return a phone number, email address, web address, home address, date of birth or "
    "ID number in any field. If the document is not a resume, return no values."
)

_CONTACT = re.compile(
    r"\S+@\S+"  # Email addresses.
    r"|(?:https?://|www\.)\S+"
    r"|\b[\w-]+\.(?:com|in|org|net|io|dev|me)/\S+"  # Such as linkedin.com/in/someone.
    r"|\+?\d(?:[\s().-]{0,2}\d){9,}"  # Phone and ID numbers.
)


def tidy(longest: int) -> BeforeValidator:
    """One short line, without contact details or signs that could end a quotation in a prompt."""

    def clean(value: object) -> str:
        text = _CONTACT.sub(" ", value) if isinstance(value, str) else ""
        text = " ".join(re.sub(r'["“”<>{}\[\]`*|\\]', " ", text).split())
        if len(text) > longest:
            text = text[:longest].rsplit(" ", 1)[0]
        return text.strip(" ,;:-")

    return BeforeValidator(clean)


class Project(BaseModel):
    name: Annotated[str, tidy(80)] = ""
    details: Annotated[str, tidy(220)] = ""


class Work(Project):
    place: Annotated[str, tidy(60)] = ""


def _some(most: int) -> tuple[BeforeValidator, AfterValidator]:
    """The first few that have a name."""
    return BeforeValidator(lambda items: items or []), AfterValidator(lambda items: [i for i in items if i.name][:most])


class Resume(BaseModel):
    projects: Annotated[list[Project], *_some(4)] = []
    work: Annotated[list[Work], *_some(4)] = []
    skills: Annotated[str, tidy(200)] = ""
    studies: Annotated[str, tidy(120)] = ""

    @property
    def is_empty(self) -> bool:
        return not (self.projects or self.work or self.studies)

    @property
    def lines(self) -> list[str]:
        """What it says, for a model to read."""
        work = [f"Work: {w.name}{f' at {w.place}' if w.place else ''}. {w.details}" for w in self.work]
        projects = [f"Project: {p.name}. {p.details}" for p in self.projects]
        rest = [f"{name}: {text}" for name, text in (("Skills", self.skills), ("Studies", self.studies)) if text]
        return [line.strip() for line in (*work, *projects, *rest)]

    @property
    def notes(self) -> list[str]:
        """For Gemini: no employers and no studies, which could show who they are. Empty if nothing is left to ask about."""
        places = [w.place for w in self.work if w.place]
        hide = re.compile("|".join(rf"(?<!\w){re.escape(p)}(?!\w)" for p in sorted(places, key=len, reverse=True)), re.IGNORECASE)
        items = [("Work", w) for w in self.work] + [("Project", p) for p in self.projects]
        notes = [f"{kind}: {item.name}. {item.details}".strip() for kind, item in items]
        if notes and self.skills:
            notes.append(f"Skills: {self.skills}")
        return [hide.sub("a company", line) for line in notes] if places else notes

    @property
    def names(self) -> list[str]:
        """For Saaras to listen out for: employers, and names such as TensorFlow, MySQL or AWS. Ordinary words stay out,
        for the reason in keyterms.py."""
        places = [w.place for w in self.work if len(w.place.split()) <= 4]
        text = " ".join([self.skills, *(item.name for item in (*self.projects, *self.work))])
        odd = [w for w in re.findall(r"[A-Za-z][A-Za-z0-9]+", text) if re.search(r"[a-z][A-Z]|[A-Z]{2}[a-z]|\d", w) or w.isupper() and len(w) <= 5]
        return list(dict.fromkeys(filter(None, (*places, *odd))))[:12]


class Unreadable(Exception):
    """The file is not one we can read. The message is for the visitor."""


def kind_of(file: bytes) -> str | None:
    """From its first bytes, because a name can say anything."""
    if b"%PDF-" in file[:1024]:
        return "application/pdf"
    if file.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    return "image/png" if file.startswith(b"\x89PNG\r\n\x1a\n") else None


def first_pages(pdf: bytes, most: int) -> bytes:
    """A new PDF with only these, because Sarvam charges for each page and a file can have hundreds."""
    try:
        reader = PdfReader(io.BytesIO(pdf))
        if reader.is_encrypted and not reader.decrypt(""):  # Many can be read without the password.
            raise Unreadable(LOCKED)
        writer = PdfWriter()
        for number in range(min(most, len(reader.pages))):
            writer.add_page(reader.pages[number])
        if not writer.pages:
            raise Unreadable(LOCKED)
        short = io.BytesIO()
        writer.write(short)
        return short.getvalue()
    except Unreadable:
        raise
    except Exception as error:  # A broken file can fail anywhere in pypdf.
        raise Unreadable(LOCKED) from error


async def extract(file: bytes, kind: str, client: AsyncSarvamAI, settings: Settings) -> Resume:
    """Sends the file to Sarvam and waits for the answer."""
    quick = {"timeout_in_seconds": 15, "max_retries": 0}
    name = f"resume.{kind.split('/')[1]}"  # Not its own name, which often has the person's.
    job = await client.doc_ai.extract(
        file=[(name, file, kind)],
        schema=json.dumps(_SCHEMA),
        instructions=_INSTRUCTIONS,
        language="en-IN",
        output_format="json",
        mode="basic",
        request_options={"timeout_in_seconds": int(settings.wait_for_resume), "max_retries": 0},
    )
    while True:
        status = (await client.doc_ai.get_status(job.job_id, request_options=quick)).status
        if status in _DONE:
            break
        if status in _FAILED:
            raise RuntimeError(f"the job {status}")
        await asyncio.sleep(settings.ask_about_resume)
    results = await client.doc_ai.get_results(job.job_id, request_options=quick)
    return Resume.model_validate(results.result or {})


async def _body(request: Request, most: int) -> bytes:
    body = bytearray()
    async for piece in request.stream():
        body += piece
        if len(body) > most:
            raise HTTPException(413, TOO_BIG)
    return bytes(body)


def routes(client: AsyncSarvamAI, settings: Settings, today: Callable[[], date] = today_in_india) -> APIRouter:
    router = APIRouter()
    read: dict[date, int] = {}
    reading = 0

    @router.post("/resume")
    async def resume(request: Request) -> Resume:
        """The body is the file itself."""
        nonlocal reading
        if not same_site(request):
            raise HTTPException(403)
        if reading >= settings.resumes_at_once:
            raise HTTPException(503, BUSY)
        reading += 1
        try:
            file = await asyncio.wait_for(_body(request, settings.longest_resume), settings.wait_for_upload)
            kind = kind_of(file)
            if not kind:
                raise Unreadable(NOT_A_FILE)
            if kind == "application/pdf":
                file = await asyncio.to_thread(first_pages, file, settings.resume_pages)
            day = today()
            so_far = read.get(day, 0)
            if so_far >= settings.resumes_a_day:
                raise HTTPException(503, USED_UP)
            read.clear()
            read[day] = so_far + 1
            found = await asyncio.wait_for(extract(file, kind, client, settings), settings.wait_for_resume)
            if found.is_empty:
                raise Unreadable(NOTHING_FOUND)
        except HTTPException:
            raise
        except Unreadable as error:
            raise HTTPException(422, str(error))
        except Exception as error:
            log.warning("Could not read a resume (%s).", reason(error))
            raise HTTPException(503, TRY_AGAIN)
        finally:
            reading -= 1
        note("RESUME", f"{len(found.work)} jobs, {len(found.projects)} projects")
        return found

    return router


def read_resume(text: str) -> Resume | None:
    """What the page sends back when the interview starts. Anyone can change it there, so it is cleaned again."""
    try:
        resume = Resume.model_validate_json(text)
    except ValueError:
        return None
    return None if resume.is_empty else resume
