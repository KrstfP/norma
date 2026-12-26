"""Refuse requests that do not come from the interface itself (AD-8)."""

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class OriginGuard:
    """There is no password: this keeps other web sites away from the receiver."""

    def __init__(self, app: ASGIApp, allowed_hosts: frozenset[str]) -> None:
        self._app = app
        self._hosts = allowed_hosts
        self._origins = {f"http://{host}" for host in allowed_hosts}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] not in ("http", "websocket"):
            await self._app(scope, receive, send)
            return
        refusal = self._refusal(scope)
        if refusal is None:
            await self._app(scope, receive, send)
        elif scope["type"] == "websocket":
            await receive()
            await send({"type": "websocket.close"})  # before accepting: the server answers 403
        else:
            await JSONResponse(refusal, status_code=403)(scope, receive, send)

    def _refusal(self, scope: Scope) -> dict[str, str] | None:
        headers = Headers(scope=scope)
        if headers.get("host", "").lower() not in self._hosts:
            return {"code": "host_not_allowed", "message": "Adresse non autorisée."}
        origin = headers.get("origin")
        if origin is None:
            # A browser sends no Origin to open a page, but always sends one for a WebSocket.
            allowed = scope["type"] == "http"
        else:
            allowed = origin.lower() in self._origins
        if not allowed:
            return {"code": "origin_not_allowed", "message": "Origine non autorisée."}
        return None
