from __future__ import annotations

from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, Any

from terrarium.clock import Clock
from terrarium.context import StepContext
from terrarium.conversations import clean_speech, copied_line
from terrarium.entity import ActionSpec, Component, Entity
from terrarium.events import MessageSent
from terrarium.phases import Phase, StepRecord

if TYPE_CHECKING:
    from terrarium.game_master import GameMaster

RECENT = 50


@dataclass
class Channel:
    name: str
    private: bool = False
    members: list[str] = field(default_factory=list)


@dataclass
class Message:
    id: int
    t: int
    sender: str | None
    sender_name: str
    channel: str | None
    recipients: list[str]
    recipient_names: list[str]
    text: str

    def render(self, reader: str, clock: Clock | None = None) -> str:
        """Writes the message as one line for a reader, such as `[Tue 14:00] #general, Alpha: Done.`.

        Args:
            reader: The id of the entity reading it, so its own messages read as "You".
            clock: The world's clock, to stamp the message with simulated time; steps otherwise.
        """
        when = clock.short(self.t) if clock is not None else f"step {self.t + 1}"
        sender = "You" if self.sender == reader else self.sender_name
        if self.channel is not None:
            return f"[{when}] {self.channel}, {sender}: {self.text}"
        if self.sender == reader:
            return f"[{when}] You to {', '.join(self.recipient_names)}: {self.text}"
        return f"[{when}] {sender} to you: {self.text}"


