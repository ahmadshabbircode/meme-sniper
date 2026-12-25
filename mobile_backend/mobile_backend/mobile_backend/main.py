import os
import sys
import time
import subprocess
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[3]
LOG = ROOT / "bot_logs" / "mobile_api_engine.log"
LOG.parent.mkdir(exist_ok=True)

PROCESS: Optional[subprocess.Popen] = None
STARTED = None

app = FastAPI(title="Meme Sniper Mobile API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

def auth(key):
    expected = os.getenv("MEME_SNIPER_API_KEY", "")
    if not expected:
        raise HTTPException(503, "API key not configured")
    if key != expected:
        raise HTTPException(401, "Invalid API key")


def status_data():
    running = PROCESS is not None and PROCESS.poll() is None
    try:
        logs = LOG.read_text(errors="replace").splitlines()[-40:]
    except FileNotFoundError:
        logs = []

    return {
        "running": running,
        "pid": PROCESS.pid if running else None,
        "started_at": STARTED if running else None,
        "mode": "paper" if os.getenv("SNIPER_PAPER_MODE", "1") != "0" else "live",
        "log_tail": logs
    }


class Mode(BaseModel):
    mode: str = Field(pattern="^(paper|live)$")
    confirmation: str = ""


@app.get("/health")
def health():
    return {"ok": True, "service": "meme-sniper-mobile-api"}


@app.get("/api/status")
def status(x_api_key: Optional[str] = Header(default=None)):
    auth(x_api_key)
    return status_data()


@app.post("/api/start")
def start(x_api_key: Optional[str] = Header(default=None)):
    global PROCESS, STARTED
    auth(x_api_key)

    if PROCESS is not None and PROCESS.poll() is None:
        return status_data()

    launcher = ROOT / "bots" / "sniper.py"
    if not launcher.exists():
        raise HTTPException(500, "bots/sniper.py not found")

    os.environ["SNIPER_PAPER_MODE"] = "1"
    os.environ["AGENT_MODE"] = "suggest"
    os.environ["LAUNCH_RAIL_ENABLED"] = "false"
    os.environ["LAUNCH_RAIL_LIVE"] = "0"
    os.environ["ARMED_STOPS"] = "0"

    log = LOG.open("a", buffering=1)

    try:
        PROCESS = subprocess.Popen(
            [sys.executable, str(launcher), "--start", "--no-ui"],
            cwd=str(ROOT),
            env=os.environ.copy(),
            stdout=log,
            stderr=subprocess.STDOUT
        )
    except Exception as e:
        log.close()
        raise HTTPException(500, str(e))

    STARTED = time.time()
    return {"ok": True, **status_data()}


@app.post("/api/stop")
def stop(x_api_key: Optional[str] = Header(default=None)):
    global PROCESS
    auth(x_api_key)

    if PROCESS is not None and PROCESS.poll() is None:
        PROCESS.terminate()

    return {"ok": True, **status_data()}


@app.post("/api/mode")
def mode(body: Mode, x_api_key: Optional[str] = Header(default=None)):
    auth(x_api_key)

    if PROCESS is not None and PROCESS.poll() is None:
        raise HTTPException(409, "Stop engine first")

    if body.mode == "live":
        raise HTTPException(
            403,
            "Live trading is disabled until the engine is tested and secured"
        )

    os.environ["SNIPER_PAPER_MODE"] = "1"
    return {"ok": True, "mode": "paper"}


@app.get("/")
def home():
    return {"message": "MEME SNIPER API is ready"}
