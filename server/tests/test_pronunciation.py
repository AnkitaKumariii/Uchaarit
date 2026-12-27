"""Practising pronunciation, against stand-ins for Azure and Sarvam."""

import asyncio
import base64
import json
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date
from pathlib import Path

import httpx
import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sarvamai import AsyncSarvamAI
from sarvamai.environment import SarvamAIEnvironment

from server.config import SPEEDS
from server import pronunciation
from server.azure import Azure, Ear, Said, Sound, read
from server.main import create_app
from server.pronunciation import BUSY, SENTENCES, TRY_AGAIN, USED_UP, Sentence, judge, own_sentence
from server.pronunciation_list import PAIRS, SETS
from server.pronunciation_list import S_SH as S_AND_SH
from server.swaps import swaps
from server.tests.fake_sarvam import create_fake
from server.tests.test_conversation import LOUD, SETTINGS, serve

SITE = "https://coach.test"
TRY = "/pronunciation/s-sh/0"  # She sent the shirt back to the shop.
A_SECOND = LOUD * 10
SHIRT = Sentence("*She* *sent* the *shirt* back to the *shop*.")
S_SH = SETS["s-sh"]
CLEAR = {"heard": True, "word": None, "swap": None}
SH_AS_S = {"wanted": "SH", "heard": "S", "tip": S_AND_SH.tip}
TOO_CLOSE = 17  # One "leave" for "live". Azure gave both sounds 100, so it is let through.
REAL = json.loads((Path(__file__).parent / "azure_answers.json").read_text())


def answer(**heard) -> dict:
    """Azure's answer. For each word, how much its first sound was like S. None means that the word was left out."""
    words = []
    for word in SHIRT.words:
        likes = heard.get(word, 5.0)
        nbest = [{"Phoneme": "ʃ", "Score": 80.0}, {"Phoneme": "s", "Score": likes}]
        phonemes = [{"Phoneme": "ʃ", "AccuracyScore": 90.0, "NBestPhonemes": nbest}, {"Phoneme": "ɚ", "AccuracyScore": 90.0}]
        words.append({"Word": word, "ErrorType": "Omission"} if likes is None else {"Word": word, "ErrorType": "None", "Phonemes": phonemes})
    return {"RecognitionStatus": "Success", "NBest": [{"Words": words}]}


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
        assert sets.json()[0]["sentences"][0] == {"text": "She sent the shirt back to the shop.", "targets": [0, 1, 3, 7]}
        assert "secret" not in sets.text


async def test_azure_gets_the_sentence_and_the_sound(monkeypatch):
    async with practice(monkeypatch) as (page, azure, _):
        assert (await page.post(TRY, content=A_SECOND)).json() == CLEAR
        [(query, headers, body)] = azure.asked
        wanted = json.loads(base64.b64decode(headers["pronunciation-assessment"]))
        assert (query["language"], headers["ocp-apim-subscription-key"]) == ("en-US", "secret")
        assert (wanted["ReferenceText"], wanted["NBestPhonemeCount"]) == ("She sent the shirt back to the shop.", 5)
        assert body[:4] == b"RIFF" and body.endswith(A_SECOND)


async def test_only_the_clearest_swap_comes_back(monkeypatch):
    async with practice(monkeypatch) as (page, azure, _):
        azure.answer = answer(she=85.0, shirt=100.0, back=100.0)
        assert (await page.post(TRY, content=A_SECOND)).json() == {"heard": True, "word": 3, "swap": SH_AS_S}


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
    async with practice(monkeypatch, replace(SETTINGS, wait_for_azure=0.7)) as (page, azure, _):
        azure.delay = 0.2
        first, second = await asyncio.gather(*(page.post(TRY, content=A_SECOND) for _ in range(2)))
        assert (first.status_code, second.status_code) == (200, 200)
        azure.delay = 5
        slow, waiting = await asyncio.gather(*(page.post(TRY, content=A_SECOND) for _ in range(2)))
        assert {slow.json()["detail"], waiting.json()["detail"]} <= {TRY_AGAIN, BUSY}


async def test_the_daily_limit(monkeypatch):
    day = [date(2026, 12, 26)]
    app = FastAPI()
    settings = replace(SETTINGS, azure_seconds_a_day=2)
    app.include_router(pronunciation.routes(None, settings, Ear(Azure("k", "r"), settings, lambda: day[0])))

    async def assess(*_):
        return [Said(word) for word in SHIRT.words]

    monkeypatch.setattr("server.azure.assess", assess)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app), base_url=SITE, headers={"Origin": SITE}) as page:
        answers = [await page.post(TRY, content=A_SECOND) for _ in range(3)]
        assert [a.status_code for a in answers] == [200, 200, 503]
        assert answers[2].json()["detail"] == USED_UP
        day[0] = date(2026, 12, 27)
        assert (await page.post(TRY, content=A_SECOND)).status_code == 200


