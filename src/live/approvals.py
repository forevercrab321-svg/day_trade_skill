from __future__ import annotations

from src.core.models import MetaDecision


def requires_human_approval(decision: MetaDecision) -> bool:
    return decision.live_allowed and decision.human_confirm_required
