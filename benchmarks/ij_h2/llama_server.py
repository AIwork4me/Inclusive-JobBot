"""Pinned llama.cpp server controller + OpenAI-compatible chat client for IJ-H2.

Reuses the already-qualified pinned binary (llama.cpp b12359 vulkan,
sha256 prefix 38c5affb..., verified 2026-11-30 by IJ-NANO 14A platform
verification).  This module only STARTS/STOPS servers it owns and speaks
/v1/chat/completions on 127.0.0.1 loopback.

Sampling identity is frozen per configs/ij_h2/experiment_plan.json:
temperature 0, seed 42, context 8192, -ngl 99, --jinja (14A contract).
Sequential model loading; one server process per model at a time.
"""

from __future__ import annotations

import hashlib
import json
import socket
import subprocess
import tempfile
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path

BIN = Path("C:/IJRUNTIME/llama-server.exe")  # overwritten by resolve_binary()
FALLBACKS = [
    str(Path.home() / "Desktop" / "Job" / "IJNANO" / "runtime" / "llama-cpp"
        / "vulkan" / "llama-server.exe"),
]
PORT = 18392


def resolve_binary() -> Path:
    global BIN
    for cand in FALLBACKS:
        if Path(cand).is_file():
            BIN = Path(cand)
            return BIN
    raise RuntimeError(f"pinned llama-server not found: {FALLBACKS}")


def sha256_prefix(p: Path, n: int = 16) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


@dataclass
class ServerHandle:
    model_id: str
    model_path: str
    binary: str
    binary_sha256_16: str
    weights_sha256_16: str
    pid: int
    port: int
    started_utc: float
    ctx: int
    ngl: int


class LlamaServer:
    """One loopback llama-server per model; sequential lifecycle."""

    def __init__(self, model_path: str, model_id: str, port: int = PORT, ctx: int = 8192):
        self.model_path = str(model_path)
        self.model_id = model_id
        self.port = port
        self.ctx = ctx
        self.proc: subprocess.Popen | None = None
        self.handle: ServerHandle | None = None

    def start(self, timeout_s: int = 300) -> ServerHandle:
        binary = resolve_binary()
        cmd = [
            str(binary),
            "-m", self.model_path,
            "--port", str(self.port),
            "--host", "127.0.0.1",
            "-c", str(self.ctx),
            "-ngl", "99",
            "--jinja",
            "--metrics",
            "--seed", "42",
            "--temp", "0",
            "--flash-attn", "off",
            "--reasoning", "off",
        ]
        log_path = Path(tempfile.gettempdir()) / f"ijh2_llama_{self.port}.log"
        self._log_f = open(log_path, "w", encoding="utf-8")
        lora = getattr(self, "lora", None)
        if lora:
            cmd += ["--lora-scaled", f"{lora}:1.0"]
        self.proc = subprocess.Popen(
            cmd,
            stdout=self._log_f,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        t0 = time.time()
        while time.time() - t0 < timeout_s:
            if self.proc.poll() is not None:
                out = self.proc.stdout.read() if self.proc.stdout else ""
                raise RuntimeError(f"llama-server exited early rc={self.proc.returncode}: {out[-2000:]}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=2) as r:
                    if r.status == 200:
                        break
            except (urllib.error.URLError, socket.timeout, ConnectionError, OSError):
                time.sleep(1.0)
        else:
            self.stop()
            raise RuntimeError(f"llama-server health timeout after {timeout_s}s")
        self.handle = ServerHandle(
            model_id=self.model_id,
            model_path=self.model_path,
            binary=str(binary),
            binary_sha256_16=sha256_prefix(binary),
            weights_sha256_16=sha256_prefix(Path(self.model_path)),
            pid=self.proc.pid,
            port=self.port,
            started_utc=time.time(),
            ctx=self.ctx,
            ngl=99,
        )
        return self.handle

    def stop(self) -> None:
        if self.proc is None:
            return
        try:
            self.proc.terminate()
            self.proc.wait(timeout=20)
        except Exception:
            try:
                self.proc.kill()
            except Exception:
                pass
        self.proc = None
        self.handle = None
        try:
            self._log_f.close()
        except Exception:
            pass


def chat(server: LlamaServer, messages: list[dict], *, max_tokens: int = 1024,
         temperature: float = 0.0, seed: int = 42, timeout_s: int = 300) -> dict:
    """POST /v1/chat/completions; returns the full response json."""
    payload = {
        "model": server.model_id,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "seed": seed,
        "stream": False,
    }
    req = urllib.request.Request(
        f"http://127.0.0.1:{server.port}/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout_s) as r:
        body = json.loads(r.read().decode("utf-8"))
    body["_latency_s"] = round(time.time() - t0, 3)
    return body


def extract(content: str) -> dict | None:
    """Extract the single JSON action object from a reply.

    Bounded parser: prefers a fenced ```json block, then the first
    balanced {...} region.  Never invents content; returns None on
    failure (caller counts an invalid action).
    """
    if not content:
        return None
    fence = content.find("```json")
    if fence >= 0:
        end = content.find("```", fence + 7)
        if end > fence:
            content = content[fence + 7:end]
    else:
        m = content.find("```")
        if m >= 0:
            end = content.find("```", m + 3)
            if end > m:
                content = content[m + 3:end]
    start = content.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(content)):
        c = content[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(content[start:i + 1])
                except json.JSONDecodeError:
                    return None
    return None


if __name__ == "__main__":  # smoke: python -m benchmarks.ij_h2.llama_server <model.gguf>
    srv = LlamaServer(sys.argv[1], "smoke")
    h = srv.start()
    print(json.dumps({"handle": {k: str(v) for k, v in h.__dict__.items()}}, indent=1))
    srv.stop()
