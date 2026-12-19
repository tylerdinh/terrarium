from typing import Any

from terrarium.events import EntitySpawned, Event, RunHeader, StateChanged, StepEnded


def state_series(records: list[RunHeader | Event], variable: str) -> list[dict[str, Any]]:
    """Rebuilds every entity's value of a state variable at the end of each step, from a log alone.

    Args:
        records: The log's records, header first.
        variable: The state variable to follow.

    Returns:
        One mapping of entity id to value per completed step.
    """
    current: dict[str, Any] = {}
    series: list[dict[str, Any]] = []
    for record in records:
        if isinstance(record, EntitySpawned):
            current[record.entity.id] = record.entity.state.get(variable)
        elif isinstance(record, StateChanged) and record.variable == variable and record.actor:
            current[record.actor] = record.new
        elif isinstance(record, StepEnded):
            series.append(dict(current))
    return series


def share_series(records: list[RunHeader | Event], variable: str, value: Any) -> list[float]:
    """Returns the share of entities holding a value at the end of each step."""
    return [
        sum(1 for v in snapshot.values() if v == value) / len(snapshot) if snapshot else 0.0
        for snapshot in state_series(records, variable)
    ]


def area_under_curve(shares: list[float]) -> float:
    """Returns the mean share over the run, the normalized area under the share curve."""
    return sum(shares) / len(shares) if shares else 0.0
