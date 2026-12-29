"""Try each Sarvam service once, with your key. Run: bash start.sh check

To run only some checks, add a word from their names: bash start.sh check language

Bulbul says a sentence full of "um" and pauses, then Saaras listens to it.
"""

import asyncio
import base64
import os
import re
import sys
import time
from dataclasses import replace
from functools import partial

from sarvamai import RealtimeAudioInput, RealtimeConfigUpdate, RealtimeEnd, RealtimeError, RealtimeTranscriptFinal

from . import pronunciation
from .about_english import notes
from .advice import ADVICE
from .azure import assess
from .bring_back import Phrase
from .coach import Coach
from .config import SPEEDS, Settings
from .deep_interview import DeepInterview, topics
from .extras import ALOUD, TONES, dictate, rewrite, say_as
from .fixes import Fix
from .delivery import Word, measure
from .chat_report import Mistake, wrong_in
from .fixes import contains, plain
from .interview import GOODBYE, ROLES, Interview
from .keyterms import keyterms
from .level import LEVELS as ENGLISH
from .level import USUAL
from .main import ROOT, load_client
from .opening_list import EVERYDAY
from .openings import Deck, new_subjects
from .own_language import LANGUAGES, Language, translate, translate_coach
from .questions import write_first_questions, write_questions
from .report import Report
from .resume import Resume, extract
from .samples import (
    A_CANDIDATE,
    A_CHAT,
    A_RESUME,
    A_SALES_INTERVIEW,
    ABOUT_A_PROJECT,
    ABOUT_THE_COACH,
    ADDED_ANSWERS,
    ALSO_NOT,
    ALSO_SUBJECTS,
    ANSWERS_TO_LEVELS,
    ASKED,
    BROKEN,
    BRUSHED_OFF,
    CLEAR,
    COACH_SAYS,
    FALSE_REASONS,
    FOUND_IN_RESUME,
    IN_A_DISCUSSION,
    IN_A_STANDUP,
    INTERVIEW_ANSWERS,
    JUMBLED,
    LAST_TIME,
    MISTAKE_KINDS,
    MISTAKES,
    MOVES_ON,
    NATURAL,
    NEW,
    NO_MISTAKES,
    NOT_TO_REPEAT,
    NOT_TYPED,
    OWN_LANGUAGE,
    OWN_LANGUAGE_MEANT,
    PHRASES,
    PRONOUNCED,
    RANDOM,
    REASONS,
    RUN_ON,
    SAME_OLD,
    SCENE_PARTS,
    SECOND_TRIES,
    SEEN,
    SHORT,
    STIFF,
    STAYS,
    TALKS,
    TIDIED,
    TRIES,
    TURNS,
    TYPED,
    WAS_IT_RIGHT,
    WHOLE_ANSWERS,
    as_pdf,
)
from .scene import LISTENERS, SCENES, Line, exchanges, remembered, scene_for, transcript
from .scene_session import WHAT_WENT_WELL
from .second_hearing import hear_again
from .second_try import judge
from .session import Answer, describe
from .sound import to_16k
from .swaps import places
from .topic_list import EASY, HARD, MEDIUM
from .topics import LISTED, NotAnArea, Topic, chance_of_area
from .topics import write as write_topic
from .turns import breaks_off
from .voice import speak
from .voice_tests import VOICES

LEVELS = (EASY, MEDIUM, HARD)
NAMES = "My name is Shubham Kshirsagar. I know Tally, and I have filed GST and TDS returns."
SOONER = ("That sounds like a lot of hard work.", "What did you like most about it?", "Tell me one thing you learned.")
OLD_ONES_ALLOWED = 4  # Of 10. Now and then is natural, but it used to be nearly every time.
SENTENCE = "Um, yesterday I have went to, uh, my college. Then I was meeting my friends."

MESSAGE = (
    "Um, tell Priya ma'am I am not able to come for interview on Tuesday, no sorry, Wednesday. My mother is having fever. "
    "Please to give me any slot in Friday after 3 PM."
)


