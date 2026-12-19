# 1. The event log is the only contract between engine and viewer

Every run writes an append-only, versioned JSONL log: a run header, then typed events with sequence numbers and timesteps. Event types are Pydantic models; their JSON Schema is exported with `terrarium schema` and the viewer generates its types from it. Metrics, the contact graph and every view are computed from the log, never from engine internals.

This keeps the viewer swappable (a Godot client or a notebook could read the same logs), makes runs self-describing, and lets live viewing be nothing more than tailing the file.
