# Uchaarit

Speak English with a coach who lets you finish!

Uchaarit is a live voice coach for college students and job seekers in India. You talk, it waits while you think, it
replies out loud, and it gives you one thing to say better. Built for the Sarvam Year-End Hackathon, in the "Learn a New
Skill" track.

## What it does today

- **A first win in about 90 seconds.** A new visitor gets one easy question with words to start from, one thing to say
  better and a second try, then hears both, before and after. The coach says what changed and carries on.
- **Everyday chat or a job interview**, by voice, in the browser.
- **A mock interview for your job.** Pick one of nine jobs, or any job. While you introduce yourself, the coach gets fresh
  questions for it. It asks them, follows up on what you say, and tells you when it is the last one.
- **Three situations with other people**, each with a voice of their own. Give your update in a **daily standup** after a
  teammate gives theirs. Take part in a **group discussion**, where two students answer you and each other, and go on
  without you if you stay silent. **Explain a project** to a newcomer, an expert or a busy manager, hear what they
  understood, then explain it again in thirty seconds. Nobody stops you to correct your English there. The corrections
  are on the page, and the coach says one of them at the end.
- **You choose your level and the coach's speed**, on the start page or during a chat. Beginners get easy words, a choice of
  two when they make a mistake, and no stop for a missing "a" or "the". Advanced learners get harder questions, and a more
  natural way to say things that are already correct.
- **It rarely starts the same way.** The coach picks from more than 200 questions, and each browser hears the others first
  before one comes back.
- **It waits.** If you stop partway through a thought, it holds back and offers a few words to carry on with. If you
  start again as it replies, it stops and adds your new words to the same answer.
- **You can retake an answer.** If you hear yourself go wrong, press "Retake" or say "let me start again". What you said so
  far is forgotten, and the coach hears only the new answer.
- **People talking behind you** don't become part of your answer if they are much fainter than you, and "I'm done" ends your
  answer even if they keep talking. Someone as loud as you still sounds like you to it.
- **You can interrupt it.** Say "wait", or just start talking. "Okay" and "hmm" don't stop it.
- **One thing to say better after each answer:** a mistake put right, such as "I have went" → "I went", or a fuller way to
  say a very short answer. Good sentences are left alone.
- **You fix it first.** The coach says back what you said and asks how you would say it better. If you are stuck, it offers
  a choice of two, and only then the answer. It lets at least every second answer go on without stopping.
- **It tells you why.** When you needed help with a mistake, and at the first fix of your very first chat, the coach also
  says the exact rule behind it. The reason is also on screen. Prism checks that it is true first.
- **Help with the answer itself**, in interview practice: one real example, what you did yourself, or how it ended. The
  coach asks for the one thing that is missing.
- **A second take.** Say the same answer again, then play both, before and after, and compare your pauses. The coach tells you
  whether you used the fix, and the conversation carries on.

- **Say it in your language.** When you are stuck, say the thought in Hindi, Bengali, Gujarati, Kannada, Malayalam,
  Marathi, Odia, Punjabi, Tamil or Telugu. The coach gives you one simple English sentence, you say it aloud, and the
  conversation carries on.
- **Read the coach in your language.** The icon after the coach's last words translates them. English that you are learning,
  such as the part to fix, stays in English.
- **A correction explained in your language.** One button under the fix says what was wrong and why, in any of the same 10
  languages.
- **Tomorrow's question, from today's mistake.** A mistake you put right comes back the next day in a new question. Get
  it right and it returns after 3 days, then 7, then it is learned. One spoken answer keeps your streak, and a missed day
  is covered.

- **The 45-second challenge.** Pick a subject, such as sales, banking or teaching, or type your own, and get a random topic.
  Prepare with key points and useful words, or start right away. The coach stays silent while you speak. Then see whether
  you had a clear point, a reason, an example and an ending, and which key points you covered. Speak on it again and
  compare both takes. There is also a new topic every day, the same for everyone.
- **Pronunciation.** Switch on "Check my pronunciation" and just chat. After each answer, you see which word had a wrong sound, such
  as S for SH, and can hear it said right. The coach never stops you for it, and the report lists those words to practise.
  You can also practise sentences: nine pairs of sounds that people swap, everyday subjects such as interviews, or
  your own words. There is no score, and nobody has to change their accent. It needs an Azure key.
- **A report after every chat.** It shows your best moment, the mistakes the coach noticed but did not mention, one of
  your answers said better, and how you spoke. For people who are signed in it is saved, the next chats practise the
  mistakes that keep coming back, and a progress page compares you only with your own first chats. There is no score.
- **Everything is free to try.** The first 3 chats need no account. After that, signing in with Google gives 3 chats a
  day, still free, and keeps the streak, phrases and reports on any device. We store no voice and no whole
  conversations, and one button deletes the account.

We are still building it.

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

