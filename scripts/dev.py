"""Start both local servers; Ctrl+C stops the owned child processes."""

import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
LOCAL_HTTP = build_opener(ProxyHandler({}))


def ensure_port_free(port: int) -> None:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            raise RuntimeError(f"Port {port} is already in use. Stop that server before starting TRACE.")
    except (ConnectionRefusedError, TimeoutError):
        return


def wait_for_url(url: str, processes: list[subprocess.Popen]) -> None:
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        if any(process.poll() is not None for process in processes):
            raise RuntimeError("A development server exited before it became ready. See output above.")
        try:
            with LOCAL_HTTP.open(url, timeout=1) as response:
                if response.status == 200:
                    return
        except (URLError, TimeoutError, ConnectionError):
            time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}")


def main() -> int:
    interpreter = BACKEND / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    node = shutil.which("node")
    vite = FRONTEND / "node_modules" / "vite" / "bin" / "vite.js"
    if not interpreter.exists() or not node or not vite.exists():
        print("Setup is incomplete. Run uv sync --locked in backend/ and npm ci in frontend/.", file=sys.stderr)
        return 1
    processes: list[subprocess.Popen] = []
    try:
        ensure_port_free(8000)
        ensure_port_free(5173)
        env = {**os.environ, "PYTHONUNBUFFERED": "1", "LANGSMITH_TRACING": "false"}
        processes.append(subprocess.Popen([str(interpreter), "-m", "trace_app"], cwd=BACKEND, env=env))
        processes.append(subprocess.Popen([node, str(vite), "--host", "127.0.0.1", "--port", "5173", "--strictPort"], cwd=FRONTEND, env=env))
        wait_for_url("http://127.0.0.1:8000/api/ready", processes)
        wait_for_url("http://127.0.0.1:5173/overview", processes)
        print("\nTRACE is ready.\nFrontend: http://127.0.0.1:5173/overview\nBackend:  http://127.0.0.1:8000/api/health\nAPI docs: http://127.0.0.1:8000/docs\nPress Ctrl+C to stop both servers.\n", flush=True)
        while all(process.poll() is None for process in processes):
            time.sleep(0.5)
        raise RuntimeError("A development server exited. Stopping its companion.")
    except KeyboardInterrupt:
        print("\nStopping TRACE...", flush=True)
        return 0
    except (OSError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    raise SystemExit(main())
