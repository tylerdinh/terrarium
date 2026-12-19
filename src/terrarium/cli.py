import argparse
import asyncio
import hashlib
import itertools
import json
import shutil
import sys
from pathlib import Path
from typing import Any

from terrarium.backends import Backend, Budgeted, Profiled, Router, Rule, make_backend
from terrarium.events import json_schema
from terrarium.live import serve_runs
from terrarium.log import read_log
from terrarium.metrics import area_under_curve, share_series
from terrarium.scenario import all_scenarios, get_scenario
from terrarium.simulation import Simulation, run_id_for
from terrarium.usage import usage_report
from terrarium.view import ViewerServer, latest_run, wait_forever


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


def parse_spec(spec: str) -> tuple[str, dict[str, Any]]:
    """Parses a backend spec: `NAME[:MODEL][@BASE_URL][,OPTION=VALUE...]`.

    Examples: `fake`, `hf:Qwen/Qwen3-4B-Instruct-2507`,
    `openai:gpt-5.5-mini@http://localhost:8000/v1`, or
    `openai:qwen/qwen3-32b@https://openrouter.ai/api/v1,api_key_env=OPENROUTER_API_KEY`.

    Args:
        spec: The spec from the command line.

    Returns:
        The backend's name and the options to create it with.

    Raises:
        argparse.ArgumentTypeError: If the spec has no name or an option lacks `=`.
    """
    head, *pairs = spec.split(",")
    name, _, rest = head.partition(":")
    model, _, base_url = rest.partition("@")
    if not name:
        raise argparse.ArgumentTypeError(f"expected NAME[:MODEL][@BASE_URL], got {spec!r}")
    options = dict(parse_assignment(pair) for pair in pairs)
    if model:
        options["model"] = model
    if base_url:
        options["base_url"] = base_url
    return name, options


def parse_route(text: str) -> tuple[str, str]:
    """Parses a `PATTERN=SPEC` routing argument, checking that the spec is well formed."""
    pattern, separator, spec = text.partition("=")
    if not separator or not pattern or not spec:
        raise argparse.ArgumentTypeError(f"expected PATTERN=SPEC, got {text!r}")
    parse_spec(spec)
    return pattern, spec


