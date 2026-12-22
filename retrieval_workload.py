"""Test F v1. Make the exact synthetic text and independent answer key before inference."""
import hashlib
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CORPUS = ROOT / "corpus" / "retrieval-v1.json"
SIZES = (32768, 128000, 256000)
WINDOW = 262144
BUDGET = 4096
VERSION = "ledger-v1"
KINDS = ("early", "middle", "late", "pair", "absent")
KEYS = "ABCDE"
POSITIONS = (.06, .50, .94, .24, .76)
OVERHEAD = 52  # One user message and generation prefix, verified again on every request.


def design():
    yield "warmup", 4096, 0, 735467, 512
    yield "pilot", 32768, 0, 735471, BUDGET
    for i in range(5):
        for j in range(3):
            size = SIZES[(i + j) % 3]
            yield f"F_{size}_{i+1}", size, i+1, 736000 + 10*i + j, BUDGET


def make(spec, count):
    name, target, rep, seed, budget = spec
    rng = random.Random(seed)
    # Sample without replacement. Both near matches and the absent key have
    # the same syntax and range as ordinary entries. Values never encode positions.
    ids = rng.sample(range(100000, 1000000), count + 1)
    values = rng.sample(range(100000, 1000000), count)
    spots = [round((x + rng.uniform(-.018, .018)) * (count-1)) for x in POSITIONS]
    lookups = [ids[i] for i in spots] + [ids[-1]]
    if len({x//10 for x in lookups}) != len(lookups):
        raise ValueError("Colliding queries")
    # Guarantee a distractor one digit away for every queried ID.
    choices = [i for i in range(count) if i not in spots]
    for i, key in zip(rng.sample(choices, len(lookups)), lookups):
        near = key + (1 if key % 10 != 9 else -1)
        if near not in ids:
            ids[i] = near
    a, b, c, left, right, missing = lookups
    if rng.randrange(2):
        left, right = right, left
    items = [(a,), (b,), (c,), (left, right), (missing,)]
    order = list(range(5))
    rng.shuffle(order)
    queries = {letter: list(items[i]) for letter, i in zip(KEYS, order)}
    kinds = {letter: KINDS[i] for letter, i in zip(KEYS, order)}
    lines = [f"Batch {seed}. This synthetic register maps ticket IDs to receipt codes.",
             "Use only the exact ID matches in the register. Answer the five lookups below it.",
             "BEGIN REGISTER"]
    lines.extend(f"Ticket {k} | receipt {v}" for k, v in zip(ids, values))
    lines.extend(["END REGISTER", "Look up these ticket IDs:",
                  *(f"{letter}: " + ", ".join(map(str, q)) for letter, q in queries.items()),
                  'Return only one JSON object with keys "A", "B", "C", "D", "E" and string values.',
                  'For a single ID return its six-digit receipt code. For a pair return the two codes in the requested order joined with a slash, without spaces.',
                  'If an ID has no exact entry, use "ABSENT". Do not infer a missing code.'])
    text = "\n".join(lines)
    # Derive the key from the serialized evidence, independently of insertion.
    table = {int(k): v for k, v in re.findall(r"^Ticket (\d{6}) \| receipt (\d{6})$", text, re.M)}
    expected = {letter: "/".join(table.get(k, "ABSENT") for k in q) for letter, q in queries.items()}
    if (len(table) != count or len(set(table.values())) != count or
            list(expected.values()).count("ABSENT") != 1 or missing in table or
            any(k not in table for k in lookups[:-1])):
        raise ValueError("Invalid ledger")
    return dict(label=name, stage="F", task="ledger", target=target, rep=rep, seed=seed,
                rows=count, max_tokens=budget, content=text, queries=queries, expected=expected,
                kinds=kinds, row_indices={str(ids[i]): i for i in spots})


def cases(path=CORPUS):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FROZEN:
        raise ValueError("Unverified corpus")
    doc = json.loads(raw)
    if (doc["window"], doc["overhead"], doc["version"]) != (WINDOW, OVERHEAD, VERSION):
        raise ValueError("Corpus version")
    for spec, case in zip(design(), doc["cases"], strict=True):
        check = make(spec, case["rows"])
        if (any(case[k] != v for k,v in check.items()) or abs(case["expected_prompt"]-spec[1]) > 12
                or case["expected_prompt"]+case["max_tokens"] > WINDOW):
            raise ValueError("Inconsistent case")
    return doc["cases"]


FROZEN = "5ebfa60bef3439346515729041b7f8541514859e719ce0535259549277becfee"
if __name__=="__main__":
    print("Verified",len(cases()),"cases")