class Inbox(Component):
    label = "Your messages"

    def __init__(self, history: int = 5, clock: Clock | None = None):
        """Creates an entity's inbox of channel posts and direct messages.

        Messages arrive at the next commit. Before each decision the inbox shows unread
        messages, then marks them read; it also shows the latest read messages, including
        the entity's own.

        Args:
            history: How many read messages to keep showing.
            clock: The world's clock, to stamp messages with simulated time.
        """
        self.history_limit = history
        self.clock = clock
        self.unread: list[Message] = []
        self.history: list[Message] = []
        self._pending: list[tuple[Message, bool]] = []

    def receive(self, message: Message, read: bool = False) -> None:
        """Buffers a message until the next commit; a message the entity sent arrives already read."""
        self._pending.append((message, read))

    def update(self) -> None:
        """Delivers buffered messages."""
        for message, read in self._pending:
            if read:
                self.history.append(message)
            else:
                self.unread.append(message)
        self.history = self.history[-self.history_limit:] if self.history_limit > 0 else []
        self._pending = []

    def pre_act(self, spec: ActionSpec) -> str:
        """Shows unread and recent messages, then marks the unread ones read."""
        reader = self.entity.id
        sections = []
        if self.history:
            sections.append("Earlier:\n" + "\n".join(message.render(reader, self.clock) for message in self.history))
        if self.unread:
            sections.append("New:\n" + "\n".join(message.render(reader, self.clock) for message in self.unread))
        else:
            sections.append("No new messages.")
        self.history = (self.history + self.unread)[-self.history_limit:] if self.history_limit > 0 else []
        self.unread = []
        return "\n\n".join(sections)

    def get_state(self) -> dict[str, Any]:
        """Returns unread, read and undelivered messages."""
        return {
            "unread": [asdict(message) for message in self.unread],
            "history": [asdict(message) for message in self.history],
            "pending": [[asdict(message), read] for message, read in self._pending],
        }

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores unread, read and undelivered messages."""
        self.unread = [Message(**message) for message in state.get("unread", [])]
        self.history = [Message(**message) for message in state.get("history", [])]
        self._pending = [(Message(**message), read) for message, read in state.get("pending", [])]


class Messaging:

    def __init__(self, entities: list[Entity], channels: list[Channel] | None = None, clock: Clock | None = None):
        """Creates the world's message service: named channels and direct messages.

        Anyone can read and post in a public channel; a private channel is read and
        written only by its members. Direct messages reach only their recipients.
        Messages are delivered to inboxes at the next commit, so they are read in the
        next phase that commits or the next step. An entity without an Inbox observes
        messages into its memory instead. List the service in the World's shared objects
        so snapshots include channel membership.

        Args:
            entities: Everyone who can send and receive messages.
            channels: The channels; names start with "#".
            clock: The world's clock, to stamp messages remembered without an Inbox.
        """
        self.entities = list(entities)
        self.channels: dict[str, Channel] = {}
        self.clock = clock
        self.next_id = 0
        self.recent: list[str] = []
        for channel in channels or []:
            self.add_channel(channel)

    def add_channel(self, channel: Channel) -> None:
        """Adds a channel.

        Raises:
            ValueError: If the name doesn't start with "#" or is taken.
        """
        if not channel.name.startswith("#") or channel.name in self.channels:
            raise ValueError(f"channel names must start with # and be unique: {channel.name!r}")
        self.channels[channel.name] = channel

    def join(self, channel: str, entity: Entity) -> None:
        """Adds an entity to a channel's members."""
        members = self.channels[channel].members
        if entity.id not in members:
            members.append(entity.id)

    def leave(self, channel: str, entity: Entity) -> None:
        """Removes an entity from a channel's members."""
        members = self.channels[channel].members
        if entity.id in members:
            members.remove(entity.id)

    def can_post(self, entity: Entity, channel: str) -> bool:
        """Returns whether an entity may read and post in a channel."""
        found = self.channels.get(channel)
        return found is not None and (not found.private or entity.id in found.members)

    def destinations(self, entity: Entity) -> list[str]:
        """Returns where an entity can send a message: its channels, then everyone else's name."""
        channels = [name for name in self.channels if self.can_post(entity, name)]
        return channels + [other.name for other in self.entities if other is not entity and other.active]

    def send(self, sender: Entity | None, destination: str, text: str, context: StepContext, sender_name: str = "") -> Message:
        """Sends a message to a channel ("#name") or to one entity by name.

        Args:
            sender: Who sends it, or None for a message from the world itself.
            destination: A channel name or an entity's name.
            text: The message.
            context: The step context, for the log.
            sender_name: The name shown for a message without a sender.

        Returns:
            The message.

        Raises:
            ValueError: If the destination is unknown or the sender can't post there.
        """
        if destination.startswith("#"):
            return self.post(sender, destination, text, context, sender_name)
        for entity in self.entities:
            if entity.name == destination:
                return self.direct(sender, [entity], text, context, sender_name)
        raise ValueError(f"no channel or entity named {destination!r}")

    def post(self, sender: Entity | None, channel: str, text: str, context: StepContext, sender_name: str = "") -> Message:
        """Posts a message in a channel; everyone who can read the channel receives it.

        Raises:
            ValueError: If the channel is unknown or the sender may not post in it.
        """
        found = self.channels.get(channel)
        if found is None:
            raise ValueError(f"no channel named {channel!r}")
        if sender is not None and not self.can_post(sender, channel):
            raise ValueError(f"{sender.name} is not a member of {channel}")
        readers = [entity for entity in self.entities if not found.private or entity.id in found.members]
        return self._deliver(sender, channel, readers, text, context, sender_name, "private" if found.private else "public")

    def direct(
        self,
        sender: Entity | None,
        recipients: list[Entity],
        text: str,
        context: StepContext,
        sender_name: str = "",
    ) -> Message:
        """Sends a direct message that only its recipients receive."""
        return self._deliver(sender, None, recipients, text, context, sender_name, "private")

    def _deliver(
        self,
        sender: Entity | None,
        channel: str | None,
        readers: list[Entity],
        text: str,
        context: StepContext,
        sender_name: str,
        visibility: str,
    ) -> Message:
        """Logs a message and buffers it in every reader's inbox and the sender's own."""
        recipients = [entity for entity in readers if entity is not sender]
        message = Message(
            id=self.next_id,
            t=context.t,
            sender=sender.id if sender is not None else None,
            sender_name=sender.name if sender is not None else (sender_name or "System"),
            channel=channel,
            recipients=[entity.id for entity in recipients],
            recipient_names=[entity.name for entity in recipients],
            text=text,
        )
        self.next_id += 1
        self.recent = [*self.recent, text][-RECENT:]
        context.log.emit(
            MessageSent,
            actor=message.sender,
            targets=message.recipients,
            channel=channel,
            sender=message.sender_name,
            text=text,
            visibility=visibility,
        )
        for entity in recipients:
            self._hand(entity, message, read=False)
        if sender is not None:
            self._hand(sender, message, read=True)
        return message

    def _hand(self, entity: Entity, message: Message, read: bool) -> None:
        """Puts a message in an entity's inbox, or its memory when it has no inbox."""
        for component in entity.components:
            if isinstance(component, Inbox):
                component.receive(message, read)
                return
        if not read:
            entity.observe(message.render(entity.id, self.clock), "message")

    def get_state(self) -> dict[str, Any]:
        """Returns the channels and their members, the next message id, and the recent messages' text."""
        return {
            "channels": [asdict(channel) for channel in self.channels.values()],
            "next_id": self.next_id,
            "recent": list(self.recent),
        }

    def set_state(self, state: dict[str, Any]) -> None:
        """Restores the channels, the next message id and the recent messages' text."""
        self.channels = {channel["name"]: Channel(**channel) for channel in state.get("channels", [])}
        self.next_id = state.get("next_id", 0)
        self.recent = list(state.get("recent", []))


