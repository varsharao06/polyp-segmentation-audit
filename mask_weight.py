"""Lower bounds on evaluation weight for reported shared mask groups."""

import json
from fractions import Fraction
from pathlib import Path

REPORT = Path(__file__).with_name("recorded.json")
TESTS = ("kvasir", "clinicdb", "colondb", "etis", "cvc300")
PAIR = ("colondb", "cvc300")


def count(n):
    if type(n) is not int or n < 0:
        raise ValueError("Expected a nonnegative integer")
    return n


def audit(data):
    counts = data["manifest_check"]["counts"]
    if set(counts) != set(TESTS) | {"train", "validation"}:
        raise ValueError("Unexpected benchmark splits")
    sizes = {key: count(counts[key]) for key in TESTS}
    if not all(sizes.values()):
        raise ValueError("Empty test split")
    mask = data["saved_duplicate_report"]["mask"]
    groups = count(mask["shared"][" / ".join(PAIR)])
    if groups > min(sizes[key] for key in PAIR):
        raise ValueError("More shared groups than available rows")
    if count(mask["within"].get("cvc300", 0)):
        raise ValueError("Cannot infer one CVC-300 row per group")
    direct = data["direct_mask_comparison"]
    checked = count(direct["candidate_pairs_checked"])
    identical = count(direct["byte_identical_processed_mask_pairs"])
    if not groups == checked == identical:
        raise ValueError("Group and comparison totals disagree")

    # Each distinct group contains at least one row on each side.
    # Additional occurrences in ColonDB cannot be inferred from group counts.
    total = sum(sizes.values())
    row = {key: Fraction(groups, total) for key in PAIR}
    split = {key: Fraction(groups, len(TESTS) * sizes[key]) for key in PAIR}

    def percentages(parts):
        return {
            "by_split": {k: float(100 * v) for k, v in parts.items()},
            "total": float(100 * sum(parts.values())),
        }

    return {
        "test_rows": total,
        "test_sizes": sizes,
        "shared_groups": groups,
        "minimum_rows": len(PAIR) * groups,
        "minimum_weight_percent": {
            "Equal weight per row": percentages(row),
            "Equal weight per test set": percentages(split),
        },
    }


if __name__ == "__main__":
    print(json.dumps(audit(json.loads(REPORT.read_text(encoding="utf-8"))), indent=2))
