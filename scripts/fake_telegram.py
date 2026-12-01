"""A tiny fake Telegram Bot API server for local end-to-end tests (no internet, no real bot).

    python scripts/fake_telegram.py --port 18081

Control endpoints:
  POST /_push            body = Telegram Update JSON -> delivered on the next getUpdates
  POST /_file/{file_id}  body = {"path": "/local/video.mp4"} -> served via getFile/download
  GET  /_calls           -> every Bot API call received so far
"""
from __future__ import annotations

import argparse
import asyncio
import json
import time

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse

app = FastAPI()
updates: list[dict] = []
calls: list[dict] = []
files: dict[str, str] = {}
_next_update = [1]


@app.post("/_push")
async def push(req: Request):
    u = await req.json()
    u["update_id"] = _next_update[0]
    _next_update[0] += 1
    updates.append(u)
    return {"ok": True}


@app.post("/_file/{file_id}")
async def add_file(file_id: str, req: Request):
    files[file_id] = (await req.json())["path"]
    return {"ok": True}


@app.get("/_calls")
async def get_calls():
    return calls


@app.get("/file/bot{token}/{path:path}")
async def download(token: str, path: str):
    return FileResponse(files[path])


@app.post("/bot{token}/{method}")
async def api(token: str, method: str, req: Request):
    ctype = req.headers.get("content-type", "")
    if ctype.startswith("multipart"):
        form = await req.form()
        body = {k: (v if isinstance(v, str) else f"<file {getattr(v, 'filename', '')} "
                    f"{len(await v.read())} bytes>") for k, v in form.items()}
    else:
        raw = await req.body()
        body = json.loads(raw) if raw else {}
    if method == "getUpdates":
        offset = int(body.get("offset", 0))
        end = time.time() + min(float(body.get("timeout", 0)), 2)
        while time.time() < end and not [u for u in updates if u["update_id"] >= offset]:
            await asyncio.sleep(0.1)
        return {"ok": True, "result": [u for u in updates if u["update_id"] >= offset]}
    calls.append({"method": method, "body": body, "t": time.time()})
    if method == "getFile":
        return {"ok": True, "result": {"file_id": body["file_id"], "file_path": body["file_id"]}}
    result = {"message_id": len(calls), "chat": {"id": body.get("chat_id")}} if method.startswith("send") else True
    return {"ok": True, "result": result}


if __name__ == "__main__":
    import uvicorn

    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=18081)
    uvicorn.run(app, host="127.0.0.1", port=ap.parse_args().port, log_level="warning")
