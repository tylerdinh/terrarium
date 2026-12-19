import asyncio
import json
from pathlib import Path
from urllib.parse import parse_qs

from websockets.asyncio.server import ServerConnection, serve
from websockets.exceptions import ConnectionClosed

POLL_SECONDS = 0.25


def should_send(line: str, from_seq: int) -> tuple[bool, int | None]:
    """Decides whether a log line goes to a client resuming from a sequence number.

    The run header is always sent, so a reconnecting client can check which run it
    is following. Events are sent only from from_seq on.

    Args:
        line: One JSONL record.
        from_seq: The first event sequence number the client wants.

    Returns:
        Whether to send the line, and the event's sequence number if it has one.
    """
    record = json.loads(line)
    if record.get("type") == "run_header":
        return True, None
    seq = record.get("seq")
    return seq is not None and seq >= from_seq, seq


async def follow(connection: ServerConnection, runs: Path) -> None:
    """Streams one run's log to a client and keeps sending new records as the run writes them.

    The client connects to /<run id>?from_seq=N. Each message holds one or more JSONL
    records separated by newlines. If the log is rewritten, for example when a run
    resumes from a snapshot, the server starts reading it again from the top; clients
    drop events they already have by sequence number.

    Args:
        connection: The WebSocket connection.
        runs: The folder that holds one sub-folder per run.
    """
    path, _, query = connection.request.path.partition("?")
    run_id = path.strip("/")
    from_seq = int(parse_qs(query).get("from_seq", ["0"])[0])
    log_path = (runs / run_id / "log.jsonl").resolve()
    if runs.resolve() not in log_path.parents or not log_path.is_file():
        await connection.close(1008, f"unknown run {run_id!r}")
        return
    position = 0
    partial = ""
    try:
        while True:
            size = log_path.stat().st_size
            if size < position:
                position, partial = 0, ""
            if size > position:
                with log_path.open(encoding="utf-8") as file:
                    file.seek(position)
                    chunk = file.read()
                    position = file.tell()
                lines = (partial + chunk).split("\n")
                partial = lines.pop()
                outgoing = []
                for line in lines:
                    if not line.strip():
                        continue
                    send, seq = should_send(line, from_seq)
                    if send:
                        outgoing.append(line)
                    if seq is not None:
                        from_seq = max(from_seq, seq + 1)
                if outgoing:
                    await connection.send("\n".join(outgoing))
            await asyncio.sleep(POLL_SECONDS)
    except ConnectionClosed:
        return


async def serve_runs(runs: Path, host: str, port: int, quiet: bool = False) -> None:
    """Serves every run in a folder over WebSocket until cancelled.

    Args:
        runs: The folder that holds one sub-folder per run.
        host: Interface to listen on.
        port: Port to listen on.
        quiet: Don't print the address.
    """
    async with serve(lambda connection: follow(connection, runs), host, port):
        if not quiet:
            print(f"Streaming runs in {runs} at ws://{host}:{port}/<run id>", flush=True)
        await asyncio.Future()