async def main(only: str) -> None:
    client, settings = load_client(), Settings()
    coach = Coach(client, settings, "everyday")
    coach.remember("assistant", coach.opening)
    audio = b""

    async def voice() -> str:
        nonlocal audio
        async def text():
            yield SENTENCE

        started, first = time.monotonic(), None
        async for chunk in speak(client, settings, text()):
            first = first or time.monotonic() - started
            audio += chunk
        return f"first sound after {first:.2f}s"

    async def listening() -> str:
        if not audio:
            raise RuntimeError("needs the voice check to pass first")
        heard, words = await transcribe(client, settings, audio)
        return f"heard: {heard}\n      delivery: {measure(words)}"

    async def hearing_names() -> str:
        """The same sound without the words to listen out for, and with them. Read both, because they can differ each time."""
        async def text():
            yield NAMES

        sound = b"".join([chunk async for chunk in speak(client, settings, text())])
        without, _ = await transcribe(client, settings, sound)
        having, _ = await transcribe(client, settings, sound, terms=keyterms("Shubham Kshirsagar", "accounts"))
        return f"said:    {NAMES}\n      without: {without}\n      with:    {having}"

    async def starting_sooner() -> str:
        """How long the coach's voice takes to start, when the words come in pieces as they do in a chat."""
        async def text():
            for sentence in SOONER:
                yield f"{sentence} "
                await asyncio.sleep(0.3)

        lines = []
        for letters in (50, settings.voice_starts_at) * 3:
            started = time.monotonic()
            async for _ in speak(client, replace(settings, voice_starts_at=letters), text()):
                lines.append(f"waiting for {letters} letters: first sound after {time.monotonic() - started:.2f}s")
                break
        return "\n      ".join(lines)

    async def talking() -> str:
        started, first, reply = time.monotonic(), None, ""
        async for piece in coach.reply(SENTENCE):
            first = first or time.monotonic() - started
            reply += piece
        return f"first word after {first:.2f}s: {reply}"

    async def replying() -> str:
        async def reply(answer: str) -> str:
            return "".join([piece async for piece in coach.reply(answer)])

        replies = await asyncio.gather(*(reply(answer) for answer in ABOUT_THE_COACH))
        return "\n      ".join(f"{answer}\n            {said}" for answer, said in zip(ABOUT_THE_COACH, replies))

    async def asked_if_right() -> str:
        results = []
        for number, (question, said, wrong) in enumerate(WAS_IT_RIGHT):
            one = Coach(client, settings, "everyday", opening=question)
            found = await one.improve(question, said)
            answer = Answer(1, question, said, fix=found.fix, mistakes=found.mistakes, doubt=found.doubt)
            for role, text in (("assistant", question), ("user", said), ("assistant", "I see. Who was with you?")):
                one.remember(role, text)
            asked = ASKED[number % len(ASKED)]
            reply = "".join([piece async for piece in one.reply(asked, notes([answer], asked))])
            # The right sentence, or at least the words that were wrong.
            told = any(
                contains(reply, fix.sentence) or set(plain(fix.better).split()) - set(plain(fix.said).split()) <= set(plain(reply).split())
                for fix in wrong_in(answer)
            )
            results.append((told if wrong else not wrong_in(answer), f"{said} {asked}", reply))
            await asyncio.sleep(12)  # The live website shares Sarvam's limit.
        return score(results)

    async def judging() -> str:
        chances = await asyncio.gather(*(coach.chance_finished(asked, answer) for asked, answer, _ in TURNS))
        patience = settings.patience
        results = []
        for (_, answer, finished), chance in zip(TURNS, chances):
            chance = 0.0 if breaks_off(answer) else chance  # As in a real chat.
            right = chance >= patience.finished if finished else chance < patience.unfinished
            results.append((right, answer, f"{chance:.2f}, should be {'finished' if finished else 'unfinished'}"))
        return score(results)

    async def understanding() -> str:
        chances = await asyncio.gather(*(coach.chance_of_sense(answer) for answer in JUMBLED + CLEAR + RANDOM))
        results = []
        for answer, chance in zip(JUMBLED + CLEAR + RANDOM, chances):
            right = (chance < settings.sure_of_sense) == (answer in JUMBLED)
            results.append((right, answer, f"{chance:.2f}, should {'not ' if answer in JUMBLED else ''}make sense"))
        return score(results)

    async def going_along() -> str:
        replies = []
        for answer in RANDOM:  # One at a time, to stay under Sarvam's limit.
            replies.append("".join([piece async for piece in coach.reply(answer)]))
        return score(
            [(not re.search(BRUSHED_OFF, said, re.IGNORECASE), answer, said) for answer, said in zip(RANDOM, replies)]
        )

    async def reacting() -> str:
        one = Coach(client, settings, "everyday")
        one.remember("assistant", "What did you do last weekend?")
        results = []
        for answer in A_CHAT:
            said = "".join([piece async for piece in one.reply(answer)])
            one.remember("user", answer)
            one.remember("assistant", said)
            words = plain(re.split(r"(?<=[.!?])\s", said.strip())[0]).split()
            theirs = set(plain(answer).split()) | {"you", "your", "he", "she", "a", "an", "the", "is", "are"}
            repeats = sum(word in theirs for word in words) >= 0.8 * len(words)
            reacted = len(re.findall(r"[.!?](?=\s|$)", said)) > 1
            results.append((reacted and not repeats and not re.search(SAME_OLD, said, re.IGNORECASE), answer, said))
        old = sum(not new for new, _, _ in results)
        if old > OLD_ONES_ALLOWED:
            return score(results)
        return f"{old} of {len(results)} that only repeat, or react in the old way\n      " + "\n      ".join(f"{answer}\n            {said}" for _, answer, said in results)

    async def finding_subjects() -> str:
        async def moved(answer: str) -> tuple[bool, str]:
            about = new_subjects(Deck())
            one = Coach(client, settings, "everyday", about=about)
            one.remember("assistant", "What did you do last weekend?")
            said = "".join([piece async for piece in one.reply(answer)])
            offered = [set(plain(question).split()) for question in EVERYDAY if question in about]
            heard = set(plain(said).split())
            return any(len(words & heard) >= 0.75 * len(words) for words in offered), said

        cases = [(answer, False) for answer in STAYS * 2] + [(answer, True) for answer in MOVES_ON * 2]
        found = await asyncio.gather(*(moved(answer) for answer, _ in cases))
        return score([(did == wanted, answer, said) for (answer, wanted), (did, said) in zip(cases, found)])

    async def talking_to_levels() -> str:
        """Read the replies too. Only the length of a beginner's sentences is checked."""
        results = []
        for turn, (asked, answer) in enumerate(ANSWERS_TO_LEVELS):  # One answer at a time, to stay under Sarvam's limit.
            async def reply(name: str) -> str:
                one = Coach(client, settings, "everyday")
                one.level = ENGLISH[name]
                for _ in range(turn):  # Each answer gets the next kind of question.
                    one.remember("user", "Hello.")
                    one.remember("assistant", "Hello.")
                one.remember("assistant", asked)
                return "".join([piece async for piece in one.reply(answer)])

            for name, said in zip(ENGLISH, await asyncio.gather(*map(reply, ENGLISH))):
                longest = max(len(part.split()) for part in re.split(r"[.!?]", said))
                results.append((name != "beginner" or longest <= 11, f"{name}: {answer}", said))
        return score(results)

    async def sounding_natural() -> str:
        asked = "What have you been doing lately?"

        async def rated(answer: str) -> tuple[bool, str]:
            better = await coach.natural_way(asked, answer)
            if plain(better) == plain(answer):
                return False, "left alone"
            natural, same, whole = await coach.chances_natural(asked, answer, better)
            shown = natural >= settings.sure_of_natural and same >= settings.sure_it_is_theirs and whole >= settings.sure_of_sentence
            return shown, f"{better} (more natural: {natural:.2f}, same meaning: {same:.2f}, good sentence: {whole:.2f})"

        found = await asyncio.gather(*map(rated, STIFF + NATURAL))
        return score([(shown == (answer in STIFF), answer, said) for answer, (shown, said) in zip(STIFF + NATURAL, found)])

    async def speeds() -> str:
        async def text():
            yield " ".join(SOONER)

        lines = []
        for name, (pace, slow) in SPEEDS.items():
            for which in (pace, slow):
                sound = b"".join([chunk async for chunk in speak(client, replace(settings, voice_pace=which), text())])
                minutes = len(sound) / 2 / settings.voice_rate / 60
                lines.append(f"{name}, {which}: {len(' '.join(SOONER).split()) / minutes:.0f} words a minute")
        return "\n      ".join(lines)

    async def improving() -> str:
        return await improved([(coach.opening, answer, wanted) for answer, wanted in SEEN + NEW] + SHORT)

    async def standard() -> str:
        return await improved([(coach.opening, answer, wanted) for answer, wanted in PHRASES])

    async def noticing() -> str:
        """A wrong answer must get a correction, and a right one must be left alone. Takes about 8 minutes."""
        results = []
        for samples, wrong in ((MISTAKES, True), (NO_MISTAKES, False)):
            for asked, answer in samples:  # One at a time, to stay under Sarvam's limit of 60 requests a minute.
                began = time.monotonic()
                found = await coach.improve(asked, answer)
                took = time.monotonic() - began
                said = "; ".join(f"{fix.said} -> {fix.better}" for fix in found.mistakes) or found.doubt or "nothing to fix"
                results.append((bool(found.mistakes) == wrong, f"{answer} ({took:.1f}s)", said))
                await asyncio.sleep(max(0.0, 5 - took))
        return score(results)

    async def hearing_again() -> str:
        """Wrong English that Saaras writes as good English, and good English that must stay good. Takes about 15 minutes."""
        results, tidied, noticed = [], 0, 0
        for voice in VOICES[:2]:
            speaker = replace(settings, voice=voice, voice_pace=1.0)
            for wrong, right in [*TIDIED, *(("", answer) for _, answer in NO_MISTAKES)]:
                for said in filter(None, (wrong, right)):

                    async def words(said=said):
                        yield said + "."

                    sound = to_16k(b"".join([piece async for piece in speak(client, speaker, words())]))
                    heard = await hear_again(client, replace(settings, listen_again_model=settings.listen_model), sound)
                    again = await hear_again(client, settings, sound)
                    found = await coach.tidied_away(coach.opening, heard, again)
                    shown = f'heard "{heard}", then "{again}", shown: {found.said + " -> " + found.better if found else "nothing"}'
                    if said == right:
                        results.append((not found, said, shown))
                    elif plain(heard) == plain(right):
                        tidied, noticed = tidied + 1, noticed + bool(found)
                        results.append((True, said, shown))
                    await asyncio.sleep(1)
        return f"{noticed} of {tidied} tidied mistakes were noticed. Good English left alone:\n      {score(results)}"

    async def practising() -> str:
        """The coach must answer wrong English with a good whole sentence. Read every sentence yourself: this only counts
        the answers that got one. Takes about 3 minutes."""
        results = []
        for answer, bad, why in NOT_TO_REPEAT:
            theirs, whole = await coach.chances_of_sentence(answer, bad)
            kept_out = theirs < settings.sure_it_is_theirs or whole < settings.sure_of_sentence
            results.append((kept_out, bad, f"{why}. What they said: {theirs:.2f}, good: {whole:.2f}"))
        for asked, answer in [*RUN_ON, *MISTAKES[::3]]:  # One at a time, to stay under Sarvam's limit.
            began = time.monotonic()
            fix = (await coach.improve(asked, answer)).fix
            took = time.monotonic() - began
            whole = bool(fix and (fix.aloud or not fix.said))
            how = "says" if fix and fix.big else "shows"
            results.append((whole, f"{answer} ({took:.1f}s)", f"{how}: {fix.spoken() if fix else 'nothing'}"))
            await asyncio.sleep(max(0.0, 6 - took))
        return score(results)

    async def guessing() -> str:
        """Broken answers must get help, and never "what do you mean?". Read what the coach says, and the starters."""
        results = []
        for asked, answer, wanted in BROKEN:  # One at a time, to stay under Sarvam's limit.
            one = Coach(client, settings, "everyday")
            one.remember("assistant", asked)
            sense = await one.chance_of_sense(answer)
            found, says = await asyncio.gather(one.improve(asked, answer), one.help(answer))
            better = found.fix.aloud or found.fix.better if found.fix else ""
            right = bool(re.search(wanted, better, re.IGNORECASE)) if wanted else not (found.fix and found.fix.said)
            chance = f"{found.fix.chance:.2f}" if found.fix else "-"
            starter = await one.starter(asked, "")
            said = f"sense {sense:.2f}, chance {chance}, page: {better or found.doubt}\n            coach: {says or '(chats on)'}\n            starter: {starter}"
            results.append((right and "do you mean by" not in says, f"{asked} {answer}", said))
            await asyncio.sleep(4)
        return score(results)

    async def improved(samples: list[tuple[str, str, str | None]]) -> str:
        found = await asyncio.gather(*(coach.improve(asked, answer) for asked, answer, _ in samples))
        fixes = [improved.fix for improved in found]
        results = []
        for (_, answer, wanted), fix in zip(samples, fixes):
            said = fix.better if fix else "SAME"
            right = bool(re.search(wanted, said, re.IGNORECASE)) if wanted else not fix
            results.append((right, answer, fix.spoken() if fix else "nothing to say"))
        return score(results)

    async def asking_again() -> str:
        async def opening(mode: str, said: str, better: str) -> tuple[bool, str, str]:
            one = Coach(client, settings, mode)
            usual = one.opening
            await one.bring_back(Phrase(said, better, better))
            yes_or_no = re.search(r"\. (do|did|does|have|has|are|is|can|will)\b[^.]*\?$", one.opening, re.IGNORECASE)
            return one.opening != usual and not yes_or_no, f"{mode}: {said}", one.opening

        modes = ("everyday", "interview")
        return score(await asyncio.gather(*(opening(mode, *sample[:2]) for sample in LAST_TIME for mode in modes)))

    async def recalling() -> str:
        cases = [(Phrase(said, better, better), answer, answer is right) for said, better, right, wrong in LAST_TIME for answer in (right, wrong)]
        got = await asyncio.gather(*(coach.got_right(phrase, answer) for phrase, answer, _ in cases))
        return score(
            [(g == wanted, f"{phrase.better}: {answer}", "right" if g else "not yet") for (phrase, answer, wanted), g in zip(cases, got)]
        )

    async def trying() -> str:
        """Do the coach's words after "How would you say that better?" fit the try?"""
        got = await asyncio.gather(*(coach.got_right(Phrase(said, better, ""), attempt) for said, better, attempt, _ in TRIES))
        return score(
            [(g == right, f"{better}: {attempt}", "right" if g else "not yet") for (_, better, attempt, right), g in zip(TRIES, got)]
        )

    async def trying_twice() -> str:
        """Is the second try judged on what was said? Takes about a minute and a half."""
        results = []
        for first, said, better, sentence, second, wanted in SECOND_TRIES:  # One at a time, for Sarvam's limit.
            began = time.monotonic()
            fix = Fix(said, better, aloud=sentence) if said else Fix(None, better)
            verdict = await judge(coach, settings, "Tell me about your day.", first, fix, second)
            took = time.monotonic() - began
            results.append((verdict.kind.value == wanted, f"{first} > {second}", f"{verdict.kind.value}, should be {wanted} ({took:.1f}s): {verdict.spoken()}"))
            await asyncio.sleep(max(0.0, 3 - took))
        return score(results)

    async def advising() -> str:
        found = await asyncio.gather(*(coach.advise(asked, answer) for asked, answer, _ in INTERVIEW_ANSWERS))
        chances = await asyncio.gather(*(coach.chances_missing(asked, answer) for asked, answer, _ in INTERVIEW_ANSWERS))
        names = {advice: name for name, advice in ADVICE.items()} | {None: "nothing"}
        results = [
            (advice is ADVICE.get(missing), answer, f"{names[advice]} missing, should be {missing or 'nothing'}. { {name: tuple(round(n, 2) for n in pair) for name, pair in numbers.items()} }")
            for (_, answer, missing), advice, numbers in zip(INTERVIEW_ANSWERS, found, chances)
        ]
        added = await asyncio.gather(*(coach.chance_added(ADVICE[name], answer) for name, answer, _ in ADDED_ANSWERS))
        for (name, answer, wanted), got in zip(ADDED_ANSWERS, added):
            results.append(((got >= settings.sure_of_added) == wanted, f"{name}: {answer}", f"{got:.2f}, should be {'added' if wanted else 'not added'}"))
        return score(results)

    async def own_language() -> str:
        """All of it, as in a real chat: a voice says it, and it is heard, translated and made simple."""
        few_at_once = asyncio.Semaphore(4)

        async def rescue(code: str, voice: str, question: str, said: str) -> tuple[str, str]:
            async def text():
                yield said

            language = LANGUAGES[code]
            speaker = replace(settings, voice=voice)
            async with few_at_once:
                sound = b"".join([chunk async for chunk in speak(client, speaker, text(), code)])
                heard, _ = await transcribe(client, settings, sound, language)
            translation = await translate(client, settings, heard, language)
            return f"{heard}\n            {translation}", await coach.simply(question, "", heard, translation)

        async def result(code: str, voice: str, said: str, question: str, wanted: list[str]) -> tuple[bool, str, str]:
            asked = f"{LANGUAGES[code].name}: {said}"
            try:
                middle, english = await rescue(code, voice, question, said)
            except Exception as error:
                return False, asked, describe(error)
            right = all(re.search(words, english, re.IGNORECASE) for words in wanted)
            return right, asked, f"{middle}\n            {english}"

        results = await asyncio.gather(
            *(
                result(code, voice, said, *meant)
                for code, (voice, *answers) in OWN_LANGUAGE.items()
                for said, meant in zip(answers, OWN_LANGUAGE_MEANT)
            )
        )
        return score(results)

    async def in_their_words(code: str, text: str, kept: list[str], meant: str) -> tuple[bool, str]:
        """Is it in their language, with the English they are learning left alone? Its meaning is checked in English again."""
        own = sum(letter.isalpha() and not letter.isascii() for letter in text)
        back = await translate(client, settings, text, LANGUAGES[code])
        right = own >= 8 and all(plain(words) in plain(text) for words in kept) and re.search(meant, back, re.IGNORECASE)
        return bool(right), f"{text}\n            {back}"

    async def in_all_languages(cases: list, make) -> str:
        few_at_once = asyncio.Semaphore(3)  # Sarvam's basic plan takes 60 requests a minute.

        async def result(code: str, case: tuple) -> tuple[bool, str, str]:
            async with few_at_once:
                began = time.monotonic()
                try:
                    text, kept, meant = await make(LANGUAGES[code], case)
                    took = time.monotonic() - began
                    right, got = await in_their_words(code, text, kept, meant)
                except Exception as error:
                    return False, f"{LANGUAGES[code].name}: {case[0]}", describe(error)
            return right, f"{LANGUAGES[code].name}, {took:.1f}s: {case[0]}", got

        return score(await asyncio.gather(*(result(code, case) for code in LANGUAGES for case in cases)))

    async def translating() -> str:
        async def make(language: Language, case: tuple) -> tuple[str, list[str], str]:
            says, kept, meant = case
            return await translate_coach(client, settings, says, language), [kept], meant

        return await in_all_languages(COACH_SAYS, make)

    async def explaining_in_theirs() -> str:
        async def make(language: Language, case: tuple) -> tuple[str, list[str], str]:
            fix, meant = case[1:]
            return await coach.explain_in(language, fix), [], meant

        cases = [("yes", Fix(None, "Yes, I like cooking at home"), r"confiden|reassur")]
        for answer, said, better, meant in REASONS[:4]:
            fix = Fix(said, better)
            fix = replace(fix, why=await coach.explain(answer, fix))
            # Without a reason that is surely true, it only has to say what is right.
            cases.append((f"{better}. {fix.why}", fix, meant if fix.why else ""))
        return await in_all_languages(cases, make)

    async def interviewing() -> str:
        """From Gemini when there is a key. The Terminal says if it did not work and Sarvam wrote them."""
        key = os.getenv("GEMINI_API_KEY", "").strip()
        lines = ["asking Gemini first" if key else "no Gemini key, so asking Sarvam"]
        for name in ("sales", "software"):
            role, started = ROLES[name], time.monotonic()
            questions = await write_questions(role.job, role.field, role.subjects, client, settings, key)
            lines += [f"{role.name}, after {time.monotonic() - started:.1f}s:", *(f"      {q}" for q in questions)]
        return "\n      ".join(lines)

    async def resume() -> str:
        """Read it: every question must fit the made-up resume in samples.py, and none may be about pizza. It costs about Rs 1."""
        started = time.monotonic()
        found = await extract(as_pdf(A_RESUME), "application/pdf", client, settings)
        lines = [f"read in {time.monotonic() - started:.1f}s", *found.lines, f"names to listen for: {found.names}"]
        role = ROLES["software"]
        lines += ["what Gemini gets:", *found.notes]
        for name, key in (("Sarvam", ""), ("Gemini, or Sarvam if a warning says so", os.getenv("GEMINI_API_KEY", "").strip())):
            if key or name == "Sarvam":
                asked = await write_first_questions(topics(found), role.job, role.subjects, client, settings, key)
                lines += [f"First questions from {name}:", *(f"      {q}" for q in asked)]
        await transcribe(client, settings, bytes(24_000), terms=keyterms("Asha", "software", found.names))
        lines.append("Saaras takes the names to listen for")
        text = "\n      ".join(lines)
        if not found.projects or not found.work or re.search(r"pizza|98765|@", text, re.IGNORECASE):
            raise RuntimeError(text)
        return text

    async def deep() -> str:
        """In writing, with 105B as the candidate. Read it: do the follow-ups dig into what was said, and is the report fair?"""
        role = ROLES["software"]
        write = partial(write_first_questions, job=role.job, subjects=role.subjects, client=client, settings=settings)
        interview = DeepInterview(role, Resume.model_validate(FOUND_IN_RESUME), write, settings.resume_seconds)
        await interview.prepare(settings.resume_seconds)
        interviewer = Coach(client, settings, "interview", interview.opening)
        interviewer.remember("assistant", interview.opening)
        lines, slowest = [f"Interviewer: {interview.opening}"], 0.0
        for number in range(20):
            way = "general and a little vague, without an example" if number % 3 == 1 else "exact, with one real detail"
            answer = await interviewer.read_through(A_CANDIDATE.format(way=way), interviewer.last_question)
            history, started = [*interviewer.history, {"role": "user", "content": answer}], time.monotonic()
            said = "".join([piece async for piece in interview.reply(interviewer, history)])
            slowest = max(slowest, time.monotonic() - started)
            interviewer.remember("user", answer)
            interviewer.remember("assistant", said)
            lines += [f"Candidate: {answer}", f"Interviewer: {said}"]
            if said.endswith(GOODBYE):
                break
        lines.append(f"slowest reply {slowest:.1f}s")
        for section in await interview.findings(interviewer, interviewer.history):
            lines += [section.title, *(f"      {f.name}, {f.level}: {f.quote or '-'} / {f.add or '-'}" for f in section.findings)]
        text = "\n      ".join(lines)
        if GOODBYE not in text:
            raise RuntimeError(f"it did not come to an end\n      {text}")
        return text

    async def whole_interview() -> str:
        """In writing, with two planned questions, so that it is short."""
        role = ROLES["sales"]

        async def write() -> list[str]:
            return (await write_questions(role.job, role.field, role.subjects, client, settings))[:2]

        interview = Interview(role, write, settings.last_question_at)
        await interview.prepare(settings.max_session_seconds)
        interviewer = Coach(client, settings, "interview", interview=interview)
        interviewer.remember("assistant", interviewer.opening)
        lines = []
        for answer in A_SALES_INTERVIEW:
            said = "".join([piece async for piece in interviewer.reply(answer)])
            interviewer.remember("user", answer)
            interviewer.remember("assistant", said)
            lines.append(f"{answer}\n            {said}")
            if said.endswith(GOODBYE):
                return "\n      ".join(lines)
        raise RuntimeError("\n      ".join(["it did not come to an end", *lines]))

    async def situations() -> str:
        """In writing, from start to end. Read them: do the others fit what the learner said?"""
        async def play(mode: str, answers: list[str], listener: str = "", level: str = USUAL) -> str:
            scene = scene_for(mode, Deck(), settings.last_question_at, listener)
            scene.begin(settings.max_session_seconds)
            one = Coach(client, settings, mode, scene.opening[-1].text, setting=scene.setting)
            one.choose_level(level)
            lines, slowest = [], 0.0

            def speaks(line: Line) -> None:
                one.remember(**{"text" if k == "content" else k: v for k, v in remembered(line).items()})
                lines.append(f"{line.who.name}: {line.text}")

            for line in scene.opening:
                speaks(line)
            for answer in answers:
                one.remember("user", answer)
                lines.append(f"      Learner: {answer}")
                started = time.monotonic()
                async for line in scene.next_lines(one, one.history):
                    slowest = max(slowest, time.monotonic() - started)
                    speaks(line)
                    started = time.monotonic()
                    if line.text == scene.over:
                        best = await one.line(WHAT_WENT_WELL.format(setting=scene.setting), transcript(one.history), "Coach")
                        lines += [f"Coach: {best or '(nothing)'}", f"parts: {await scene.done(one, one.history)}"]
                        return "\n            ".join([f"{mode}, {level}. {scene.about} Slowest line {slowest:.1f}s", *lines])
            raise RuntimeError("\n            ".join([f"{mode} did not come to an end", *lines]))

        plays = [play("standup", IN_A_STANDUP * 2), play("discussion", IN_A_DISCUSSION), play("discussion", IN_A_DISCUSSION)]
        plays += [play("discussion", IN_A_DISCUSSION, level=level) for level in ("beginner", "advanced")]
        plays += [play("project", ABOUT_A_PROJECT, listener) for listener in LISTENERS]
        return "\n      ".join([await one for one in plays])  # One at a time, to stay under Sarvam's limit.

    async def scene_parts() -> str:
        async def found(mode: str, asked: str, answer: str) -> tuple[dict[str, float], dict[str, bool]]:
            history = [{"role": "assistant", "content": asked, "name": "Rohan"}, {"role": "user", "content": answer}]
            chances = await coach.chances({"conversation": exchanges(history)}, SCENES[mode].parts)
            return chances, scene_for(mode, Deck(), 0).there(chances, settings.sure_it_is_there, answer)

        parts = await asyncio.gather(*(found(*sample[:3]) for sample in SCENE_PARTS))
        return score(
            [
                (heard == (part in there), f"{part}: {answer}", f"should be {'there' if part in there else 'missing'}. { {p: round(c, 2) for p, c in chances.items()} }")
                for (_, _, answer, there), (chances, got) in zip(SCENE_PARTS, parts)
                for part, heard in got.items()
            ]
        )

    async def explaining() -> str:
        mistakes = [Mistake(said=said, better=better, aloud=better, mentioned=True, fixed=False) for said, better, _ in MISTAKE_KINDS]
        found = await coach.explain_all(mistakes)
        return score(
            [(m.topic == kind and bool(m.why), f"{m.said} -> {m.better}", f"{m.topic}, should be {kind}. {m.why}")
             for m, (_, _, kind) in zip(found, MISTAKE_KINDS)]
        )

    async def reasons() -> str:
        fixes = [Fix(said, better) for _, said, better, _ in REASONS]
        whys = await asyncio.gather(*(coach.reason(answer, fix) for (answer, *_), fix in zip(REASONS, fixes)))
        texts = [(answer, fix, why, wanted) for fix, why, (answer, *_, wanted) in zip(fixes, whys, REASONS)]
        texts += [(said, Fix(said, better), why, None) for said, better, why in FALSE_REASONS]
        chances = await asyncio.gather(*(coach.chance_exact(*text) for *text, _ in texts))
        results = []
        for (_, fix, why, wanted), chance in zip(texts, chances):
            said = chance >= settings.sure_of_reason
            right = said and bool(re.search(wanted, why, re.IGNORECASE)) if wanted else not said
            results.append((right, f"{fix.said} -> {fix.better}", f"{chance:.2f}, should be {'said' if wanted else 'left out'}. {why}"))
        return score(results)

    async def stronger() -> str:
        wanted = settings.sure_of_same_facts
        better = await asyncio.gather(*(coach.stronger(asked, answer) for asked, answer, _ in WHOLE_ANSWERS))
        results = [(bool(b), answer, b or "left out") for (_, answer, _), b in zip(WHOLE_ANSWERS, better)]
        texts = [(asked, answer, b, True) for (asked, answer, _), b in zip(WHOLE_ANSWERS, better) if b]
        texts += [(*sample, False) for sample in WHOLE_ANSWERS]
        chances = await asyncio.gather(*(coach.chance_of_same_facts(*text) for *text, _ in texts))
        for (_, _, text, same), chance in zip(texts, chances):
            results.append(((chance >= wanted) == same, text, f"{chance:.2f}, should be {'the same facts' if same else 'changed facts'}"))
        return score(results)

    async def talks() -> str:
        async def chances(topic: Topic, talk: str):
            return await coach.chances_in_talk(topic.text, topic.points, talk)

        found = await asyncio.gather(*(chances(LISTED[name], talk) for name, talk, _, _ in TALKS))
        results = []
        for (name, talk, parts, covered), (had, points) in zip(TALKS, found):
            got = had | dict(enumerate(points))
            for part, chance in got.items():
                enough = settings.sure_it_is_there if part in had else settings.sure_it_is_covered
                right = (chance >= enough) == (part in parts or part in covered)
                results.append((right, f"{name}, {part}", f"{chance:.2f}, should be {'there' if part in parts or part in covered else 'missing'}"))
        lines = []
        for name, talk, _, _ in TALKS:
            mistakes = await coach.mistakes(LISTED[name].text, talk)
            best = await coach.best_sentence(LISTED[name].text, talk, mistakes)
            lines.append((True, f"best: {best or 'none'}", "; ".join(f"{m.said} -> {m.better}" for m in mistakes) or "no mistakes"))
        return score(results + lines)

    async def typed_topics() -> str:
        key = os.getenv("GEMINI_API_KEY", "").strip()

        async def topic(area: str, level: str) -> tuple[bool, str, str]:
            try:
                made = await write_topic(area, level, "", client, settings, key)
            except NotAnArea:
                return area in NOT_TYPED, area, "refused"
            # Without words, it is one of the topics that are always here.
            return area in TYPED and bool(made.words), f"{area}, {level}", f"{made.text} {made.points} {made.words}"

        async def allowed(area: str) -> tuple[bool, str, str]:
            chance = await chance_of_area(area, client, settings)
            return (chance >= settings.sure_it_is_there) == (area in ALSO_SUBJECTS), area, f"{chance:.2f} that it is a subject"

        made = await asyncio.gather(*(topic(a, LEVELS[n % 3]) for n, a in enumerate(TYPED + NOT_TYPED)))
        return score(made + await asyncio.gather(*(allowed(a) for a in ALSO_SUBJECTS + ALSO_NOT)))

    async def pronouncing() -> str:
        """The coach's voice says every sentence as it is, and some with a wrong sound."""
        azure = pronunciation.from_environment()
        if not azure:
            return "no Azure key, so this practice is off"
        results = []
        right = [(name, number, "", None) for name, sentences in pronunciation.SENTENCES.items() for number in range(len(sentences))]
        for name, number, said, wanted in right + PRONOUNCED:  # One at a time, which is all that the free plan allows.
            sentence = pronunciation.SENTENCES[name][number]

            async def text():
                yield said or sentence.text

            sound = to_16k(b"".join([chunk async for chunk in speak(client, settings, text())]))
            words = await assess(azure, sentence.text, sound, settings.mic_rate, settings.wait_for_azure)
            about = sentence.targets or range(len(sentence.words))
            judged = pronunciation.judge(sentence, words, pronunciation.SETS[name])
            place, swap = judged["word"], judged["swap"]
            got = sentence.words[place] if place is not None else None
            targets = [w for p, w in places(sentence.words, words).items() if p in about]
            scores = f"{swap['heard']} instead of {swap['wanted']}. " if swap else ""
            scores += "; ".join(map(pronunciation.describe, targets)) or "nothing heard"
            results.append((bool(words) and got == wanted, said or sentence.text, f"{got or 'all clear'}, should be {wanted or 'all clear'}. {scores}"))
        return score(results)

    async def other_features() -> str:
        """A computer voice stands in for the learner. The copied voice is saved in results/, to listen to."""
        async def text():
            yield MESSAGE

        sound = to_16k(b"".join([chunk async for chunk in speak(client, settings, text())]))[: int(settings.longest_own_voice * settings.mic_rate) * 2]
        said = await dictate(sound, client, settings)
        lines = [f"said:     {MESSAGE}", f"dictated: {said}"]
        lines += [f"{tone + ':':9} {await rewrite(said, how, client, settings)}" for tone, how in TONES.items()]
        aloud = await rewrite(said, ALOUD, client, settings)
        started = time.monotonic()
        copy = base64.b64decode(await say_as(sound, aloud, client, settings))
        path = ROOT / "results" / "own_voice.mp3"
        path.write_bytes(copy)
        lines += [f"aloud:    {aloud}", f"voice:    {len(copy)} bytes after {time.monotonic() - started:.1f}s, in {path.relative_to(ROOT)}"]
        return "\n      ".join(lines)

    checks = {
        "Voice (Bulbul)": voice,
        "Listening (Saaras)": listening,
        "Hearing names and short forms (Saaras)": hearing_names,
        "How soon the voice starts (Bulbul)": starting_sooner,
        "Talking (105B Conversations)": talking,
        "Talking about the coach": replying,
        "Asked if it was right (105B, Prism)": asked_if_right,
        "Is it finished? (Prism)": judging,
        "Does it make sense? (Prism)": understanding,
        "Going along with something random": going_along,
        "Reacting in different ways": reacting,
        "Staying with a subject, and finding a new one": finding_subjects,
        "Levels: how the coach talks (105B Conversations)": talking_to_levels,
        "Levels: a more natural way (105B, Prism)": sounding_natural,
        "The coach's speeds (Bulbul)": speeds,
        "Something better to say (105B)": improving,
        "Phrases that are not standard English (105B)": standard,
        "Wrong English that goes unnoticed (105B, Prism)": noticing,
        "Mistakes that Saaras tidied away (Bulbul, Saaras, Prism)": hearing_again,
        "Whole sentences to practise (105B, Prism)": practising,
        "Broken answers: what did they mean? (105B, Prism)": guessing,
        "Last time's phrase, in a new question (105B)": asking_again,
        "Last time's phrase, right this time? (Prism)": recalling,
        "Their own fix, right or not? (Prism)": trying,
        "A second try, right or not? (Prism, 105B)": trying_twice,
        "What is missing from an interview answer? (Prism)": advising,
        "Why a mistake is wrong (105B, Prism)": reasons,
        "In the report: kinds of mistakes, and why (105B)": explaining,
        "In the report: an answer said better (105B, Prism)": stronger,
        "45-second talk: parts, points, mistakes, best sentence (Prism, 105B)": talks,
        "45-second talk: topics for typed subjects (Gemini or 105B)": typed_topics,
        "Say it in your language (Saaras, Sarvam Translate, 105B)": own_language,
        "The coach's words in your language (Sarvam Translate)": translating,
        "A mistake explained in your language (105B)": explaining_in_theirs,
        "Pronunciation: which sound was swapped? (Bulbul, Azure)": pronouncing,
        "Other features: a message, and their own voice (Dictate, Gemma 4, Voice Cloning)": other_features,
        "Interview questions (Gemini or 105B)": interviewing,
        "A resume, and questions about it (Document AI, 105B, Gemini)": resume,
        "A deep interview about a resume, from start to end (105B)": deep,
        "A short interview, from start to end": whole_interview,
        "Situations: what the learner covered (Prism)": scene_parts,
        "Situations: standup, discussion and project, from start to end": situations,
    }
    report = Report("check")
    for name, check in checks.items():
        if only.lower() not in name.lower():
            continue
        try:
            report.add(f"OK    {name}\n      {await check()}")
        except Exception as error:
            report.add(f"FAIL  {name}\n      {describe(error)}")
    report.saved()


