"""Uchaarit inside Sarvam Cowork: today's speaking topic, and a message put into good English.

Cowork can use tools from any server that speaks MCP (https://modelcontextprotocol.io) over HTTP. This is such a server, at
/cowork, with two tools and no sign-in. It remembers nothing between requests. Anyone may ask, so there
is a limit for each day. The steps to add it are in docs/deploy.md.
"""

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ValidationError
from sarvamai import AsyncSarvamAI

from .config import Settings
from .extras import TONES, TRY_AGAIN, USED_UP, Message, rewrite
from .limits import today_in_india
from .questions import reason
from .topics import of_the_day
from .uses import Uses

log = logging.getLogger(__name__)

VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")  # Of MCP, newest first.
LONGEST_REQUEST = 20_000  # Bytes.

TOPIC = "todays_speaking_topic"
MESSAGE = "say_it_in_good_english"
TOOLS = [
    {
        "name": TOPIC,
        "title": "Today's speaking topic",
        "description": "The topic of the day for a 45-second talk in English, with points to cover and useful words. "
        "It is the same for everyone, and changes at midnight in India.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
    {
        "name": MESSAGE,
        "title": "Say it in good English",
        "description": "Rewrites a message in correct, natural English and keeps its facts. The message can be in broken English "
        "or in an Indian language. It only gives back the text, and sends nothing to anyone.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "minLength": 1, "maxLength": 1500, "description": "The message, as they wrote or said it."},
                "tone": {"type": "string", "enum": list(TONES), "default": "plain", "description": "plain keeps their own way of saying it."},
            },
            "required": ["text"],
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True, "openWorldHint": False},
    },
]


class Asked(BaseModel):
    """A request or, without an ID, a notification. MCP uses JSON-RPC 2.0."""

    method: str
    id: int | str | None = None
    params: dict[str, Any] = {}


class Wrong(Exception):
    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code


def routes(client: AsyncSarvamAI, settings: Settings) -> APIRouter:
    router = APIRouter()
    uses = Uses()

    async def use(name: str, given: dict[str, Any]) -> str:
        if name == TOPIC:
            topic = of_the_day(today_in_india())
            points = "\n".join(f"- {point}" for point in topic.points)
            return f"{topic.text}\n\nPoints to cover:\n{points}\n\nUseful words:\n" + "\n".join(f"- {word}" for word in topic.words)
        if name != MESSAGE:
            raise Wrong(-32602, "There is no such tool.")
        try:
            message = Message(**given)
        except (TypeError, ValidationError):
            raise Wrong(-32602, f"It needs a text of up to 1,500 letters, and one of these tones: {', '.join(TONES)}.")
        if not uses.take("messages", settings.cowork_messages_a_day):
            raise RuntimeError(USED_UP)
        try:
            return await rewrite(message.text, TONES[message.tone], client, settings)
        except Exception as error:
            log.warning("Rewriting for Cowork did not work (%s).", reason(error))
            raise RuntimeError(TRY_AGAIN)

    async def result(asked: Asked) -> dict[str, Any]:
        if asked.method == "initialize":
            wanted = asked.params.get("protocolVersion")
            return {
                "protocolVersion": wanted if wanted in VERSIONS else VERSIONS[0],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "uchaarit", "title": "Uchaarit", "version": "1.0.0"},
            }
        if asked.method == "ping":
            return {}
        if asked.method == "tools/list":
            return {"tools": TOOLS}
        if asked.method == "tools/call":
            try:
                text, failed = await use(asked.params.get("name", ""), asked.params.get("arguments") or {}), False
            except RuntimeError as problem:
                text, failed = str(problem), True
            return {"content": [{"type": "text", "text": text}], "isError": failed}
        raise Wrong(-32601, "This server does not know that method.")

    @router.api_route("/cowork", methods=["GET", "DELETE"])
    async def nothing_to_follow() -> Response:
        """MCP clients try these too. This answer says that there are no live messages and no session to end. A 404 would say
        that there is no server here."""
        return Response(status_code=405, headers={"Allow": "POST"})

    @router.post("/cowork")
    async def cowork(request: Request) -> Response:
        body = bytearray()
        async for piece in request.stream():
            body += piece
            if len(body) > LONGEST_REQUEST:
                raise HTTPException(413)
        try:
            asked = Asked.model_validate_json(bytes(body))
        except ValidationError:
            return _reply(None, error=Wrong(-32600, "That is not a request this server can read."), status=400)
        if asked.id is None:
            return Response(status_code=202)
        try:
            return _reply(asked.id, await result(asked))
        except Wrong as problem:
            return _reply(asked.id, error=problem)

    return router


def _reply(to: int | str | None, result: dict[str, Any] | None = None, error: Wrong | None = None, status: int = 200) -> Response:
    said = {"error": {"code": error.code, "message": str(error)}} if error else {"result": result}
    return JSONResponse({"jsonrpc": "2.0", "id": to, **said}, status)
