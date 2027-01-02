# Memory Reference

Kader's memory layer manages conversation history, session persistence and
context summaries. Most classes live under `kader.memory` (plus
`kader.utils` for checkpointing); the exception is
`PersistentSlidingWindowConversationManager`, which lives in
`kader.tools.agent`.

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
tasks/                  # Background command logs: <task_id>.log (v2.20.0+)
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

Auto-saves history to a JSON file on every `add_message`/`add_messages`:

```python
from pathlib import Path
from kader.tools.agent import PersistentSlidingWindowConversationManager

conv_mgr = PersistentSlidingWindowConversationManager(
    file_path=Path.home() / ".kader/memory/sessions/my-session/conversation.json",
    window_size=20,
)
```

## Tool output compression

`ToolOutputCompressor` applies per-tool `CompressionConfig` rules. With no
arguments it uses built-in rules tailored to each built-in tool; pass
`custom_rules` to override specific tools.

```python
from kader.memory import ToolOutputCompressor
from kader.memory.compression import CompressionConfig, CompressionStrategy

compressor = ToolOutputCompressor(
    custom_rules={
        "read_file": CompressionConfig(
            max_chars=1000,
            strategy=CompressionStrategy.TRUNCATE_END,
        ),
    },
)
compressed = compressor.compress(tool_name="read_file", output="Very long ...")
```

`CompressionConfig` fields: `max_lines` (100), `max_chars` (5000),
`preserve_patterns` (regex list), `strategy`, `enabled` (True). Outputs within
both limits are returned unchanged.

| `CompressionStrategy` | Behavior |
|---|---|
| `TRUNCATE_END` | Keep the beginning, cut the end |
| `TRUNCATE_MIDDLE` | Keep the first and last portions, cut the middle |
| `SMART_TRUNCATE` | Keep lines matching `preserve_patterns` and truncate the rest |

## Context aggregation

Merges sub-agent checkpoint files into one summary so the planner sees prior
results. Requires a `session_id` and an LLM `provider` (summarization is
LLM-backed):

```python
from kader.providers import OllamaProvider
from kader.utils.context_aggregator import ContextAggregator

aggregator = ContextAggregator(
    session_id="my-session",
    provider=OllamaProvider(model="llama3.2"),
)
# Merge a sub-agent's checkpoint.md; returns the aggregated Markdown path
path = aggregator.aggregate(
    "/path/to/subagent/checkpoint.md", subagent_name="research-agent"
)
```

`aggregate()` writes/updates
`~/.kader/memory/sessions/<session-id>/executors/checkpoint.md` and returns its
path. The planner-executor workflow merges sub-agent results into the session's
root `checkpoint.md` automatically during sub-agent runs.

## Checkpoint generation

`Checkpointer` summarizes a saved conversation's JSON file into a Markdown
checkpoint via an LLM provider. There is no `record_action()` step — pass the
conversation path to `generate_checkpoint()`, which returns the Markdown file
path:

```python
from kader.providers import OllamaProvider
from kader.utils.checkpointer import Checkpointer

checkpointer = Checkpointer(provider=OllamaProvider(model="llama3.2"))
# Relative paths resolve under ~/.kader/memory/sessions/; absolute paths work too
checkpoint_path = checkpointer.generate_checkpoint(
    "my-session/conversation.json"
)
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
