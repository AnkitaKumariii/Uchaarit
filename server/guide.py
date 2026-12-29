"""The guide in the other features (beta): a Sarvam Voice Agent that tells visitors which practice suits them.

The agent itself is made in Sarvam's dashboard. What to paste there is in docs/deploy.md. The page talks to Sarvam directly, over
an address that works for one call. The page asks us for it, so that the key stays here. The page asks at the same path as
Sarvam's own server has, because Sarvam's library for websites expects that.
"""

import logging
import os
import re
from dataclasses import dataclass

import httpx
from fastapi import APIRouter, HTTPException, Request

from .config import Settings
from .questions import reason
from .uses import Uses

log = logging.getLogger(__name__)

SARVAM = "https://apps.sarvam.ai/api/app-runtime"
FROM_OUR_PAGE = "x-uchaarit"  # Other websites can't send a header like this one here, because browsers ask us first.
USED_UP = "Our guide has taken all its calls for today. Please come back tomorrow!"
NOT_NOW = "Our guide can't talk just now. Please try again in a minute."


@dataclass(frozen=True)
class Agent:
    key: str
    org_id: str
    workspace_id: str
    app_id: str
    base: str = SARVAM

    @property
    def path(self) -> str:
        return f"orgs/{self.org_id}/workspaces/{self.workspace_id}/apps/{self.app_id}/url"


def from_environment() -> Agent | None:
    names = ("VOICE_AGENT_ORG_ID", "VOICE_AGENT_WORKSPACE_ID", "VOICE_AGENT_APP_ID")
    ids = [os.getenv(name, "").strip() for name in names]
    key = os.getenv("VOICE_AGENT_API_KEY", "").strip() or os.getenv("SARVAM_API_KEY", "").strip()
    if not key or not all(ids):
        return None
    if not all(re.fullmatch(r"[A-Za-z0-9._-]+", one) for one in ids):
        log.error("One of %s is not an ID. The guide is off.", ", ".join(names))
        return None
    return Agent(key, *ids)


async def address_for_a_call(agent: Agent, settings: Settings) -> dict:
    """What Sarvam's library needs to start one call. It uses the newest version that was committed in the dashboard."""
    async with httpx.AsyncClient(timeout=settings.wait_for_guide) as web:
        answer = await web.get(f"{agent.base}/{agent.path}", params={"interaction_type": "call"}, headers={"X-API-Key": agent.key})
        answer.raise_for_status()
        made = answer.json()
        return {"url": made["url"], "reference_id": made["reference_id"]}


def routes(agent: Agent | None, settings: Settings) -> APIRouter:
    router = APIRouter(prefix="/guide")
    uses = Uses()

    @router.get("")
    async def ours() -> dict | None:
        """None when it is off, and then the page does not offer it."""
        if not agent:
            return None
        return {"org_id": agent.org_id, "workspace_id": agent.workspace_id, "app_id": agent.app_id, "seconds": settings.guide_seconds}

    @router.get("/{path:path}")
    async def call(path: str, request: Request) -> dict:
        if not agent or path != agent.path:
            raise HTTPException(404)
        if FROM_OUR_PAGE not in request.headers:
            raise HTTPException(403)
        if not uses.take("calls", settings.guide_calls_a_day):
            raise HTTPException(503, USED_UP)
        try:
            return await address_for_a_call(agent, settings)
        except Exception as error:
            log.warning("The guide did not answer (%s).", reason(error))
            raise HTTPException(503, NOT_NOW)

    return router
