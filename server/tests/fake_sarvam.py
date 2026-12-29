"""A small stand-in for Sarvam, so the app can be tested with no key or cost.

It copies the message shapes in Sarvam's SDK. "Speech" is any loud audio, and
each burst of it becomes the next line of the script.
"""

import asyncio
import base64
import json
import math
import re
import time
from array import array

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, StreamingResponse

SECOND = 16_000 * 2
QUESTIONS = [
    "Tell me about a time you persuaded someone to change their mind.",
    "How would you answer a customer who says it costs too much?",
    "Why do you want to work in sales?",
]

PAGES = {"pages_total": 1, "pages_processed": 1, "pages_succeeded": 1, "pages_failed": 0}

TOPIC = """Topic: What makes nursing a hard job?
Ask: Which part is the hardest?
Ask: Why do people choose it?
Ask: Have you met a good nurse?
Word: patient care
Word: night shift
Word: ward"""


def create_fake(script: list[str], reply: str = "That sounds fun. What did you do there?") -> FastAPI:
    app = FastAPI()
    app.state.chats = []
    lines = iter(script)  # A challenge listens twice, and the second take gets the next line.
    app.state.speech = []
    app.state.listened = []  # The options of each connection.
    app.state.refuse_keyterms = ""  # Or how: "error" or "close".
    app.state.reply_delay = 0.0
    app.state.questions_delay = 0.0
    app.state.correction_delay = 0.0
    app.state.fail_chat = False
    app.state.topic = TOPIC
    app.state.reason = "Yesterday is finished, so it needs the simple past."
    app.state.reason_is_true = True
    app.state.explanation = "कल बीत चुका है, इसलिए simple past आएगा।"
    app.state.switches = []  # Each language the app asked to listen in, and the mode.
    app.state.translate = lambda text: "Due to ill health I was unable to attend."
    app.state.translations = []
    app.state.missing = set()  # Parts of a situation that the learner has not said. See scene.py.
    app.state.questions = QUESTIONS
    app.state.probes = []  # The follow-ups in an interview about a resume.
    app.state.findings = ""
    app.state.resume = {}  # What is found in a document.
    app.state.documents = []  # Each document that was sent, and the form around it.
    app.state.document_status = ["pending", "running", "completed"]  # One for each time the app asks.
    app.state.heard_again = ""  # What the older Saaras writes for the same sound.
    app.state.sounds = []  # What was sent to it.
    app.state.voices = []  # The voice of each thing said.
    app.state.dictated = "Yesterday I have went to Pune."  # What Dictate makes of any sound.
    app.state.recordings = []  # Each one sent to Dictate, and the form around it.
    app.state.rewrites = []  # Each request for better English.
    app.state.copied = []  # Each request to copy a voice.
    app.state.fail_copy = False
    app.state.calls = []  # Each request for the address of a call with a voice agent.
    app.state.fail_calls = False
    app.state.call_starts = []  # What the page sends first in a call.

    @app.websocket("/speech-to-text-realtime/ws")
    async def listen(socket: WebSocket) -> None:
        await socket.accept()
        asked = dict(socket.query_params)
        app.state.listen_options = asked
        app.state.listened.append(asked)
        how = app.state.refuse_keyterms or any(re.search("[,;]", term) for term in json.loads(asked.get("keyterms", "[]"))) and "error"
        if how and "keyterms" in asked:
            await socket.receive_json()  # It says so only once there is sound.
            if how == "error":
                await socket.send_json({"event": "error", "code": "invalid_request", "is_fatal": True, "message": "No."})
            await socket.close(4000)
            return
        silence_needed = int(asked["silence_duration_ms"]) / 1000
        await socket.send_json({"event": "session.begin", "request_id": "fake"})
        clock = quiet = 0.0
        number, talking, began = 0, False, 0.0
        try:
            while True:
                message = await socket.receive_json()
                if message["event"] == "end":
                    await socket.send_json({"event": "session.end", "request_id": "fake"})
                    return
                if message["event"] == "config.update":
                    app.state.switches.append((message["language_code"], message["mode"]))
                    await socket.send_json({"event": "config.updated", "applied": []})
                    continue
                samples = array("h", base64.b64decode(message["audio"]))
                length = len(samples) * 2 / SECOND
                clock += length
                loud = max(map(abs, samples), default=0) > 500
                if loud:
                    quiet = 0.0
                    if not talking:
                        talking, began = True, clock - length
                        line = next(lines, "")
                        await socket.send_json({"event": "vad.speech_start", "utterance_idx": number})
                        await socket.send_json(
                            {"event": "transcript.partial", "utterance_idx": number, "text": line[:12]}
                        )
                elif talking:
                    quiet += length
                    if quiet >= silence_needed:
                        talking = False
                        ended = clock - quiet
                        await socket.send_json({"event": "vad.speech_end", "utterance_idx": number})
                        await socket.send_json(
                            {
                                "event": "transcript.final",
                                "utterance_idx": number,
                                "text": line,
                                "words": spread(line, began, ended),
                            }
                        )
                        number += 1
        except WebSocketDisconnect:
            pass

    @app.post("/speech-to-text")
    async def listen_again(request: Request):
        app.state.sounds.append(await request.body())
        if not app.state.heard_again:
            return JSONResponse({"error": {"message": "busy"}}, status_code=429)
        return {"request_id": "fake", "transcript": app.state.heard_again, "language_code": "en-IN"}

    @app.websocket("/text-to-speech/ws")
    async def voice(socket: WebSocket) -> None:
        await socket.accept()
        spoken = ""
        try:
            while True:
                message = await socket.receive_json()
                if message["type"] == "config":
                    app.state.voice_options = message["data"]
                    app.state.voices.append(message["data"]["speaker"])
                elif message["type"] == "text":
                    spoken += message["data"]["text"]
                elif message["type"] == "flush":
                    app.state.speech.append(spoken.strip())
                    spoken = ""
                    for _ in range(5):
                        audio = base64.b64encode(tone(0.1)).decode()
                        await socket.send_json(
                            {"type": "audio", "data": {"content_type": "audio/l16", "audio": audio}}
                        )
                    await socket.send_json({"type": "event", "data": {"event_type": "final"}})
        except WebSocketDisconnect:
            pass

    @app.post("/v2/dictate")
    async def dictate(request: Request):
        app.state.recordings.append(await request.body())
        usage = {"audio_duration_s": 6.0, "words": 6, "llm_input_tokens": 1, "llm_output_tokens": 1}
        answer = {"request_id": "fake", "model": "dictate", "transcript": app.state.dictated, "text": app.state.dictated}
        return answer | {"language_code": "en-IN", "corrections": [], "degraded": None, "usage": usage}

    @app.post("/v2/chat/completions")
    async def rewrite(request: Request):
        body = await request.json()
        app.state.rewrites.append(body)
        message = {"role": "assistant", "content": body["messages"][-1]["content"].split("\n", 1)[1].replace("have went", "went")}
        choices = [{"index": 0, "finish_reason": "stop", "message": message}]
        return {"id": "fake", "object": "chat.completion", "created": 0, "model": body["model"], "choices": choices}

    @app.get("/orgs/{org}/workspaces/{workspace}/apps/{agent}/url")
    async def call_an_agent(org: str, workspace: str, agent: str, request: Request):
        app.state.calls.append((org, workspace, agent, request.headers["x-api-key"], str(request.query_params)))
        if app.state.fail_calls:
            return JSONResponse({"detail": "App has no committed version, key test"}, status_code=404)
        return {"url": f"ws://{request.url.netloc}/call?token=once", "reference_id": "call-1", "more": "not for the page"}

    @app.websocket("/call")
    async def call(socket: WebSocket) -> None:
        """It picks up, greets them, hears one second and answers."""
        await socket.accept()
        app.state.call_starts.append(await socket.receive_json())

        async def send(kind: str, **rest) -> None:
            await socket.send_json({"type": kind, "origin": "server", "timestamp": time.time(), **rest})

        try:
            await send("server.action.interaction_connected", interaction_id="i-1")
            await send("server.event.transcription", role="bot", content="Hello! What do you need English for?")
            for _ in range(30):
                await socket.receive_json()
            await send("server.event.transcription", role="user", content="I have an interview on Friday.")
            await send("server.event.transcription", role="bot", content="Then start with a mock interview.")
            while True:
                await socket.receive_json()
        except WebSocketDisconnect:
            pass

    @app.post("/voices/clone")
    async def copy_voice(request: Request):
        app.state.copied.append(await request.body())
        if app.state.fail_copy:
            return JSONResponse({"error": {"message": "busy", "code": "model_call_error", "request_id": "fake"}}, status_code=503)
        audio = base64.b64encode(b"an MP3").decode()
        return {"audio_b64": audio, "audio": audio, "request_id": "fake"}

    @app.post("/v1/chat/completions")
    async def chat(request: Request):
        body = await request.json()
        app.state.chats.append(body)
        if app.state.fail_chat:
            return StreamingResponse(iter(["busy"]), status_code=400)
        if body.get("stream"):
            return StreamingResponse(stream_words(reply, app), media_type="text/event-stream")
        asked = body["messages"][-1]["content"]
        if body["messages"][0]["content"].startswith("You explain corrections"):
            content = '1 | past | Yesterday is finished, so we say "I went".'
        elif body["messages"][0]["content"].startswith("You get a note from an English teacher"):
            content = app.state.explanation
        elif body["messages"][0]["content"].startswith("You are an English teacher"):
            content = app.state.reason
        elif "how a confident speaker would give the same answer" in body["messages"][0]["content"]:
            content = "I went to college and met my friends."
        elif body["messages"][0]["content"].startswith("You prepare mock interviews"):
            await asyncio.sleep(app.state.questions_delay)
            content = "\n".join(f"{i}. {question}" for i, question in enumerate(app.state.questions, 1))
        elif body["messages"][0]["content"].startswith("You prepare speaking practice"):
            content = app.state.topic
        elif body["messages"][0]["content"].startswith("You get numbered sentences"):
            content = "2"
        elif "practice group discussion" in body["messages"][0]["content"]:
            content = f"I have point number {len(app.state.chats)}."
        elif body["messages"][0]["content"].startswith("You are Rohan"):
            content = "Rohan: Good to hear. When can I use it?"
        elif body["messages"][0]["content"].startswith("You are a kind English coach. Someone"):
            content = "I liked how you gave a reason."
        elif "is explaining a project to you" in body["messages"][0]["content"]:
            content = "A game, nice. Who plays it?"
        elif body["messages"][0]["content"].startswith("Someone explained a project"):
            content = "So, you made a game."
        elif body["messages"][0]["content"].startswith("You are a calm, sharp interviewer"):
            content = app.state.probes.pop(0) if app.state.probes else "NEXT."
        elif body["messages"][0]["content"].startswith("You are an AI interviewer in a practice"):
            content = "I work for no company, but teams are often small."
        elif body["messages"][0]["content"].startswith("You check a practice interview"):
            content = app.state.findings
        elif body["messages"][0]["content"].startswith("You are a calm, fair interviewer"):
            content = "I see. What was that like?"
        elif body["messages"][0]["content"].startswith("Someone who is learning English answered"):
            content = "I decided to stay home." if "took a decision" in asked else asked.split("\nAnswer: ")[1]
        elif "Translation: " in asked:
            content = "I was sick, so I could not go."
        elif "They said: " in asked and "\nBetter: " in asked:
            content = "Where did you go last weekend?"
        elif body["messages"][0]["content"].startswith("Someone who is just starting to speak English"):
            content = "NONE" if "Green" in asked else "I went to the blue house."
        elif "you could not follow it" in body["messages"][0]["content"]:
            content = "Thanks for trying. Is it red or green?"
        elif body["messages"][0]["content"].startswith("You help"):
            content = "I mostly slept today." if asked.endswith("I slept.") else "SAME"
        elif body["messages"][0]["content"].startswith("A learner of English gave a spoken answer"):
            content = asked.split("\nAnswer: ")[1]
            content = content[:1].upper() + content[1:]
        elif "\nAnswer: " in asked:
            await asyncio.sleep(app.state.correction_delay)
            content = asked.split("\nAnswer: ")[1].replace("have went", "went").replace("bought car", "bought a car")
        else:
            content = "I also like to..."
        return {
            "id": "fake",
            "object": "chat.completion",
            "created": 0,
            "model": body["model"],
            "choices": [
                {
                    "index": 0,
                    "finish_reason": "stop",
                    "message": {"role": "assistant", "content": content},
                }
            ],
        }

    @app.post("/doc-ai/v1/job/extract")
    async def read_document(request: Request):
        app.state.documents.append(await request.body())
        return JSONResponse({"job_id": "doc", "status": "pending", "run_id": "run"}, status_code=201)

    @app.get("/doc-ai/v1/job/doc/status")
    async def document_status():
        left = app.state.document_status
        status = left.pop(0) if len(left) > 1 else left[0]
        return {"job_id": "doc", "status": status, "usage": PAGES, "created_at": "", "updated_at": ""}

    @app.get("/doc-ai/v1/job/doc/results")
    async def document_results():
        return {"job_id": "doc", "type": "extract", "status": "completed", "result": app.state.resume, "annotations": {}, "usage": PAGES, "version": 1}

    @app.post("/translate")
    async def translate(request: Request):
        body = await request.json()
        app.state.translations.append(body)
        if app.state.fail_chat:
            return JSONResponse({"error": {"message": "busy"}}, status_code=400)
        english = app.state.translate(body["input"])
        return {"translated_text": english, "source_language_code": body["source_language_code"]}

    @app.post("/v2/systemone")
    async def judge(request: Request):
        body = await request.json()
        so_far = body["state"].get("answer_so_far", "")
        unfinished = so_far.rstrip().endswith(("and", "because", "to"))
        new_answer = body["state"].get("new_answer", "went")
        chance = 0.05 if unfinished or "went" not in new_answer or "blah" in body["state"].get("answer", "") else 0.95
        chances = dict.fromkeys(body["questions"], chance)
        if "meant" in chances:
            chances |= {"meant": 0.95, "whole": 0.95}
        if "exact" in chances:
            chances["exact"] = 0.95 if app.state.reason_is_true else 0.05
        answer = body["state"].get("answer", "")
        needs = {"own_part_needed": "We made" in answer, "example_needed": "hard-working" in answer, "result_needed": False}
        for name in chances:
            if name.endswith("_needed"):
                chances[name] = 0.95 if needs[name] else 0.05
            elif name.endswith("_there"):
                chances[name] = 0.05
        chances |= {name: 0.05 for name in chances if name in app.state.missing}
        if "same" in chances and "target" in body["state"]:  # They share most of their words.
            wanted, said = (set(body["state"][name].lower().replace(".", "").split()) for name in ("target", "answer"))
            chances["same"] = 0.95 if len(wanted & said) >= len(wanted) / 2 else 0.05
        talk = body["state"].get("talk", "")
        for name in chances:
            if name in ("point", "reason", "example", "ending") or name.startswith("covers_"):
                sign = {"reason": "because", "example": "last year", "ending": "that is why", "covers_1": "need"}.get(name, "")
                chances[name] = 0.9 if sign in talk else 0.1
        return {
            "model": body["model"],
            "answers": {name: {"type": "noul", "noul": chance} for name, chance in chances.items()},
            "usage": {"input_tokens": 1, "output_tokens": 0, "total_tokens": 1},
        }

    return app


async def stream_words(reply: str, app: FastAPI):
    await asyncio.sleep(app.state.reply_delay)
    for word in reply.split(" "):
        chunk = {
            "id": "fake",
            "object": "chat.completion.chunk",
            "created": 0,
            "model": "fake",
            "choices": [{"index": 0, "delta": {"content": word + " "}, "finish_reason": None}],
        }
        yield f"data: {json.dumps(chunk)}\n\n"
    yield "data: [DONE]\n\n"


def spread(line: str, start: float, end: float) -> list[dict]:
    words = line.split()
    step = (end - start) / max(1, len(words))
    return [
        {"text": w, "start": start + i * step, "end": start + (i + 1) * step}
        for i, w in enumerate(words)
    ]


def tone(seconds: float, rate: int = 24_000) -> bytes:
    count = int(seconds * rate)
    return array("h", (int(6000 * math.sin(i * 0.06)) for i in range(count))).tobytes()
