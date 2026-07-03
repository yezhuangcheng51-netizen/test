"""Validate a ticket assistant task JSON without contacting a ticket platform."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlparse


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("task", type=Path)
    args = parser.parse_args()
    data = json.loads(args.task.read_text(encoding="utf-8"))
    required = {
        "platform", "eventUrl", "saleAt", "quantity", "datePriorities",
        "sessionPriorities", "ticketPriorities", "attendeeDisplayNames",
        "stopAt", "manualLoginConfirmed", "platformRulesConfirmed", "realPageMode",
    }
    missing = sorted(required - data.keys())
    if missing:
        raise SystemExit(f"Missing fields: {', '.join(missing)}")
    if data["stopAt"] != "before_submit":
        raise SystemExit("stopAt must be before_submit")
    if data["quantity"] != 1:
        raise SystemExit("quantity must be 1")
    if len(data["attendeeDisplayNames"]) != 1:
        raise SystemExit("exactly one attendee display name is required")
    host = (urlparse(data["eventUrl"]).hostname or "").lower()
    suffix = "damai.cn" if data["platform"] == "damai" else "bilibili.com"
    if host != suffix and not host.endswith("." + suffix):
        raise SystemExit("eventUrl is not an official platform domain")
    if data["realPageMode"] and not data["platformRulesConfirmed"]:
        raise SystemExit("platformRulesConfirmed is required for realPageMode")
    print("Task is valid and stops before submission.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
