# Memory Reference

Kader's memory layer manages conversation history, session persistence and
context summaries. All classes live under `kader.memory` (plus
`kader.utils` for checkpointing).

## Table of contents

- [AgentState](#agentstate)
- [Session management](#session-management)
- [Conversation managers](#conversation-managers)
- [Tool output compression](#tool-output-compression)
- [Context aggregation](#context-aggregation)
- [Checkpoint generation](#checkpoint-generation)
- [Class selection table](#class-selection-table)

## AgentState

Key-value storage for agent data:

```python
from kader.memory import AgentState

state = AgentState(agent_id="my-agent")
state.set("user_name", "Alice")
state.set("preferences", {"theme": "dark", "language": "en"})
print(state.get("user_name"))
if "user_name" in state:
    ...
```

## Session management

```python
from kader.memory import FileSessionManager, AgentState

session_mgr = FileSessionManager()
session = session_mgr.create_session("my-agent")
print(f"Session ID: {session.session_id}")

state = AgentState(agent_id="my-agent")
state.set("counter", 0)
session_mgr.save_agent_state(session.session_id, state)
loaded_state = session_mgr.load_agent_state(session.session_id)
```

Storage layout under `~/.kader/memory/sessions/<session-id>/`:

```
conversation.json       # Message history
agent_state.json        # Agent state
executors/              # Sub-agent contexts
└── <agent-name>-<uuid>/
    ├── conversation.json
    └── checkpoint.md
checkpoint.md           # Aggregated context from all sub-agents
```

## Conversation managers

### SlidingWindowConversationManager

Keeps context within a token/message budget:

```python
from kader.memory import SlidingWindowConversationManager
from kader.providers import Message

conv_mgr = SlidingWindowConversationManager(window_size=10)
conv_mgr.add_message(Message.user("Hello"))
conv_mgr.add_message(Message.assistant("Hi there!"))
messages = conv_mgr.get_messages()   # window applied automatically
```

### PersistentSlidingWindowConversationManager

Auto-saves history for sub-agents:

```python
from pathlib import Path
from kader.memory import PersistentSlidingWindowConversationManager

conv_mgr = PersistentSlidingWindowConversationManager(
    session_id="my-session",
    window_size=20,
    persistence_dir=Path("~/.kader/memory/sessions"),
)
```

## Tool output compression

```python
from kader.memory import ToolOutputCompressor

compressor = ToolOutputCompressor(
    max_length=1000,
    summary_type="truncate",   # or "first_last"
)
compressed = compressor.compress(tool_name="read_file", output="Very long ...")
```

| Type | Behavior |
|---|---|
| `truncate` | Keep first N characters |
| `first_last` | Keep first and last N characters |

## Context aggregation

Merges sub-agent output into the main session so the planner sees prior
results:

```python
from kader.utils.context_aggregator import ContextAggregator

aggregator = ContextAggregator()
aggregator.add_context(agent_id="research-agent", context="Research findings ...")
summary = aggregator.get_summary()
```

The harness/`ContextAggregator` writes the merged result to the session's
`checkpoint.md` automatically during sub-agent runs.

## Checkpoint generation

Markdown summaries of agent actions:

```python
from kader.utils.checkpointer import Checkpointer

checkpointer = Checkpointer()
checkpointer.record_action(
    agent_name="PlannerAgent",
    action="Created todo list",
    details=["Step 1: Setup", "Step 2: Implement"],
)
checkpoint = checkpointer.generate_checkpoint()
```

## Class selection table

| Class | Use case |
|---|---|
| `AgentState` | Key-value storage for agent data |
| `FileSessionManager` | Persist sessions to disk |
| `SlidingWindowConversationManager` | History within token limits |
| `PersistentSlidingWindowConversationManager` | Auto-save sub-agent history |
| `ToolOutputCompressor` | Shrink tool outputs |
| `ContextAggregator` | Merge sub-agent contexts |
| `Checkpointer` | Action summaries |
