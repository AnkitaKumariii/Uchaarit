# Uchaarit

[![Uchaarit: speak English with a coach who lets you finish](web/public/share.png)](https://uchaarit-817395650384.asia-south1.run.app)

**Try it: [uchaarit-817395650384.asia-south1.run.app](https://uchaarit-817395650384.asia-south1.run.app)**. Use Chrome and a microphone. The first 3 chats are free and need no
account.

Uchaarit is a live voice coach for college students and job seekers in India. You talk, it waits while you think, it
replies out loud, and it shows you how to say it better. Built for the Sarvam Year-End Hackathon, in the "Learn a New
Skill" track.

## What it does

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

### A coach who lets you finish

- **It waits.** If you stop partway through a thought, it holds back and offers a few words to carry on with. If you start
  again as it replies, it stops and adds your new words to the same answer.
- **You can interrupt it.** Say "wait", or just start talking. "Okay" and "hmm" don't stop it.
- **You can retake an answer.** Press "Retake" or say "let me start again", and the coach hears only the new answer.
- **It ignores faint voices behind you.** "I'm done" ends your answer even if other people keep talking. Someone as loud as
  you still sounds like you to it.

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
- **Pronunciation.** Switch on "Check my pronunciation" and just chat, or practise nine pairs of sounds that people swap,
  everyday sentences or your own words. You see which word had a wrong sound and hear it said right. There is no score, and
  nobody has to change their accent.

### Help in your language

Hindi, Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil and Telugu.

- **Stuck? Say it in your language.** The coach gives you one simple English sentence, you say it aloud, and the talk goes on.
- **Read the coach's words** or **the reason for a correction** in your language, with one tap.

### Other features (beta)

- **Say it, send it.** Say a message the way it comes to you, in English or in your own language, and get clear English to
  copy. You can make it more formal, friendlier or shorter.
- **Hear your fluent self.** Talk for about ten seconds, then hear the same thing in better English, in a copy of your own
  voice. It asks first, uses the recording once and saves nothing.
- **Ask our guide.** Call a voice agent for up to 2 minutes. Say what you need English for, and it suggests where to start.
- **Use it in Sarvam Cowork.** Your agents there can get today's speaking topic, or put your message into good English.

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

## How it works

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

### Your data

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

## Find your way around

Start with `server/session.py`, which runs one live conversation, and `web/src/App.tsx`, which shows it.

<details>
<summary>Every important file and its job</summary>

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

</details>

## Put it online

These are the limits for a public website, unless you change them: 5 minutes per chat (10 for an interview on a resume), 90
minutes a day for everyone together, and 4 people at the same time. The next visitor is asked to try again in a few
minutes, because Sarvam's basic plan allows 60 requests a minute.

### With Google Cloud Run

This is what our live site uses. `deploy.sh` puts the app in Mumbai. It wakes faster than Render's free plan and keeps the
daily total. It needs a Google Cloud project with billing turned on.

1. Open [Cloud Shell](https://shell.cloud.google.com), a Terminal in your browser that is already signed in to Google.
2. Run:

   ```
   git clone https://github.com/AnkitaKumariii/Uchaarit.git
   cd Uchaarit
   bash deploy.sh your-project-id
   ```

3. Paste your Sarvam key when it asks, then the two values for registration, a Gemini key and the two values from
   Azure. Press Enter to leave one out. They are kept in Google's Secret Manager, not in the code.
4. It prints the public address at the end. For registration, add that address to **Authorized JavaScript origins** in
   your [Google client](https://console.cloud.google.com/auth/clients).

To put a newer version online, run `git pull` and `bash deploy.sh your-project-id` again. It keeps the values. To paste
one again, first delete the old one, for example with
`gcloud secrets delete uchaarit-database-url --project your-project-id`.

To change the limits, run it like this:
`CHAT_MINUTES=8 DAILY_MINUTES=200 MAX_CHATS=12 bash deploy.sh your-project-id`. `REGISTRATION=off` works
the same way. To take the website down, run
`gcloud run services delete uchaarit --region asia-south1 --project your-project-id`.

### With Render

Free, with no bank card. `render.yaml` holds the settings.

1. Open [this link](https://render.com/deploy?repo=https://github.com/AnkitaKumariii/Uchaarit) and sign in to Render.
2. Paste your Sarvam key next to `SARVAM_API_KEY`, then approve. The first build takes a few minutes.

To put a newer version online, open the service in Render and choose **Manual Deploy**, then **Deploy latest commit**. To
change the limits, edit them under **Environment**.

The app sleeps after 15 minutes without visitors, and the next one waits about a minute. The daily total also starts again
from zero when it sleeps or restarts.

### Turn on registration

Without these steps, everything stays open to everyone.

1. In [Supabase](https://supabase.com/dashboard), make a free project near your website, such as in Mumbai or Singapore. Use a database
   password with only letters and numbers. Choose **Connect**, then **Session pooler**, copy the address and put your
   password in place of `[YOUR-PASSWORD]`, without the brackets.
2. In [Google Cloud](https://console.cloud.google.com/auth/clients), set up the sign-in screen for **External** users and
   publish it. Then create a client of the type **Web application**, with your website's address, such as
   `https://uchaarit.onrender.com`, under **Authorized JavaScript origins**. Copy its client ID.
3. In Render, under **Environment**, add `DATABASE_URL` (the address from step 1) and `GOOGLE_CLIENT_ID`.

The app makes its own tables. To turn registration off again, set `REGISTRATION` to `off`. If the database is down, people
can still talk without an account. Supabase pauses a free project after a week with little use, and you can restore it on
its page.

On Google Cloud Run, `deploy.sh` asks for the same two values.

### Let Gemini write the interview questions

It then also writes the topics for subjects that people type in the 45-second challenge. This is optional. Without a key,
Sarvam writes both.

1. Open [Google AI Studio](https://aistudio.google.com/api-keys), choose **Create API key** and copy it.
2. On Google Cloud Run, run `bash deploy.sh your-project-id` and paste the key when it asks. On Render, add it as
   `GEMINI_API_KEY` under **Environment**. On your computer, put it in `.env`.

To stop using it on Google Cloud Run, run `GEMINI=off bash deploy.sh your-project-id`. On Google's free plan, what we send
may be used to improve Google's products, so we send only the job and a few
subjects, or the subject that someone typed.

### Turn on pronunciation

This is optional. Without a key, the page does not offer it.

1. In the [Azure portal](https://portal.azure.com/#create/Microsoft.CognitiveServicesSpeechServices), create a **Speech**
   resource. Choose the pricing tier **Free F0** and the region **Central India**, or the nearest one that your
   subscription allows.
2. Open the resource, then **Keys and Endpoint**. Copy **KEY 1** and the **Location/Region**, such as `centralindia`.
3. On Google Cloud Run, run `bash deploy.sh your-project-id` and paste both when it asks. On Render, add them as
   `AZURE_SPEECH_KEY` and `AZURE_SPEECH_REGION` under **Environment**. On your computer, put them in `.env`, then try them
   with `bash start.sh check pronunciation`.

The free plan has 5 hours of sound a month and checks one recording at a time. The app sends at most 60 minutes a
day, of which chats get 45. When the month's 5 hours are gone, Azure refuses and only the pronunciation stops. You can change
the limits in `server/config.py`. To turn it off on Google Cloud Run, run `AZURE=off bash deploy.sh your-project-id`.

### Turn on the voice guide

This is optional. Without it, the page does not offer the call.

1. Open [Agents](https://indus.sarvam.ai/samvaad/build/my-agents) in Sarvam's dashboard and choose **Create from Scratch**.
2. Under **Instructions**, paste this as the **Greeting**:

   > Hello! I'm the Uchaarit guide. What do you need English for?

   And this as the system prompt:

   > You are the voice guide of Uchaarit, a website where people practise speaking English with an AI coach. Find out what the
   > caller needs English for, and suggest one practice to start with.
   >
   > The practices are: an everyday conversation; a mock interview for a job, also on their own resume; a standup meeting; a
   > group discussion; explaining a project; a 45-second talk on a topic; and pronunciation practice.
   >
   > Ask at most two short questions. Then name one practice, say in one sentence why it suits them, and tell them that they
   > find it in the menu on the left. Say one or two short, simple sentences at a time. Always speak standard English.
   > If they speak another language, answer in simple English. Do not correct their English, because the coach does that. Never ask for
   > names, phone numbers or other personal details. If they ask about anything else, say that you can only help them
   > choose a practice. If you do not know something about Uchaarit, say so. When they know where to start, wish them luck and say goodbye.

3. Under **Settings**, choose English as the starting language and set **Max call length** to 2 minutes.
4. Try it with **Test agent**, then commit a version. Without a committed version, calls do not connect.
5. Open [Deploy with code](https://indus.sarvam.ai/samvaad/deploy/with-code) and choose the agent. Its embed code has the IDs of the
   organisation, the workspace and the agent (app). Do not paste that code into the website, because the key would be public.
6. Under **Settings**, then **API Key**, create a key.
7. On Google Cloud Run, run `bash deploy.sh your-project-id` and paste the four values when it asks. On your computer, put them
   in `.env`.

Sarvam charges by the minute. The website allows 20 calls a day of up to 2 minutes, and you can change both in `server/config.py`.
To turn it off on Google Cloud Run, run `GUIDE=off bash deploy.sh your-project-id`.

### Add it to Sarvam Cowork

In Cowork, add your own connector. Its address is the website's, followed by `/cowork`, and it needs no sign-in. Then attach it to an
agent and ask, for example, "Give me today's speaking topic from Uchaarit". The two tools are `todays_speaking_topic` and
`say_it_in_good_english`. Other apps that can use MCP servers can use the same address.

### Move to a new address

When the new website works, set `MOVED_TO` to its address on the old one. The old one then only sends visitors to the new
one, so links people already have keep working and it uses no Sarvam credits.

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
