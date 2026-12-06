"""Evaluate the committed locked predictions against test reference track IDs."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from select_frames import DEFAULT_DATA_ROOT, PROJECT_ROOT


PREDICTIONS_CSV = PROJECT_ROOT / "test_predictions_locked.csv"
LOCK_METADATA = PROJECT_ROOT / "test_predictions_lock.json"
RESULTS_CSV = PROJECT_ROOT / "test_results.csv"
METRICS_CSV = PROJECT_ROOT / "test_metrics.csv"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_locked_commit() -> None:
    metadata = json.loads(LOCK_METADATA.read_text(encoding="utf-8"))
    if sha256(PREDICTIONS_CSV) != metadata["predictions_sha256"]:
        raise RuntimeError("Locked prediction CSV hash changed; refusing test evaluation")
    if metadata["test_reference_files_opened"] or metadata["test_reference_values_read"]:
        raise RuntimeError("Lock metadata does not certify a reference-blind prediction stage")
    required = ["final_pipeline.json", "test_predictions_locked.csv", "test_predictions_lock.json"]
    for relpath in required:
        subprocess.run(
            ["git", "-C", str(PROJECT_ROOT), "ls-files", "--error-unmatch", relpath],
            check=True,
            capture_output=True,
            text=True,
        )
    status = subprocess.run(
        ["git", "-C", str(PROJECT_ROOT), "status", "--porcelain", "--", *required],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if status:
        raise RuntimeError(f"Locked files have uncommitted changes; refusing test evaluation: {status}")


def main() -> None:
    verify_locked_commit()
    predictions = pd.read_csv(PREDICTIONS_CSV)
    references = []
    for row in predictions.itertuples(index=False):
        frame = int(row.frame_index)
        label_path = DEFAULT_DATA_ROOT / "02_GT" / "TRA" / f"man_track{frame:03d}.tif"
        labels = cv2.imread(str(label_path), cv2.IMREAD_UNCHANGED)
        if labels is None or labels.ndim != 2:
            raise FileNotFoundError(f"Could not read test reference labels: {label_path}")
        positive_ids = np.unique(labels)
        positive_ids = positive_ids[positive_ids > 0]
        references.append(int(len(positive_ids)))

    predictions["reference_count"] = references
    predictions["baseline_signed_error"] = predictions["baseline_prediction"] - predictions["reference_count"]
    predictions["baseline_absolute_error"] = predictions["baseline_signed_error"].abs()
    predictions["final_signed_error"] = predictions["final_pipeline_prediction"] - predictions["reference_count"]
    predictions["final_absolute_error"] = predictions["final_signed_error"].abs()
    predictions.to_csv(RESULTS_CSV, index=False)

    summary_rows = []
    for label, prediction_column, signed_column, time_column in (
        ("Baseline", "baseline_prediction", "baseline_signed_error", "baseline_time_ms"),
        ("Final pipeline", "final_pipeline_prediction", "final_signed_error", "final_pipeline_time_ms"),
    ):
        errors = predictions[signed_column].to_numpy(dtype=float)
        summary_rows.append(
            {
                "method": label,
                "mae": float(np.mean(np.abs(errors))),
                "rmse": float(np.sqrt(np.mean(errors**2))),
                "bias": float(np.mean(errors)),
                "exact_count_accuracy": float(np.mean(errors == 0)),
                "mean_processing_time_ms": float(predictions[time_column].mean()),
            }
        )
    pd.DataFrame(summary_rows).to_csv(METRICS_CSV, index=False)
    print(predictions[["test_block", "frame_index", "reference_count", "baseline_prediction", "final_pipeline_prediction", "baseline_absolute_error", "final_absolute_error"]].to_string(index=False))
    print(pd.DataFrame(summary_rows).to_string(index=False))
    print(f"Saved test results: {RESULTS_CSV}")


if __name__ == "__main__":
    main()
