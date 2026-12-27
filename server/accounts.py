"""Accounts, kept in a Postgres database: who someone is, their progress and how many chats and challenges they had today.

Their reports are kept too, see chat_report.py, and their days in the New Year challenge, see new_year.py. No voice and no conversations are.
"""

import asyncio
import hashlib
import json
import logging
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

import asyncpg
from pydantic import ValidationError

from .chat_report import Report
from .limits import today_in_india
from .new_year import Run, can_start, first_day

log = logging.getLogger(__name__)

CHATS_A_DAY = 3
CHALLENGES_A_DAY = 3  # Of 45 seconds. They are short, so they do not use up a chat.
SIGNED_IN_DAYS = 90
MOST_REPORTS = 60  # The oldest make room for new ones.
PATIENCE = 5  # Seconds to wait for the database.
BAD_ADDRESS = (
    "DATABASE_URL is not a database address. Put the password in place of [YOUR-PASSWORD], without the brackets. "
    "It must have only letters and numbers."
)

# Supabase also offers tables to the web by itself. Row level security with no rules turns that off, and this server
# still gets in, because it owns the tables.
TABLES = """
create table if not exists accounts (
    google_id text primary key,
    name text not null,
    email text not null,
    progress jsonb,
    chat_day date,
    chats int not null default 0
);
alter table accounts add column if not exists challenges int not null default 0;
create table if not exists sign_ins (
    token_hash text primary key,
    google_id text not null references accounts on delete cascade,
    since timestamptz not null default now()
);
create table if not exists reports (
    id bigint generated always as identity primary key,
    google_id text not null references accounts on delete cascade,
    report jsonb not null
);
create table if not exists new_year (
    google_id text primary key references accounts on delete cascade,
    started date not null,
    days date[] not null default '{}',
    shoutout text
);
create index if not exists reports_of on reports (google_id, id);
alter table accounts enable row level security;
alter table sign_ins enable row level security;
alter table reports enable row level security;
alter table new_year enable row level security;
"""


class Unavailable(Exception):
    """The database did not answer."""


@dataclass(frozen=True)
class Account:
    google_id: str
    name: str
    email: str
    progress: dict | None
    chats_left: int  # Today.
    challenges_left: int = CHALLENGES_A_DAY
    new_year: Run | None = None  # None if they have not joined.


def hashed(token: str) -> str:
    """Only this is stored, so nobody can sign in with what is in the database."""
    return hashlib.sha256(token.encode()).hexdigest()


def _read(saved: str) -> Report | None:
    try:
        return Report.model_validate_json(saved)
    except ValidationError as error:
        log.warning("Left out a saved report with %s problems.", error.error_count())  # Its text can hold their words.
        return None


def _run_in(row: asyncpg.Record) -> Run:
    return Run(row["started"], tuple(sorted(row["days"])), row["shoutout"])


