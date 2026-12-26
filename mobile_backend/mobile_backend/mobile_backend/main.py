import os
import sys
import time
import subprocess
import signal
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[3]
LOG = ROOT / "bot_logs" / "mobile_api_engine.log"
LOG.parent.mkdir(parents=True, exist_ok=True)

PROCESS: Optional[subprocess.Popen] = None
STARTED = None

app = FastAPI(title="Meme Sniper Mobile API", version="1.1")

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


def prepare_bot_env():
    bots_dir = ROOT / "bots"
    bots_dir.mkdir(parents=True, exist_ok=True)

    keys = [
        "HOT_WALLET_ADDRESS",
        "OWNER_WALLET_ADDRESS",
        "RPC_URL",
        "HELIUS_API_KEY",
        "HELIUS_DAILY_CREDIT_CAP",
        "LLM_MAIN",
        "LLM_FALLBACK",
        "LLM_PROVIDER_ORDER",
        "VISION_PROVIDER_ORDER",
        "OPENAI_COMPAT_BASE_URL",
        "OPENAI_COMPAT_API_KEY",
        "OPENAI_COMPAT_MODEL",
        "OPENAI_COMPAT_VISION_MODEL",
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "ANTHROPIC_API_KEY",
        "ANTHROPIC_MODEL",
        "GROK_API_KEY",
    ]

    values = {}
    for key in keys:
        value = os.getenv(key)
        if value is not None:
            values[key] = value

    # Force safe operating settings.
    values["SNIPER_PAPER_MODE"] = "1"
    values["AGENT_MODE"] = "suggest"
    values["ARMED_STOPS"] = "0"
    values["LAUNCH_RAIL_ENABLED"] = "false"
    values["LAUNCH_RAIL_LIVE"] = "0"
    values["OLLAMA_ENABLED"] = "false"

    lines = []
    for key, value in values.items():
        lines.append(f"{key}={json.dumps(value)}")

    env_file = bots_dir / ".env"
    env_file.write_text("\n".join(lines) + "\n", encoding="utf-8")


def status_data():
    running = PROCESS is not None and PROCESS.poll() is None
    bot_logs = ROOT / "bot_logs"

    def read_json_file(path):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def read_tail(path, count=12):
        try:
            with path.open("rb") as f:
                f.seek(0, 2)
                size = f.tell()
                f.seek(max(0, size - 65536))
                data = f.read()
            if size > 65536:
                data = data.split(b"\n", 1)[-1]
            return data.decode("utf-8", errors="replace").splitlines()[-count:]
        except Exception:
            return []

    launcher_hb = read_json_file(
        bot_logs / "sniper_launcher_heartbeat.json"
    )

    engine_hb = read_json_file(
        bot_logs / "meme_sniper_heartbeat.json"
    )

    component_names = [
        "meme_sniper",
        "security_warden",
        "agent_autoagent",
        "x_intel",
        "agent_scraper",
        "code_tuner",
        "log_janitor",
        "learnings_writer",
    ]

    states = launcher_hb.get("states", {})
    components = {}

    for name in component_names:
        log_file = bot_logs / f"{name}.console.log"

        components[name] = {
            "state": states.get(name, "unknown"),
            "log_exists": log_file.exists(),
            "log_tail": read_tail(log_file, 12),
        }

    return {
        "running": running,
        "pid": PROCESS.pid if running else None,
        "started_at": STARTED if running else None,
        "mode": "paper",
        "launcher_heartbeat": launcher_hb,
        "engine_heartbeat": engine_hb,
        "components": components,
        "launcher_log_tail": read_tail(
            bot_logs / "sniper_launcher.log", 20
        ),
        "api_log_tail": read_tail(LOG, 20),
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

    try:
        prepare_bot_env()
    except Exception as e:
        raise HTTPException(500, f"Configuration preparation failed: {e}")

    os.environ["SNIPER_PAPER_MODE"] = "1"
    os.environ["AGENT_MODE"] = "suggest"
    os.environ["LAUNCH_RAIL_ENABLED"] = "false"
    os.environ["LAUNCH_RAIL_LIVE"] = "0"
    os.environ["ARMED_STOPS"] = "0"
    os.environ["SNIPER_COMPONENTS"] = "meme_sniper"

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
        PROCESS.send_signal(signal.SIGINT)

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
