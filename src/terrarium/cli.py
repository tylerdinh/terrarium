import argparse
import asyncio
import itertools
import json
import sys
from pathlib import Path
from typing import Any

from terrarium.backends import Backend, Budgeted, Profiled, make_backend
from terrarium.events import json_schema
from terrarium.live import serve_runs
from terrarium.log import read_log
from terrarium.metrics import area_under_curve, share_series
from terrarium.scenario import all_scenarios
from terrarium.simulation import Simulation, run_id_for


def parse_value(raw: str) -> Any:
    """Reads a command-line value as JSON when possible, otherwise as a string."""
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return raw


def parse_assignment(text: str) -> tuple[str, Any]:
    """Parses a `name=value` argument.

    Args:
        text: The assignment from the command line.

    Returns:
        The name and the value, read as JSON when possible.

    Raises:
        argparse.ArgumentTypeError: If there is no `=`.
    """
    name, separator, raw = text.partition("=")
    if not separator or not name:
        raise argparse.ArgumentTypeError(f"expected name=value, got {text!r}")
    return name, parse_value(raw)


def parse_variation(text: str) -> tuple[str, list[Any]]:
    """Parses a `name=v1,v2,...` sweep axis."""
    name, separator, raw = text.partition("=")
    if not separator or not name:
        raise argparse.ArgumentTypeError(f"expected name=v1,v2, got {text!r}")
    return name, [parse_value(part) for part in raw.split(",")]


def parse_seeds(text: str) -> list[int]:
    """Parses seeds as `a:b` (a up to but not including b) or a comma-separated list."""
    if ":" in text:
        start, end = text.split(":", 1)
        return list(range(int(start), int(end)))
    return [int(part) for part in text.split(",")]


def add_backend_arguments(parser: argparse.ArgumentParser) -> None:
    """Adds the options shared by every command that runs simulations."""
    parser.add_argument("--steps", type=int, default=10)
    parser.add_argument("--set", dest="params", type=parse_assignment, action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("--backend", default="fake", help="fake or hf")
    parser.add_argument("--model", help="model id or path for the hf backend")
    parser.add_argument("--backend-option", dest="backend_options", type=parse_assignment, action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("--batch-size", type=int, default=0)
    parser.add_argument("--budget", type=int, help="stop after this many model requests")
    parser.add_argument("--profile", action="store_true", help="print time spent per kind of request")
    parser.add_argument("--snapshot-every", type=int, default=5, help="steps between snapshots; 0 disables them")
    parser.add_argument("--out", type=Path, default=Path("runs"))


def build_parser() -> argparse.ArgumentParser:
    """Builds the command-line parser."""
    parser = argparse.ArgumentParser(prog="terrarium", description="Run generative agent-based simulations.")
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="run a scenario and write its event log")
    run.add_argument("scenario")
    run.add_argument("--seed", type=int, default=0)
    add_backend_arguments(run)

    sweep = commands.add_parser("sweep", help="run a scenario over seeds and parameter values, loading the model once")
    sweep.add_argument("scenario")
    sweep.add_argument("--seeds", type=parse_seeds, default=[0], help="a:b or a,b,c")
    sweep.add_argument("--vary", type=parse_variation, action="append", default=[], metavar="NAME=V1,V2")
    add_backend_arguments(sweep)

    resume = commands.add_parser("resume", help="continue a stopped run from its last snapshot")
    resume.add_argument("run", type=Path, help="the run's folder")
    add_backend_arguments(resume)

    branch = commands.add_parser("branch", help="start a new run from a snapshot of another run, with changed settings")
    branch.add_argument("run", type=Path, help="the parent run's folder")
    branch.add_argument("--at", type=int, required=True, help="the step whose snapshot to start from")
    branch.add_argument("--name", help="the new run's id; defaults to <parent>-branch<step>")
    add_backend_arguments(branch)

    serve = commands.add_parser("serve", help="stream run logs over WebSocket for live viewing")
    serve.add_argument("--runs", type=Path, default=Path("runs"))
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8765)

    schema = commands.add_parser("schema", help="print the JSON Schema of log records")
    schema.add_argument("--out", type=Path)

    commands.add_parser("scenarios", help="list the available scenarios")

    metrics = commands.add_parser("metrics", help="print the share of entities in a state over time, from a log")
    metrics.add_argument("log", type=Path)
    metrics.add_argument("--var", dest="variable", required=True)
    metrics.add_argument("--value", required=True)
    return parser


