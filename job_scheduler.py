"""In-memory, session-scoped scheduler for recurring content generation.

Schedules live only while the server runs (the user explicitly does not want a
24/7 / cloud setup). Each schedule fires a fixed number of times at a chosen
interval; every run executes the full crew with fresh research and appends the
result to the Excel log. When the server stops, scheduling stops with it — the
Excel file remains as the durable record.
"""

import threading
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

import storage
from orchestrator import run_studio

# key -> (human label, IntervalTrigger kwargs)
INTERVALS = {
    "every_1_min":   ("Every 1 minute",   {"minutes": 1}),
    "every_5_min":   ("Every 5 minutes",  {"minutes": 5}),
    "every_15_min":  ("Every 15 minutes", {"minutes": 15}),
    "every_30_min":  ("Every 30 minutes", {"minutes": 30}),
    "hourly":        ("Hourly",           {"hours": 1}),
    "every_6_hours": ("Every 6 hours",    {"hours": 6}),
    "daily":         ("Daily",            {"days": 1}),
}

MAX_RUNS = 50  # hard cap so a schedule can never generate unbounded content
_TS = "%Y-%m-%d %H:%M:%S"

_scheduler = BackgroundScheduler(daemon=True)
_schedules: dict[str, dict] = {}
_history: list[dict] = []
_lock = threading.RLock()
_counter = {"n": 0}


def start():
    if not _scheduler.running:
        _scheduler.start()


def shutdown():
    if _scheduler.running:
        _scheduler.shutdown(wait=False)


def interval_options() -> list[dict]:
    return [{"key": k, "label": v[0]} for k, v in INTERVALS.items()]


def _safe_remove(sid: str):
    try:
        _scheduler.remove_job(sid)
    except Exception:
        pass


def create_schedule(topic: str, tone: str, interval_key: str, runs: int) -> dict:
    if interval_key not in INTERVALS:
        raise ValueError(f"Unknown interval '{interval_key}'.")
    topic = (topic or "").strip()
    if not topic:
        raise ValueError("Topic is required.")
    runs = max(1, min(int(runs), MAX_RUNS))
    label, kwargs = INTERVALS[interval_key]

    with _lock:
        _counter["n"] += 1
        sid = f"SCH-{_counter['n']:04d}"

    meta = {
        "id": sid,
        "topic": topic,
        "tone": (tone or "professional").strip().lower(),
        "interval_key": interval_key,
        "interval_label": label,
        "total_runs": runs,
        "completed": 0,
        "status": "scheduled",
        "created": datetime.now().strftime(_TS),
        "last_run": "",
        "next_run": "",
    }
    _schedules[sid] = meta

    # First run shortly after creation so the user sees activity immediately,
    # then every interval after that.
    _scheduler.add_job(
        _run_job,
        trigger=IntervalTrigger(**kwargs),
        args=[sid],
        id=sid,
        max_instances=1,
        coalesce=True,
        next_run_time=datetime.now() + timedelta(seconds=3),
    )
    job = _scheduler.get_job(sid)
    if job and job.next_run_time:
        meta["next_run"] = job.next_run_time.strftime(_TS)
    storage.upsert_schedule(meta)
    return _public(meta)


def _run_job(sid: str):
    meta = _schedules.get(sid)
    if not meta:
        _safe_remove(sid)
        return
    if meta["completed"] >= meta["total_runs"]:
        _safe_remove(sid)
        return

    meta["status"] = "running"
    storage.upsert_schedule(meta)

    captured: dict = {}

    def emit(event: dict):
        kind = event.get("type")
        if kind == "complete":
            captured["data"] = event
        elif kind == "error":
            captured["error"] = event.get("message", "unknown error")

    try:
        run_studio(meta["topic"], meta["tone"], emit)
    except Exception as exc:
        captured["error"] = str(exc)

    run_no = meta["completed"] + 1
    ts = datetime.now().strftime(_TS)

    if "data" in captured:
        result = captured["data"]
        storage.append_content(meta, run_no, result, ts)
        summary = {
            "time": ts, "schedule_id": sid, "topic": meta["topic"],
            "title": result.get("title", ""), "score": result.get("score"),
            "status": "ok",
        }
    else:
        summary = {
            "time": ts, "schedule_id": sid, "topic": meta["topic"],
            "title": "", "score": None, "status": "error",
            "error": captured.get("error", "no output"),
        }

    meta["completed"] = run_no
    meta["last_run"] = ts

    if meta["completed"] >= meta["total_runs"]:
        meta["status"] = "completed"
        meta["next_run"] = "—"
        _safe_remove(sid)
    else:
        meta["status"] = "scheduled"
        job = _scheduler.get_job(sid)
        meta["next_run"] = (
            job.next_run_time.strftime(_TS) if job and job.next_run_time else ""
        )

    storage.upsert_schedule(meta)
    with _lock:
        _history.insert(0, summary)
        del _history[50:]


def _public(meta: dict) -> dict:
    """A copy with a live next_run pulled from the scheduler."""
    out = dict(meta)
    job = _scheduler.get_job(meta["id"])
    if job and job.next_run_time:
        out["next_run"] = job.next_run_time.strftime(_TS)
    elif meta["status"] in ("completed", "cancelled"):
        out["next_run"] = "—"
    return out


def list_schedules() -> list[dict]:
    items = [_public(m) for m in _schedules.values()]
    return sorted(items, key=lambda m: m["created"], reverse=True)


def history() -> list[dict]:
    with _lock:
        return list(_history)


def cancel_schedule(sid: str) -> bool:
    meta = _schedules.get(sid)
    if not meta:
        return False
    _safe_remove(sid)
    if meta["status"] not in ("completed",):
        meta["status"] = "cancelled"
        meta["next_run"] = "—"
    storage.upsert_schedule(meta)
    return True
