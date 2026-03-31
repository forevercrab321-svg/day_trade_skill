from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel


class AppConfig(BaseModel):
    default: dict[str, Any]
    brokers: dict[str, Any]
    risk: dict[str, Any]
    strategy: dict[str, Any]


def load_yaml(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def load_app_config(root: str | Path) -> AppConfig:
    root = Path(root)
    config_dir = root / "config"
    return AppConfig(
        default=load_yaml(config_dir / "default.yaml"),
        brokers=load_yaml(config_dir / "brokers.yaml"),
        risk=load_yaml(config_dir / "risk.yaml"),
        strategy=load_yaml(config_dir / "strategy.yaml"),
    )
