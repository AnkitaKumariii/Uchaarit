"""Runs realistic answers through the real coach, by voice. Run: bash start.sh test

One of Sarvam's voices speaks each case, pauses included. It is heard, judged and answered exactly as
in a real chat. Add the start of some case IDs to run only those: bash start.sh test PAUSE FIX-01

The cases are table rows in notes/real_world_test_list.md: ID | question | answer | rules. In an answer,
[1.5s] is silence and " / " separates turns. The rules are listed in broken_rules().
"""

import asyncio
import hashlib
import logging
import os
import re
import sys
import time
from dataclasses import dataclass, replace

from .config import Settings
from .fixes import Fix, contains
from .main import ROOT, load_client
from .report import Report
from .session import LISTENING, Session, describe
from .sound import to_16k
from .voice import speak

CASES = ROOT / "notes" / "real_world_test_list.md"
VOICES = ("rohan_en_recovery", "ishita_en_social", "dev_en_conversational", "neha_en_customer")
START_EVERY = 6.0  # Seconds between cases. Sarvam allows 60 requests a minute to 105B on the basic plan.
JUDGE_EVERY = 1.5  # Seconds between requests to the judge, for the same reason.
INTERVIEW = re.compile(r"yourself|strength|weakness|job|apply|project|internship|challenge|team|conflict|work", re.I)
LONGEST_CASE = 90  # Seconds.

VOICE_RATE = Settings().voice_rate
BLOCK_SECONDS = 0.1
BLOCK = 3200  # Bytes of 16 kHz, 16-bit sound in one block.


@dataclass
class Case:
    id: str
    question: str
    answers: list[str]
    rules: list[str]


def read_cases(text: str) -> list[Case]:
    """Read every table row that has an ID such as PAUSE-03."""
    cases = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if len(cells) >= 4 and re.fullmatch(r"[A-Z]+-\d+", cells[0]):
            rules = [rule.strip().replace("\\|", "|") for rule in cells[3].split(";")]
            cases.append(Case(cells[0], cells[1], cells[2].split(" / "), [r for r in rules if r]))
    return cases


@dataclass
class Turn:
    """What happened to one answer."""

    heard: str = ""
    fix: Fix | None = None
    reply: str = ""
    waited: float = 0.0  # Seconds from the last word to the coach's voice.
    cut_off: bool = False  # The coach spoke before the last word.

    @property
    def aloud(self) -> str:
        return f"{self.fix.spoken()} {self.reply}" if self.fix else self.reply


class Learner:
    """Stands in for the browser: plays the answers in real time and notes what comes back."""

    def __init__(self, recordings: list[bytes]):
        self.turns: list[Turn] = []
        self.problem = ""
        self._recordings = recordings
        self._sound = b""
        self._commands: list[str] = []
        self._last_word_at = 0.0
        self._waiting = False  # For the coach to reply.
        self._voice_bytes = 0
        self._leave_at = float("inf")
        self._tick = time.monotonic()

    async def receive(self) -> dict:
        if self._commands:
            return {"type": "websocket.receive", "text": self._commands.pop(0)}
        if time.monotonic() > self._leave_at:
            return {"type": "websocket.disconnect"}
        self._tick += BLOCK_SECONDS
        await asyncio.sleep(max(0.0, self._tick - time.monotonic()))
        block, self._sound = self._sound[:BLOCK], self._sound[BLOCK:]
        if block and not self._sound:
            self._last_word_at = time.monotonic()
        return {"type": "websocket.receive", "bytes": block.ljust(BLOCK, b"\0")}

    async def send_bytes(self, audio: bytes) -> None:
        self._voice_bytes += len(audio)
        if not self._waiting:
            return
        self._waiting, self._voice_bytes = False, len(audio)
        if self._sound:
            self.turns[-1].cut_off = True
        else:
            self.turns[-1].waited = time.monotonic() - self._last_word_at

    async def send_json(self, message: dict) -> None:
        kind = message["type"]
        if kind == "state" and message["state"] == LISTENING:
            self._my_turn()
        elif kind == "audio_end":
            # The coach's voice is not waited for, unless the learner is talking over it.
            length = self._voice_bytes / 2 / VOICE_RATE if self._sound else 0
            asyncio.get_running_loop().call_later(length, self._commands.append, "playback_ended")
        elif kind == "interrupted":
            self._waiting = True
        elif kind == "coach" and self.turns and not self._waiting:
            self.turns[-1].reply = message["text"]
        elif kind in ("notice", "ended"):
            self.problem = message.get("text") or message["message"]
            self._leave_at = 0.0

    def _my_turn(self) -> None:
        if self._waiting:  # The coach gave way, and the same answer goes on.
            return
        self._waiting = bool(self._sound)  # Cut off, but still talking.
        if self._sound:
            return
        if len(self.turns) == len(self._recordings):
            self._leave_at = time.monotonic() + 1  # A slow correction still counts.
            return
        self._sound = bytes(BLOCK * 5) + self._recordings[len(self.turns)]
        self._waiting = True
        self.turns.append(Turn())


