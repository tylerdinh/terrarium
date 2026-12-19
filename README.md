# Terrarium

Terrarium is an engine for generative agent-based modeling: simulations where many LLM agents with personas live in a shared world, move, talk, remember and change their minds. Every run writes an event log that a 3D viewer can replay or follow live.

## Quick start

You need [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org). From the repository folder:

```sh
uv run terrarium
```

That's it. It simulates four demo runs, builds the viewer the first time, and opens it in your browser. Press Ctrl+C to stop.

## Running your own

```sh
uv run terrarium run election --watch          # run a simulation and watch it live
uv run terrarium view                          # open the latest run in the viewer
uv run terrarium scenarios                     # list scenarios
uv run terrarium run election --set world='"network"' --set agents=16 --watch
uv run terrarium run election --set mind='"rich"' --watch
uv run terrarium run clocktower --set players=10 --watch   # social deduction with hidden roles
uv run terrarium report runs/clocktower-seed0             # who won, and how well the town found the Demon
```

Runs use a deterministic fake model by default. To use a local Hugging Face model:

```sh
uv sync --extra hf
uv run terrarium run election --backend hf --model Qwen/Qwen3-4B-Instruct-2507 --steps 12 --watch
```

Other commands: `sweep` (seeds and parameter grids, loading the model once), `resume`, `branch`, `metrics`, `serve` (live streaming only) and `schema`.

In the viewer: Space plays and pauses, the arrow keys step, drag to orbit, scroll to zoom, and click an agent to follow it and see its details.

## Developing the viewer

```sh
cd viewer
npm install
npm run dev
```

Then open `http://localhost:5174/?log=/runs/<run id>/log.jsonl`.

## Docs

- `GLOSSARY.md`: the project's vocabulary.
- `docs/adr/`: design decisions.
- `docs/guides/writing-a-scenario.md`: how to add a study.
- `docs/specs/engine.md`: the original design spec.

## Inspired by

Terrarium was inspired by a class research project on how misaligned behavior spreads among LLM agents, built with Oliver Gu and Jeremy Lembong.
