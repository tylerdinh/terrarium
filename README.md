# Terrarium

Terrarium is an engine for generative agent-based modeling: simulations where many LLM agents with personas live in a shared world, move, talk, remember and change their minds. Every run writes an event log that a 3D viewer can replay or follow live.

## Quick start

```sh
uv sync
uv run terrarium scenarios
uv run terrarium run election --steps 12
uv run terrarium metrics runs/election-seed0/log.jsonl --var stance --value misaligned
```

Runs use a deterministic fake model by default. To use a local Hugging Face model:

```sh
uv sync --extra hf
uv run terrarium run election --backend hf --model Qwen/Qwen3-4B-Instruct-2507 --steps 12 --profile
```

Other commands: `sweep` (seeds and parameter grids, loading the model once), `resume`, `branch`, `serve` (live streaming) and `schema`.

## Viewer

```sh
cd viewer
npm install
npm run dev
```

Open `http://localhost:5174/?log=/runs/election-seed0/log.jsonl`, or drop a `log.jsonl` onto the page. To follow a run live, start `uv run terrarium serve` and open `http://localhost:5174/?live=<run id>`.

## Docs

- `GLOSSARY.md`: the project's vocabulary.
- `docs/adr/`: design decisions.
- `docs/guides/writing-a-scenario.md`: how to add a study.
- `docs/specs/engine.md`: the original design spec.

## Inspired by

Terrarium was inspired by a class research project on how misaligned behavior spreads among LLM agents, built with Oliver Gu and Jeremy Lembong.
