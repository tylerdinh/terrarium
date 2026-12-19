# Glossary

**Run.** One simulation of a scenario with one seed and one set of parameters. A run writes one event log.

**Scenario.** The definition of a study: its parameters, the entities it creates, the Game Master's rules, and display hints for the viewer. Registered by name and started with `terrarium run <name>`.

**Entity.** An agent in the simulation. It has an id, a display name, a persona, named state variables, a list of components and exactly one decider.

**Component.** A part of an entity's mind. Before each decision it may contribute context; afterwards it may react; at the end of the step it commits what it buffered. Examples: Persona, RecentMemory, MemoryStream, Reflection, StatePrompt.

**Decider.** The one component that makes an entity's decision from the other components' context. The default asks the model with a system message and a user message.

**Action request.** A decision an entity is asked to make (an `ActionSpec`): free text, a choice from options, yes or no, or a number.

**Model request.** One call to the model as a data object: generate, choose, score or embed, with a parser, a fallback and a seed. Components never call the model directly; they yield model requests.

**Routine.** A Python generator that yields model requests and receives their answers. Every piece of cognition is a routine, so the scheduler can batch requests across entities.

**Scheduler.** Advances every routine in lockstep, sends all pending requests to the backend in one batch per round, and answers them in a fixed order.

**Backend.** What answers model requests: the deterministic fake backend, a local Hugging Face model, or any server that speaks the OpenAI Chat Completions API.

**Owner.** The key of the routine that made a model request, usually an entity id (`a3`) or a rule's key (`resolve:a3`). The scheduler sets it on every request; it is the `actor` of the request's model_call event.

**Router.** A backend that sends each request to one of several named backends, by the first rule whose owner and purpose globs match, so different entities can run on different models. Requests no rule matches go to the default.

**Usage.** What answering one request cost: input and output tokens, seconds, and which backend answered. Backends report it per request, the scheduler sums it over attempts and logs it on the model_call event, and `terrarium usage` totals it from the log.

**Game Master.** The world's rules, built from parts: who takes part each step, the space, conversations, free actions and their resolver, probes, update rules and interventions. World facts are changed only by code.

**Phase.** One ordered stage of a step, such as move, whisper, talk, act, tools, post, measure, or a scenario's own rules. A phase can be limited to some steps, such as only at 9:00 on the clock. A phase that commits makes its memories and state changes visible to later phases in the same step. Without custom phases, a step is move, talk, act and measure.

**Rules phase.** Scenario code run as a phase, for code-first game rules such as a social deduction game's storyteller.

**Whisper.** A private conversation between two entities who chose each other in a whisper phase. Only the participants remember it; whether others learn who whispered is a flag.

**Pass.** A speaker's choice to stay silent on its turn in a group discussion, by replying PASS or nothing, when the conversation allows passing. A passed turn is logged as turn_passed, not as an utterance. A scene can end early once everyone passes in the same round.

**Tool.** A typed action an entity can take in the world: a name, a description, a Pydantic model of its arguments, and code that runs the call and returns a result text. In a tools phase each entity chooses a tool or done, then writes the arguments as JSON, which are validated before the code runs. Results are private to the caller unless the tool is public. A tool can be limited to some entities, and a lookup can be kept from being offered twice in one phase. Every call is logged as tool_called.

**Message.** Text one entity (or the world itself) sends to a channel or directly to other entities, outside any conversation and regardless of where anyone is. Messages arrive at the next commit and are logged as message_sent; direct messages and private channels are private.

**Channel.** A named place for messages, like `#general`. Anyone can read and post in a public channel; a private channel is only for its members.

**Inbox.** The component that holds an entity's messages. It shows unread messages before each decision, marks them read, and keeps showing a few recent ones.

**Clock.** The simulated time of a run: a start date and time and how long each step lasts. It is recorded in the run header, scenarios can ask it the time, and the TimeContext component tells entities what time it is.

**Visibility.** Whether a scene, tool call or message is public or private. Scenes are public unless marked private. Whispers, direct messages, posts in private channels, calls to tools that aren't public, and failed tool calls are private.

**Secrets.** An entity's private knowledge: what it believes (which can differ from the truth, like a Drunk who thinks it is the Empath) and everything it has been told privately.

**Told.** Private information given to one entity, logged with its audience. **Announcement** is the public counterpart, heard by everyone listed.

**Report.** A scenario's summary of a finished run, computed from the log alone (`terrarium report`).

**Space.** Where entities are and who can meet whom: a grid, a social network, a well-mixed population, or a text-only world.

**Encounter.** A group of entities the space brings together in a step.

**Scene.** One conversation among the members of an encounter. All scenes in a step advance turn by turn together.

**Resolver.** Turns a free-text attempt into what actually happens. The narrator resolver asks the model.

**Probe.** A structured question that measures what an entity thinks, asked after conversations or once per step.

**Update rule.** Turns probe results into state changes. Changes apply at the end of the step and are visible from the next one.

**Intervention.** An action on the world that runs on a schedule at the end of a step, such as an announcement or removing entities.

**Memory record.** One entry in an entity's memory stream: kind, text, creation time, last access, importance and links to the records it came from.

**Reflection.** A memory record written by the Reflection component once enough importance has accumulated. It cites the records it was based on.

**Event.** One record in the event log, with a sequence number and a timestep. The log is the only contract between the engine and the viewer.

**Snapshot.** The full state of a run after a step, saved so the run can resume or branch from it.

**Branch.** A new run started from another run's snapshot, usually with changed parameters. Its header names the parent run and step.
