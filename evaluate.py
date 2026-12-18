"""Run the engine over data/clip_signals.csv and compare with the reviewer labels.

    python evaluate.py [labelled.csv] [signals.csv]
"""

import csv
import sys
from pathlib import Path

from moderation import Signals, decide

ROOT = Path(__file__).resolve().parent
LABELS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "Reviewer-Labelled Clip Set (12 clips).csv"
SIGNALS = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "data" / "clip_signals.csv"

def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main() -> int:
    labels = {r["clip_id"]: r for r in read(LABELS)}
    mismatches = 0
    print(f"{'clip':9} {'engine':10} {'18+':5} {'rule(s)':16} {'reviewer':10} {'18+':5} ok")

    for row in read(SIGNALS):
        s = Signals.from_row(row)
        d = decide(s)
        lab = labels[s.clip_id]
        exp_dec = lab["reviewer_decision"]
        exp_age = lab["reviewer_age_restricted"].lower() == "true"
        ok = d.decision == exp_dec and d.age_restricted == exp_age
        mismatches += not ok

        print(f"{s.clip_id:9} {d.decision:10} {str(d.age_restricted):5} {','.join(d.rule_ids) or '-':16} "
              f"{exp_dec:10} {str(exp_age):5} {'OK' if ok else 'MISMATCH'}")
        
    print(f"\n{len(labels) - mismatches}/{len(labels)} match the reviewer labels")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
