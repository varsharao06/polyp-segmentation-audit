# Polyp segmentation · Shared mask weighting audit

**Team project · Varsha S Rao and collaborators**

## How much of the test average comes from rows with shared masks?

At least **118 of 798 test rows** belong to the 59 processed mask groups reported in both CVC-300 and CVC-ColonDB. Their minimum contribution to the weight of an average depends on the averaging rule.

| Averaging rule | Minimum weight of these rows |
|---|---:|
| Each row counts equally | 14.79% |
| Each of the five test sets counts equally | 22.77% |

These are lower bounds on **weight**, rounded to two decimal places. They cannot tell us whether the score would rise or fall if the rows were removed. Neither rule is assumed to have been used in a published evaluation.

## Why the two rules differ

CVC-300 has 60 rows. With equal weight per row it represents 60/798 of the benchmark, about 7.52%. With equal weight per test set it receives 20%. Since 59 of its 60 rows are in the reported shared groups, the averaging rule matters.

| Test set | Rows | Minimum rows in these groups |
|---|---:|---:|
| CVC-300 | 60 | 59 |
| CVC-ColonDB | 380 | 59 |
| Kvasir | 100 | 0 |
| CVC-ClinicDB | 62 | 0 |
| ETIS | 196 | 0 |

For equal rows, divide 118 by 798. For equal sets, average the five proportions, giving (59/60 + 59/380 + 0 + 0 + 0) / 5. Both calculations assume an arithmetic mean of per-row scores within each set. They do not apply to a metric calculated by pooling pixels first.

## What the counts establish

The [existing checker](verify.py) counts shared groups once per split pair. The [saved report](recorded.json) records 59 shared mask groups, 59 byte-identical mask comparisons and no repeated mask groups within CVC-300. Each shared group therefore accounts for one CVC-300 row and at least one CVC-ColonDB row.

CVC-ColonDB has 14 repeated mask groups internally. The summary does not identify how many of them intersect the 59 shared groups, so we do not add 14 to the count. The paired image files differed in byte size in all 59 comparisons. Shared masks alone cannot establish patient overlap, training leakage or model performance.

## Reproduce the calculation

From the repository root, run these commands with Python 3.12 and the standard library.

```sh
python mask_weight.py
python -m unittest -v test_mask_weight
```

The script reads only the existing aggregate report. The tests check the denominators, both weighting formulas, comparison totals and assumptions about group membership. No images, masks, manifests, patient identifiers or model outputs are needed.