`bash start.sh check` tries each Sarvam service once, using a few credits, and tells you what works.
`bash start.sh check language` runs only the check of the 10 languages, and `bash start.sh check phrase` only the
questions about last time's mistakes.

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
```

| Sarvam product | What we use it for |
|---|---|
| Saaras v4 (`saaras:v4`) | Live speech to text. Verbatim mode keeps "um" and "uh", and word times give us pauses. |
| Sarvam 105B (`sarvam-105b`, `sarvam-105b-conversations`) | The conversation, the corrected answer, and explaining it in your language |
| Sarvam Prism (`sarvam-prism`) | Deciding when you have finished, and rejecting wrong corrections |
| Sarvam Translate (`sarvam-translate:v1`) | Turning what you say in your own language into English, and the coach's words into your language |
| Gemini 3.5 Flash-Lite (`gemini-3.5-flash-lite`), optional | Writing the interview questions, and topics for typed subjects. It gets only the job or the subject. Without it, Sarvam 105B writes them. |
| Bulbul v4 Flash (`bulbul:v4-flash`) | The coach's voice, also for the sentences in pronunciation practice |
| Azure pronunciation assessment, optional | Hearing that one sound was swapped for another. It gets the words and the recording, only in that practice and in chats where you switched the check on. |

The fix is found by comparing your answer with its corrected version in code. The model does not get to describe your
mistake, so it cannot quote one you did not make.

Your voice goes to Sarvam to be understood. Your takes stay in your browser tab and are gone when you end the
conversation. The mistakes you put right and your streak are kept in your browser, with a button to forget them. When one
comes back, it is sent to the server and Sarvam for that chat. The API key stays on the server.

## Find your way around

| File | Job |
|---|---|
| `server/config.py` | Every setting: waiting times, voice, models |
| `server/session.py` | Runs one live conversation |
| `server/turns.py` | Decides when you have finished |
| `server/nearness.py` | Tells your voice from fainter ones further away |
| `server/retake.py` | Cuts off what they said before they started again |
| `server/coach.py` | What the coach says, and the one fix |
| `server/fixes.py` | Compares an answer with its corrected version |
| `server/level.py` | What the learner's level changes. The speeds are in `server/config.py` |
| `server/nudge.py` | Asks learners to put a mistake right themselves |
| `server/advice.py` | What can be missing from an interview answer |
| `server/first_win.py` | A new visitor's first question, second take and comparison |
| `server/interview.py` | The jobs, and what the interviewer does next |
| `server/questions.py` | Gets the interview questions |
| `server/topic_list.py` | The topics for the 45-second challenge, with key points and useful words |
| `server/topics.py` | Picks a topic, or gets one for a subject that someone typed |
| `server/challenge.py` | What makes a good short talk |
| `server/challenge_session.py` | Runs one challenge: two takes and the report |
| `server/pronunciation.py` | Pronunciation practice: the voice, the check, and which word to work on |
| `server/pronunciation_list.py` | Its sentences and tips |
| `server/listen_closely.py` | Checks the pronunciation in a chat |
| `server/swaps.py` | Which sounds were swapped, and when to stay silent |
| `server/sound_alikes.py` | Words such as "live" and "leave", which can be written down for each other |
| `server/azure.py` | Asks Azure which sounds it heard, and keeps to the daily limit |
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
| `server/chatlog.py` | The live log for `bash start.sh logs` |
| `web/src/` | The React screen |
| `web/src/Welcome.tsx` | What a new visitor sees first |
| `web/src/Start.tsx` | The start page, and when to offer registering |
| `web/src/memory.ts` | The phrases and the streak, kept in the browser |
| `web/src/Report.tsx` | The report on screen |
| `web/src/Progress.tsx` | The progress page. `web/src/reports.ts` does its sums |
| `web/src/Challenge.tsx` | The 45-second challenge on screen |
| `web/src/Pronunciation.tsx` | Pronunciation practice on screen |
| `web/src/account.ts` | Keeps them in step with an account |
| `web/privacy.html` | What we keep, for visitors |

## Put it online

Visitors can talk for 5 minutes per chat and 90 minutes a day in total, and 4 people can talk at the same time. The
next visitor is asked to try again in a few minutes, because Sarvam's basic plan allows 60 requests a minute.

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

1. In [Supabase](https://supabase.com/dashboard), make a free project in Singapore, near the Render app. Use a database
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

### With Google Cloud Run

`deploy.sh` puts the app in Mumbai, wakes faster and keeps the daily total. It needs a Google Cloud project with billing
turned on.

1. Open [Cloud Shell](https://shell.cloud.google.com), a Terminal in your browser that is already signed in to Google.
2. Run:

   ```
   git clone https://github.com/AnkitaKumariii/Uchaarit.git
   cd Uchaarit
   bash deploy.sh your-project-id
   ```

3. Paste your Sarvam key when it asks, then the two values for registration, a Gemini key and the two values from
   Azure. Press Enter to leave one out.
   They are kept in Google's Secret Manager, not in the code.
4. It prints the public address at the end. For registration, add that address to **Authorized JavaScript origins** in
   your [Google client](https://console.cloud.google.com/auth/clients).

To put a newer version online, run `git pull` and `bash deploy.sh your-project-id` again. It keeps the values. To paste
one again, first delete the old one, for example with
`gcloud secrets delete uchaarit-database-url --project your-project-id`.

To change the limits, run it like this:
`CHAT_MINUTES=8 DAILY_MINUTES=200 MAX_CHATS=12 bash deploy.sh your-project-id`. `REGISTRATION=off` works
the same way. To take the website down, run
`gcloud run services delete uchaarit --region asia-south1 --project your-project-id`.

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
