# Find your way around the code

Start with `server/session.py`, which runs one live conversation, and `web/src/App.tsx`, which shows it.

| File | Job |
|---|---|
| `server/config.py` | Every setting: waiting times, voice, models |
| `server/main.py` | Starts the server and opens each chat |
| `server/session.py` | Runs one live conversation |
| `server/turns.py` | Decides when you have finished |
| `server/nearness.py` | Tells your voice from fainter ones further away |
| `server/retake.py` | Cuts off what they said before they started again |
| `server/coach.py` | What the coach says, and the one fix |
| `server/second_hearing.py` | Listens again for mistakes that were tidied away |
| `server/second_try.py` | Did the second try say it right? |
| `server/fixes.py` | Compares an answer with its corrected version |
| `server/level.py` | What the learner's level changes. The speeds are in `server/config.py` |
| `server/nudge.py` | Asks learners to put a mistake right themselves |
| `server/about_english.py` | Tells the chat model what was wrong, when someone asks about their own English |
| `server/advice.py` | What can be missing from an interview answer |
| `server/first_win.py` | A new visitor's first question, second take and comparison |
| `server/openings.py` | Picks how a chat starts. The questions are in `server/opening_list.py` |
| `server/interview.py` | The jobs, and what the interviewer does next |
| `server/questions.py` | Gets the interview questions |
| `server/resume.py` | Reads a resume with Document AI |
| `server/deep_interview.py` | The interview about a resume. `server/resume_session.py` runs it |
| `server/scene.py` | The standup, the discussion and the project. `server/scene_session.py` runs them |
| `server/topic_list.py` | The topics for the 45-second challenge, with key points and useful words |
| `server/topics.py` | Picks a topic, or gets one for a subject that someone typed |
| `server/challenge.py` | What makes a good short talk |
| `server/challenge_session.py` | Runs one challenge: two takes and the report |
| `server/new_year.py` | The New Year challenge: its days and rules |
| `server/pronunciation.py` | Pronunciation practice: the voice, the check, and which word to work on |
| `server/pronunciation_list.py` | Its sentences and tips |
| `server/listen_closely.py` | Checks the pronunciation in a chat |
| `server/swaps.py` | Which sounds were swapped, and when to stay silent |
| `server/sound_alikes.py` | Words such as "live" and "leave", which can be written down for each other |
| `server/azure.py` | Asks Azure which sounds it heard, and keeps to the daily limit |
| `server/extras.py` | The other features (beta): spoken messages, and your own voice saying it fluently |
| `server/guide.py` | Lets the page call our voice agent, without the key leaving the server |
| `server/cowork.py` | The two tools for Sarvam Cowork |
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
| `server/check.py` | The checks for `bash start.sh check` |
| `server/voice_tests.py` | The spoken tests for `bash start.sh test` |
| `server/chatlog.py` | The live log for `bash start.sh logs` |
| `web/src/` | The React screen |
| `web/src/App.tsx` | Which page to show, and the talk screen |
| `web/src/LastAnswer.tsx` | The card with the correction |
| `web/src/Side.tsx` | The panel on the left |
| `web/src/Table.tsx` | The other people in a standup, a group discussion or an interview |
| `web/src/Home.tsx` | The home page: one question and one button |
| `web/src/Welcome.tsx` | What a new visitor sees first |
| `web/src/Start.tsx` | The pages to choose what to do, and when to offer registering |
| `web/src/memory.ts` | The phrases and the streak, kept in the browser |
| `web/src/Report.tsx` | The report on screen |
| `web/src/Progress.tsx` | The progress page. `web/src/reports.ts` does its sums |
| `web/src/Challenge.tsx` | The 45-second challenge on screen |
| `web/src/Pronunciation.tsx` | Pronunciation practice on screen |
| `web/src/Extras.tsx` | The other features (beta) on screen. `web/src/useGuide.ts` runs the call with the guide |
| `web/src/NewYear.tsx` | The New Year challenge on screen. `web/src/certificate.ts` draws the certificate |
| `web/src/account.ts` | Signing in, and keeping the phrases and streak in step with an account |
| `web/privacy.html` | What we keep, for visitors |