async def record(client, settings: Settings, answer: str, voice: str) -> bytes:
    """Speak an answer such as "I went to [1.5s] um, my college". Kept, so a re-run costs less."""
    sound = b""
    for part in re.split(r"(\[[\d.]+s\])", answer):
        if pause := re.fullmatch(r"\[([\d.]+)s\]", part):
            sound += bytes(int(float(pause[1]) * 16_000) * 2)
        elif re.search(r"\w", part):
            sound += await _speech(client, replace(settings, voice=voice), part.strip())
    return sound


async def _speech(client, settings: Settings, text: str) -> bytes:
    name = hashlib.sha256(f"{settings.voice_model} {settings.voice} {text}".encode()).hexdigest()[:16]
    saved = ROOT / "results" / "voices" / f"{name}.raw"
    if saved.exists():
        return _trim(saved.read_bytes())

    async def words():
        yield text

    sound = to_16k(b"".join([chunk async for chunk in speak(client, settings, words())]))
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_bytes(sound)
    return _trim(sound)


def _trim(sound: bytes) -> bytes:
    """Cut the silence and the breath at both ends, so a pause lasts as long as the case says."""
    samples = memoryview(sound).cast("h")
    quiet = max(map(abs, samples), default=0) * 0.04
    loud = [i for i, sample in enumerate(samples) if abs(sample) > quiet]
    return sound[loud[0] * 2 : (loud[-1] + 1) * 2] if loud else sound


async def run(client, settings: Settings, case: Case, voice: str) -> list[Turn]:
    learner = Learner([await record(client, settings, answer, voice) for answer in case.answers])
    mode = "interview" if INTERVIEW.search(case.question) else "everyday"
    session = Session(learner, client, settings, mode, opening=case.question)
    await asyncio.wait_for(session.run(), LONGEST_CASE)
    turns = learner.turns
    # An answer that was cut off becomes two answers. The fix and the words are those of the last one.
    for turn, answer in zip(reversed(turns), reversed(session.answers)):
        turn.heard, turn.fix = answer.text, answer.fix
    if learner.problem or len(turns) < len(case.answers) or not turns[-1].reply:
        raise RuntimeError(learner.problem or "The chat stopped before every answer got a reply")
    return turns


async def broken_rules(client, settings: Settings, case: Case, turns: list[Turn]) -> list[str]:
    """"waits" covers every answer. The other rules are about the last one."""
    last, broken = turns[-1], []
    for rule in case.rules:
        name, _, wanted = (part.strip() for part in rule.partition(":"))
        if name == "waits":
            ok = not any(turn.cut_off for turn in turns)
        elif limit := re.fullmatch(r"replies within ([\d.]+)s", name):
            ok = last.waited <= float(limit[1])
        elif name == "no fix":
            ok = last.fix is None
        elif name == "fix":
            ok = bool(last.fix and last.fix.said) and has_one_of(last.fix.spoken(), wanted)
        elif name == "fuller":
            ok = last.fix is not None and has_one_of(last.fix.better, wanted)
        elif name == "reply":
            chat = [line for turn in turns for line in (f"Learner: {turn.heard}", f"Coach: {turn.aloud}")]
            chat.insert(0, f"Coach: {case.question}")
            # One no is not enough, because a single judge sometimes gets it wrong.
            against = await noes(client, settings, chat, wanted, asks=1)
            if against:
                against += await noes(client, settings, chat, wanted, asks=2)
            ok, verdict = len(against) < 2, "; ".join(against)
            rule = f"{rule} ({verdict})"
        else:
            raise ValueError(f"This test does not know the rule: {rule}")
        if not ok:
            broken.append(rule)
    return broken


