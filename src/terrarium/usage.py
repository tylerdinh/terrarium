from collections import defaultdict
from dataclasses import dataclass, field

from terrarium.events import Event, ModelCall, RunHeader
from terrarium.requests import Usage

GROUPS = (("backend", "backend"), ("purpose", "purpose"), ("entity", "actor"))


@dataclass
class Totals:
    calls: int = 0
    attempts: int = 0
    fallbacks: int = 0
    usage: Usage = field(default_factory=Usage)

    def add(self, call: ModelCall) -> None:
        """Counts one model_call event."""
        self.calls += 1
        self.attempts += call.attempts
        self.fallbacks += int(call.fallback)
        self.usage = self.usage.plus(Usage(call.tokens_in, call.tokens_out, call.seconds))


def usage_totals(records: list[RunHeader | Event]) -> dict[str, dict[str, Totals]]:
    """Totals a run's model calls overall and by backend, purpose and entity, from its log alone.

    Calls logged without a backend, as in logs written before usage was recorded, count
    under the run header's backend.

    Args:
        records: The log's records, header first.

    Returns:
        Totals keyed by grouping ("all", "backend", "purpose", "entity"), then by group value.
    """
    header = records[0]
    fallback_backend = header.backend if isinstance(header, RunHeader) else "unknown"
    totals: dict[str, dict[str, Totals]] = {"all": defaultdict(Totals)}
    for title, _ in GROUPS:
        totals[title] = defaultdict(Totals)
    for record in records:
        if not isinstance(record, ModelCall):
            continue
        totals["all"]["total"].add(record)
        for title, attribute in GROUPS:
            key = getattr(record, attribute) or (fallback_backend if title == "backend" else "-")
            totals[title][key].add(record)
    return totals


def _cell(value: float | None, digits: int = 0) -> str:
    """Formats an optional number for the usage table, showing a dash when it was never reported."""
    if value is None:
        return "-"
    return f"{value:.{digits}f}" if digits else str(int(value))


def usage_report(records: list[RunHeader | Event]) -> str:
    """Renders a run's usage totals as aligned tables, busiest groups first."""
    columns = ["calls", "attempts", "fallbacks", "tokens in", "tokens out", "seconds"]
    lines: list[str] = []
    for title, groups in usage_totals(records).items():
        rows = [[title if title != "all" else "", *columns]]
        for key, totals in sorted(groups.items(), key=lambda item: (-item[1].calls, item[0])):
            usage = totals.usage
            rows.append([
                key,
                str(totals.calls),
                str(totals.attempts),
                str(totals.fallbacks),
                _cell(usage.tokens_in),
                _cell(usage.tokens_out),
                _cell(usage.seconds, 2),
            ])
        widths = [max(len(row[i]) for row in rows) for i in range(len(columns) + 1)]
        for row in rows:
            cells = [row[0].ljust(widths[0])] + [cell.rjust(width) for cell, width in zip(row[1:], widths[1:])]
            lines.append("  ".join(cells).rstrip())
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
