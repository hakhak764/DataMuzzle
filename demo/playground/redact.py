"""Mask personal data in text from the command line (rules only, nothing leaves the machine).

    python demo/playground/redact.py "Call Wei Zhang on 415-555-0132"
    echo "..." | python demo/playground/redact.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from gateway.pii import redact  # noqa: E402

text = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else sys.stdin.read()
masked, mapping = redact(text)
print(masked)
for tag, value in mapping.items():
    print(f"  {tag} = {value}", file=sys.stderr)