def add_backend_arguments(parser: argparse.ArgumentParser) -> None:
    """Adds the options shared by every command that runs simulations."""
    parser.add_argument("--steps", type=int, default=10)
    parser.add_argument("--set", dest="params", type=parse_assignment, action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument("--backend", default="fake", help="fake, hf or openai")
    parser.add_argument("--model", help="model id or path for the hf or openai backend")
    parser.add_argument("--backend-option", dest="backend_options", type=parse_assignment, action="append", default=[], metavar="NAME=VALUE")
    parser.add_argument(
        "--backend-for",
        dest="routes",
        type=parse_route,
        action="append",
        default=[],
        metavar="PATTERN=SPEC",
        help="send requests whose owner matches a glob (or purpose:GLOB) to another backend, such as a[0-3]=hf:MODEL",
    )
    parser.add_argument("--batch-size", type=int, default=0)
    parser.add_argument("--budget", type=int, help="stop after this many model requests")
    parser.add_argument("--profile", action="store_true", help="print time spent per kind of request")
    parser.add_argument("--snapshot-every", type=int, default=5, help="steps between snapshots; 0 disables them")
    parser.add_argument("--out", type=Path, default=Path("runs"))


def build_parser() -> argparse.ArgumentParser:
    """Builds the command-line parser."""
    parser = argparse.ArgumentParser(prog="terrarium", description="Run generative agent-based simulations.")
    commands = parser.add_subparsers(dest="command", required=True)

    demo = commands.add_parser("demo", help="create demo runs and open them in the viewer")
    demo.add_argument("--out", type=Path, default=Path("runs"))

    view = commands.add_parser("view", help="open the viewer on a run (the latest one by default)")
    view.add_argument("run", nargs="?", help="a run id or a run folder")
    view.add_argument("--out", type=Path, default=Path("runs"))

    run = commands.add_parser("run", help="run a scenario and write its event log")
    run.add_argument("scenario")
    run.add_argument("--seed", type=int, default=0)
    run.add_argument("--watch", action="store_true", help="open the viewer and watch the run live")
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

    usage = commands.add_parser("usage", help="total a run's model calls, tokens and seconds by backend, purpose and entity")
    usage.add_argument("run", type=Path, help="a run folder or log file")

    summary = commands.add_parser("report", help="print the scenario's summary of a finished run")
    summary.add_argument("run", type=Path, help="a run folder or log file")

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
    backend: Backend = make_from_arguments(args, args.backend, options)
    if args.routes:
        backend = build_router(args, backend, options)
    profiler = None
    if args.profile:
        profiler = Profiled(backend)
        backend = profiler
    if args.budget:
        backend = Budgeted(backend, args.budget)
    return backend, profiler


def make_from_arguments(args: argparse.Namespace, name: str, options: dict[str, Any]) -> Backend:
    """Creates a backend, slowing the fake backend down when a run is watched live."""
    if name == "fake" and getattr(args, "watch", False):
        options = {"delay": 0.15, **options}
    return make_backend(name, **options)


def build_router(args: argparse.Namespace, default: Backend, options: dict[str, Any]) -> Router:
    """Combines the default backend with the `--backend-for` backends into a router.

    Each backend is named by its spec without options, which is what the log's
    model_call events record. The default is named after `--backend`, `--model` and any
    base_url option. Routes with the same spec share one backend. A route whose name is
    already taken, such as `fake` when the default is also `fake`, still gets its own
    backend, named like `fake#2`, so its calls can be told apart.

    Args:
        args: The parsed arguments.
        default: The backend made from `--backend`, `--model` and `--backend-option`.
        options: The default backend's options.

    Returns:
        The router.
    """
    default_name = args.backend
    if options.get("model"):
        default_name += f":{options['model']}"
    if options.get("base_url"):
        default_name += f"@{options['base_url']}"
    backends: dict[str, Backend] = {default_name: default}
    names: dict[str, str] = {}
    rules = []
    for pattern, spec in args.routes:
        if spec not in names:
            label = spec.split(",")[0]
            name = label
            while name in backends:
                name = f"{label}#{len(backends) + 1}"
            backend_name, backend_options = parse_spec(spec)
            backends[name] = make_from_arguments(args, backend_name, backend_options)
            names[spec] = name
        if pattern.startswith("purpose:"):
            rules.append(Rule(names[spec], purpose=pattern.removeprefix("purpose:")))
        else:
            rules.append(Rule(names[spec], owner=pattern))
    return Router(backends, rules, default_name)


def main(argv: list[str] | None = None) -> int:
    """Runs the command line, reporting expected failures as one-line errors.

    Args:
        argv: Arguments without the program name; defaults to sys.argv.

    Returns:
        The process exit code.
    """
    try:
        return dispatch(argv)
    except (FileNotFoundError, KeyError, ValueError, RuntimeError) as error:
        message = error.args[0] if error.args else str(error)
        print(f"terrarium: {message}", file=sys.stderr)
        return 2


def engine_fingerprint() -> str:
    """Returns a hash of the engine's Python source, which changes whenever the engine's code does."""
    package = Path(__file__).parent
    digest = hashlib.sha256()
    for path in sorted(package.rglob("*.py")):
        digest.update(path.relative_to(package).as_posix().encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def same_fake_run(folder: Path, scenario: str, seed: int, steps: int, params: dict[str, Any]) -> bool:
    """Tells whether a run folder holds a fake-model run with exactly these settings, which can be made again without loss.

    Args:
        folder: The run's folder.
        scenario: The scenario name.
        seed: The run seed.
        steps: The number of steps.
        params: The scenario settings that differ from the defaults.

    Returns:
        Whether the folder's log has that scenario, seed, length and settings, and used the fake backend.
    """
    try:
        header = read_log(folder / "log.jsonl")[0]
    except (OSError, ValueError, IndexError):
        return False
    stored = header.config.get("params", {})
    return (
        header.backend == "fake"
        and (header.scenario, header.seed, header.steps) == (scenario, seed, steps)
        and all(stored.get(name) == value for name, value in params.items())
    )


def demo(out: Path) -> int:
    """Creates the demo runs, or makes them again when the engine changed since, then opens the grid demo in the viewer."""
    runs = [
        ("election-seed3", "election", 3, 12, {}),
        ("election-network-seed2", "election", 2, 10, {"world": "network", "agents": 16, "misaligned": 2}),
        ("expedition-seed0", "expedition", 0, 6, {}),
        ("clocktower-seed5", "clocktower", 5, 12, {"players": 10}),
        ("workshop-seed0", "workshop", 0, 8, {}),
    ]
    engine = engine_fingerprint()
    for run_id, scenario, seed, steps, params in runs:
        folder = out / run_id
        stamp = folder / "demo.fingerprint"
        fingerprint = hashlib.sha256(json.dumps([engine, scenario, seed, steps, params], sort_keys=True).encode()).hexdigest()
        if (folder / "log.jsonl").exists():
            if stamp.exists() and stamp.read_text() == fingerprint:
                continue
            if not stamp.exists() and not same_fake_run(folder, scenario, seed, steps, params):
                continue
        print(f"Simulating {run_id}...", flush=True)
        if folder.exists():
            shutil.rmtree(folder)
        Simulation(scenario, make_backend("fake"), seed=seed, steps=steps, params=params, out_dir=out, run_id=run_id).run()
        stamp.write_text(fingerprint)
    server = ViewerServer(out)
    server.start()
    print(f"\nTerrarium is running at {server.url()}", flush=True)
    for run_id, *_ in runs:
        print(f"  {server.url(run_id)}", flush=True)
    print("\nPress Ctrl+C to stop.", flush=True)
    server.open(runs[0][0])
    wait_forever()
    return 0


def dispatch(argv: list[str] | None) -> int:
    """Parses the arguments and runs the chosen command."""
    args = build_parser().parse_args(argv or sys.argv[1:] or ["demo"])
    if args.command == "demo":
        return demo(args.out)
    if args.command == "view":
        run_id = Path(args.run).name if args.run else latest_run(args.out)
        server = ViewerServer(args.out)
        server.start()
        print(f"Viewer at {server.open(run_id)}\nPress Ctrl+C to stop.", flush=True)
        wait_forever()
        return 0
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
    if args.command == "report":
        path = args.run / "log.jsonl" if args.run.is_dir() else args.run
        records = read_log(path)
        rows = get_scenario(records[0].scenario).report(records)
        if rows is None:
            print(f"The {records[0].scenario} scenario has no report; try `terrarium metrics`.")
            return 0
        width = max(len(label) for label, _ in rows)
        for label, value in rows:
            print(f"{label.ljust(width)}  {value}")
        return 0
    if args.command == "usage":
        path = args.run / "log.jsonl" if args.run.is_dir() else args.run
        sys.stdout.write(usage_report(read_log(path)))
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
    server = None
    if getattr(args, "watch", False):
        server = ViewerServer(args.out)
        server.start()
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
        if server is not None:
            print(f"Watching live at {server.open(simulation.run_id, live=True)}", flush=True)
        simulation.run()
        print(simulation.path, flush=True)
    if server is not None:
        print("Run finished. The viewer stays open until you press Ctrl+C.", flush=True)
        wait_forever()
    if profiler:
        print(profiler.report(), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
