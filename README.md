# Uchaarit

**Speak English with a coach who lets you finish.** [Try it live](https://uchaarit-817395650384.asia-south1.run.app), in Chrome, with a microphone. The first chats need no
account.

[![The coach plays both takes, before and after one correction](docs/screen.png)](https://uchaarit-817395650384.asia-south1.run.app)

Uchaarit is a live voice coach for college students and job seekers in India. You talk, it waits while you think, it
replies out loud, and it gives you one thing to say better. We built it for the Sarvam Year-End Hackathon, in the "Learn a
New Skill" track.

## What happens in a chat

1. **You talk, and it waits.** If you stop partway through a thought, it holds back, then offers a few words to carry on with.
2. **You fix one mistake.** It says back what you said and asks for a better way. If you are stuck, it offers a choice of
   two, then the answer and the exact rule. Good sentences are left alone.
3. **You say it again** and hear both takes, before and after.
4. **Stuck?** Say it in Hindi, Bengali, Gujarati, Kannada, Malayalam, Marathi, Odia, Punjabi, Tamil or Telugu. You get one
   simple English sentence to say. The coach's words and its corrections can also be shown in your language.
5. **You get a report:** your best moment, what to say better, and how you spoke. There is no score.
6. **The mistake comes back** on a later day, in a new question.

## What you can practise

- **Everyday chat**, or a **mock interview** for one of nine jobs, with help on the answer itself
- A **daily standup**, a **group discussion** or **explaining a project**, with other people who each have a voice
- The **45-second challenge**: one topic, one talk that nobody interrupts, a report, and a second take
- **Pronunciation**: pairs of sounds that people swap, such as S and SH

You choose your level and the coach's speed. After 3 free chats and 3 free challenges, signing in with Google gives 3 of each
every day, still free. [What we keep](https://uchaarit-817395650384.asia-south1.run.app/privacy.html) is short: no voice and no whole conversations.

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
| Azure pronunciation assessment, optional | Hearing that one sound was swapped for another. It gets the sentence and the recording, and only in that practice. |

The fix is found by comparing your answer with its corrected version in code. The model does not get to describe your
mistake, so it cannot quote one you did not make.

## Run it on your computer

You need Python 3.10 or newer, Node.js 22 or newer, Chrome, and a
[Sarvam API key](https://indus.sarvam.ai/key-management).

```
git clone https://github.com/AnkitaKumariii/Uchaarit.git
cd Uchaarit
cp .env.example .env     # then paste your key after SARVAM_API_KEY=
bash start.sh
```

Open http://localhost:8000. The first start takes longer, because it installs what the app needs.

- [Put it online](docs/deploy.md): Google Cloud Run or Render, registration, Gemini and Azure
- [Work on the code](docs/code.md): the tests, the live log, and what each file does
