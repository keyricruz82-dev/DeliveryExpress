
import re
import uuid
from contextvars import ContextVar

from starlette.types import ASGIApp, Message, Receive, Scope, Send

correlation_id_context: ContextVar[str | None] = ContextVar(
    "correlation_id",
    default=None,
)


class CorrelationIdMiddleware:
    """Propaga el identificador de correlación en HTTP y WebSocket."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ) -> None:

        if scope["type"] not in ("http", "websocket"):
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))
        incoming_id = headers.get(b"x-correlation-id", b"").decode(
            "ascii",
            errors="ignore",
        )

        if re.fullmatch(r"[a-zA-Z0-9._-]{1,64}", incoming_id):
            correlation_id = incoming_id
        else:
            correlation_id = str(uuid.uuid4())

        token = correlation_id_context.set(correlation_id)

        scope.setdefault("state", {})
        scope["state"]["correlation_id"] = correlation_id

        async def send_with_correlation(message: Message) -> None:
            if (
                scope["type"] == "http"
                and message["type"] == "http.response.start"
            ) or (
                scope["type"] == "websocket"
                and message["type"] == "websocket.accept"
            ):
                response_headers = [
                    (name, value)
                    for name, value in message.get("headers", [])
                    if name.lower() != b"x-correlation-id"
                ]

                response_headers.append(
                    (
                        b"x-correlation-id",
                        correlation_id.encode("ascii"),
                    )
                )

                message = {
                    **message,
                    "headers": response_headers,
                }

            await send(message)

        try:
            await self.app(receive_scope(scope), receive, send_with_correlation)
        finally:
            correlation_id_context.reset(token)


def receive_scope(scope: Scope) -> Scope:
    """Devuelve el scope con el estado de correlación disponible."""
    return scope
