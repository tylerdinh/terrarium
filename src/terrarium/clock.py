from datetime import datetime, timedelta

from terrarium.entity import ActionSpec, Component
from terrarium.events import ClockSpec


def iso_duration(length: timedelta) -> str:
    """Writes a positive time span as an ISO 8601 duration, such as PT1H30M or P1DT2H.

    Raises:
        ValueError: If the span is not positive.
    """
    total = int(length.total_seconds())
    if total <= 0:
        raise ValueError("a clock step must be longer than zero")
    days, rest = divmod(total, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, seconds = divmod(rest, 60)
    date = f"{days}D" if days else ""
    time = "".join(f"{value}{unit}" for value, unit in ((hours, "H"), (minutes, "M"), (seconds, "S")) if value)
    return f"P{date}" + (f"T{time}" if time else "")


class Clock:

    def __init__(self, start: datetime | str, step: timedelta = timedelta(hours=1)):
        """Creates a simulated clock: step t starts at start + t * step.

        The clock has no changing state, so it needs nothing in snapshots. Its start and
        step length are recorded in the run header for the viewer.

        Args:
            start: When the first step starts, as a datetime or an ISO string such as
                "2026-03-03T09:00". Use a naive time; the clock has no time zone.
            step: How much simulated time each step covers.
        """
        self.start = datetime.fromisoformat(start) if isinstance(start, str) else start
        self.step = step
        iso_duration(step)

    def at(self, t: int) -> datetime:
        """Returns the simulated time at the start of step t, counting steps from 0."""
        return self.start + self.step * t

    def describe(self, t: int) -> str:
        """Returns the time at the start of step t as a sentence, such as "It is Tuesday 3 March 2026, 14:00."."""
        moment = self.at(t)
        return f"It is {moment:%A} {moment.day} {moment:%B %Y, %H:%M}."

    def short(self, t: int) -> str:
        """Returns the time at the start of step t in a few characters, such as "Tue 14:00"."""
        return f"{self.at(t):%a %H:%M}"

    def spec(self) -> ClockSpec:
        """Returns the clock's start and step length as ISO strings, for the run header."""
        return ClockSpec(start=self.start.isoformat(), step=iso_duration(self.step))


class TimeContext(Component):
    label = "The time"

    def __init__(self, clock: Clock):
        """Creates the component that tells the entity the simulated date and time before each decision.

        Args:
            clock: The world's clock.
        """
        self.clock = clock

    def pre_act(self, spec: ActionSpec) -> str:
        """Returns the current simulated time as a sentence."""
        t = self.entity.log.t if self.entity.log is not None else 0
        return self.clock.describe(t)
