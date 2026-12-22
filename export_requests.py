"""Write a capture's original request bodies in order. No HTTP or model access."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from rebuild import ROOT, NAMES, PROFILES, inputs, read


def payloads(build, profile, stage, plans):
    if profile == "stock" and stage == "F":
        raise ValueError("Test F was measured at 825 mV only")
    model = read(ROOT/"data/models.json")[build]["profile"]["model_name"]
    records = read(ROOT/"data"/build/profile/stage/"requests.json")
    for record in records:
        body = dict(model=model, **plans[stage][record["label"]])
        encoded = json.dumps(body, separators=(",", ":")).encode("utf8")
        if sha256(encoded).hexdigest() != record["request_sha256"]:
            raise ValueError("Unexpected request body for "+record["label"])
        yield encoded


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("build", choices=NAMES)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("stage", choices=("B", "CE", "D", "F"))
    parser.add_argument("output", type=Path, help="New JSON Lines file")
    args = parser.parse_args()
    if args.stage == "F" and args.profile != "uv":
        parser.error("Test F is available for uv only")
    bodies = list(payloads(args.build, args.profile, args.stage, inputs()[0]))
    with args.output.open("xb") as out:
        out.write(b"\n".join(bodies)+b"\n")
    print("Exported", len(bodies), "verified request bodies, including setup requests")
