"""Independent review of the PraNet benchmark layout. Outputs aggregates only."""

import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path, PureWindowsPath

import yaml
from PIL import Image

TESTS = {
    "kvasir": ("Kvasir", "test_kvasir.tsv", 100),
    "clinicdb": ("CVC-ClinicDB", "test_cvc_clinicdb.tsv", 62),
    "colondb": ("CVC-ColonDB", "test_cvc_colondb.tsv", 380),
    "etis": ("ETIS-LaribPolypDB", "test_etis_laribpolypdb.tsv", 196),
    "cvc300": ("CVC-300", "test_cvc_300.tsv", 60),
}
SPLITS = {
    "train": ("train_pranet_train.tsv", 1232),
    "validation": ("val_pranet.tsv", 218),
    **{k: (v[1], v[2]) for k, v in TESTS.items()},
}
MANIFESTS = "data/processed/manifests/"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def relative(value):
    require(
        isinstance(value, str) and value.strip() and not PureWindowsPath(value).anchor,
        "Invalid relative path",
    )
    p = Path(value.replace(chr(92), "/"))
    require(p.parts and ".." not in p.parts, "Path traversal")
    return p


def local(root, path):
    p = (root / path).resolve()
    require(p.is_relative_to(root), "File outside project")
    return p


def read(path, expected):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = csv.reader(f, delimiter="\t")
        require(
            next(rows, None) == ["image", "mask"], "Expected image and mask columns"
        )
        pairs = []
        for row in rows:
            require(len(row) == 2, "Invalid TSV row")
            i, m = map(relative, row)
            require(i.stem == m.stem and m.suffix.lower() == ".png", "Pair mismatch")
            pairs.append((i, m))
    require(len(pairs) == expected, "Unexpected split size")
    for j in range(2):
        require(len({r[j] for r in pairs}) == expected, "Repeated path")
    return pairs


def partition(rows, seed=42):
    order = list(range(len(rows)))
    random.Random(seed).shuffle(order)
    selected = set(order[: round(len(rows) * 0.15)])
    return tuple(
        [r for i, r in enumerate(rows) if (i in selected) == val]
        for val in (False, True)
    )


def manifests(folder, config):
    data = yaml.safe_load(config.read_text(encoding="utf8"))["data"]
    require(data.get("data_root", ".") == ".", "Expected project-relative data")
    settings = {
        "train": data["train_manifest"],
        "validation": data["val_manifest"],
        **data["test_manifests"],
    }
    require(set(data["test_manifests"]) == set(TESTS), "Test list mismatch")
    full = read(local(folder, Path("train_pranet.tsv")), 1450)
    splits = {}
    for key, (filename, count) in SPLITS.items():
        require(
            relative(settings[key]) == Path(MANIFESTS) / filename,
            "Unexpected split configuration",
        )
        splits[key] = read(local(folder, Path(filename)), count)
    require(
        partition(full) == (splits["train"], splits["validation"]),
        "Seed 42 partition differs",
    )
    for a, b in combinations(splits, 2):
        for j in range(2):
            require(
                {x[j] for x in splits[a]}.isdisjoint(x[j] for x in splits[b]),
                "Cross-split path reuse",
            )
    return splits


def summarize(groups):
    within = Counter()
    across = Counter()
    for roles in groups.values():
        for key, n in roles.items():
            if n > 1:
                within[key] += 1
        for pair in combinations(sorted(roles), 2):
            across[" / ".join(pair)] += 1
    return {"within": dict(within), "shared": dict(across)}


def inspect_file(path, mask):
    with Image.open(path) as im:
        im.load()
        size = im.size
        if mask:
            require(
                im.format == "PNG" and im.mode in {"1", "L"},
                "Expected single-channel PNG",
            )
            require(sum(im.convert("L").histogram()[1:255]) == 0, "Nonbinary mask")
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").digest()
    return size, digest


def mask_path(root, role, path):
    # Only the known ClinicDB directory has a case mismatch in the shared copy.
    p = local(root, path)
    expected = Path("data/processed/cleaned_masks/CVC-ClinicDB")
    if role == "clinicdb" and path.parent == expected and not p.parent.exists():
        p = local(root, expected.parent / "cvc-clinicdb" / path.name)
    return p


def run(root):
    root = root.resolve()
    splits = manifests(
        local(root, Path(MANIFESTS)), local(root, Path("configs/baseline_unet.yaml"))
    )
    groups = {kind: defaultdict(Counter) for kind in ("images", "masks")}
    for role, pairs in splits.items():
        for i, m in pairs:
            image_size, a = inspect_file(local(root, i), False)
            mask_size, b = inspect_file(mask_path(root, role, m), True)
            require(image_size == mask_size, "Dimension mismatch")
            groups["images"][a][role] += 1
            groups["masks"][b][role] += 1
    duplicate = {k: summarize(v) for k, v in groups.items()}
    issues = any(any(v.values()) for v in duplicate.values())
    return {
        "status": "review_required" if issues else "no_exact_matches_found",
        "pairs": {k: len(v) for k, v in splits.items()},
        "duplicate_groups": duplicate,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("project", type=Path)
    args = cli.parse_args()
    try:
        report = run(args.project)
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        csv.Error,
        yaml.YAMLError,
        Image.DecompressionBombError,
    ):
        cli.exit(
            2,
            "Check the input paths, configuration, split membership and mask format locally.\n",
        )
    print(json.dumps(report, indent=2))
    raise SystemExit(int(report["status"] == "review_required"))
