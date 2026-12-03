"""Rule data loading — YAML files are the single source of rule content."""
from __future__ import annotations

from functools import lru_cache
from typing import Any

import yaml

from backend.config import rules_path


@lru_cache
def _load(name: str) -> Any:
    with open(rules_path(name), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def keywords(lang: str) -> dict[str, list[dict]]:
    """Manipulation keyword packs: {category: [{phrase, weight}, ...]}."""
    return _load(f"keywords_{lang}.yaml")


def brands() -> dict:
    return _load("brands.yaml")


def tlds() -> dict:
    return _load("tlds.yaml")


def all_keyword_packs() -> dict[str, dict[str, list[dict]]]:
    """Both language packs merged per category (max weight per phrase wins)."""
    merged: dict[str, dict[str, list[dict]]] = {}
    for lang in ("ms", "en"):
        for cat, entries in keywords(lang).items():
            merged.setdefault(cat, {})
            for e in entries:
                key = e["phrase"].lower()
                if key not in merged[cat] or e["weight"] > merged[cat][key]["weight"]:
                    merged[cat][key] = e
    return merged