class Accounts:
    def __init__(self, url: str, today: Callable[[], date] = today_in_india):
        self._url = url
        self.today = today
        self._pool: asyncpg.Pool | None = None
        self._connecting = asyncio.Lock()

    async def sign_in(self, google_id: str, name: str, email: str) -> str:
        """Makes the account if it is new. Returns the token that keeps this browser signed in."""
        token = secrets.token_urlsafe(32)
        await self._run(
            """insert into accounts (google_id, name, email) values ($1, $2, $3)
            on conflict (google_id) do update set name = $2, email = $3""",
            google_id, name, email,
        )
        await self._run("delete from sign_ins where since < now() - make_interval(days => $1)", SIGNED_IN_DAYS)
        await self._run("insert into sign_ins (token_hash, google_id) values ($1, $2)", hashed(token), google_id)
        return token

    async def find(self, token: str) -> Account | None:
        rows = await self._run(
            """select google_id, name, email, progress, case when chat_day = $2 then chats else 0 end as chats,
                case when chat_day = $2 then challenges else 0 end as challenges,
                started, days, shoutout
            from accounts join sign_ins using (google_id) left join new_year using (google_id)
            where token_hash = $1 and since > now() - make_interval(days => $3)""",
            hashed(token), self.today(), SIGNED_IN_DAYS,
        )
        if not rows:
            return None
        row = rows[0]
        progress = json.loads(row["progress"]) if row["progress"] else None
        return Account(
            row["google_id"],
            row["name"],
            row["email"],
            progress,
            chats_left=max(0, CHATS_A_DAY - row["chats"]),
            challenges_left=max(0, CHALLENGES_A_DAY - row["challenges"]),
            new_year=_run_in(row) if row["started"] else None,
        )

    async def save_progress(self, google_id: str, progress: dict) -> None:
        await self._run("update accounts set progress = $2 where google_id = $1", google_id, json.dumps(progress))

    async def count_chat(self, google_id: str) -> None:
        await self._count(google_id, chats=1)

    async def count_challenge(self, google_id: str) -> None:
        await self._count(google_id, challenges=1)

    async def _count(self, google_id: str, chats: int = 0, challenges: int = 0) -> None:
        """Both start again from zero on a new day."""
        await self._run(
            """update accounts set chat_day = $2,
                chats = $3 + case when chat_day = $2 then chats else 0 end,
                challenges = $4 + case when chat_day = $2 then challenges else 0 end
            where google_id = $1""",
            google_id, self.today(), chats, challenges,
        )

    async def join_new_year(self, google_id: str) -> None:
        """Starts the challenge, or starts it again if they missed too many days."""
        today = self.today()
        run = await self._new_year(google_id)
        if can_start(today) and (run is None or run.over(today)):
            await self._run(
                """insert into new_year (google_id, started) values ($1, $2)
                on conflict (google_id) do update set started = $2, days = '{}', shoutout = null""",
                google_id, first_day(today),
            )

    async def add_new_year_day(self, google_id: str) -> Run | None:
        """They gave a whole talk today. Returns their challenge, or None if they are not in it."""
        today = self.today()
        run = await self._new_year(google_id)
        if run is None or today < run.started or today in run.days or run.finished or run.over(today):
            return run
        await self._run(
            "update new_year set days = array_append(days, $2) where google_id = $1 and not $2 = any(days)", google_id, today
        )
        return await self._new_year(google_id)

    async def set_shoutout(self, google_id: str, name: str | None) -> None:
        await self._run("update new_year set shoutout = $2 where google_id = $1", google_id, name)

    async def _new_year(self, google_id: str) -> Run | None:
        rows = await self._run("select started, days, shoutout from new_year where google_id = $1", google_id)
        return _run_in(rows[0]) if rows else None

    async def save_report(self, google_id: str, report: Report) -> None:
        """If it was saved before, this takes its place. A challenge gets its second take later."""
        saved = report.model_dump_json()
        await self._run("insert into reports (google_id, report) values ($1, $2)", google_id, saved)
        await self._run(
            """delete from reports where google_id = $1 and (
                id not in (select id from reports where google_id = $1 order by id desc limit $2)
                or id in (select id from reports where google_id = $1 and report->>'made' = $3::jsonb->>'made'
                          order by id desc offset 1)
            )""",
            google_id, MOST_REPORTS, saved,
        )

    async def reports(self, google_id: str, most: int = MOST_REPORTS) -> list[Report]:
        """Newest first. One that an older version saved in another shape is left out."""
        rows = await self._run("select report from reports where google_id = $1 order by id desc limit $2", google_id, most)
        return [report for row in rows if (report := _read(row["report"]))]

    async def delete_reports(self, google_id: str) -> None:
        await self._run("delete from reports where google_id = $1", google_id)

    async def sign_out(self, token: str) -> None:
        await self._run("delete from sign_ins where token_hash = $1", hashed(token))

    async def delete(self, google_id: str) -> None:
        await self._run("delete from accounts where google_id = $1", google_id)

    async def _run(self, query: str, *values) -> list[asyncpg.Record]:
        try:
            pool = await self._connect()
            return await pool.fetch(query, *values)
        except (OSError, TimeoutError, asyncpg.PostgresError, asyncpg.InterfaceError) as error:
            raise Unavailable(f"{type(error).__name__}: {error}") from error

    async def _connect(self) -> asyncpg.Pool:
        """Connects when it is first needed, so that the website starts even if the database is down."""
        async with self._connecting:
            if self._pool is None:
                pool = asyncpg.create_pool(
                    self._url,
                    min_size=0,
                    max_size=5,
                    timeout=PATIENCE,
                    command_timeout=PATIENCE,
                    statement_cache_size=0,  # Database addresses that go through a pooler can need this.
                )
                try:
                    await pool
                    await pool.execute(TABLES)
                except ValueError:  # Its text can hold a piece of the password, so it must not reach the log.
                    raise Unavailable(BAD_ADDRESS) from None
                except BaseException:
                    pool.terminate()
                    raise
                self._pool = pool
            return self._pool
