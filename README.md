# Terrarium

Terrarium is an engine for generative agent-based modeling: simulations where many LLM agents with personas live in a shared world, move, talk, remember and change their minds. Every run writes an event log that a 3D viewer can replay or follow live.

## Quick start

You need [uv](https://docs.astral.sh/uv/) and [Node.js](https://nodejs.org). From the repository folder:

```sh
uv run terrarium
```

That's it. It simulates five demo runs, builds the viewer the first time, and opens it in your browser. Press Ctrl+C to stop.

## Running your own

```sh
uv run terrarium run election --watch          # run a simulation and watch it live
uv run terrarium view                          # open the latest run in the viewer
uv run terrarium scenarios                     # list scenarios
uv run terrarium run election --set world='"network"' --set agents=16 --watch
uv run terrarium run election --set mind='"rich"' --watch
uv run terrarium run clocktower --set players=10 --watch   # social deduction with hidden roles
uv run terrarium run chatter --set turns=6 --set order=random --set allow_pass=true --set end_when_all_pass=true --watch
uv run terrarium report runs/clocktower-seed0             # who won, and how well the town found the Demon
uv run terrarium run workshop --steps 8 --watch            # a team on a clock using tools, channels and stand-ups
```

Beyond moving and talking, agents can use typed tools that change the world in code, send messages in channels and direct messages, and live on a simulated clock; group discussions can let speakers pass. In chatter, election and clocktower, `--set order=random`, `allow_pass=true` and `end_when_all_pass=true` change how conversations take turns, and `turns` (or `talk_rounds` in clocktower) sets how many rounds they can run. When a reply mostly copies a line already said that step, the speaker is asked once more; `avoid_repeats=false` turns that off. `docs/guides/writing-a-scenario.md` shows how.

Runs use a deterministic fake model by default. To use a local Hugging Face model:

```sh
uv sync --extra hf
uv run terrarium run election --backend hf --model Qwen/Qwen3-4B-Instruct-2507 --steps 12 --watch
```

To use any server that speaks the OpenAI Chat Completions API (vLLM, Ollama, LM Studio, llama.cpp server, OpenRouter, OpenAI, or Anthropic's OpenAI-compatible endpoint):

```sh
uv run terrarium run election --backend openai --model gpt-5.5-mini                  # key from OPENAI_API_KEY
uv run terrarium run election --backend openai --model qwen3:8b --backend-option base_url=http://localhost:11434/v1
```

Its options, set with `--backend-option NAME=VALUE`, are `base_url`, `api_key_env` (the variable holding the key), `temperature`, `max_concurrency`, `timeout`, `extra_body` (JSON merged into every request) and `embedding_model`.

To give some agents a different model, add `--backend-for PATTERN=SPEC` once per rule. PATTERN is a glob on the request's owner (an entity id like `a3`, or a key like `resolve:a3`), or `purpose:GLOB` for a kind of request (`purpose:probe:*`). SPEC is `NAME[:MODEL][@BASE_URL][,OPTION=VALUE...]`. The first matching rule wins; everything else uses `--backend`, which is also the only backend `--backend-option` applies to.

```sh
uv run terrarium run clocktower --backend hf --model Qwen/Qwen3-4B-Instruct-2507 \
  --backend-for 'a[0-3]=openai:gpt-5.5-mini' \
  --backend-for 'purpose:vote=openai:qwen3:8b@http://localhost:11434/v1'
uv run terrarium usage runs/clocktower-seed0    # calls, tokens and seconds by backend, purpose and entity
```

Other commands: `sweep` (seeds and parameter grids, loading the model once), `resume`, `branch`, `metrics`, `usage`, `serve` (live streaming only) and `schema`.

In the viewer: Space plays and pauses, the arrow keys step, drag to orbit, scroll to zoom, and click an agent to follow it and see its details.

## Checking the engine

```sh
uv run pytest
```

This runs every scenario on the fake model and checks that the same seed still gives byte-for-byte the same log as the saved one in `tests/golden/`, at any batch size and after resuming from a snapshot. When a change is meant to alter runs, save new logs with `TERRARIUM_UPDATE_GOLDEN=1 uv run pytest` and review the diff.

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
