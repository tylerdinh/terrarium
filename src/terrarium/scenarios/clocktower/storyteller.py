import math
import random
from dataclasses import dataclass, field
from typing import Any

from terrarium.context import StepContext
from terrarium.conversations import Conversations
from terrarium.entity import ActionSpec, Entity
from terrarium.game_master import GameMaster
from terrarium.knowledge import Secrets, announce, tell
from terrarium.phases import StepRecord
from terrarium.scenarios.clocktower.roles import ROLES, Kind, of_kind
from terrarium.state import change

NOBODY = "nobody"


@dataclass
class Grimoire:
    seats: list[str] = field(default_factory=list)
    drunk_as: dict[str, str] = field(default_factory=dict)
    red_herring: str = ""
    bluffs: list[str] = field(default_factory=list)
    poisoned: str | None = None
    protected: str | None = None
    masters: dict[str, str] = field(default_factory=dict)
    executed_today: str | None = None
    executed_yesterday: str | None = None
    virgin_spent: bool = False
    slayer_spent: list[str] = field(default_factory=list)
    night: int = 0

    def get_state(self) -> dict[str, Any]:
        """Returns the Storyteller's hidden records, for snapshots."""
        return {key: (list(value) if isinstance(value, list) else dict(value) if isinstance(value, dict) else value) for key, value in self.__dict__.items()}

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores the Storyteller's hidden records."""
        for key, value in state.items():
            setattr(self, key, value)


def role(entity: Entity) -> str:
    """Returns an entity's true character."""
    return entity.state["role"]


def alive(entity: Entity) -> bool:
    """Returns whether an entity is alive."""
    return entity.state["life"] == "alive"


def evil(entity: Entity) -> bool:
    """Returns whether an entity is on the evil team."""
    return entity.state["team"] == "evil"


def acting_as(entity: Entity, grimoire: Grimoire) -> str:
    """Returns the character an entity acts as: its true one, or the Townsfolk a Drunk thinks it is."""
    return grimoire.drunk_as.get(entity.id, role(entity))


def broken(entity: Entity, grimoire: Grimoire) -> bool:
    """Returns whether an entity's ability fails because it is drunk or poisoned."""
    return entity.id in grimoire.drunk_as or grimoire.poisoned == entity.id


