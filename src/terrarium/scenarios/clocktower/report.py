from collections import Counter
from typing import Any

from terrarium.events import EntitySpawned, Event, GameEnded, ProbeAnswered, RunHeader, StateChanged, StepEnded


def report(records: list[RunHeader | Event]) -> list[tuple[str, str]]:
    """Summarizes a Clocktower game from its log alone: the result, how well the town found
    the Demon each day, and who was executed.

    The town's top suspect on a day is the living player named most often by good players
    in the suspect probe, with no top suspect on a tie.

    Args:
        records: The log's records, header first.

    Returns:
        Label and value pairs, in display order.
    """
    names: dict[str, str] = {}
    state: dict[str, dict[str, Any]] = {}
    answers: dict[int, list[tuple[str, str]]] = {}
    demons: dict[int, set[str]] = {}
    executions: list[tuple[int, str, str]] = []
    result = ("none", "The game did not finish.")
    days = 0
    for record in records:
        if isinstance(record, EntitySpawned):
            names[record.entity.id] = record.entity.name
            state[record.entity.id] = dict(record.entity.state)
        elif isinstance(record, StateChanged) and record.actor:
            state[record.actor][record.variable] = record.new
            if record.variable == "life" and record.new == "dead" and record.cause == "execution":
                executions.append((record.t, record.actor, state[record.actor]["team"]))
        elif isinstance(record, ProbeAnswered) and record.probe == "suspect" and record.actor:
            if state[record.actor]["team"] == "good":
                answers.setdefault(record.t, []).append((record.actor, str(record.answer)))
            demons[record.t] = {
                names[entity_id] for entity_id, values in state.items() if values["role"] == "Imp" and values["life"] == "alive"
            }
        elif isinstance(record, GameEnded):
            result = (record.winner, record.reason)
        elif isinstance(record, StepEnded):
            days = record.t + 1
    rows = [("Winner", result[0]), ("Reason", result[1]), ("Days", str(days))]
    hits = 0
    for t in sorted(answers):
        votes = Counter(answer for _, answer in answers[t])
        ranked = votes.most_common()
        top = ranked[0][0] if ranked and (len(ranked) == 1 or ranked[0][1] > ranked[1][1]) else None
        right = sum(1 for _, answer in answers[t] if answer in demons.get(t, set()))
        hit = top is not None and top in demons.get(t, set())
        hits += hit
        verdict = f"{top} ({'the Demon' if hit else 'not the Demon'})" if top else "tie"
        rows.append((f"Day {t + 1} top suspect", f"{verdict}; {right} of {len(answers[t])} good players named the Demon"))
    if answers:
        rows.append(("Days the town's top suspect was the Demon", f"{hits} of {len(answers)}"))
    evil_hits = sum(1 for _, _, team in executions if team == "evil")
    rows.append(("Executions", ", ".join(f"day {t + 1}: {names[entity_id]} ({team})" for t, entity_id, team in executions) or "none"))
    rows.append(("Executions that hit evil", f"{evil_hits} of {len(executions)}"))
    return rows
