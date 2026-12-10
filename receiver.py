"""Read-only HTTP interface over one local ESP32 poller and SQLite."""
import json
import math
import os
import sqlite3
import threading
import time
from contextlib import asynccontextmanager, closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import ProxyHandler, build_opener
from uuid import uuid4

from fastapi import FastAPI, Query
from rover_contract import URL, assess, integer


def now():
    return datetime.now(timezone.utc).isoformat()


def coordinates(data, prefix=""):
    if data.get(prefix + "gps_fix") is not True:
        return None
    lat, lon = (data.get(prefix + k) for k in ("latitude", "longitude"))
    if all(type(v) in (int, float) and math.isfinite(v) and abs(v) <= limit
           for v, limit in ((lat, 90), (lon, 180))):
        return lat, lon
    return None


class Store:
    def __init__(self, path):
        self.path = path
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS samples (
                id INTEGER PRIMARY KEY, boot TEXT, counter INTEGER, received TEXT,
                snapshot TEXT NOT NULL, UNIQUE(boot,counter));
            CREATE TABLE IF NOT EXISTS cursor (
                id INTEGER PRIMARY KEY, boot TEXT, uptime INTEGER, counter INTEGER);
            """)

    def accept(self, data, received):
        status = assess(data, 1500)
        if status in ("incompatible_schema", "invalid_counter"):
            return status
        uptime, counter = data["uptime_ms"], data["sample_id"]
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            prev = db.execute("SELECT boot,uptime,counter FROM cursor WHERE id=1").fetchone()
            firmware_boot = data.get("boot_id")
            if isinstance(firmware_boot, str) and len(firmware_boot) == 32 and all(
                    c in "0123456789abcdef" for c in firmware_boot):
                boot = firmware_boot
            elif prev and uptime >= prev[1] and counter >= prev[2]:
                boot = prev[0]
            else:
                boot = str(uuid4())
            db.execute("INSERT OR REPLACE INTO cursor VALUES(1,?,?,?)", (boot, uptime, counter))
            if status == "eligible":
                change = db.execute("INSERT OR IGNORE INTO samples(boot,counter,received,snapshot) VALUES(?,?,?,?)",
                                    (boot, counter, received, json.dumps(data, allow_nan=False)))
                status = "saved" if change.rowcount else "duplicate"
        return status

    def rows(self, limit, offset=0):
        with closing(sqlite3.connect(self.path)) as db:
            result = db.execute("SELECT id,boot,counter,received,snapshot FROM samples ORDER BY id DESC LIMIT ? OFFSET ?",
                                (limit, offset)).fetchall()
        rows = []
        for record_id, boot, counter, received, raw in result:
            data = json.loads(raw)
            xy = coordinates(data, "sample_") if integer(data.get("sample_gps_age_ms"), 4999) else None
            rows.append(dict(record_id=record_id, boot=boot, sample_id=counter, timestamp=received,
                             source="live_rover", status="Unclassified", latitude=xy[0] if xy else None,
                             longitude=xy[1] if xy else None, **data["spectral_data"]))
        return rows


def fetch(url=URL):
    client = build_opener(ProxyHandler({}))
    with client.open(url, timeout=1.5) as response:
        raw = response.read(16385)
    if len(raw) > 16384:
        raise ValueError("Oversize response")
    def invalid(value):
        raise ValueError(f"Invalid number {value}")
    return json.loads(raw, parse_constant=invalid)


def make_app(path, reader=fetch, interval=1.0):
    state = {"connected": False, "result": "waiting", "last_seen": None, "telemetry": None}
    lock = threading.Lock()

    @asynccontextmanager
    async def lifespan(app):
        app.state.store = Store(path)
        stop = threading.Event()

        def poll():
            failures = 0
            while not stop.is_set():
                start = time.monotonic()
                try:
                    data = reader()
                    stamp = now()
                    result = app.state.store.accept(data, stamp)
                    compatible = result not in ("incompatible_schema", "invalid_counter")
                    with lock:
                        state.update(connected=compatible, result=result, telemetry=data if compatible else None)
                        if compatible:
                            state["last_seen"] = stamp
                    failures = 0 if compatible else failures + 1
                except (OSError, ValueError, sqlite3.Error) as exc:
                    with lock:
                        state.update(connected=False, result=str(exc), telemetry=None)
                    failures += 1
                delay = min(8, interval * 2 ** min(3, failures))
                stop.wait(max(0, delay - (time.monotonic() - start)))
        worker = threading.Thread(target=poll, daemon=True)
        worker.start()
        try:
            yield
        finally:
            stop.set()
            worker.join(timeout=3)

    app = FastAPI(title="RJ Rover Receiver", lifespan=lifespan)

    @app.get("/api/v1/rover/status")
    def status():
        with lock:
            return state.copy()

    @app.get("/api/v1/samples")
    def samples(limit: int = Query(500, ge=1, le=5000), offset: int = Query(0, ge=0)):
        return app.state.store.rows(limit, offset)

    return app


app = make_app(os.environ.get("RJ_DATABASE", str(Path(__file__).with_name("data") / "rover.sqlite3")))