async def test_what_is_refused(monkeypatch):
    async with practice(monkeypatch) as (page, azure, _):
        assert (await page.post(TRY, content=A_SECOND * 14)).status_code == 413
        assert (await page.post("/pronunciation/s-sh/99", content=A_SECOND)).status_code == 404
        assert (await page.get(f"{TRY}/voice", params={"word": 99})).status_code == 404
        assert not azure.asked
    async with practice(monkeypatch, origin="https://evil.test") as (page, _, _):
        assert (await page.post(TRY, content=A_SECOND)).status_code == 403


async def test_the_voice_is_made_only_once(monkeypatch):
    async with practice(monkeypatch) as (page, _, sarvam):
        whole, again = await asyncio.gather(*(page.get(f"{TRY}/voice") for _ in range(2)))
        assert whole.content == again.content and len(whole.content) % 2 == 0 and whole.content
        await page.get(f"{TRY}/voice", params={"word": 3})
        assert sarvam.speech == ["She sent the shirt back to the shop.", "shirt."]


async def test_the_voice_follows_the_chosen_speed(monkeypatch):
    async with practice(monkeypatch) as (page, _, sarvam):
        await page.get(f"{TRY}/voice")
        assert sarvam.voice_options["pace"] == SPEEDS["normal"][0]
        await page.get(f"{TRY}/voice", params={"speed": "slow", "word": 3})
        assert sarvam.voice_options["pace"] == SPEEDS["slow"][1]
        assert (await page.get(f"{TRY}/voice", params={"speed": "9"})).status_code == 404


async def test_one_slow_answer_is_asked_again(monkeypatch):
    async with practice(monkeypatch, replace(SETTINGS, wait_for_azure=0.3)) as (page, azure, _):
        azure.delay = 1
        trying = asyncio.create_task(page.post(TRY, content=A_SECOND))
        while not azure.asked:
            await asyncio.sleep(0.01)
        azure.delay = 0
        assert (await trying).json() == CLEAR
        assert len(azure.asked) == 2


@pytest.mark.parametrize("case", REAL, ids=[f"{n}-{case['said']}" for n, case in enumerate(REAL)])
def test_what_real_azure_heard(case):
    """Two of Sarvam's voices said these on 26 December 2026. In half of them, one sound was wrong."""
    sentence = Sentence(case["sentence"])
    judged = judge(sentence, read(case["azure"]), SETS[case["set"]])
    [target] = sentence.targets
    right = case["said"] == sentence.words[target]
    if REAL.index(case) == TOO_CLOSE:
        right = True
    assert judged["heard"] and judged["word"] == (None if right else target)


def test_no_other_pair_is_found_in_what_real_azure_heard_right():
    right = [case for case in REAL if case["sentence"].split("*")[1].lower() == case["said"]]
    assert len(right) > 15
    for case in right:
        words = dict(enumerate(read(case["azure"])))
        assert swaps(words, PAIRS, lead=SETTINGS.sure_of_swap) == [], case["said"]


def test_a_word_that_was_left_out_comes_first():
    swap = (Sound("ʃ", {"s": 100, "ʃ": 4}),)
    said = [Said(word, swap if word == "she" else (), missed=word == "shirt") for word in SHIRT.words]
    assert judge(SHIRT, said, S_SH) == {"heard": True, "word": 3, "swap": None}
    assert judge(SHIRT, [replace(one, missed=True) for one in said], S_SH)["heard"] is False


def test_a_tie_is_not_a_mistake():
    """What real Azure gave for a right "feel"."""
    feel = Sentence("*Feel* it.")
    said = [Said("feel", (Sound("f", {"f": 100, "d": 11}), Sound("i", {"i": 100, "ɪ": 100, "l": 28}))), Said("it")]
    assert judge(feel, said, SETS["i-ee"]) == CLEAR


def test_other_sounds_and_other_words_do_not_count():
    accent = (Sound("ʃ", {"tʃ": 100, "ʃ": 4}), Sound("ɚ", {"a": 100}))
    said = [Said(word, accent if word == "shirt" else (Sound("ʃ", {"s": 100}),) if word == "back" else ()) for word in SHIRT.words]
    assert judge(SHIRT, said, S_SH) == CLEAR


def test_extra_words_are_left_out():
    words = [{"Word": "um", "ErrorType": "Insertion"}, {"Word": "she", "ErrorType": "None"}]
    assert read({"RecognitionStatus": "Success", "NBest": [{"Words": words}]}) == [Said("she")]


def test_the_region_is_read_as_the_portal_shows_it(monkeypatch):
    monkeypatch.setenv("AZURE_SPEECH_KEY", "k")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "Central India")
    assert pronunciation.from_environment() == Azure("k", "centralindia")
    monkeypatch.setenv("AZURE_SPEECH_REGION", "https://evil.test/")
    assert pronunciation.from_environment() is None


