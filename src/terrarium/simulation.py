import json
from pathlib import Path
from typing import Any

from terrarium.backends.base import Backend, describe_backend
from terrarium.context import StepContext
from terrarium.events import (
    SCHEMA_VERSION,
    EntitySpawned,
    Event,
    RunEnded,
    RunHeader,
    SnapshotTaken,
    StepEnded,
    StepStarted,
)
from terrarium.log import EventLog, read_log
from terrarium.rng import Streams
from terrarium.scenario import World, get_scenario
from terrarium.scheduler import Scheduler


def run_id_for(scenario: str, seed: int) -> str:
    """Returns the deterministic run id for a scenario and seed."""
    return f"{scenario}-seed{seed}"


class Simulation:

    def __init__(
        self,
        scenario: str,
        backend: Backend,
        seed: int = 0,
        steps: int = 10,
        params: dict[str, Any] | None = None,
        out_dir: Path | None = None,
        batch_size: int = 0,
        max_attempts: int = 3,
        run_id: str | None = None,
        snapshot_every: int = 5,
    ):
        """Prepares a run of a scenario.

        Args:
            scenario: Name of a registered scenario.
            backend: The model backend.
            seed: The run seed; it controls every random choice.
            steps: Number of timesteps.
            params: Scenario parameters; unknown names are rejected.
            out_dir: Folder that receives one sub-folder per run, or None to keep the log in memory.
            batch_size: Most requests per backend call; 0 means no limit. It never changes results.
            max_attempts: Attempts per model request before its fallback is used.
            run_id: Name of the run and its folder; defaults to the scenario and seed.
            snapshot_every: Write a full snapshot after every this many steps; 0 disables snapshots.
        """
        self.scenario = get_scenario(scenario)
        self.params = self.scenario.params_type(**(params or {}))
        self.backend = backend
        self.seed = seed
        self.steps = steps
        self.run_id = run_id or run_id_for(self.scenario.name, seed)
        self.folder = out_dir / self.run_id if out_dir is not None else None
        self.path = self.folder / "log.jsonl" if self.folder is not None else None
        self.batch_size = batch_size
        self.max_attempts = max_attempts
        self.snapshot_every = snapshot_every
        self.parent: dict[str, Any] | None = None

    def header(self, world: World) -> RunHeader:
        """Builds the run header for this run and its world."""
        return RunHeader(
            run_id=self.run_id,
            scenario=self.scenario.name,
            seed=self.seed,
            steps=self.steps,
            backend=self.backend.name,
            config={
                "params": self.params.model_dump(),
                "snapshot_every": self.snapshot_every,
                "backend": describe_backend(self.backend),
            },
            world=world.game_master.space.describe(),
            view=self.scenario.view,
            parent=self.parent,
            clock=world.clock.spec() if world.clock is not None else None,
        )

    def run(self) -> EventLog:
        """Runs every timestep from the start and writes the log as it goes.

        Returns:
            The finished log.
        """
        streams = Streams(self.seed)
        world = self.scenario.build(self.params, streams)
        log = EventLog(self.path)
        log.write_header(self.header(world))
        context = self._context(world, log, streams)
        try:
            for entity in world.entities:
                log.emit(EntitySpawned, actor=entity.id, entity=entity.describe())
            world.game_master.start(world.entities, context)
            self._loop(world, context, 0)
        finally:
            log.close()
        return log

    def resume(self) -> EventLog:
        """Continues a crashed or stopped run from its last snapshot, dropping everything logged after it.

        Returns:
            The finished log.

        Raises:
            FileNotFoundError: If the run has no snapshot.
        """
        records = read_log(self.path)
        snapshot = self._last_snapshot(records)
        return self._continue(records, snapshot, records[0])

    def branch_from(self, parent_folder: Path, step: int) -> EventLog:
        """Starts this run as a branch of another run, from the snapshot taken after a step.

        The branch copies the parent's log up to that snapshot, then continues with this
        run's settings. Its header records the parent run and step.

        Args:
            parent_folder: The parent run's folder.
            step: The 1-based step whose snapshot to branch from.

        Returns:
            The finished log.

        Raises:
            FileNotFoundError: If the parent has no snapshot after that step.
        """
        records = read_log(parent_folder / "log.jsonl")
        snapshots = [r for r in records if isinstance(r, SnapshotTaken) and r.t == step - 1]
        if not snapshots:
            available = sorted({r.t + 1 for r in records if isinstance(r, SnapshotTaken)})
            raise FileNotFoundError(f"no snapshot after step {step}; snapshots exist after steps {available}")
        parent_header = records[0]
        self.parent = {"run_id": parent_header.run_id, "step": step}
        self.seed = parent_header.seed
        return self._continue(records, snapshots[0], None, parent_folder)

    def _continue(
        self,
        records: list[RunHeader | Event],
        snapshot: SnapshotTaken,
        header: RunHeader | None,
        source: Path | None = None,
    ) -> EventLog:
        """Rebuilds the world, restores the snapshot, and runs the remaining steps."""
        streams = Streams(self.seed)
        world = self.scenario.build(self.params, streams)
        snapshot_path = (source or self.folder) / snapshot.file
        state = json.loads(snapshot_path.read_text(encoding="utf-8"))
        streams.set_state(state["streams"])
        for entity in world.entities:
            entity.set_state(state["entities"][entity.id])
        world.game_master.set_state(state["game_master"])
        for shared, shared_state in zip(world.shared, state["shared"], strict=True):
            shared.set_state(shared_state)
        kept = [r for r in records[1:] if isinstance(r, Event) and r.seq <= snapshot.seq]
        log = EventLog.continue_from(self.path, [header or self.header(world), *kept])
        if source is not None and self.folder is not None:
            copy = self.folder / snapshot.file
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_text(json.dumps(state), encoding="utf-8")
        context = self._context(world, log, streams)
        try:
            self._loop(world, context, snapshot.t + 1)
        finally:
            log.close()
        return log

    def _context(self, world: World, log: EventLog, streams: Streams) -> StepContext:
        """Connects entities to the log and creates the step context."""
        for entity in world.entities:
            entity.log = log
        scheduler = Scheduler(self.backend, log, self.seed, self.max_attempts, self.batch_size)
        return StepContext(scheduler, log, streams, game_master=world.game_master, clock=world.clock)

    def _loop(self, world: World, context: StepContext, start: int) -> None:
        """Runs steps from start to the end, snapshotting on schedule, then logs the end of the run."""
        log = context.log
        completed = start
        for t in range(start, self.steps):
            log.t = t
            log.emit(StepStarted)
            world.game_master.step(world.entities, context)
            world.game_master.commit(world.entities, context)
            log.emit(StepEnded)
            completed = t + 1
            if world.game_master.finished:
                break
            if self.snapshot_every and (t + 1) % self.snapshot_every == 0 and t + 1 < self.steps:
                self._snapshot(world, context)
        log.emit(RunEnded, steps_completed=completed)

    def _snapshot(self, world: World, context: StepContext) -> None:
        """Writes the full state after the current step and logs where it is."""
        if self.folder is None:
            return
        name = f"snapshots/step-{context.t + 1:06d}.json"
        event = context.log.emit(SnapshotTaken, file=name)
        state = {
            "schema_version": SCHEMA_VERSION,
            "run_id": self.run_id,
            "t": context.t,
            "seq": event.seq,
            "streams": context.streams.get_state(),
            "entities": {entity.id: entity.get_state() for entity in world.entities},
            "game_master": world.game_master.get_state(),
            "shared": [shared.get_state() for shared in world.shared],
        }
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state), encoding="utf-8")

    def _last_snapshot(self, records: list[RunHeader | Event]) -> SnapshotTaken:
        """Returns the latest snapshot event whose file exists."""
        for record in reversed(records):
            if isinstance(record, SnapshotTaken) and self.folder is not None and (self.folder / record.file).exists():
                return record
        raise FileNotFoundError(f"{self.run_id} has no snapshot to resume from")
