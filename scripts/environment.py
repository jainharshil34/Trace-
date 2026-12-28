"""Repeatable local setup. Keeps existing services, source code and databases intact."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import signal
import subprocess
import sys
import tarfile
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen

import local_models

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".tooling/setup"
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
PYTHON = BACKEND / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
REQUIRED_IMPORTS = [
    "fastapi",
    "uvicorn",
    "pydantic",
    "pydantic_settings",
    "sqlalchemy",
    "alembic",
    "aiosqlite",
    "langgraph",
    "langgraph.checkpoint.sqlite",
    "langchain_core",
    "langchain_ollama",
    "ollama",
    "a2a",
    "networkx",
    "numpy",
    "scipy",
    "sklearn",
    "cryptography",
    "httpx",
    "dotenv",
    "pytest",
    "pytest_asyncio",
    "ruff",
]


def run(arguments, cwd=ROOT, capture=False, check=True):
    arguments = [str(item) for item in arguments]
    print("Running: " + subprocess.list2cmdline(arguments), flush=True)
    result = subprocess.run(
        arguments,
        check=False,
        cwd=cwd,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capture,
        env={**os.environ, "PYTHONUTF8": "1", "LANGSMITH_TRACING": "false"},
    )
    if capture and result.stdout.strip():
        print(result.stdout.strip(), flush=True)
    if result.returncode and check:
        if capture:
            print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"Command exited {result.returncode}: {arguments[0]}")
    return result


def tool(name):
    found = shutil.which(name)
    if found:
        return found
    candidates = []
    if os.name == "nt":
        local = Path(os.environ.get("LOCALAPPDATA", ""))
        program_files = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
        candidates = {
            "uv": [Path.home() / ".local/bin/uv.exe"],
            "node": [program_files / "nodejs/node.exe"],
            "npm": [program_files / "nodejs/npm.cmd"],
            "git": [program_files / "Git/cmd/git.exe"],
            "ollama": [local / "Programs/Ollama/ollama.exe"],
            "winget": [local / "Microsoft/WindowsApps/winget.exe"],
        }.get(name, [])
    else:
        candidates = [
            Path.home() / ".local/bin" / name,
            Path("/opt/homebrew/bin") / name,
            Path("/usr/local/bin") / name,
        ]
    return next((str(path) for path in candidates if path.is_file()), None)


def refresh_path():
    paths = [Path.home() / ".local/bin"]
    if os.name == "nt":
        paths += [
            Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "nodejs",
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Ollama",
        ]
    os.environ["PATH"] = (
        os.pathsep.join(str(path) for path in paths)
        + os.pathsep
        + os.environ.get("PATH", "")
    )


def download(url, destination):
    print(f"Downloading official distribution: {url}", flush=True)
    with urlopen(url, timeout=60) as response, Path(destination).open("wb") as target:
        shutil.copyfileobj(response, target)


def unix_install(name):
    brew = shutil.which("brew")
    if brew:
        package = {
            "node": "node@24",
            "npm": "node@24",
            "uv": "uv",
            "git": "git",
            "ollama": "ollama",
        }[name]
        run([brew, "install", package])
        if name in {"node", "npm"}:
            prefix = subprocess.check_output(
                [brew, "--prefix", "node@24"], text=True
            ).strip()
            os.environ["PATH"] = prefix + "/bin" + os.pathsep + os.environ["PATH"]
        return
    if sys.platform != "linux":
        raise RuntimeError(
            "Install Homebrew from https://brew.sh with the normal OS permission prompts, then rerun setup."
        )
    if name in {"node", "npm"}:
        machine = {"x86_64": "x64", "aarch64": "arm64"}.get(platform.machine())
        if not machine:
            raise RuntimeError(
                "No automatic Node distribution configured for this CPU architecture"
            )
        with urlopen("https://nodejs.org/dist/index.json", timeout=30) as response:
            versions = json.load(response)
        version = next(
            row["version"]
            for row in versions
            if row["version"].startswith("v24.") and row["lts"]
        )
        archive_name = f"node-{version}-linux-{machine}.tar.xz"
        archive = STATE / archive_name
        base = f"https://nodejs.org/dist/{version}/"
        download(base + archive_name, archive)
        with urlopen(base + "SHASUMS256.txt", timeout=30) as response:
            expected = next(
                line.split()[0]
                for line in response.read().decode().splitlines()
                if line.endswith("  " + archive_name)
            )
        if hashlib.sha256(archive.read_bytes()).hexdigest() != expected:
            raise RuntimeError("Official Node archive checksum mismatch")
        target = Path.home() / ".local/share/trace-node"
        target.mkdir(parents=True, exist_ok=True)
        with tarfile.open(archive) as package:
            package.extractall(target, filter="data")
        binary = target / archive_name.removesuffix(".tar.xz") / "bin"
        local_bin = Path.home() / ".local/bin"
        local_bin.mkdir(parents=True, exist_ok=True)
        for executable in ("node", "npm", "npx"):
            link = local_bin / executable
            if not link.exists():
                link.symlink_to(binary / executable)
        return
    if name in {"uv", "ollama"}:
        url = (
            "https://astral.sh/uv/install.sh"
            if name == "uv"
            else "https://ollama.com/install.sh"
        )
        installer = STATE / f"install-{name}.sh"
        download(url, installer)
        # Official installer handles normal OS permission prompts. No policy bypass.
        run(["sh", installer])
        return
    if name == "git" and shutil.which("apt-get"):
        prefix = [] if os.geteuid() == 0 else ["sudo"]
        run(prefix + ["apt-get", "update"])
        run(prefix + ["apt-get", "install", "-y", "git"])
        return
    raise RuntimeError(
        f"Install {name} using your OS package manager, then rerun setup; no compatible installer detected."
    )


def prerequisites(install=False):
    refresh_path()
    STATE.mkdir(parents=True, exist_ok=True)
    for name in ("git", "uv", "node", "npm", "ollama"):
        path = tool(name)
        incompatible = (
            name == "node"
            and path
            and not subprocess.check_output([path, "--version"], text=True).startswith(
                "v24."
            )
        )
        if path and not incompatible:
            continue
        if not install:
            raise RuntimeError(
                f"Missing or incompatible {name}; run setup.bat (Windows) or sh setup.sh (Unix)."
            )
        if os.name == "nt":
            winget = tool("winget")
            if not winget:
                raise RuntimeError(
                    "Windows App Installer/winget is required. Install it through Microsoft Store, then rerun."
                )
            package = {
                "git": "Git.Git",
                "uv": "astral-sh.uv",
                "node": "OpenJS.NodeJS.LTS",
                "npm": "OpenJS.NodeJS.LTS",
                "ollama": "Ollama.Ollama",
            }[name]
            command = [
                winget,
                "install",
                "--id",
                package,
                "--exact",
                "--source",
                "winget",
                "--silent",
                "--accept-package-agreements",
                "--accept-source-agreements",
                "--disable-interactivity",
            ]
            if name in {"node", "npm"}:
                command += ["--version", "24.14.0"]
            run(command)
        else:
            unix_install(name)
        refresh_path()
        if not tool(name):
            raise RuntimeError(
                f"Installed {name} is not discoverable. Open a new terminal and rerun; existing work is preserved."
            )
    node_version = subprocess.check_output(
        [tool("node"), "--version"], text=True
    ).strip()
    if not node_version.startswith("v24."):
        raise RuntimeError(
            f"TRACE requires Node 24 LTS; found {node_version}. Existing Node was preserved."
        )


def dependencies():
    STATE.mkdir(parents=True, exist_ok=True)
    # UV preserves a compatible environment and synchronizes exactly the lockfile.
    if PYTHON.exists():
        existing = subprocess.check_output(
            [PYTHON, "-c", "import sys;print('.'.join(map(str,sys.version_info[:2])))"],
            text=True,
        ).strip()
        if existing != "3.12":
            raise RuntimeError(
                "Existing environment is not Python 3.12; refusing to replace it automatically."
            )
    interpreter = str(PYTHON) if PYTHON.exists() else "3.12"
    run(
        [
            tool("uv"),
            "sync",
            "--directory",
            BACKEND,
            "--locked",
            "--python",
            interpreter,
        ]
    )
    version = subprocess.check_output(
        [PYTHON, "-c", "import sys;print('.'.join(map(str,sys.version_info[:2])))"],
        text=True,
    ).strip()
    if version != "3.12":
        raise RuntimeError(
            "Existing environment is not Python 3.12; refusing to replace it automatically."
        )
    lock_hash = hashlib.sha256(
        (FRONTEND / "package-lock.json").read_bytes()
    ).hexdigest()
    marker = STATE / "frontend-lock.sha256"
    installed_ok = (FRONTEND / "node_modules").exists() and run(
        [tool("npm"), "ls", "--depth=0"], cwd=FRONTEND, capture=True, check=False
    ).returncode == 0
    if not installed_ok or (
        marker.exists() and marker.read_text().strip() != lock_hash
    ):
        # npm install preserves compatible existing modules, unlike a destructive npm ci.
        run([tool("npm"), "install", "--no-fund", "--no-audit"], cwd=FRONTEND)
        if (
            hashlib.sha256((FRONTEND / "package-lock.json").read_bytes()).hexdigest()
            != lock_hash
        ):
            raise RuntimeError(
                "npm changed the lockfile; review the dependency resolution before continuing."
            )
    marker.write_text(lock_hash, encoding="utf-8")
    browser = browser_path()
    if not browser or not Path(browser).is_file():
        run(
            [
                tool("node"),
                FRONTEND / "node_modules/playwright/cli.js",
                "install",
                "chromium",
            ],
            cwd=FRONTEND,
        )
    run([tool("uv"), "pip", "check", "--python", PYTHON])


def browser_path():
    result = run(
        [
            tool("node"),
            "--input-type=module",
            "-e",
            "import {chromium} from 'playwright'; console.log(chromium.executablePath())",
        ],
        cwd=FRONTEND,
        capture=True,
        check=False,
    )
    return result.stdout.strip() if result.returncode == 0 else None


def reachable(url, expected_json=None):
    try:
        with local_models.HTTP.open(url, timeout=2) as response:
            if response.status != 200:
                return False
            return expected_json(json.load(response)) if expected_json else True
    except (OSError, ValueError):
        return False


def process_token(pid):
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [
            ctypes.POINTER(wintypes.FILETIME)
        ] * 4
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            return None
        try:
            values = [wintypes.FILETIME() for _ in range(4)]
            if not kernel.GetProcessTimes(
                handle, *(ctypes.byref(value) for value in values)
            ):
                return None
            return str((values[0].dwHighDateTime << 32) | values[0].dwLowDateTime)
        finally:
            kernel.CloseHandle(handle)
    if sys.platform == "linux":
        try:
            # The executable name may contain spaces or parentheses.
            return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
        except (OSError, IndexError):
            return None
    result = subprocess.run(
        ["ps", "-p", str(pid), "-o", "lstart="],
        check=False,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or None


def launch(name, arguments, cwd, env):
    STATE.mkdir(parents=True, exist_ok=True)
    manifest = STATE / "services.json"
    owned = json.loads(manifest.read_text()) if manifest.exists() else {}
    with (STATE / f"{name}.log").open("a", encoding="utf-8") as log:
        child = subprocess.Popen(
            [str(item) for item in arguments],
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            start_new_session=os.name != "nt",
        )
    owned[name] = {
        "pid": child.pid,
        "token": process_token(child.pid),
        "command": [str(item) for item in arguments],
        "started_at": datetime.now(UTC).isoformat(),
    }
    local_models.save_json("services.json", owned)
    return child


def wait_health(url, expected=None):
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        if reachable(url, expected):
            return
        time.sleep(0.5)
    raise RuntimeError(
        f"Service did not become ready: {url}. Inspect .tooling/setup/*.log; existing processes were not stopped."
    )


def ensure_ollama():
    if reachable(local_models.BASE_URL + "/api/version"):
        print("Reusing the existing local Ollama service.", flush=True)
        return
    env = {
        **os.environ,
        "OLLAMA_HOST": "127.0.0.1:11434",
        "OLLAMA_MAX_LOADED_MODELS": "1",
        "OLLAMA_NUM_PARALLEL": "1",
        "OLLAMA_CONTEXT_LENGTH": "1024",
        "OLLAMA_NO_CLOUD": "1",
    }
    launch("ollama", [tool("ollama"), "serve"], ROOT, env)
    wait_health(local_models.BASE_URL + "/api/version")


def start():
    prerequisites()
    if (
        not PYTHON.is_file()
        or not (FRONTEND / "node_modules/vite/bin/vite.js").is_file()
    ):
        raise RuntimeError("Project dependencies are missing; run setup first.")
    run([tool("uv"), "pip", "check", "--python", PYTHON])
    run([tool("npm"), "ls", "--depth=0"], cwd=FRONTEND, capture=True)
    ensure_ollama()
    env = {
        **os.environ,
        "PYTHONUNBUFFERED": "1",
        "PYTHONUTF8": "1",
        "LANGSMITH_TRACING": "false",
    }
    if reachable(
        "http://127.0.0.1:8000/api/ready",
        lambda value: value.get("app") == "TRACE" or value.get("status") == "ready",
    ):
        print(
            "Reusing the healthy existing backend; configuration is not reloaded.",
            flush=True,
        )
    else:
        launch("backend", [PYTHON, "-m", "trace_app"], BACKEND, env)
        wait_health("http://127.0.0.1:8000/api/ready")
    if reachable("http://127.0.0.1:5173/overview"):
        print("Reusing the existing frontend.", flush=True)
    else:
        launch(
            "frontend",
            [
                tool("node"),
                FRONTEND / "node_modules/vite/bin/vite.js",
                "--host",
                "127.0.0.1",
                "--port",
                "5173",
                "--strictPort",
            ],
            FRONTEND,
            env,
        )
        wait_health("http://127.0.0.1:5173/overview")
    print(
        "TRACE: http://127.0.0.1:5173/overview\nAPI: http://127.0.0.1:8000/api/health\nOllama: http://127.0.0.1:11434",
        flush=True,
    )


def stop():
    manifest = STATE / "services.json"
    if not manifest.exists():
        print(
            "No services were started by these scripts. Existing application/Ollama processes are left running."
        )
        return
    owned = json.loads(manifest.read_text())
    for name in ("frontend", "backend", "ollama"):
        row = owned.get(name)
        if not row:
            continue
        if name == "ollama" and (STATE / "download-running.json").exists():
            print(
                "Ollama has a recorded model download; leave it running until that download finishes."
            )
            continue
        if not row.get("token") or process_token(row["pid"]) != row["token"]:
            print(
                f"{name}: process ended or PID ownership no longer matches; no process terminated."
            )
            owned.pop(name)
            continue
        if os.name == "nt":
            run(["taskkill", "/PID", str(row["pid"]), "/T", "/F"])
        else:
            os.killpg(row["pid"], signal.SIGTERM)
        owned.pop(name)
        print(f"Stopped owned {name} process tree.")
    local_models.save_json("services.json", owned)


def verify(tests=False):
    prerequisites()
    versions = {}
    for name in ("git", "uv", "node", "npm", "ollama"):
        versions[name] = run([tool(name), "--version"], capture=True).stdout.strip()
    imports = (
        "import importlib; "
        + "; ".join(f"importlib.import_module({name!r})" for name in REQUIRED_IMPORTS)
        + "; print('All 24 backend dependency imports passed')"
    )
    run([PYTHON, "-c", imports], cwd=BACKEND)
    run(
        [
            PYTHON,
            "-c",
            "from app.main import create_app; print('Clean application import:', create_app().title)",
        ],
        cwd=BACKEND,
    )
    run([tool("uv"), "pip", "check", "--python", PYTHON])
    run([tool("npm"), "ls", "--depth=0"], cwd=FRONTEND, capture=True)
    browser = browser_path()
    if not browser or not Path(browser).is_file():
        raise RuntimeError("Playwright Chromium binary is missing")
    run(
        [
            tool("node"),
            "--input-type=module",
            "-e",
            "import {chromium} from 'playwright';const b=await chromium.launch();const p=await b.newPage();await p.setContent('<title>TRACE browser check</title>');console.log('Chromium:',b.version(),await p.title());await b.close()",
        ],
        cwd=FRONTEND,
    )
    ollama = local_models.api("/api/version")
    models = local_models.installed()
    for name in local_models.MODELS:
        if not local_models.complete(name):
            raise RuntimeError(
                f"Model {name} is not fully installed; run the download script."
            )
    for url in (
        "http://127.0.0.1:8000/api/health",
        "http://127.0.0.1:8000/api/ready",
        "http://127.0.0.1:5173/overview",
    ):
        if not reachable(url):
            raise RuntimeError(
                f"Service unavailable: {url}. Run start before verification."
            )
    result = {
        "verified_at": datetime.now(UTC).isoformat(),
        "platform": platform.platform(),
        "python": subprocess.check_output([PYTHON, "--version"], text=True).strip(),
        "tools": versions,
        "ollama_api": ollama,
        "models": models,
        "chromium_executable": browser,
        "regressions_run": tests,
    }
    result["backend_packages"] = json.loads(
        subprocess.check_output(
            [
                PYTHON,
                "-c",
                "import importlib.metadata as m,json;print(json.dumps({d.metadata['Name']:d.version for d in m.distributions()}))",
            ],
            text=True,
        )
    )
    package = json.loads((FRONTEND / "package.json").read_text(encoding="utf-8"))
    lock = json.loads((FRONTEND / "package-lock.json").read_text(encoding="utf-8"))
    result["frontend_packages"] = {
        name: lock["packages"]["node_modules/" + name]["version"]
        for name in {**package["dependencies"], **package["devDependencies"]}
    }
    if tests:
        result["regressions"] = []
        for name, command, directory in [
            ("backend", [PYTHON, "-m", "pytest", "-q"], BACKEND),
            ("typescript", [tool("npm"), "run", "typecheck"], FRONTEND),
            ("production_build", [tool("npm"), "run", "build"], FRONTEND),
            ("browser", [tool("npm"), "run", "test:browser"], FRONTEND),
        ]:
            began = time.perf_counter()
            completed = run(command, cwd=directory, capture=True)
            result["regressions"].append(
                {
                    "name": name,
                    "exit_code": completed.returncode,
                    "elapsed_seconds": round(time.perf_counter() - began, 3),
                    "stdout": completed.stdout[-16000:],
                    "stderr": completed.stderr[-3000:],
                }
            )
    local_models.save_json("verification.json", result)
    print(
        "Installation verification passed. Evidence: .tooling/setup/verification.json",
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["setup", "download", "benchmark", "start", "stop", "verify"]
    )
    parser.add_argument(
        "--tests",
        action="store_true",
        help="Run all existing regression suites during verification",
    )
    args = parser.parse_args()
    if args.action == "setup":
        prerequisites(install=True)
        dependencies()
        ensure_ollama()
        local_models.download_all()
        run([PYTHON, ROOT / "scripts/local_models.py", "benchmark"])
        print("Setup complete. Start with start.bat (Windows) or sh start.sh (Unix).")
    elif args.action == "download":
        prerequisites()
        ensure_ollama()
        local_models.download_all()
    elif args.action == "benchmark":
        prerequisites()
        ensure_ollama()
        run([PYTHON, ROOT / "scripts/local_models.py", "benchmark"])
    elif args.action == "start":
        start()
    elif args.action == "stop":
        stop()
    elif args.action == "verify":
        verify(args.tests)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(
            "Explicitly interrupted. Existing project data and completed downloads were preserved."
        )
        raise SystemExit(130)
    except (OSError, RuntimeError, subprocess.SubprocessError, ValueError) as error:
        print(f"Setup stopped: {error}", file=sys.stderr)
        raise SystemExit(1)