class Post(Phase):
    name = "post"

    def __init__(
        self,
        messaging: Messaging,
        call_to_action: str = "Do you want to send a message? Choose a channel or a person, or no message.",
        write: str = "Write your message to {destination}. Reply with only the message, in one to three sentences.",
        skip: str = "no message",
        eligible: Callable[[Entity], bool] | None = None,
        max_tokens: int = 150,
        avoid_repeats: bool = True,
        **options: Any,
    ):
        """Creates the phase where each entity may send one message.

        Every eligible entity chooses a channel, a person or no message, all in one batch;
        those who chose a destination then write the message, in one batch. Messages are
        delivered at the next commit. When repeats are avoided, a writer whose message
        mostly copies one of the world's recent messages, their own included, is asked
        once more; a second copy is sent.

        Args:
            messaging: The message service.
            call_to_action: The question each entity answers when choosing where to write.
            write: The instruction for writing; {destination} becomes the channel or name.
            skip: The option for sending nothing.
            eligible: Decides who may post; every active entity taking part by default.
            max_tokens: Longest message.
            avoid_repeats: Ask a writer again when their message copies a recent one.
            **options: Phase options: announce, commit, name, when.
        """
        super().__init__(**options)
        self.messaging = messaging
        self.call_to_action = call_to_action
        self.write = write
        self.skip = skip
        self.eligible = eligible or (lambda entity: entity.active)
        self.max_tokens = max_tokens
        self.avoid_repeats = avoid_repeats

    def write_spec(self, destination: str, copied: str | None = None) -> ActionSpec:
        """Builds the decision that writes a message, warning the writer off a message it copied.

        Args:
            destination: The channel or person the message goes to.
            copied: A recent message the writer's last attempt copied.

        Returns:
            The decision.
        """
        situation = f'This was already sent: "{copied}" Do not repeat it. Write something new.' if copied else ""
        return ActionSpec(
            self.write.format(destination=destination), situation=situation, purpose="post:write", max_tokens=self.max_tokens
        )

    def run(self, gm: GameMaster, step: StepRecord, context: StepContext) -> None:
        """Lets every eligible entity choose where to write, write, and send."""
        people = [entity for entity in step.taking_part if self.eligible(entity)]
        options = {entity.id: [self.skip] + self.messaging.destinations(entity) for entity in people}
        choices = context.scheduler.run(
            {
                entity.id: entity.act(ActionSpec(self.call_to_action, kind="choice", options=options[entity.id], purpose="post:choose"))
                for entity in people
                if len(options[entity.id]) > 1
            }
        )
        writers = [(entity, str(choices[entity.id])) for entity in people if choices.get(entity.id, self.skip) != self.skip]
        texts = context.scheduler.run({entity.id: entity.act(self.write_spec(destination)) for entity, destination in writers})
        if self.avoid_repeats:
            sent = list(self.messaging.recent)
            retries = {}
            for entity, destination in writers:
                text = clean_speech(str(texts[entity.id]))
                copied = copied_line(text, sent)
                if copied is None:
                    sent.append(text)
                else:
                    retries[entity.id] = entity.act(self.write_spec(destination, copied))
            if retries:
                texts = {**texts, **context.scheduler.run(retries)}
        for entity, destination in writers:
            self.messaging.send(entity, destination, clean_speech(str(texts[entity.id])), context)
