"""FastAPI app: serves the studio UI and streams the crew run over WebSocket."""

import asyncio
import os
import queue

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

load_dotenv()  # pick up OPENAI_API_KEY from a local .env file if present
from contextlib import asynccontextmanager

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import job_scheduler
import storage
from orchestrator import run_studio

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")


@asynccontextmanager
async def lifespan(app: FastAPI):
    job_scheduler.start()  # in-memory scheduler lives only while the server runs
    yield
    job_scheduler.shutdown()


app = FastAPI(title="Atelier — Agentic Content Studio", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

_DONE = object()  # sentinel marking the end of the event stream


class ScheduleRequest(BaseModel):
    topic: str
    tone: str = "professional"
    interval: str
    runs: int = 3


@app.get("/")
async def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


@app.get("/health")
async def health():
    return {"ok": True, "openai_key": bool(os.environ.get("OPENAI_API_KEY"))}


# ---- scheduling API ----------------------------------------------------
@app.get("/intervals")
async def intervals():
    return job_scheduler.interval_options()


@app.post("/schedules")
async def create_schedule(req: ScheduleRequest):
    if not os.environ.get("OPENAI_API_KEY"):
        return {"ok": False, "error": "OPENAI_API_KEY is not set on the server."}
    try:
        meta = job_scheduler.create_schedule(
            req.topic, req.tone, req.interval, req.runs
        )
        return {"ok": True, "schedule": meta}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


@app.get("/schedules")
async def list_schedules():
    return job_scheduler.list_schedules()


@app.delete("/schedules/{sid}")
async def cancel_schedule(sid: str):
    return {"ok": job_scheduler.cancel_schedule(sid)}


@app.get("/history")
async def run_history():
    return job_scheduler.history()


@app.get("/download/excel")
async def download_excel():
    path = storage.snapshot_for_download()
    return FileResponse(
        path,
        filename="content_log.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    try:
        request = await websocket.receive_json()
    except WebSocketDisconnect:
        return

    topic = (request.get("topic") or "").strip()
    tone = (request.get("tone") or "professional").strip().lower()

    if not topic:
        await websocket.send_json({"type": "error", "message": "Topic is required."})
        await websocket.close()
        return
    if not os.environ.get("OPENAI_API_KEY"):
        await websocket.send_json(
            {"type": "error", "message": "OPENAI_API_KEY is not set on the server."}
        )
        await websocket.close()
        return

    # The crew runs synchronously in a worker thread. Events are pushed onto a
    # thread-safe queue and drained here in FIFO order, guaranteeing the UI sees
    # them in the order they happened.
    events: "queue.Queue" = queue.Queue()
    loop = asyncio.get_running_loop()

    def emit(event: dict):
        events.put(event)

    def worker():
        try:
            run_studio(topic, tone, emit)
        except Exception as exc:  # surface any failure to the client
            events.put({"type": "error", "message": str(exc)})
        finally:
            events.put(_DONE)

    run_future = loop.run_in_executor(None, worker)

    try:
        while True:
            event = await loop.run_in_executor(None, events.get)
            if event is _DONE:
                break
            await websocket.send_json(event)
    except WebSocketDisconnect:
        pass
    finally:
        await run_future
        try:
            await websocket.close()
        except Exception:
            pass


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
