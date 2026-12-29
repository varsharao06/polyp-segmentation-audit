# Polyp segmentation benchmark audit

**Team project · Varsha S Rao and collaborators**

**Review required · PraNet benchmark layout**

A file list can pass every row-count check and still hide repeated annotations. This project checks how polyp images and binary segmentation masks are assigned to training, validation and five test sets. It adapts the project’s Colab verification notebook and Python integrity checks into a local command that prints only aggregate results.

## Main finding

The saved independent cross-check identified 59 groups of identical processed mask files shared by CVC-300 and CVC-ColonDB. A fresh byte comparison confirmed all 59 candidate pairs. For each pair, the associated image files differed in byte length. This establishes that the image files differ at the byte level. Re-encoding could still preserve the same scene.

Both sets are held out for testing. Shared masks could affect a comparison across test sets. This finding alone cannot establish training leakage, an annotation error or patient overlap. Check the original releases and inspect the image-mask alignment privately before changing any data or reporting independent test performance.

## Partition checks

| Split | Image-mask pairs | Repeated image groups within split | Repeated mask groups within split |
|---|---:|---:|---:|
| Training | 1,232 | 0 | 0 |
| Validation | 218 | 0 | 0 |
| Kvasir | 100 | 0 | 0 |
| CVC-ClinicDB | 62 | 0 | 0 |
| CVC-ColonDB | 380 | 17 | 14 |
| ETIS-LaribPolypDB | 196 | 3 | 0 |
| CVC-300 | 60 | 2 | 0 |
| **Total** | **2,248** | **22** | **14** |

**Verified in this review.** Eight TSV files include the original 1,450-row pool and seven active splits. Replaying the original 15% validation split with seed 42 recovered the exact rows in order. The configuration referenced the correct seven splits. All 21 split combinations had distinct image and mask paths. Each of the 2,248 image names had a corresponding raw mask stem. The directory listing contained every referenced cleaned mask after accounting for the ClinicDB folder capitalization.

**From the saved reports.** The cleaning report recorded zero unreadable images, unreadable masks, dimension mismatches or masks requiring binarization. The integrity report found 36 groups within splits. The independent cross-check listed 95 groups in all. Its 73 mask groups include 14 within one test set and 59 across two test sets. Counting all 73 as within-split duplicates would double-count the shared groups. A group may contain more than two files.

**Scope.** The first integrity script checked 11 split combinations and skipped the 10 comparisons between test sets. The revised checker includes all 21. Only the 59 reported cross-set candidate pairs were freshly byte-compared. No full image decode, rehash of all 4,496 files, source archive authentication, patient matching or model training was performed for this review. There are no segmentation performance claims.

## Run the checks

Use Python 3.12 from this directory. The unit tests run without the private benchmark.

~~~bash
python -m pip install -r requirements.txt
python -m unittest -v
~~~

For a full local file check, point the command at an authorized copy of the project. It needs configs/baseline_unet.yaml, the eight files in data/processed/manifests, the referenced images in data/raw/pranet_benchmark and the referenced PNG masks in data/processed/cleaned_masks. Keep all private inputs outside this repository.

~~~bash
python verify.py /path/to/project
~~~

The checker handles the original Windows path separators and the lowercase cvc-clinicdb folder. It uses the manifest membership, so the additional 495 entries in that cleaned-mask folder do not enlarge the 62-row test set. It validates pair names, dimensions and single-channel binary PNG values. It groups repeated files by SHA-256 digest across all seven splits. This does not detect visually similar frames with different encodings.

| Exit code | Meaning |
|---|---|
| 0 | Structural checks completed with no identical file digests detected. Provenance and patient separation still need separate review. |
| 1 | Repeated files found. Inspect the aggregate categories locally. |
| 2 | Input validation failed. Check local configuration, paths and image formats. |

## Source and privacy

The source project contains Colab_Verification_Gate.ipynb, create_train_val_manifest.py, prepare_pranet_benchmark.py and integrity_check.py. The recorded aggregate file draws on the September 19–20, 2026 cleaning, integrity and independent cross-check reports and the new targeted checks above. This review package excludes clinical images, masks, file lists, private paths, individual file digests, predictions, model weights and original notebooks.