def has_one_of(text: str, wanted: str) -> bool:
    return any(contains(text, words) for words in wanted.split("|"))


async def noes(client, settings: Settings, chat: list[str], wanted: str, asks: int) -> list[str]:
    verdicts = [await judge(client, settings, chat, wanted) for _ in range(asks)]
    return [verdict for verdict in verdicts if not verdict.upper().startswith("YES")]


async def judge(client, settings: Settings, chat: list[str], wanted: str) -> str:
    """Ask 105B, with thinking on, because these need more judgement than Prism's quick yes or no."""
    instructions = (
        "You check one thing about the coach's last message in a chat with an English learner. Read the "
        "description. If it fits the coach's last message, answer YES. If it does not, answer NO. Go by the "
        "ordinary meaning of the words, as a sensible person would. Then give the reason in one short sentence."
    )
    asked = "\n".join([*chat, "", f"Description: the coach's last message {wanted}"])
    for effort in ("medium", "low", None):  # It sometimes thinks for so long that no answer comes.
        await asyncio.sleep(JUDGE_EVERY)
        response = await client.chat.completions(
            model=settings.think_model,
            messages=[{"role": "system", "content": instructions}, {"role": "user", "content": asked}],
            reasoning_effort=effort,
            temperature=0.3,
            max_tokens=3000,
        )
        if verdict := response.choices[0].message.content:
            return " ".join(verdict.split())
    raise RuntimeError("The judge gave no answer, so this case was not checked")


async def main(only: list[str]) -> int:
    if not CASES.exists():
        sys.exit(f"Put the list of cases in {CASES.relative_to(ROOT)} and run this again.")
    client, report = load_client(), Report("test")
    # The cases check the fix itself, so the coach says it at once.
    settings = replace(Settings(), ask_first=False, talk_model=os.getenv("TALK_MODEL", Settings.talk_model))  # To compare models.
    every_case = read_cases(CASES.read_text(encoding="utf-8"))
    voices = {case.id: VOICES[i % len(VOICES)] for i, case in enumerate(every_case)}  # The same one in every run.
    cases = [case for case in every_case if not only or case.id.startswith(tuple(only))]
    minutes = (len(cases) * START_EVERY + 180) / 60
    print(f"Running {len(cases)} cases by voice. This takes about {minutes:.0f} minutes, to stay under Sarvam's limits.\n")
    problems = Problems()
    logging.getLogger("server").addHandler(problems)

    async def talk(number: int, case: Case) -> list[Turn] | str:
        await asyncio.sleep(number * START_EVERY)
        try:
            return await run(client, settings, case, voices[case.id])
        except Exception as error:
            return describe(error)

    chats = await asyncio.gather(*(talk(i, case) for i, case in enumerate(cases)))
    failed = []
    for case, turns in zip(cases, chats):
        if isinstance(turns, str):
            turns, broken = [], [turns]
        else:
            try:
                broken = await broken_rules(client, settings, case, turns)
            except Exception as error:
                broken = [describe(error)]
        if broken:
            failed.append(case.id)
            problems.refused += any("429" in reason for reason in broken)
        report.add(f"{'FAIL' if broken else 'pass'}  {case.id}  {'; '.join(broken)}")
        report.add(details(case, turns), quiet=not broken)

    report.add(f"\n{len(cases) - len(failed)} of {len(cases)} passed. {' '.join(failed)}")
    if problems.refused:
        report.add(f"Sarvam refused {problems.refused} requests for coming too fast, so this run does not count.")
    report.saved()
    return bool(failed)


class Problems(logging.Handler):
    """Prints each problem, and counts the requests Sarvam refused. A missing fix may then not be the coach's fault."""

    refused = 0

    def emit(self, record: logging.LogRecord) -> None:
        problem = record.getMessage()
        print(f"      {record.levelname}: {problem}")
        self.refused += bool(re.search("429|TooManyRequests", problem))


def details(case: Case, turns: list[Turn]) -> str:
    lines = [f"      asked:  {case.question}"]
    for answer, turn in zip(case.answers, turns):
        sure = f", fix {turn.fix.chance:.2f} sure" if turn.fix else ""
        speed = "cut in" if turn.cut_off else f"{turn.waited:.1f}s after the last word"
        lines += [
            f"      said:   {answer}",
            f"      heard:  {turn.heard}",
            f"      coach:  {turn.aloud}  ({speed}{sure})",
        ]
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1:])))
