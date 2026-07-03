from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AgentRunResult:
    """
    Reserved for future expansion (e.g., include intermediate artifacts).
    """
    data: dict[str, Any]
