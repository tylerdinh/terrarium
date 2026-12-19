from pathlib import Path
from typing import IO, Any

from terrarium.events import LOG_RECORD, Event, RunHeader


class EventLog:

    def __init__(self, path: Path | None = None):
        """Opens a new append-only log, replacing any file already at the path.

        Args:
            path: Where to write JSONL records, or None to keep records in memory only.
        """
        self.path = path
        self.records: list[RunHeader | Event] = []
        self.t = 0
        self._seq = 0
        self._file: IO[str] | None = None
        if path is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._file = path.open("w", encoding="utf-8")

    @classmethod
    def continue_from(cls, path: Path, records: list[RunHeader | Event]) -> "EventLog":
        """Rewrites a log with only the given records, then keeps appending after them.

        Args:
            path: The log file to rewrite.
            records: The records to keep, header first, in order.

        Returns:
            A log whose next event follows the last kept record.
        """
        log = cls(path)
        for record in records:
            log._write(record)
        events = [record for record in records if isinstance(record, Event)]
        log._seq = events[-1].seq + 1 if events else 0
        return log

    def write_header(self, header: RunHeader) -> None:
        """Writes the run header, which must be the first record."""
        if self.records:
            raise RuntimeError("the run header must be the first record")
        self._write(header)

    def emit(self, event_type: type[Event], **fields: Any) -> Event:
        """Creates an event at the current timestep, assigns its sequence number and writes it.

        Args:
            event_type: The event class to create.
            **fields: The event's fields other than seq and t.

        Returns:
            The written event.
        """
        event = event_type(seq=self._seq, t=self.t, **fields)
        self._seq += 1
        self._write(event)
        return event

    def close(self) -> None:
        """Flushes and closes the log file."""
        if self._file is not None:
            self._file.close()
            self._file = None

    def _write(self, record: RunHeader | Event) -> None:
        """Appends a record in memory and to the file, flushing so readers see it immediately."""
        self.records.append(record)
        if self._file is not None:
            self._file.write(record.model_dump_json() + "\n")
            self._file.flush()


def read_log(path: Path) -> list[RunHeader | Event]:
    """Reads and validates every record of a JSONL log.

    Args:
        path: The log file.

    Returns:
        The records, header first.
    """
    with path.open(encoding="utf-8") as file:
        return [LOG_RECORD.validate_json(line) for line in file if line.strip()]
