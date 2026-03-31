from __future__ import annotations

from src.core.models import MetaDecision
from src.live.approvals import requires_human_approval


class LiveRunner:
    def __init__(self, live_mode: bool = False) -> None:
        self.live_mode = live_mode

    def dispatch(self, decision: MetaDecision) -> dict:
        return {
            "live_mode": self.live_mode,
            "action": decision.action.value,
            "human_approval_required": requires_human_approval(decision),
            "reason_codes": decision.reason_codes,
        }
