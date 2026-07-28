from __future__ import annotations

import json
from typing import Any

EVENT_PREFIX = "MUSICCLEAN_EVENT "


def encode_event(kind: str, **payload: Any) -> str:
    return EVENT_PREFIX + json.dumps({"kind": kind, **payload}, ensure_ascii=False)


def decode_event(line: str) -> dict[str, Any] | None:
    if not line.startswith(EVENT_PREFIX):
        return None
    try:
        value = json.loads(line[len(EVENT_PREFIX) :])
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None
