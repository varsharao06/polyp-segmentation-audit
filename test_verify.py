import json
import unittest
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

import verify as v

RECORD = json.loads(Path(__file__).with_name("recorded.json").read_text())
M = RECORD["manifest_check"]
D = RECORD["saved_duplicate_report"]


class Review(unittest.TestCase):
    def test_partition_sizes(self):
        self.assertEqual(M["counts"], {k: n for k, (_, n) in v.SPLITS.items()})
        self.assertEqual(sum(M["counts"].values()), 2248)
        self.assertEqual(M["counts"]["train"] + M["counts"]["validation"], 1450)

    def test_shuffle_indices(self):
        indices = list(range(1450))
        a, b = v.partition(indices)
        self.assertEqual((len(a), len(b)), (1232, 218))
        self.assertEqual(sorted(a + b), indices)
        self.assertEqual((a, b), v.partition(indices, M["seed"]))

    def test_all_split_pairs(self):
        pairs = list(combinations(v.SPLITS, 2))
        self.assertEqual(len(pairs), M["split_comparisons"])
        self.assertIn(("colondb", "cvc300"), pairs)

    def test_recorded_group_counts(self):
        self.assertEqual(sum(D["image"]["within"].values()), 22)
        self.assertEqual(sum(D["mask"]["within"].values()), 14)
        self.assertEqual(D["image"]["shared"], {})
        self.assertEqual(
            D["mask"]["shared"]["colondb / cvc300"],
            RECORD["direct_mask_comparison"]["byte_identical_processed_mask_pairs"],
        )

    def test_cross_set_review(self):
        totals = RECORD["direct_mask_comparison"]
        self.assertEqual(set(totals.values()), {59})
        self.assertFalse(RECORD["official_archives_verified"])

    def test_counting_units(self):
        # A shared group contributes once for each pair of roles.
        result = v.summarize({0: {"colondb": 2, "cvc300": 1, "etis": 1}})
        self.assertEqual(result["within"], {"colondb": 1})
        self.assertEqual(len(result["shared"]), 3)
        self.assertEqual(result["shared"]["colondb / cvc300"], 1)

    def test_catalog_counts(self):
        self.assertEqual(M["images_with_matching_raw_mask_stem"], 2248)
        self.assertEqual(M["cleaned_masks_located_by_name"], 2248)

    def test_portability(self):
        self.assertEqual(
            v.relative(r"data\processed\manifests"), Path("data/processed/manifests")
        )

    def test_reject_escape(self):
        for p in ["/", "..", "data/../../outside", r"C:\data", r"..\file", ""]:
            with self.assertRaises(ValueError):
                v.relative(p)

    def test_case_fallback(self):
        with TemporaryDirectory() as d:
            root = Path(d).resolve()
            mask = Path("data/processed/cleaned_masks/CVC-ClinicDB")
            alternate = mask.parent / "cvc-clinicdb"
            self.assertEqual(
                v.mask_path(root, "clinicdb", mask / "x.png"),
                root / alternate / "x.png",
            )
            self.assertEqual(
                v.mask_path(root, "other", mask / "x.png"), root / mask / "x.png"
            )
            (root / mask).mkdir(parents=True)
            self.assertEqual(
                v.mask_path(root, "clinicdb", mask / "x.png"), root / mask / "x.png"
            )

    def test_invalid_header(self):
        with TemporaryDirectory() as d:
            p = Path(d) / "empty.tsv"
            p.touch()
            with self.assertRaises(ValueError):
                v.read(p, 1)
