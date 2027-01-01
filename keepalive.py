from __future__ import annotations

import asyncio
import logging

from aiohttp import web

log = logging.getLogger("keepalive")


async def _ok(_: web.Request) -> web.Response:
    return web.Response(text="ok")


async def start(port: int) -> None:
    app = web.Application()
    app.router.add_get("/", _ok)
    app.router.add_get("/healthz", _ok)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port).start()
    log.info("listening on %s", port)


def boot() -> None:
    import os

    port = int(os.getenv("PORT", "8080"))
    asyncio.create_task(start(port))
