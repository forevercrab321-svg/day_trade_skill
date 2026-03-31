from __future__ import annotations


class KillSwitch:
    def __init__(self, active: bool = False) -> None:
        self.active = active
        self.reason = "manual_kill_switch" if active else ""

    def engage(self, reason: str) -> None:
        self.active = True
        self.reason = reason

    def release(self) -> None:
        self.active = False
        self.reason = ""
