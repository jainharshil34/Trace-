"""Sequential real Ollama download/benchmark tooling. No operational data or workflow code."""

from __future__ import annotations

import argparse
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".tooling" / "setup"
MODELS = ("qwen3.5:2b", "qwen3.5:4b", "qwen3.5:9b")
EXPECTED_BYTES = (3_100_000_000, 4_000_000_000, 7_600_000_000)
BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
HTTP = build_opener(ProxyHandler({}))
ANSI = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def save_json(name, value):
    STATE.mkdir(parents=True, exist_ok=True)
    path = STATE / name
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2), encoding="utf-8")
    temporary.replace(path)


def api(path, body=None, timeout=15):
    from urllib.parse import urlparse

    parsed = urlparse(BASE_URL)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
        or parsed.username
        or parsed.password
    ):
        raise RuntimeError("Only a credential-free loopback Ollama URL is permitted")
    request = Request(
        BASE_URL + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
    )
    with HTTP.open(request, timeout=timeout) as response:
        return json.load(response)


def find_ollama():
    candidates = [shutil.which("ollama")]
    if os.name == "nt":
        candidates += [
            str(Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Ollama/ollama.exe")
        ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    raise RuntimeError("Ollama executable is not installed")


def installed():
    return {model["name"]: model for model in api("/api/tags").get("models", [])}


def complete(model):
    row = installed().get(model)
    if not row or not row.get("size") or not row.get("digest"):
        return False
    try:
        api("/api/show", {"model": model})
        return True
    except (HTTPError, URLError, OSError):
        return False


def stream_pull(executable, model, attempt):
    print(f"Running: ollama pull {model} (attempt {attempt}/4)", flush=True)
    process = subprocess.Popen(
        [executable, "pull", model],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    )
    events = queue.Queue()

    def read():
        for line in process.stdout:
            events.put(ANSI.sub("", line).strip())
        events.put(None)

    threading.Thread(target=read, daemon=True).start()
    began = last_print = time.monotonic()
    last_percent = {}
    reported_status = set()
    tail = []
    save_json(
        "download-running.json",
        {
            "pid": process.pid,
            "model": model,
            "started_at": datetime.now(UTC).isoformat(),
        },
    )
    try:
        while True:
            try:
                line = events.get(timeout=10)
            except queue.Empty:
                print(
                    f"{model}: download still running ({time.monotonic() - began:.0f}s elapsed)",
                    flush=True,
                )
                continue
            if line is None:
                break
            if not line:
                continue
            tail = (tail + [line])[-8:]
            match = re.search(r"pulling ([a-f0-9]{8,}):\s*(\d+)%", line)
            blob = match.group(1) if match else None
            percent = int(match.group(2)) if match else None
            due = time.monotonic() - last_print >= 10
            significant = percent is not None and (
                percent // 5 != last_percent.get(blob, -1) // 5
            )
            status = next(
                (
                    word
                    for word in ("error", "success", "verifying", "manifest")
                    if word in line.lower()
                ),
                None,
            )
            terminal = (
                status is not None and status not in reported_status and not match
            )
            if due or significant or terminal:
                display = (
                    line[match.start() : match.start() + 180] if match else line[-200:]
                )
                print(f"{model}: {display}", flush=True)
                with (STATE / "downloads.log").open("a", encoding="utf-8") as log:
                    log.write(f"{datetime.now(UTC).isoformat()} {model} {display}\n")
                last_print = time.monotonic()
                if percent is not None:
                    last_percent[blob] = percent
                if terminal:
                    reported_status.add(status)
        return process.wait(), "\n".join(tail)
    except KeyboardInterrupt:
        print(
            f"Explicit interruption: {model}; partial download can be resumed.",
            flush=True,
        )
        process.terminate()
        process.wait()
        raise
    finally:
        (STATE / "download-running.json").unlink(missing_ok=True)


@contextmanager
def download_lock():
    """Reject overlapping download invocations instead of pulling in parallel."""
    STATE.mkdir(parents=True, exist_ok=True)
    with (STATE / "download.lock").open("a+b") as handle:
        handle.seek(0, 2)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        handle.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise RuntimeError(
                "Another download invocation is active; leave it running and try again after completion."
            ) from error
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def download_all():
    with download_lock():
        return _download_all()


def _download_all():
    executable = find_ollama()
    STATE.mkdir(parents=True, exist_ok=True)
    results = []
    for model, estimated in zip(MODELS, EXPECTED_BYTES):
        if complete(model):
            print(f"{model}: fully installed; skipping download", flush=True)
            results.append(
                {
                    "model": model,
                    "status": "already_installed",
                    "size": installed()[model]["size"],
                }
            )
            continue
        storage = Path(
            os.environ.get("OLLAMA_MODELS", str(Path.home() / ".ollama/models"))
        )
        disk_path = storage
        while not disk_path.exists():
            disk_path = disk_path.parent
        free = shutil.disk_usage(disk_path).free
        print(
            f"Before {model}: {free / 2**30:.1f} GiB free; estimated model upper bound {estimated / 2**30:.1f} GiB",
            flush=True,
        )
        if free < estimated * 1.2 + 2 * 2**30:
            results.append(
                {"model": model, "status": "insufficient_disk", "free_bytes": free}
            )
            save_json("downloads.json", results)
            continue
        for attempt in range(1, 5):
            code, tail = stream_pull(executable, model, attempt)
            if code == 0 and complete(model):
                results.append(
                    {
                        "model": model,
                        "status": "installed",
                        "size": installed()[model]["size"],
                        "attempts": attempt,
                    }
                )
                break
            print(f"{model}: pull failed: {tail}", flush=True)
            permanent = any(
                word in tail.lower()
                for word in (
                    "file does not exist",
                    "invalid model name",
                    "unauthorized",
                )
            )
            if attempt == 4 or permanent:
                results.append(
                    {
                        "model": model,
                        "status": "failed",
                        "attempts": attempt,
                        "error": tail,
                    }
                )
                break
            print(f"Temporary failure; retrying {model} in {attempt * 3}s", flush=True)
            time.sleep(attempt * 3)
        save_json("downloads.json", results)
    save_json("downloads.json", results)
    if any(row["status"] not in {"installed", "already_installed"} for row in results):
        raise RuntimeError(
            "Not all requested models were installed; see downloads.json"
        )
    return results


def memory_status():
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class Memory(ctypes.Structure):
            _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD)] + [
                (name, ctypes.c_ulonglong)
                for name in (
                    "total",
                    "available",
                    "page_total",
                    "page_available",
                    "virtual_total",
                    "virtual_available",
                    "extended",
                )
            ]

        memory = Memory()
        memory.length = ctypes.sizeof(memory)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory))
        total, available = memory.total, memory.available
    elif sys.platform == "linux":
        values = {
            line.split(":")[0]: int(line.split()[1]) * 1024
            for line in Path("/proc/meminfo").read_text().splitlines()
            if len(line.split()) >= 2 and line.split()[1].isdigit()
        }
        total, available = values["MemTotal"], values["MemAvailable"]
    else:
        total = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"]).strip())
        available = (
            total // 3
        )  # Conservative fallback; reported explicitly in benchmark evidence.
    gpu_free = 0
    nvidia = shutil.which("nvidia-smi") or (
        "C:/Windows/System32/nvidia-smi.exe" if os.name == "nt" else None
    )
    if nvidia:
        try:
            result = subprocess.check_output(
                [nvidia, "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                text=True,
                timeout=10,
            )
            gpu_free = max(int(line.strip()) for line in result.splitlines()) * 2**20
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
    return {
        "total_ram_bytes": total,
        "available_ram_bytes": available,
        "free_gpu_bytes": gpu_free,
        "macos_memory_estimate": sys.platform == "darwin",
    }


def unload(model):
    try:
        api("/api/generate", {"model": model, "keep_alive": 0}, timeout=30)
    except (OSError, URLError):
        print(f"Unable to confirm unload for {model}", flush=True)
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline:
        if not any(
            item.get("name") == model for item in api("/api/ps").get("models", [])
        ):
            return
        time.sleep(0.5)
    raise RuntimeError(
        f"Model {model} did not release memory; refusing to load another model"
    )


def benchmark_all():
    sys.path.insert(0, str(ROOT / "backend"))
    from typing import Literal

    from app.services.model_configuration import choose_default_model
    from pydantic import BaseModel, ConfigDict, Field

    class Probe(BaseModel):
        model_config = ConfigDict(extra="forbid")
        status: Literal["ok"]
        synthetic: Literal[True]

    class TextProbe(BaseModel):
        content: str = Field(min_length=1, max_length=2000)

    rows = []
    for model in MODELS:
        if not complete(model):
            rows.append({"model": model, "status": "not_downloaded"})
            continue
        memory = memory_status()
        size = installed()[model]["size"]
        reserve = int(1.25 * 2**30)
        # Leave room for Windows and runtime overhead; GPU weights also need spare VRAM.
        spill = max(0, size - max(0, memory["free_gpu_bytes"] - 1 * 2**30))
        required_ram = spill + reserve
        row = {
            "model": model,
            "downloaded": True,
            "memory_preflight": memory,
            "required_free_ram_bytes": required_ram,
        }
        if memory["available_ram_bytes"] < required_ram:
            row.update(
                status="downloaded_unavailable",
                reason="Current free RAM is below conservative offload-plus-runtime reserve; model was not loaded.",
            )
            rows.append(row)
            print(
                f"{model}: downloaded; inference skipped by current-memory safety check",
                flush=True,
            )
            save_json("benchmarks.json", rows)
            continue
        print(
            f"Testing {model}: one model at a time, 1024-token context, bounded output",
            flush=True,
        )
        for kind in ("text", "structured"):
            body = {
                "model": model,
                "stream": False,
                "think": False,
                "keep_alive": 0,
                "messages": [
                    {
                        "role": "user",
                        "content": "Reply with one short greeting for a local software setup check."
                        if kind == "text"
                        else 'Return exactly the JSON object {"status":"ok","synthetic":true}. No other fields.',
                    }
                ],
                "options": {
                    "temperature": 0,
                    "num_ctx": 1024,
                    "num_predict": 80,
                    "num_batch": 128,
                },
            }
            if kind == "structured":
                body["format"] = Probe.model_json_schema()
            start = time.perf_counter()
            try:
                response = api("/api/chat", body, timeout=180)
                content = response["message"]["content"]
                if kind == "structured":
                    Probe.model_validate_json(content)
                else:
                    TextProbe(content=content.strip())
                row[kind] = {
                    "success": True,
                    "latency_seconds": round(time.perf_counter() - start, 3),
                    "response": content[:300],
                    "eval_count": response.get("eval_count"),
                    "eval_duration_ns": response.get("eval_duration"),
                }
            except (OSError, URLError, ValueError, KeyError, TypeError) as error:
                row[kind] = {
                    "success": False,
                    "latency_seconds": round(time.perf_counter() - start, 3),
                    "error": str(error),
                }
            finally:
                unload(model)
            print(f"{model} {kind}: {row[kind]}", flush=True)
        row["status"] = (
            "passed"
            if all(row[kind]["success"] for kind in ("text", "structured"))
            else "failed"
        )
        rows.append(row)
        save_json("benchmarks.json", rows)
    selected, reason = choose_default_model(rows)
    selection = {
        "selected_model": selected,
        "reason": reason,
        "execution_mode": "auto" if selected else "deterministic",
        "measured_at": datetime.now(UTC).isoformat(),
        "models": rows,
    }
    save_json("model-selection.json", selection)
    update_environment(selected)
    print(
        f"Active default: {selected or 'deterministic fallback'}: {reason}", flush=True
    )
    return selection


def update_environment(selected):
    path = ROOT / "backend/.env"
    content = (
        path.read_text(encoding="utf-8-sig")
        if path.exists()
        else "# Local setup configuration; contains no credentials.\n"
    )
    values = {
        "OLLAMA_BASE_URL": BASE_URL,
        "TRACE_MODEL": selected or MODELS[0],
        "TRACE_LIGHT_MODEL": MODELS[0],
        "TRACE_PRIMARY_MODEL": MODELS[1],
        "TRACE_ADVANCED_MODEL": MODELS[2],
        "TRACE_INFERENCE_TIMEOUT": "180",
        "TRACE_EXECUTION_MODE": "auto" if selected else "deterministic",
        "TRACE_OLLAMA_ENABLED": "true" if selected else "false",
        "TRACE_OLLAMA_MODEL": selected or MODELS[0],
    }
    for key, value in values.items():
        pattern = re.compile(r"^" + re.escape(key) + r"=.*$", re.MULTILINE)
        content = (
            pattern.sub(key + "=" + value, content)
            if pattern.search(content)
            else content.rstrip() + "\n" + key + "=" + value + "\n"
        )
    path.write_text(content, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["download", "benchmark", "all"])
    args = parser.parse_args()
    if args.action in {"download", "all"}:
        download_all()
    if args.action in {"benchmark", "all"}:
        benchmark_all()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(
            "Explicitly interrupted; installed models and partial downloads are preserved.",
            flush=True,
        )
        raise SystemExit(130)
