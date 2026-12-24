#!/usr/bin/env python3
"""Minimal Kader headless harness: BaseHarness + a full HarnessUI.

Run:
    python headless_harness.py "Summarize the repository"

Rules that make this work:
  - implement EVERY HarnessUI method (a partial UI fails at construction)
  - assign self.ui BEFORE super().__init__()
  - set use_persistence=False and valid_agent_ids=set() for a throwaway
    harness that stays out of the sessions lock file
"""

from __future__ import annotations

import asyncio
import sys

from kader.harness import BaseHarness


class HeadlessUI:
    """Plain-print HarnessUI: auto-approves tools (do not ship like this)."""

    # ── Output ──
    def print_raw(self, *args, **kwargs):
        print(*args)

    def print_user_message(self, message):
        print(f">>> {message}")

    def print_assistant_message(self, message, model_name=None,
                                usage_cost=None, session_title=None):
        print(f"<<< {message}")

    def print_system_message(self, message, style="kader.info"):
        print(message)

    def print_panel(self, title, body, border_style="cyan"):
        print(f"[{title}] {body}")

    def print_table(self, title, columns, rows):
        print(title)
        for row in rows:
            print("  ", row)

    def clear(self):
        pass

    # ── Progress ──
    def start_spinner(self):
        pass

    def stop_spinner(self):
        pass

    # ── Agent-thread callbacks (required at construction) ──
    def confirm_tool(self, message):
        return (True, None)            # auto-approve; real UIs must ask

    def direct_execution(self, message, tool_name, tool_args=None):
        print(f"-> {tool_name} {tool_args or {}}")

    def tool_execution_result(self, tool_name, success, result, tool_args=None):
        print(f"<- {tool_name} {'ok' if success else 'FAILED'}")

    def display_tool_content(self, tool_name, tool_args):
        pass

    def command_output(self, output):
        print(output, end="")

    def command_input(self):
        return None

    def subagent_start(self, agent_name):
        print(f"[subagent start] {agent_name}")

    def subagent_end(self, agent_name):
        print(f"[subagent end] {agent_name}")

    # ── Harness-loop input ──
    def can_ask(self):
        return False                    # nobody there to answer
    async def choice(self, message, options):
        print(message)
        return None                    # cancel

    async def prompt(self, text):
        return ""


class HeadlessHarness(BaseHarness):
    name = "headless_example"
    use_persistence = False            # no session files
    valid_agent_ids = set()            # keep out of the sessions lock file

    def __init__(self, session_id=None):
        self.ui = HeadlessUI()         # BEFORE super().__init__()
        super().__init__(session_id)


def main() -> int:
    query = " ".join(sys.argv[1:]) or "Summarize the repository"
    response = asyncio.run(HeadlessHarness().arun(query))
    print(response)
    return 0


if __name__ == "__main__":
    sys.exit(main())
