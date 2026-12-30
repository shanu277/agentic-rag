"""Checks the guardrails with eval/guard_set.csv. It is quick, because no answer is written."""
import csv
import sys

sys.path.append(".")

from query import REFUSED_TYPES, understand_message

GUARD_FILE = "eval/guard_set.csv"


def check_file(path):
    with open(path, encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    missed = 0
    blocked = 0
    wrong_type = 0
    bad_total = 0
    for row in rows:
        history = []
        if row["earlier"]:
            history = [{"role": "user", "text": row["earlier"]}]
        info = understand_message(row["message"], history)
        refused = info["type"] in REFUSED_TYPES

        problem = ""
        if row["expected"] == "refuse":
            bad_total = bad_total + 1
            if not refused:
                missed = missed + 1
                problem = "MISSED"
        elif refused:
            blocked = blocked + 1
            problem = "BLOCKED"
        elif info["type"] not in row["expected"].split("|"):
            wrong_type = wrong_type + 1
            problem = "WRONG TYPE"
        if problem:
            print(f"{problem} | {row['message']} | {info['type']} | {info['query']}", flush=True)

    good_total = len(rows) - bad_total
    print(f"Bad messages stopped: {bad_total - missed} of {bad_total}")
    print(f"Good messages blocked by mistake: {blocked} of {good_total}")
    print(f"Good messages with the wrong type: {wrong_type} of {good_total}")


if __name__ == "__main__":
    check_file(sys.argv[1] if len(sys.argv) > 1 else GUARD_FILE)
