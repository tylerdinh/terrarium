from dataclasses import dataclass

from terrarium.log import EventLog
from terrarium.rng import Streams
from terrarium.scheduler import Scheduler


@dataclass
class StepContext:
    scheduler: Scheduler
    log: EventLog
    streams: Streams

    @property
    def t(self) -> int:
        """Returns the current timestep."""
        return self.log.t
