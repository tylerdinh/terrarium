import asyncio
import shutil
import socket
import subprocess
import threading
import webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from terrarium.live import serve_runs

REPO = Path(__file__).resolve().parents[2]
VIEWER = REPO / "viewer"
DIST = VIEWER / "dist"


def free_port(preferred: int) -> int:
    """Returns the preferred port if it is free, otherwise any free port."""
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(("127.0.0.1", port))
                return probe.getsockname()[1]
            except OSError:
                continue
    raise OSError("no free port")


def newest_change(folder: Path) -> float:
    """Returns the latest modification time of any file in a folder, or 0 if it is empty."""
    times = [path.stat().st_mtime for path in folder.rglob("*") if path.is_file()]
    return max(times, default=0.0)


def ensure_viewer_built() -> None:
    """Builds the viewer when it has never been built or its sources changed since.

    Raises:
        FileNotFoundError: If the viewer sources or npm are missing.
    """
    if not VIEWER.is_dir():
        raise FileNotFoundError("the viewer sources are missing; run Terrarium from its repository")
    built = (DIST / "index.html").stat().st_mtime if (DIST / "index.html").exists() else 0.0
    sources = max(newest_change(VIEWER / "src"), (VIEWER / "package.json").stat().st_mtime)
    if built >= sources:
        return
    npm = shutil.which("npm")
    if npm is None:
        raise FileNotFoundError("Node.js is needed to build the viewer once; install it from https://nodejs.org")
    print("Building the viewer (only needed once)...", flush=True)
    steps = [[npm, "run", "build"]]
    if not (VIEWER / "node_modules").is_dir():
        steps.insert(0, [npm, "install", "--no-fund", "--no-audit"])
    for command in steps:
        result = subprocess.run(command, cwd=VIEWER, capture_output=True, text=True)
        if result.returncode != 0:
            print(result.stdout + result.stderr, flush=True)
            raise RuntimeError(f"'{' '.join(command[1:])}' failed in {VIEWER}")


class ViewerHandler(SimpleHTTPRequestHandler):

    def __init__(self, *args, runs: Path, **kwargs):
        """Serves the built viewer, with the runs folder mounted at /runs."""
        self.runs = runs
        super().__init__(*args, directory=str(DIST), **kwargs)

    def translate_path(self, path: str) -> str:
        """Maps /runs/... to the runs folder and everything else to the built viewer."""
        route = unquote(urlparse(path).path)
        if route.startswith("/runs/"):
            target = (self.runs / route[len("/runs/"):]).resolve()
            if self.runs.resolve() in target.parents:
                return str(target)
            return str(DIST / "missing")
        return super().translate_path(path)

    def end_headers(self) -> None:
        """Stops browsers from caching logs, which change while runs are live."""
        if urlparse(self.path).path.startswith("/runs/"):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def guess_type(self, path: str) -> str:
        """Serves JSONL logs as newline-delimited JSON."""
        if str(path).endswith(".jsonl"):
            return "application/x-ndjson"
        return super().guess_type(path)

    def log_message(self, format: str, *args) -> None:
        """Keeps request logging out of the terminal."""


class ViewerServer:

    def __init__(self, runs: Path, port: int = 5174, stream_port: int = 8765):
        """Prepares the local web server for the viewer and the live stream server.

        Args:
            runs: The folder that holds one sub-folder per run.
            port: Preferred port for the viewer.
            stream_port: Preferred port for live streaming.
        """
        self.runs = runs
        self.port = free_port(port)
        self.stream_port = free_port(stream_port)

    def start(self) -> None:
        """Builds the viewer if needed and starts both servers in background threads."""
        ensure_viewer_built()
        self.runs.mkdir(parents=True, exist_ok=True)
        http = ThreadingHTTPServer(("127.0.0.1", self.port), partial(ViewerHandler, runs=self.runs))
        threading.Thread(target=http.serve_forever, daemon=True).start()
        threading.Thread(
            target=lambda: asyncio.run(serve_runs(self.runs, "127.0.0.1", self.stream_port, quiet=True)),
            daemon=True,
        ).start()

    def url(self, run_id: str | None = None, live: bool = False) -> str:
        """Returns the viewer address for a saved run, a live run, or the start page."""
        base = f"http://127.0.0.1:{self.port}/"
        if run_id is None:
            return base
        if live:
            return f"{base}?live={quote(run_id)}&server={quote(f'ws://127.0.0.1:{self.stream_port}')}"
        return f"{base}?log=/runs/{quote(run_id)}/log.jsonl"

    def open(self, run_id: str | None = None, live: bool = False) -> str:
        """Opens the viewer in the default browser and returns the address."""
        address = self.url(run_id, live)
        webbrowser.open(address)
        return address


def latest_run(runs: Path) -> str | None:
    """Returns the id of the most recently written run, if there is one."""
    logs = sorted(runs.glob("*/log.jsonl"), key=lambda path: path.stat().st_mtime, reverse=True)
    return logs[0].parent.name if logs else None


def wait_forever() -> None:
    """Blocks until Ctrl+C."""
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        print("\nStopped.")
