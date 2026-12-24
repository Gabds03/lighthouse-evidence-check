"""Standalone excerpt from Lighthouse 3.0, ai_assist.py."""

import json
import re
from decimal import Decimal


def numbers_ok(text, ev, question=""):
    """Check exact signed figures against saved values. User questions cannot supply facts.
    A fiscal-quarter label such as Q4 is a name, not a figure; it passes only if the saved evidence uses the same label."""
    numeric = r"(?:\d+(?:,\d{3})*(?:\.\d+)?|\.\d+)"
    pattern = rf"[+-]?\$?{numeric}(?:[eE][+-]?\d+)?"
    def literals(value):
        if isinstance(value, dict):
            for child in value.values():
                yield from literals(child)
        elif isinstance(value, (list, tuple)):
            for child in value:
                yield from literals(child)
        elif re.fullmatch(pattern, str(value)):
            yield Decimal(str(value).replace("$", "").replace(",", ""))
    def amounts(value):
        return {Decimal(n.replace("$", "").replace(",", "")) for n in re.findall(pattern, value.replace("−", "-"))}
    quarter = re.compile(r"\bQ[1-4]\b", re.I)
    def quarters(value):
        return {label.upper() for label in quarter.findall(value)}
    if not quarters(text) <= quarters(json.dumps(ev, default=str)):
        return False
    return amounts(quarter.sub(" ", text)) <= set(literals(ev))
