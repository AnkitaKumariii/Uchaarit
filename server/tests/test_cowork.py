"""The tools for Sarvam Cowork, against a stand-in for Sarvam."""

from dataclasses import replace

import pytest

from server import cowork, extras
from server.limits import today_in_india
from server.tests.test_conversation import SETTINGS
from server.tests.test_extras import site
from server.topics import of_the_day


async def ask(page, method, headers={}, **params):
    sent = {"jsonrpc": "2.0", "id": 7, "method": method, "params": params}
    answer = await page.post("/cowork", json=sent, headers={"Origin": "", **headers})
    assert answer.status_code == 200 and answer.json()["id"] == 7
    return answer.json()


async def use(page, tool, **given):
    return (await ask(page, "tools/call", name=tool, arguments=given))["result"]


async def test_connecting():
    async with site() as (page, sarvam):
        for wanted, got in (("2025-06-18", "2025-06-18"), ("1999-01-01", cowork.VERSIONS[0])):
            hello = await ask(page, "initialize", protocolVersion=wanted, capabilities={}, clientInfo={"name": "cowork", "version": "1"})
            assert hello["result"]["protocolVersion"] == got
        ready = await page.post("/cowork", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
        assert (ready.status_code, ready.content) == (202, b"")
        assert (await ask(page, "ping"))["result"] == {}
        assert [tool["name"] for tool in (await ask(page, "tools/list"))["result"]["tools"]] == [cowork.TOPIC, cowork.MESSAGE]


async def test_the_topic_of_the_day():
    async with site() as (page, sarvam):
        given = await use(page, cowork.TOPIC)
        topic = of_the_day(today_in_india())
        assert not given["isError"]
        assert all(part in given["content"][0]["text"] for part in (topic.text, *topic.points, *topic.words))


async def test_a_message_in_good_english():
    async with site() as (page, sarvam):
        given = await use(page, cowork.MESSAGE, text="Yesterday I have went to Pune.", tone="formal")
        assert given == {"content": [{"type": "text", "text": "Yesterday I went to Pune."}], "isError": False}
        assert extras.TONES["formal"] in sarvam.rewrites[0]["messages"][0]["content"]


async def test_only_so_many_messages_a_day():
    async with site(replace(SETTINGS, cowork_messages_a_day=1)) as (page, sarvam):
        await use(page, cowork.MESSAGE, text="Hi")
        given = await use(page, cowork.MESSAGE, text="Hi")
        assert given["isError"] and given["content"][0]["text"] == extras.USED_UP
        assert len(sarvam.rewrites) == 1


@pytest.mark.parametrize(
    "method, params, code",
    [
        ("resources/list", {}, -32601),
        ("tools/call", {"name": "other"}, -32602),
        ("tools/call", {"name": cowork.MESSAGE}, -32602),
        ("tools/call", {"name": cowork.MESSAGE, "arguments": {"text": "a" * 2000}}, -32602),
        ("tools/call", {"name": cowork.MESSAGE, "arguments": {"text": "Hi", "tone": "rude"}}, -32602),
    ],
)
async def test_what_it_does_not_know(method, params, code):
    async with site() as (page, sarvam):
        assert (await ask(page, method, **params))["error"]["code"] == code
        assert not sarvam.rewrites


async def test_requests_it_does_not_read():
    async with site() as (page, sarvam):
        assert (await page.post("/cowork", content=b"hello")).status_code == 400
        assert (await page.post("/cowork", content=b"a" * 30_000)).status_code == 413
        for method in ("GET", "DELETE"):
            assert (await page.request(method, "/cowork")).status_code == 405


async def test_cowork_may_say_where_it_is():
    async with site(origin="https://indus.sarvam.ai") as (page, sarvam):
        sent = {"jsonrpc": "2.0", "id": 1, "method": "ping"}
        assert (await page.post("/cowork", json=sent)).json()["result"] == {}
