"""Check the distributed files against SHA256SUMS using only the Python standard library."""
import hashlib
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent


def verify():
    names=set()
    for line in (ROOT/"SHA256SUMS").read_text(encoding="ascii").splitlines():
        sha, name=line.split("  ",1)
        path=ROOT/name
        if (name in names or not re.fullmatch("[0-9a-f]{64}",sha) or path.resolve()!=path
                or not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest()!=sha):
            raise ValueError("Checksum or path mismatch "+name)
        names.add(name)
    if not names:
        raise ValueError("Empty manifest")
    print("Verified",len(names),"files")


if __name__=="__main__":
    verify()
