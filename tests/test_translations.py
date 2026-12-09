"""The English and Hebrew translation files must stay in step."""

import json
from pathlib import Path

TRANSLATIONS = Path(__file__).parent.parent / "custom_components/israel_school_days/translations"


def _paths(node, prefix=""):
    if isinstance(node, dict):
        return {p for k, v in node.items() for p in _paths(v, f"{prefix}/{k}")}
    return {prefix}


def _load(lang):
    return json.loads((TRANSLATIONS / f"{lang}.json").read_text(encoding="utf-8"))


def test_same_keys_in_every_language():
    assert _paths(_load("en")) == _paths(_load("he"))
