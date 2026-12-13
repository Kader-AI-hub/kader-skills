"""Example custom tool: current date/time.

Place this directory at:
  project-level:  <project>/.kader/custom/tools/datetime_tool/   (always enabled)
  user-level:     ~/.kader/custom/tools/datetime_tool/           (enable in settings.json)

The `agent.json` sibling file controls which agents receive the tool.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from kader.tools.base import BaseTool, ParameterSchema, ToolCategory


class DateTimeTool(BaseTool[str]):
    """Return the current date and time, optionally for a UTC offset."""

    def __init__(self) -> None:
        super().__init__(
            name="datetime_tool",
            description="Get the current date and time (optionally shifted by UTC offset hours)",
            parameters=[
                ParameterSchema(
                    name="utc_offset_hours",
                    type="number",
                    description="Hours to shift from UTC (e.g. 2 for UTC+2). Omit for plain UTC.",
                    required=False,
                ),
            ],
            category=ToolCategory.UTILITY,
        )

    def execute(self, **kwargs: Any) -> str:
        offset = kwargs.get("utc_offset_hours")
        now = datetime.now(timezone.utc)
        if offset is not None:
            from datetime import timedelta

            now = now + timedelta(hours=float(offset))
        return now.strftime("%Y-%m-%d %H:%M:%S %Z")

    async def aexecute(self, **kwargs: Any) -> str:
        return self.execute(**kwargs)

    def get_interruption_message(self, **kwargs: Any) -> str:
        return "execute datetime_tool"
