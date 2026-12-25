import httpx

from server.main import moved_app


async def test_an_old_link_leads_to_the_new_address():
    old = httpx.AsyncClient(transport=httpx.ASGITransport(moved_app("https://new.test/")), base_url="https://old.test")
    async with old:
        for path in ("/", "/privacy.html"):
            answer = await old.get(path)
            assert (answer.status_code, answer.headers["location"]) == (307, f"https://new.test{path}")
        assert (await old.head("/")).status_code == 307
