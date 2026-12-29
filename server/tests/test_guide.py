"""Calls with the voice guide, against a stand-in for Sarvam."""

from contextlib import asynccontextmanager
from dataclasses import replace

import httpx
import pytest
from sarvamai import AsyncSarvamAI

from server import guide
from server.main import create_app
from server.tests.fake_sarvam import create_fake
from server.tests.test_conversation import SETTINGS, serve

CALL = "/guide/orgs/org-1/workspaces/space-1/apps/agent-1/url?interaction_type=call"
OURS = {"X-Uchaarit": "guide"}


@asynccontextmanager
async def site(settings=SETTINGS, on=True):
    sarvam = create_fake([])
    async with serve(sarvam) as port:
        agent = guide.Agent("secret-key", "org-1", "space-1", "agent-1", f"http://127.0.0.1:{port}") if on else None
        app = create_app(AsyncSarvamAI(api_subscription_key="test"), settings, agent=agent)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url="https://coach.test") as page:
            yield page, sarvam.state


async def test_the_page_gets_an_address_for_one_call_but_no_key():
    async with site() as (page, sarvam):
        ours = await page.get("/guide")
        assert ours.json() == {"org_id": "org-1", "workspace_id": "space-1", "app_id": "agent-1", "seconds": 120}
        answer = await page.get(CALL, headers=OURS)
        assert answer.json().keys() == {"url", "reference_id"}
        assert sarvam.calls == [("org-1", "space-1", "agent-1", "secret-key", "interaction_type=call")]
        assert "secret-key" not in ours.text + answer.text


async def test_without_an_agent_it_is_off():
    async with site(on=False) as (page, sarvam):
        assert (await page.get("/guide")).json() is None
        assert (await page.get(CALL, headers=OURS)).status_code == 404


async def test_only_our_agent_and_only_our_page():
    async with site() as (page, sarvam):
        assert (await page.get(CALL.replace("agent-1", "agent-2"), headers=OURS)).status_code == 404
        assert (await page.get(CALL)).status_code == 403
        assert not sarvam.calls


async def test_only_so_many_calls_a_day():
    async with site(replace(SETTINGS, guide_calls_a_day=1)) as (page, sarvam):
        assert (await page.get(CALL, headers=OURS)).status_code == 200
        answer = await page.get(CALL, headers=OURS)
        assert (answer.status_code, answer.json()["detail"]) == (503, guide.USED_UP)
        assert len(sarvam.calls) == 1


async def test_when_sarvam_refuses():
    async with site() as (page, sarvam):
        sarvam.fail_calls = True
        answer = await page.get(CALL, headers=OURS)
        assert (answer.status_code, answer.json()) == (503, {"detail": guide.NOT_NOW})


@pytest.mark.parametrize(
    "app_id, own_key, wanted",
    [("agent-1", "", "usual"), ("agent-1", "own", "own"), ("", "own", None), ("a/../b", "own", None)],
)
def test_turning_it_on(monkeypatch, app_id, own_key, wanted):
    values = {"ORG_ID": " org-1 ", "WORKSPACE_ID": "space-1", "APP_ID": app_id, "API_KEY": own_key}
    monkeypatch.setenv("SARVAM_API_KEY", "usual")
    for name, value in values.items():
        monkeypatch.setenv(f"VOICE_AGENT_{name}", value)
    agent = guide.from_environment()
    assert (agent and agent.key) == wanted