def test_every_sentence_can_be_matched():
    for name, one in SETS.items():
        assert 6 <= len(one.sentences) <= 8
        for sentence in SENTENCES[name]:
            assert sentence.marked.count("*") == 2 * len(sentence.targets)
            assert own_sentence(sentence.text) == sentence.text
            targets = {sentence.words[place] for place in sentence.targets}
            assert bool(targets) == (len(one.pairs) == 1), sentence.text


# --- Their own words ----------------------------------------------------


async def test_their_own_words(monkeypatch):
    async with practice(monkeypatch) as (page, azure, sarvam):
        kept = (await page.post("/pronunciation/own", json={"texts": ["She sent the shirt  back to the shop.", "wi-fi"]})).json()
        assert [s["text"] for s in kept["sentences"]] == ["She sent the shirt back to the shop.", "wi fi"]
        azure.answer = answer(shirt=100.0)
        checked = await page.post(f"/pronunciation/{kept['id']}/0", content=A_SECOND)
        assert checked.json() == {"heard": True, "word": 3, "swap": SH_AS_S}
        await page.get(f"/pronunciation/{kept['id']}/0/voice", params={"word": 3})
        assert sarvam.speech == ["shirt."]
        assert (await page.post("/pronunciation/own-gone/0", content=A_SECOND)).status_code == 404


@pytest.mark.parametrize("texts", [["I have 3 cats"], ["नमस्ते"], [""], ["..."], ["a " * 100], ["one"] * 2 + [f"w{'o' * n}" for n in range(12)]])
async def test_own_words_that_are_refused(monkeypatch, texts):
    async with practice(monkeypatch) as (page, _, _):
        refused = await page.post("/pronunciation/own", json={"texts": texts})
        assert refused.status_code == 422 and isinstance(refused.json()["detail"], str)
    async with practice(monkeypatch, origin="https://evil.test") as (page, _, _):
        assert (await page.post("/pronunciation/own", json={"texts": ["shop"]})).status_code == 403


async def test_only_the_newest_own_words_are_kept(monkeypatch):
    async with practice(monkeypatch, replace(SETTINGS, own_kept=1)) as (page, _, _):
        first, second = [(await page.post("/pronunciation/own", json={"texts": [t]})).json()["id"] for t in ("shop", "ship")]
        assert (await page.get(f"/pronunciation/{first}/0/voice")).status_code == 404
        assert (await page.get(f"/pronunciation/{second}/0/voice")).status_code == 200


# --- Any word, in swaps.py --------------------------------------------------


def said(word: str, *sounds: tuple[str, str]) -> Said:
    """The sound that was wanted, and the one that was heard."""
    return Said(word, tuple(Sound(wanted, {heard: 100.0, wanted: 100.0 if heard == wanted else 5.0}) for wanted, heard in sounds))


def found_in(*words: Said) -> list[str]:
    return [words[swap.place].word for swap in swaps(dict(enumerate(words)), PAIRS)]


def test_a_vowel_only_counts_in_a_short_clear_word():
    live, city = said("live", ("l", "l"), ("ɪ", "i"), ("v", "v")), said("city", ("s", "s"), ("ɪ", "i"), ("t", "t"), ("i", "ɪ"))
    assert found_in(live) == ["live"]
    assert found_in(city, said("the", ("ð", "ð"), ("i", "ɪ")), said("been", ("b", "b"), ("ɪ", "i"), ("n", "n"))) == []


def test_the_vowels_of_bed_bad_and_bud():
    bad = said("bad", ("b", "b"), ("æ", "ɛ"), ("d", "d"))
    bud = said("cut", ("k", "k"), ("ʌ", "æ"), ("t", "t"))
    either = said("catch", ("k", "k"), ("æ", "ɛ"), ("tʃ", "tʃ"))
    assert found_in(bad, bud, either) == ["bad", "cut"]


def test_sounds_that_blend_into_the_next_word_are_right():
    this, year, book = said("this", ("ð", "ð"), ("ɪ", "ɪ"), ("s", "ʃ")), said("year", ("j", "j")), said("book", ("b", "b"))
    assert found_in(this, year) == []
    assert found_in(this, book) == ["this"]
    question = said("question", ("k", "k"), ("w", "w"), ("ɛ", "ɛ"), ("s", "ʃ"), ("tʃ", "tʃ"), ("ə", "ə"), ("n", "n"))
    lunch, chair = said("lunch", ("l", "l"), ("ʌ", "ʌ"), ("n", "n"), ("tʃ", "ʃ")), said("chair", ("tʃ", "ʃ"), ("ɛɹ", "ɛɹ"))
    assert found_in(question, lunch, chair) == ["chair"]


def test_a_small_lead_only_counts_when_the_sentence_is_about_the_sound():
    """Real Azure gave a right "put" 10 more for F than for P."""
    close = [Said("put", (Sound("p", {"f": 100, "p": 90}),)), Said("it")]
    assert judge(Sentence("*Put* it."), close, SETS["f-p"], lead=15)["word"] == 0
    assert judge(Sentence("Put it."), close, SETS["office"], lead=15) == CLEAR
