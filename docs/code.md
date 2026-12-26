# Work on the code

## Try it with real Sarvam

`bash start.sh check` tries each Sarvam service once, using a few credits, and tells you what works.
`bash start.sh check language` runs only the check of the 10 languages, and `bash start.sh check phrase` only the
questions about last time's mistakes.

`bash start.sh test` speaks a list of realistic answers to the coach, with their pauses, fillers and mistakes, and checks
what it does. Write your own cases in `notes/real_world_test_list.md`. `server/voice_tests.py` explains the format.

`bash start.sh logs` starts the app and prints every step of each chat as it happens: what was heard, how long the coach
waited and why, and how the fix was chosen. It also saves the log, including what you said, in `results/` on your
computer. Git ignores that folder.

## Run the tests

The tests use a stand-in for Sarvam, so they need no key and cost nothing:

```
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
(cd web && npm test)
```

The account tests also need an empty Postgres database, and are skipped without one. They delete what is in it:
`TEST_DATABASE_URL=postgresql://postgres@localhost/uchaarit_test .venv/bin/python -m pytest`

To edit the screen with live reload, keep `bash start.sh` running and, in a second Terminal, run
`cd web && npm install && npm run dev`.

## Find your way around

| File | Job |
|---|---|
| `server/config.py` | Every setting: waiting times, voice, models |
| `server/main.py` | Starts the app and opens each chat |
| `server/session.py` | Runs one live conversation |
| `server/scene_session.py` | The same, when other people take part |
| `server/scene.py` | The standup, the group discussion and explaining a project: who speaks next, and what is still missing |
| `server/scene_list.py` | Their topics and fixed lines |
| `server/turns.py` | Decides when you have finished |
| `server/nearness.py` | Tells your voice from fainter ones further away |
| `server/retake.py` | Cuts off what they said before they started again |
| `server/coach.py` | What the coach says, and the one fix |
| `server/fixes.py` | Compares an answer with its corrected version |
| `server/level.py` | What the learner's level changes. The speeds are in `server/config.py` |
| `server/nudge.py` | Asks learners to put a mistake right themselves |
| `server/advice.py` | What can be missing from an interview answer |
| `server/first_win.py` | A new visitor's first question, second take and comparison |
| `server/openings.py` | Picks how a chat starts, so that it is not the same each time. The questions are in `server/opening_list.py` |
| `server/interview.py` | The jobs, and what the interviewer does next |
| `server/questions.py` | Gets the interview questions |
| `server/topic_list.py` | The topics for the 45-second challenge, with key points and useful words |
| `server/topics.py` | Picks a topic, or gets one for a subject that someone typed |
| `server/challenge.py` | What makes a good short talk |
| `server/challenge_session.py` | Runs one challenge: two takes and the report |
| `server/pronunciation.py` | Pronunciation practice: the voice, the check, and which word to work on |
| `server/pronunciation_list.py` | Its sentences and tips |
| `server/azure.py` | Asks Azure which sounds it heard |
| `server/own_language.py` | The 10 languages, and the simple English sentence |
| `server/bring_back.py` | A mistake from last time, in a new question |
| `server/chat_report.py` | The report after a chat, and what the next chat should practise |
| `server/keyterms.py` | Names and short forms that Saaras should listen out for |
| `server/delivery.py` | Counts pauses and fillers |
| `server/voice.py` | Text to speech |
| `server/limits.py` | The time limits for the public website |
| `server/registration.py` | Signing in with Google, and what the page can ask about an account |
| `server/accounts.py` | The accounts in the database |
| `server/care.py` | What the coach says to someone in distress |
| `server/voice_tests.py` | The spoken tests for `bash start.sh test` |
| `server/check.py` | The checks for `bash start.sh check`, with the sentences in `server/samples.py` |
| `server/chatlog.py` | The live log for `bash start.sh logs` |
| `web/src/` | The React screen |
| `web/src/App.tsx` | The conversation on screen. `web/src/useConversation.ts` talks to the server |
| `web/src/Welcome.tsx` | What a new visitor sees first |
| `web/src/Start.tsx` | The start page, and when to offer registering |
| `web/src/situations.ts` | The situations with other people. `web/src/Briefing.tsx` explains them first |
| `web/src/settings.ts` | The level and the speed they chose |
| `web/src/memory.ts` | The phrases and the streak, kept in the browser |
| `web/src/Report.tsx` | The report on screen |
| `web/src/Progress.tsx` | The progress page. `web/src/reports.ts` does its sums |
| `web/src/Challenge.tsx` | The 45-second challenge on screen |
| `web/src/Pronunciation.tsx` | Pronunciation practice on screen |
| `web/src/account.ts` | Keeps the phrases and the streak in step with an account |
| `web/privacy.html` | What we keep, for visitors |
