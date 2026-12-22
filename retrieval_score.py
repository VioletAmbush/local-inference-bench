"""Score only visible output. Invalid, absent and truncated replies stay in the denominator."""
import json
import re
from retrieval_workload import KEYS, KINDS


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate key")
    return dict(pairs)


def score(case, content, finish):
    text = content.strip()
    fence = re.fullmatch(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S | re.I)
    try:
        obj = json.loads(fence[1] if fence else text, object_pairs_hook=unique)
        if not isinstance(obj, dict):
            raise ValueError
        parsed = True
    except (ValueError, RecursionError):
        obj, parsed = {}, False
    exact_format = (parsed and not fence and set(obj)==set(KEYS)
                    and all(isinstance(x,str) for x in obj.values()))
    status = {}
    for letter, correct in case["expected"].items():
        kind = case["kinds"][letter]
        value = obj.get(letter)
        if not text:
            result = "no_answer"
        elif not parsed:
            result = "invalid_json"
        elif letter not in obj or value in (None, ""):
            result = "missing"
        elif value == correct:
            result = "correct"
        elif type(value) is int and str(value) == correct:
            result = "correct"  # exact digits, schema violation tracked independently
        elif kind=="absent":
            result = "false_positive"
        elif value=="ABSENT":
            result = "false_negative"
        else:
            result = "wrong"
        status[kind] = result
    n = sum(status[k]=="correct" for k in KINDS)
    natural = finish=="stop" and bool(text)
    return dict(status=status, correct=n, visible=bool(text), capped=finish=="length",
                parsed=parsed, strict_format=exact_format, complete=natural,
                success=natural and n==len(KINDS) and exact_format)
