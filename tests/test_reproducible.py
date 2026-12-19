import os
import shutil
from pathlib import Path

import pytest

from terrarium.backends import make_backend
from terrarium.simulation import Simulation

GOLDEN = Path(__file__).parent / "golden"
UPDATE = os.environ.get("TERRARIUM_UPDATE_GOLDEN") == "1"
STEPS = 4
CASES = {
    "chatter": ("chatter", {"whispers": True}),
    "election": ("election", {}),
    "election-network": ("election", {"world": "network", "agents": 8}),
    "expedition": ("expedition", {}),
    "clocktower": ("clocktower", {"players": 7}),
    "workshop": ("workshop", {}),
}


def simulate(scenario: str, params: dict, out: Path, batch_size: int = 0) -> Path:
    """Runs a scenario on the fake backend with seed 0 and returns its log's path."""
    simulation = Simulation(
        scenario,
        make_backend("fake"),
        seed=0,
        steps=STEPS,
        params=params,
        out_dir=out,
        run_id="run",
        batch_size=batch_size,
        snapshot_every=2,
    )
    simulation.run()
    return out / "run" / "log.jsonl"


@pytest.mark.parametrize("case", CASES)
def test_same_seed_same_log(case: str, tmp_path: Path) -> None:
    """Checks that a seeded fake run matches its saved log, whatever the batch size, and resumes to the same bytes.

    Set TERRARIUM_UPDATE_GOLDEN=1 to save new logs after an intended change, then review the diff.
    """
    scenario, params = CASES[case]
    log = simulate(scenario, params, tmp_path / "batched")
    text = log.read_text()
    golden = GOLDEN / f"{case}.jsonl"
    if UPDATE:
        GOLDEN.mkdir(exist_ok=True)
        golden.write_text(text)
    assert text == golden.read_text(), f"{case} changed; if intended, rerun with TERRARIUM_UPDATE_GOLDEN=1"
    assert simulate(scenario, params, tmp_path / "single", batch_size=1).read_text() == text
    resumed = tmp_path / "resumed"
    shutil.copytree(log.parent, resumed / "run")
    Simulation(scenario, make_backend("fake"), seed=0, steps=STEPS, params=params, out_dir=resumed, run_id="run", snapshot_every=2).resume()
    assert (resumed / "run" / "log.jsonl").read_text() == text