def score(results: list[tuple[bool, str, str]]) -> str:
    lines = [f"{'good ' if right else 'WRONG'} {asked}\n            {got}" for right, asked, got in results]
    wrong = sum(not right for right, _, _ in results)
    text = "\n      ".join([f"{len(results) - wrong} of {len(results)} right", *lines])
    if wrong:
        raise RuntimeError(text)
    return text


async def transcribe(client, settings: Settings, audio: bytes, language: Language | None = None, terms: str | None = None) -> tuple[str, list[Word]]:
    texts, words = [], []
    rate = 16_000
    async with client.speech_to_text_realtime_streaming.connect(
        language_code="en-IN",
        model=settings.listen_model,
        mode="verbatim",
        stream_type="fast",
        timestamp_granularity="word",
        keyterms=terms,
        encoding="linear16",
        sample_rate=str(rate),
        silence_duration_ms=str(settings.silence_ms),
    ) as ears:
        if language:  # Switched after connecting, as in a real chat.
            await ears.send_realtime_config_update(RealtimeConfigUpdate(language_code=language.listen_code, mode="codemix"))

        async def send() -> None:
            sound = to_16k(audio) + bytes(rate * 2 * 2)  # Two seconds of silence at the end.
            for start in range(0, len(sound), 3200):
                chunk = base64.b64encode(sound[start : start + 3200]).decode()
                await ears.send_realtime_audio_input(RealtimeAudioInput(audio=chunk))
                await asyncio.sleep(0.05)
            await ears.send_realtime_end(RealtimeEnd())

        sender = asyncio.create_task(send())
        async for event in ears:
            if isinstance(event, RealtimeTranscriptFinal):
                texts.append(event.text)
                words += [Word(w.text or "", w.start, w.end) for w in event.words or []]
            elif isinstance(event, RealtimeError):
                raise RuntimeError(f"{event.code}: {event.message}")
            elif event.event == "session.end":
                break
        sender.cancel()
    return " ".join(texts), words


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:])))