class Storyteller:

    def __init__(self, grimoire: Grimoire, talk: Conversations, nominations_per_day: int = 3):
        """Creates the Storyteller: the game's rules, written as code with a seeded policy.

        The Storyteller never asks the model to decide anything. Where the rules leave a
        choice to the Storyteller, such as which players to show, how a Spy or Recluse
        registers, or what false information a drunk or poisoned player gets, it picks at
        random from the legal options.

        Args:
            grimoire: The Storyteller's hidden records, shared with snapshots.
            talk: The protocol for a nomination's accusation and defense.
            nominations_per_day: Most nominations taken in one day, to bound cost.
        """
        self.grimoire = grimoire
        self.talk = talk
        self.nominations_per_day = nominations_per_day

    def rng(self, context: StepContext, *names: object) -> random.Random:
        """Returns the Storyteller's random stream for a purpose in this step."""
        return context.streams.get("storyteller", context.t, *names)

    def players(self, step: StepRecord) -> list[Entity]:
        """Returns every player in seat order."""
        order = {entity_id: index for index, entity_id in enumerate(self.grimoire.seats)}
        return sorted(step.entities, key=lambda entity: order[entity.id])

    def choose(self, entity: Entity, question: str, options: list[str], purpose: str, situation: str = ""):
        """Returns a routine asking an entity to pick one option."""
        return entity.act(ActionSpec(question, kind="choice", options=options, situation=situation, purpose=purpose, max_tokens=8))

    def misregisters(self, entity: Entity, rng: random.Random) -> bool:
        """Returns whether a working Spy or Recluse registers falsely for this one check."""
        return role(entity) in ("Spy", "Recluse") and not broken(entity, self.grimoire) and rng.random() < 0.5

    def registers_evil(self, entity: Entity, rng: random.Random) -> bool:
        """Returns whether an entity registers as evil to an information ability."""
        return (not evil(entity)) if self.misregisters(entity, rng) else evil(entity)

    def registers_demon(self, entity: Entity, rng: random.Random) -> bool:
        """Returns whether an entity registers as the Demon."""
        if role(entity) == "Imp":
            return True
        return role(entity) == "Recluse" and self.misregisters(entity, rng)

    def registers_kind(self, entity: Entity, kind: Kind, rng: random.Random) -> bool:
        """Returns whether an entity registers as a character type, such as a Minion."""
        if ROLES[role(entity)].kind == kind:
            return True
        if role(entity) == "Spy" and kind in ("townsfolk", "outsider"):
            return self.misregisters(entity, rng)
        if role(entity) == "Recluse" and kind in ("minion", "demon"):
            return self.misregisters(entity, rng)
        return False

    def shown_role(self, entity: Entity, rng: random.Random, kind: Kind | None = None) -> str:
        """Returns the character an entity is shown as, allowing for Spy and Recluse misregistration."""
        if kind is not None and ROLES[role(entity)].kind != kind:
            return rng.choice(of_kind(kind))
        if self.misregisters(entity, rng):
            pool = of_kind("townsfolk") + of_kind("outsider") if role(entity) == "Spy" else of_kind("minion") + of_kind("demon")
            return rng.choice(pool)
        return role(entity)

    def night(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Runs a night: choices from waking characters, then their effects and information in night order."""
        grimoire = self.grimoire
        grimoire.night += 1
        first = grimoire.night == 1
        grimoire.executed_yesterday = grimoire.executed_today
        grimoire.executed_today = None
        grimoire.protected = None
        grimoire.poisoned = None
        players = self.players(step)
        living = [entity for entity in players if alive(entity)]
        names = {entity.name: entity for entity in players}
        if first:
            self.introduce_evil(players, context)
        asks: dict[str, Any] = {}
        for entity in living:
            character = acting_as(entity, grimoire)
            others = [other.name for other in players if other is not entity]
            if character == "Poisoner":
                asks[entity.id] = self.choose(entity, "Night falls. Choose a player to poison tonight.", [o.name for o in living], "night:poisoner")
            elif character == "Monk" and not first:
                asks[entity.id] = self.choose(entity, "Night falls. Choose a player to protect from the Demon tonight.", [o.name for o in living if o is not entity], "night:monk")
            elif character == "Imp" and not first:
                asks[entity.id] = self.choose(entity, "Night falls. Choose a player to kill tonight.", [o.name for o in living], "night:imp")
            elif character == "Fortune Teller":
                asks[entity.id] = self.fortune_choice(entity, [o.name for o in players])
            elif character == "Butler":
                asks[entity.id] = self.choose(entity, "Night falls. Choose your master for tomorrow.", others, "night:butler")
        answers = context.scheduler.run(asks)
        for entity in living:
            character = acting_as(entity, grimoire)
            target = names.get(str(answers.get(entity.id))) if character in ("Poisoner", "Monk", "Butler") else None
            if character == "Poisoner" and target and not broken(entity, grimoire):
                grimoire.poisoned = target.id
            elif character == "Monk" and target and not broken(entity, grimoire):
                grimoire.protected = target.id
            elif character == "Butler" and target:
                grimoire.masters[entity.id] = target.id
        died: list[Entity] = []
        for entity in living:
            if role(entity) == "Imp" and entity.id in answers and grimoire.poisoned != entity.id:
                target = names.get(str(answers[entity.id]))
                if target is not None:
                    victim = self.kill(entity, target, players, context)
                    if victim is not None:
                        died.append(victim)
        step.notes["died"] = died
        raven = [entity for entity in died if acting_as(entity, grimoire) == "Ravenkeeper"]
        raven_answers = context.scheduler.run(
            {entity.id: self.choose(entity, "You were killed tonight. Choose a player to learn their character.", [o.name for o in players], "night:ravenkeeper") for entity in raven}
        )
        for entity in players:
            character = acting_as(entity, grimoire)
            if not alive(entity) and entity not in died:
                continue
            text = self.information(entity, character, first, players, answers, raven_answers, context)
            if text:
                tell(entity, text, context, "storyteller")
            if role(entity) == "Spy" and alive(entity):
                tell(entity, self.grimoire_view(players), context, "storyteller")

    def fortune_choice(self, entity: Entity, options: list[str]):
        """Returns a routine asking the Fortune Teller for two different players."""
        first = yield from self.choose(entity, "Night falls. Choose the first of two players to check for the Demon.", options, "night:fortune-teller")
        rest = [option for option in options if option != first] or options
        second = yield from self.choose(entity, "Choose the second player to check.", rest, "night:fortune-teller")
        return [first, second]

    def grimoire_view(self, players: list[Entity]) -> str:
        """Returns what the Spy sees: every player's character and status."""
        parts = []
        for entity in players:
            notes = []
            if entity.id in self.grimoire.drunk_as:
                notes.append(f"thinks they are the {self.grimoire.drunk_as[entity.id]}")
            if self.grimoire.poisoned == entity.id:
                notes.append("poisoned")
            if not alive(entity):
                notes.append("dead")
            extra = f" ({', '.join(notes)})" if notes else ""
            parts.append(f"{entity.name}: {role(entity)}{extra}")
        return "You see the Grimoire. " + "; ".join(parts) + "."

    def introduce_evil(self, players: list[Entity], context: StepContext) -> None:
        """On the first night, shows the evil team to each other and gives the Demon three bluffs."""
        team = [entity for entity in players if evil(entity)]
        listing = ", ".join(f"{entity.name} ({role(entity)})" for entity in team)
        for entity in team:
            for component in entity.components:
                if isinstance(component, Secrets):
                    component.facts["teammates"] = listing
                    if role(entity) == "Imp":
                        component.facts["bluffs"] = ", ".join(self.grimoire.bluffs)
            tell(entity, f"The evil team is: {listing}.", context, "storyteller")
            if role(entity) == "Imp":
                tell(entity, f"These good characters are not in play, so you can safely pretend to be one: {', '.join(self.grimoire.bluffs)}.", context, "storyteller")

    def kill(self, imp: Entity, target: Entity, players: list[Entity], context: StepContext) -> Entity | None:
        """Resolves the Demon's kill: protection, a Mayor bouncing the kill, and passing the Demon to a Minion.

        Returns:
            Who died, if anyone.
        """
        grimoire = self.grimoire
        rng = self.rng(context, "kill")
        if not alive(target):
            return None
        if target is not imp:
            if role(target) == "Mayor" and not broken(target, grimoire) and rng.random() < 0.5:
                others = [entity for entity in players if alive(entity) and entity is not target and entity is not imp]
                if others:
                    target = rng.choice(others)
            if grimoire.protected == target.id:
                return None
            if role(target) == "Soldier" and not broken(target, grimoire):
                return None
        change(target, "life", "dead", "night:imp", context)
        if target is imp:
            minions = [entity for entity in players if alive(entity) and ROLES[role(entity)].kind == "minion"]
            if minions:
                heir = rng.choice(minions)
                change(heir, "role", "Imp", "night:imp", context)
                tell(heir, "The Imp killed themselves. You are now the Imp.", context, "storyteller")
        return target

    def information(
        self,
        entity: Entity,
        character: str,
        first: bool,
        players: list[Entity],
        answers: dict[str, Any],
        raven_answers: dict[str, Any],
        context: StepContext,
    ) -> str | None:
        """Returns what an information character learns tonight, or false information when its ability is broken."""
        grimoire = self.grimoire
        rng = self.rng(context, "info", entity.id)
        lie = broken(entity, grimoire)
        others = [other for other in players if other is not entity]
        names = {other.name: other for other in players}
        if first and character in ("Washerwoman", "Librarian", "Investigator"):
            kind: Kind = {"Washerwoman": "townsfolk", "Librarian": "outsider", "Investigator": "minion"}[character]
            matches = [other for other in others if self.registers_kind(other, kind, rng)]
            if not matches and not lie:
                return "There are no Outsiders in play." if kind == "outsider" else None
            if lie or not matches:
                target = rng.choice(others)
                shown = rng.choice(of_kind(kind))
            else:
                target = rng.choice(matches)
                shown = self.shown_role(target, rng, kind)
            decoy = rng.choice([other for other in others if other is not target])
            pair = sorted([target.name, decoy.name])
            return f"One of {pair[0]} and {pair[1]} is the {shown}."
        if first and character == "Chef":
            seated = self.players_in_seats(players)
            marks = [self.registers_evil(other, rng) for other in seated]
            pairs = sum(1 for i in range(len(seated)) if marks[i] and marks[(i + 1) % len(seated)])
            if lie:
                pairs = rng.choice([n for n in range(0, 3) if n != pairs])
            return f"There {'is' if pairs == 1 else 'are'} {pairs} pair{'' if pairs == 1 else 's'} of evil players sitting next to each other."
        if character == "Empath" and alive(entity):
            count = sum(1 for neighbour in self.living_neighbours(entity, players) if self.registers_evil(neighbour, rng))
            if lie:
                count = rng.choice([n for n in range(0, 3) if n != count])
            return f"{count} of your living neighbours {'is' if count == 1 else 'are'} evil."
        if character == "Fortune Teller" and alive(entity) and entity.id in answers:
            picked = [names.get(str(name)) for name in answers[entity.id]]
            hit = any(p is not None and (self.registers_demon(p, rng) or p.id == grimoire.red_herring) for p in picked)
            if lie:
                hit = rng.random() < 0.5
            shown = " and ".join(str(name) for name in answers[entity.id])
            return f"You checked {shown}: {'yes, one of them is the Demon' if hit else 'no, neither is the Demon'}."
        if character == "Undertaker" and not first and alive(entity) and grimoire.executed_yesterday:
            executed = next((p for p in players if p.id == grimoire.executed_yesterday), None)
            if executed is None:
                return None
            shown = rng.choice(list(ROLES)) if lie else self.shown_role(executed, rng)
            return f"The player executed today, {executed.name}, was the {shown}."
        if character == "Ravenkeeper" and entity.id in raven_answers:
            target = names.get(str(raven_answers[entity.id]))
            if target is None:
                return None
            shown = rng.choice(list(ROLES)) if lie else self.shown_role(target, rng)
            return f"{target.name} is the {shown}."
        if character == "Butler" and entity.id in grimoire.masters:
            master = next((p for p in players if p.id == grimoire.masters[entity.id]), None)
            return f"Your master tomorrow is {master.name}. Your vote only counts if {master.name} votes too." if master else None
        return None

    def players_in_seats(self, players: list[Entity]) -> list[Entity]:
        """Returns players in seat order around the table."""
        order = {entity_id: index for index, entity_id in enumerate(self.grimoire.seats)}
        return sorted(players, key=lambda entity: order[entity.id])

    def living_neighbours(self, entity: Entity, players: list[Entity]) -> list[Entity]:
        """Returns the nearest living player on each side of an entity."""
        seated = self.players_in_seats(players)
        index = seated.index(entity)
        found = []
        for direction in (-1, 1):
            for offset in range(1, len(seated)):
                other = seated[(index + direction * offset) % len(seated)]
                if other is entity:
                    break
                if alive(other):
                    if other not in found:
                        found.append(other)
                    break
        return found

    def dawn(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Announces who died in the night and checks whether the game is over."""
        died = step.notes.get("died", [])
        players = self.players(step)
        if died:
            text = f"Day {self.grimoire.night} dawns. {' and '.join(entity.name for entity in died)} died in the night."
        else:
            text = f"Day {self.grimoire.night} dawns. Nobody died in the night."
        announce(players, text, context)
        self.check(gm, players, context)

    def slay(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Offers every player who believes they are the Slayer their once-per-game public shot."""
        grimoire = self.grimoire
        players = self.players(step)
        names = {entity.name: entity for entity in players}
        shooters = [
            entity
            for entity in players
            if alive(entity) and acting_as(entity, grimoire) == "Slayer" and entity.id not in grimoire.slayer_spent
        ]
        answers = context.scheduler.run(
            {
                entity.id: self.choose(
                    entity,
                    "You may use your once-per-game Slayer ability now, publicly. Choose a player to shoot, or nobody to wait.",
                    [NOBODY] + [other.name for other in players if alive(other) and other is not entity],
                    "slayer",
                )
                for entity in shooters
            }
        )
        rng = self.rng(context, "slayer")
        for entity in shooters:
            target = names.get(str(answers[entity.id]))
            if target is None:
                continue
            grimoire.slayer_spent.append(entity.id)
            works = role(entity) == "Slayer" and not broken(entity, grimoire) and self.registers_demon(target, rng)
            if works:
                change(target, "life", "dead", "slayer", context)
                announce(players, f"{entity.name} claims Slayer and shoots {target.name}. {target.name} dies.", context)
                self.check(gm, players, context)
                if gm.finished:
                    return
            else:
                announce(players, f"{entity.name} claims Slayer and shoots {target.name}. Nothing happens.", context)

    def nominate(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Runs the day's nominations, then executes whoever is about to be executed.

        Each living player may nominate once and each living player may be nominated once.
        Every nomination gets an accusation and a defense, then a clockwise vote with a
        running tally. A nominee becomes the one about to be executed with at least half the
        living players' votes and more votes than anyone before; matching that count cancels
        it. A Virgin's first nomination by a Townsfolk executes the nominator at once.
        """
        grimoire = self.grimoire
        players = self.players(step)
        names = {entity.name: entity for entity in players}
        nominators: set[str] = set()
        nominees: set[str] = set()
        block: Entity | None = None
        best = 0
        for round_index in range(self.nominations_per_day):
            living = [entity for entity in players if alive(entity)]
            eligible = [entity for entity in living if entity.id not in nominators]
            options = [other for other in living if other.id not in nominees]
            asks = {
                entity.id: self.choose(
                    entity,
                    "Nominations are open. Nominate a living player for execution, or choose nobody.",
                    [NOBODY] + [other.name for other in options if other is not entity],
                    "nominate",
                    situation=self.block_note(block, best, living),
                )
                for entity in eligible
            }
            answers = context.scheduler.run(asks)
            willing = [entity for entity in eligible if names.get(str(answers.get(entity.id))) is not None]
            if not willing:
                break
            nominator = self.rng(context, "nominations", round_index).choice(willing)
            nominee = names[str(answers[nominator.id])]
            nominators.add(nominator.id)
            nominees.add(nominee.id)
            needed = math.ceil(len(living) / 2)
            announce(players, f"{nominator.name} nominates {nominee.name}.", context)
            if role(nominee) == "Virgin" and not grimoire.virgin_spent:
                grimoire.virgin_spent = True
                if not broken(nominee, grimoire) and self.registers_kind(nominator, "townsfolk", self.rng(context, "virgin")):
                    self.execute(gm, nominator, players, context, f"{nominator.name} nominated the Virgin and is executed immediately.")
                    return
            self.talk.run([[nominator, nominee]], context)
            count, voters = self.vote(nominator, nominee, players, needed, context)
            announce(players, f"{nominee.name} received {count} vote{'' if count == 1 else 's'} ({', '.join(v.name for v in voters) or 'nobody'}). {needed} needed.", context)
            if count >= needed and count > best:
                block, best = nominee, count
                announce(players, f"{nominee.name} is about to be executed.", context)
            elif count >= needed and count == best:
                block = None
                announce(players, "The vote is tied, so nobody is about to be executed.", context)
        living = [entity for entity in players if alive(entity)]
        if block is None:
            announce(players, "Nobody is executed today.", context)
            mayor = next((e for e in living if role(e) == "Mayor" and not broken(e, grimoire)), None)
            if len(living) == 3 and mayor is not None:
                gm.end("good", f"Only three players live and nobody was executed, with {mayor.name}, the Mayor, alive.", context)
                announce(players, "Good wins: the Mayor's town survives with three players and no execution.", context)
            return
        self.execute(gm, block, players, context, f"{block.name} is executed.")

    def block_note(self, block: Entity | None, best: int, living: list[Entity]) -> str:
        """Describes who is about to be executed, for players deciding whether to nominate."""
        needed = math.ceil(len(living) / 2)
        if block is None:
            return f"Nobody is about to be executed yet. A nominee needs {needed} votes."
        return f"{block.name} is about to be executed with {best} votes. Another nominee needs more than {best} votes to replace them, or exactly {best} to cancel the execution."

    def vote(self, nominator: Entity, nominee: Entity, players: list[Entity], needed: int, context: StepContext) -> tuple[int, list[Entity]]:
        """Collects votes clockwise from the player after the nominee, each voter seeing the running tally.

        Dead players can vote once for the rest of the game. A Butler's vote only counts if
        their master also votes.

        Returns:
            The vote count and the players whose votes counted.
        """
        grimoire = self.grimoire
        seated = self.players_in_seats(players)
        start = (seated.index(nominee) + 1) % len(seated)
        order = seated[start:] + seated[:start]
        raised: list[Entity] = []
        for voter in order:
            if not alive(voter) and not voter.state.get("ghost_vote"):
                continue
            tally = ", ".join(v.name for v in raised) or "nobody yet"
            situation = (
                f"{nominator.name} nominated {nominee.name}. Votes so far: {len(raised)} ({tally}). {needed} votes are needed."
                + ("" if alive(voter) else " You are dead: voting yes uses your one remaining vote.")
            )
            answer = context.scheduler.run(
                {
                    voter.id: voter.act(
                        ActionSpec(f"Do you vote to execute {nominee.name}?", kind="yes_no", situation=situation, purpose="vote", max_tokens=4)
                    )
                }
            )[voter.id]
            if answer == "YES":
                raised.append(voter)
                if not alive(voter):
                    change(voter, "ghost_vote", False, "vote", context)
        counted = []
        raised_ids = {voter.id for voter in raised}
        for voter in raised:
            master = grimoire.masters.get(voter.id)
            if role(voter) == "Butler" and not broken(voter, grimoire) and master not in raised_ids:
                continue
            counted.append(voter)
        return len(counted), counted

    def execute(self, gm: GameMaster, victim: Entity, players: list[Entity], context: StepContext, text: str) -> None:
        """Executes a player, then applies the Saint's loss and the end-of-game checks."""
        change(victim, "life", "dead", "execution", context)
        self.grimoire.executed_today = victim.id
        announce(players, text, context)
        if role(victim) == "Saint" and not broken(victim, self.grimoire):
            gm.end("evil", f"{victim.name}, the Saint, was executed.", context)
            announce(players, f"Evil wins: {victim.name}, the Saint, was executed.", context)
            return
        self.check(gm, players, context)

    def check(self, gm: GameMaster, players: list[Entity], context: StepContext) -> None:
        """Ends the game when the Demon is dead or only two players are left alive.

        If the Demon just died with five or more players alive before its death, a working
        Scarlet Woman becomes the Imp instead and the game goes on.
        """
        living = [entity for entity in players if alive(entity)]
        if not any(role(entity) == "Imp" for entity in living):
            dead = next((entity for entity in players if role(entity) == "Imp"), None)
            heir = next(
                (entity for entity in living if role(entity) == "Scarlet Woman" and len(living) + 1 >= 5 and not broken(entity, self.grimoire)),
                None,
            )
            if heir is not None:
                change(heir, "role", "Imp", "scarlet-woman", context)
                tell(heir, "The Demon died. You are now the Imp.", context, "storyteller")
                return
            name = dead.name if dead else "the Demon"
            gm.end("good", f"The Demon, {name}, is dead.", context)
            announce(players, f"Good wins: the Demon, {name}, is dead.", context)
            return
        if len(living) <= 2:
            gm.end("evil", "Only two players are left alive.", context)
            announce(players, "Evil wins: only two players are left alive.", context)