def build_backend(args: argparse.Namespace) -> tuple[Backend, Profiled | None]:
    """Creates the backend the arguments ask for, with any budget and profiling wrappers.

    Returns:
        The backend to use and, when profiling, the profiler wrapping it.
    """
    options = dict(args.backend_options)
    if args.model:
        options["model"] = args.model
    backend: Backend = make_backend(args.backend, **options)
    profiler = None
    if args.profile:
        profiler = Profiled(backend)
        backend = profiler
    if args.budget:
        backend = Budgeted(backend, args.budget)
    return backend, profiler


def main(argv: list[str] | None = None) -> int:
    """Runs the command line, reporting expected failures as one-line errors.

    Args:
        argv: Arguments without the program name; defaults to sys.argv.

    Returns:
        The process exit code.
    """
    try:
        return dispatch(argv)
    except (FileNotFoundError, KeyError, ValueError) as error:
        message = error.args[0] if error.args else str(error)
        print(f"terrarium: {message}", file=sys.stderr)
        return 2


def dispatch(argv: list[str] | None) -> int:
    """Parses the arguments and runs the chosen command."""
    args = build_parser().parse_args(argv)
    if args.command == "schema":
        text = json.dumps(json_schema(), indent=2) + "\n"
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        else:
            sys.stdout.write(text)
        return 0
    if args.command == "serve":
        try:
            asyncio.run(serve_runs(args.runs, args.host, args.port))
        except KeyboardInterrupt:
            pass
        return 0
    if args.command == "scenarios":
        for name, scenario in sorted(all_scenarios().items()):
            print(f"{name}\t{scenario.description}")
        return 0
    if args.command == "metrics":
        shares = share_series(read_log(args.log), args.variable, args.value)
        for t, share in enumerate(shares):
            print(f"{t}\t{share:.3f}")
        print(f"auc\t{area_under_curve(shares):.3f}")
        return 0
    backend, profiler = build_backend(args)
    if args.command in ("resume", "branch"):
        header = read_log(args.run / "log.jsonl")[0]
        params = {**header.config.get("params", {}), **dict(args.params)}
        steps = args.steps if "--steps" in (argv or sys.argv) else header.steps
        run_id = header.run_id if args.command == "resume" else args.name or f"{header.run_id}-branch{args.at}"
        simulation = Simulation(
            header.scenario,
            backend,
            seed=header.seed,
            steps=steps,
            params=params,
            out_dir=args.run.parent,
            batch_size=args.batch_size,
            run_id=run_id,
            snapshot_every=header.config.get("snapshot_every", args.snapshot_every),
        )
        if args.command == "resume":
            simulation.resume()
        else:
            simulation.branch_from(args.run, args.at)
        print(simulation.path)
        if profiler:
            print(profiler.report(), file=sys.stderr)
        return 0
    base = dict(args.params)
    if args.command == "run":
        runs = [(args.seed, base, None)]
    else:
        names = [name for name, _ in args.vary]
        runs = []
        for values in itertools.product(*[values for _, values in args.vary]):
            params = {**base, **dict(zip(names, values))}
            tag = "-".join(f"{name}{value}" for name, value in zip(names, values))
            for seed in args.seeds:
                run_id = run_id_for(args.scenario, seed) if not tag else f"{args.scenario}-{tag}-seed{seed}"
                runs.append((seed, params, run_id))
    for seed, params, run_id in runs:
        simulation = Simulation(
            args.scenario,
            backend,
            seed=seed,
            steps=args.steps,
            params=params,
            out_dir=args.out,
            batch_size=args.batch_size,
            run_id=run_id,
            snapshot_every=args.snapshot_every,
        )
        simulation.run()
        print(simulation.path, flush=True)
    if profiler:
        print(profiler.report(), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
