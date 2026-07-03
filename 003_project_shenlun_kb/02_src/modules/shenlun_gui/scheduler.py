"""Daily in-process scheduler for GUI-triggered sync jobs."""

from __future__ import annotations

from datetime import date, time

from .config import GuiConfig


class DailyScheduler:
    def __init__(self, config: GuiConfig):
        self.config = config

    def should_run(self, today: date, now: time, task_running: bool) -> bool:
        if not self.config.schedule_enabled or task_running:
            return False
        if self.config.last_scheduled_run_date == today.isoformat():
            return False
        scheduled = self._parse_time(self.config.schedule_time)
        return now.hour > scheduled.hour or (now.hour == scheduled.hour and now.minute >= scheduled.minute)

    def mark_run(self, today: date) -> None:
        self.config.last_scheduled_run_date = today.isoformat()

    @staticmethod
    def _parse_time(value: str) -> time:
        hour_text, minute_text = value.split(":", 1)
        return time(hour=int(hour_text), minute=int(minute_text))
