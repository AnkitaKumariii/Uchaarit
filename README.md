# Uchaarit

[![Uchaarit: speak English with a coach who lets you finish](web/public/share.png)](https://uchaarit-817395650384.asia-south1.run.app)

**[Try it live](https://uchaarit-817395650384.asia-south1.run.app)** · **[Watch the demo video](https://www.youtube.com/watch?v=Q4Ns-P0BmxI)**

Many students and job seekers in India can read and write English, but freeze when they have to speak it in an interview. They
need practice with someone patient, but a voice app often answers the moment you pause to think.

Uchaarit is a live voice coach that lets you finish. You talk, it waits while you think, it replies out loud, and it helps
you say the same thing better. If your New Year resolution is to speak English with confidence, you can start with 45 seconds
a day. We built it for the Sarvam Year-End Hackathon, in the "Learn a New Skill" track.

## Try it in two minutes

1. Open the [website](https://uchaarit-817395650384.asia-south1.run.app) in Chrome, with a microphone. The first 3 chats need no account.
2. Press **Start speaking**, choose **Everyday English**, then **Tap to speak**, and allow the microphone.
3. Answer the question. Pause in the middle of a sentence, or make a mistake such as "I have went there yesterday".
4. Say the better version aloud, then play both and hear the difference.

After that, try a job interview or a group discussion from the menu.

## What makes it different

### It lets you finish

- **It waits.** If you stop partway through a thought, it holds back and offers a few words to carry on with. If you start
  again as it replies, it stops and adds your new words to the same answer.
- **You can interrupt it.** Say "wait", or just start talking. "Okay" and "hmm" don't stop it.
- **You can retake an answer.** Press "Retake" or say "let me start again", and the coach hears only the new answer.
- **It ignores faint voices behind you.** "I'm done" ends your answer even if other people keep talking.

### Corrections that help

- **Whole sentences.** "I have went to Pune yesterday" becomes "I went to Pune yesterday", with the reason. Broken English is
  fine: the coach works out what you probably meant and asks if that is right.
- **Small mistakes don't stop the talk.** They show on a card beside the coach's words, or above the buttons on a phone. The
  coach speaks up only about big ones.
- **You fix a big mistake first.** The coach asks how you would say it better. If you are stuck, it offers a choice of two,
  and only then the answer.
- **Before and after.** Say an answer again, then play both. The coach tells you whether the second one says it right.
- **Tomorrow's question, from today's mistake.** A mistake you put right comes back the next day in a new question, then
  after 3 days and after 7. Then it is learned.
- **Ask "was that right?"** The coach answers from the mistakes it found in what you just said, not with a polite "well done".
- **Pronunciation.** Switch on "Check my pronunciation" and just chat, or practise nine pairs of sounds that people swap,
  everyday sentences or your own words. You see which word had a wrong sound and hear it said right. There is no score, and
  nobody has to change their accent.

## How Sarvam runs it

Every word you say and hear in a chat goes through Sarvam, and each reply takes several of its models working together.

```
Browser ── your voice ──► Python server ──► Saaras: words, fillers and word times
                               │
                               ├──► Prism: "is this answer finished?"
                               ├──► Sarvam 105B Conversations: the reply ──► Bulbul: the coach's voice
                               └──► Sarvam 105B: a corrected answer ──► code finds what changed
                                                                         ──► Prism: "is this fix right?"

Stuck?    your language ──► Saaras ──► Sarvam Translate ──► Sarvam 105B: a simple sentence ──► Bulbul ──► you say it
Resume    PDF or photo ──► Document AI: projects, jobs and skills ──► questions about them
```

| Sarvam product | What we use it for |
|---|---|
| Saaras v4 (`saaras:v4`) | Live speech to text. Verbatim mode keeps "um" and "uh", and word times give us pauses. |
| Saaras v3 (`saaras:v3`) | A second listen when an answer seems to have no mistake, because v4 sometimes tidies one away |
| Sarvam 105B (`sarvam-105b`, `sarvam-105b-conversations`) | The conversation, the corrected answer, the report, and explaining a correction in your language |
| Sarvam Prism (`sarvam-prism`) | Deciding when you have finished, rejecting wrong corrections, and judging a second try |
| Bulbul v4 Flash (`bulbul:v4-flash`) | The coach's voice, and a different one for each person in a standup or a discussion |
| Sarvam Translate (`sarvam-translate:v1`) | Turning what you say in your own language into English, and the coach's words into your language |
| Sarvam Document AI | Finding the projects, jobs, skills and studies in a resume |
| Sarvam Dictate | Turning a spoken message into clean text |
| Gemma 4 on Sarvam's Token Factory (`gemma4`) | Putting that text into good English, in the tone you choose |
| Instant Voice Cloning (beta) | Saying the better version in your own voice |
| Sarvam Voice Agents | The guide that visitors can call. The page uses `@sarvam/voice-agents-sdk` |
| Sarvam Cowork | Its agents can use two tools from our server, over MCP |

| Optional, from others | What we use it for |
|---|---|
| Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`) | Writing interview questions, and topics for typed subjects. Without it, Sarvam 105B writes them. |
| Azure pronunciation assessment | Hearing that one sound was swapped for another. Without it, the page does not offer pronunciation. |

The fix is found by comparing your answer with its corrected version in code. The model does not get to describe your
mistake, so it cannot quote one you did not make.

## What you can practise

### Talk

- **Everyday chat.** The coach picks from more than 200 questions, so it rarely starts the same way.
- **Job interview.** Pick one of nine jobs, or type any job, and get fresh questions and follow-ups on what you say. The
  coach asks for the one thing your answer is missing, such as a real example or what you did yourself.
- **Interview on your own resume.** Add a PDF or a photo. The interviewer tells you its plan, stays with one project for
  several questions, gives you a situation to solve and lets you ask something at the end. The report shows what it heard
  on each topic, in your own words. It takes about 10 minutes.
- **Daily standup.** Give your update after a teammate gives theirs.
- **Group discussion.** Two students answer you and each other, and go on without you if you stay silent. You can cut in.
- **Explain a project** to a newcomer, an expert or a busy manager. Hear what they understood, then explain it again in
  thirty seconds.

### Help in your language

Hindi, Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil and Telugu.

- **Stuck? Say it in your language.** The coach gives you one simple English sentence, you say it aloud, and the talk goes on.
- **Read the coach's words** or **the reason for a correction** in your language, with one tap.

### Reasons to come back

- **The 45-second talk.** Get a random topic in your subject, prepare or start right away, and speak while the coach stays
  silent. See whether you had a clear point, a reason, an example and an ending. Then speak on it again and compare. There is
  also a new topic every day, the same for everyone.
- **The New Year challenge.** One 45-second talk a day for 21 days, with up to 3 missed days, earns a certificate. It starts on
  1 January 2027 and needs an account. You can join until 31 January.
- **A report after every chat.** Your best moment, the mistakes the coach did not mention, one answer said better, and how you
  spoke. With an account it is saved, the next chats practise what keeps coming back, and a progress page compares
  you only with your own first chats.
- **A streak** that one spoken answer keeps alive. One missed day is covered.

You choose your level and the coach's speed. Everything is free: after the first 3 chats, signing in with Google gives 3 chats
a day.

### Other features (beta)

- **Say it, send it.** Say a message the way it comes to you, in English or in your own language, and get clear English to
  copy. You can make it more formal, friendlier or shorter.
- **Hear your fluent self.** Talk for about ten seconds, then hear the same thing in better English, in a copy of your own
  voice. It asks first, uses the recording once and saves nothing.
- **Ask our guide.** Call a voice agent for up to 2 minutes. Say what you need English for, and it suggests where to start.
- **Use it in Sarvam Cowork.** Your agents there can get today's speaking topic, or put your message into good English.

## What it can't do yet

- It misses some mistakes. When speech to text writes "bought" for a spoken "buyed", the second listen catches only some of them.
- It stays silent when it is not sure of a correction, so "nothing to fix" does not always mean perfect English.
- Someone who talks near you as loudly as you do sounds like you to it.
- A chat on the website lasts up to 5 minutes, and only a few people can talk at the same time.
- We tested it mostly in Chrome, and with computer voices more than with real people.

## Your data

- **Voice.** It goes to Sarvam to be understood. We store no voice and no whole conversations. Your takes stay in your
  browser tab and are gone when you end the chat.
- **Pronunciation.** Your recording and the words go to Azure only in pronunciation practice, and in chats where you switched
  the check on.
- **Your own voice.** It is copied only in "Hear your fluent self", after you agree, for that one recording. We save nothing.
- **Calls with our guide.** Your voice goes to Sarvam directly. Sarvam saves the call, and the owner of the site can see it.
- **Resume.** We don't save it, but Sarvam says it keeps such files for up to 45 days. Gemini gets only short notes on your
  projects, jobs and skills.
- **Gemini.** It is used only for people who say they are 18 or older, and never gets your voice or your answers.
- **Progress.** Without an account, your phrases and streak stay in your browser. With one, they are saved with your
  reports, which include some of your sentences. One button deletes everything.

The [privacy page](https://uchaarit-817395650384.asia-south1.run.app/privacy.html) has the details. The API keys stay on the server.

## Run it

You need Python 3.10 or newer, Node.js 22 or newer, Chrome, and a
[Sarvam API key](https://indus.sarvam.ai/key-management).

```
git clone https://github.com/AnkitaKumariii/Uchaarit.git
cd Uchaarit
cp .env.example .env     # then paste your key after SARVAM_API_KEY=
bash start.sh
```

Open http://localhost:8000. The first start takes longer, because it installs what the app needs.

`bash start.sh check` followed by a word tries the parts with that word in their name against the real Sarvam services:
`bash start.sh check language` tries the 10 languages, and `bash start.sh check phrase` the questions about last time's
mistakes. Without a word it runs every check, which takes more than 20 minutes and uses more credits.

`bash start.sh test` speaks a list of realistic answers to the coach, with their pauses, fillers and mistakes, and checks
what it does. Write your own cases in `notes/real_world_test_list.md`. `server/voice_tests.py` explains the format.

`bash start.sh logs` starts the app and prints every step of each chat as it happens: what was heard, how long the coach
waited and why, and how the fix was chosen. It also saves the log, including what you said, in `results/` on your
computer. Git ignores that folder.

To put your own copy online, follow [docs/deploy.md](docs/deploy.md). It also explains how to turn on registration, Gemini,
pronunciation, the voice guide and Sarvam Cowork.

## Work on it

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

Start reading at `server/session.py`, which runs one live conversation, and `web/src/App.tsx`, which shows it.
[docs/code.md](docs/code.md) lists every important file and its job.
