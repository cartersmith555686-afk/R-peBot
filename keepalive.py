from __future__ import annotations

import logging
import os

from aiohttp import web

log = logging.getLogger("keepalive")


async def _ok(_: web.Request) -> web.Response:
    return web.Response(text="ok")


async def start() -> None:
    port = int(os.getenv("PORT", "8080"))
    app = web.Application()
    app.router.add_get("/", _ok)
    app.router.add_get("/healthz", _ok)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        await web.TCPSite(runner, "0.0.0.0", port).start()
        log.info("listening on %s", port)
    except OSError as exc:
        log.warning("port %s unavailable: %s", port, exc)
