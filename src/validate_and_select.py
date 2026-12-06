"""Compare predeclared candidate pipelines on validation frames and lock one."""

from __future__ import annotations

import json
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from cell_counting import PipelineConfig, run_pipeline
from select_frames import DEFAULT_DATA_ROOT, PROJECT_ROOT


SPLIT_CSV = PROJECT_ROOT / "selected_frames.csv"
REFERENCE_CSV = PROJECT_ROOT / "development_validation_references.csv"
RESULTS_CSV = PROJECT_ROOT / "validation_results.csv"
PREDICTIONS_CSV = PROJECT_ROOT / "validation_predictions.csv"
FINAL_CONFIG_JSON = PROJECT_ROOT / "final_pipeline.json"


CANDIDATES = [
    PipelineConfig(
        name="Pipeline A: Gaussian 3x3 + Otsu",
        intensity="original",
        filter_name="gaussian3",
        segmentation="otsu",
        min_area=30,
    ),
    PipelineConfig(
        name="Pipeline B: Gaussian 3x3 + fixed threshold 32",
        intensity="original",
        filter_name="gaussian3",
        segmentation="fixed",
        fixed_threshold=32,
        min_area=30,
    ),
    PipelineConfig(
        name="Pipeline C: Gaussian 3x3 + adaptive mean (51, C=2)",
        intensity="original",
        filter_name="gaussian3",
        segmentation="adaptive_mean",
        adaptive_block_size=51,
        adaptive_c=2,
        min_area=30,
    ),
]

BASELINE = PipelineConfig(name="Baseline: Otsu + connected components", min_area=30)


def load_validation() -> tuple[list[tuple[int, np.ndarray, int]], dict[int, int]]:
    split = pd.read_csv(SPLIT_CSV)
    validation = split[split["group"] == "Validation"]
    references = pd.read_csv(REFERENCE_CSV)
    references = references[references["group"] == "Validation"].set_index("frame_index")
    items = []
    for row in validation.itertuples(index=False):
        frame = int(row.frame_index)
        image = cv2.imread(str(DEFAULT_DATA_ROOT / "01" / f"t{frame:03d}.tif"), cv2.IMREAD_UNCHANGED)
        if image is None or image.ndim != 2:
            raise ValueError(f"Unable to read validation image 01/t{frame:03d}.tif")
        truth = int(references.loc[frame, "reference_cell_count"])
        items.append((frame, image, truth))
    return items, {frame: truth for frame, _, truth in items}


def evaluate(config: PipelineConfig, items: list[tuple[int, np.ndarray, int]]) -> tuple[dict[str, object], list[dict[str, object]]]:
    rows: list[dict[str, object]] = []
    durations: list[float] = []
    for frame, image, truth in items:
        start = time.perf_counter()
        result = run_pipeline(image, config)
        durations.append(time.perf_counter() - start)
        prediction = int(result["count"])
        rows.append(
            {
                "pipeline": config.name,
                "frame_index": frame,
                "reference_count": truth,
                "predicted_count": prediction,
                "signed_error": prediction - truth,
                "absolute_error": abs(prediction - truth),
            }
        )
    errors = np.asarray([row["signed_error"] for row in rows], dtype=float)
    complexity = int(config.intensity != "original") + int(config.filter_name != "none")
    complexity += 1 + len(config.morphology) + int(config.watershed)
    summary = {
        "pipeline": config.name,
        "validation_mae": float(np.mean(np.abs(errors))),
        "validation_rmse": float(np.sqrt(np.mean(errors**2))),
        "validation_bias": float(np.mean(errors)),
        "exact_count_accuracy": float(np.mean(errors == 0)),
        "mean_processing_time_ms": float(np.mean(durations) * 1000),
        "complexity_score": complexity,
        "config_json": json.dumps(config.to_dict(), sort_keys=True),
    }
    return summary, rows


def main() -> None:
    items, _ = load_validation()
    baseline_summary, baseline_rows = evaluate(BASELINE, items)
    summaries = [baseline_summary]
    prediction_rows = baseline_rows
    for candidate in CANDIDATES:
        summary, rows = evaluate(candidate, items)
        summaries.append(summary)
        prediction_rows.extend(rows)

    result_frame = pd.DataFrame(summaries)
    candidate_mask = result_frame["pipeline"].str.startswith("Pipeline ")
    candidate_frame = result_frame[candidate_mask].sort_values(
        ["validation_mae", "validation_rmse", "mean_processing_time_ms", "complexity_score"],
        kind="stable",
    )
    selected = candidate_frame.iloc[0]
    results = result_frame.copy()
    results["selection"] = ""
    results.loc[results["pipeline"] == selected["pipeline"], "selection"] = "Selected"
    results.to_csv(RESULTS_CSV, index=False)
    pd.DataFrame(prediction_rows).to_csv(PREDICTIONS_CSV, index=False)

    config = json.loads(str(selected["config_json"]))
    config["morphology"] = list(config.get("morphology", []))
    lock_record = {
        "selected_pipeline": str(selected["pipeline"]),
        "selection_rule": "lowest validation MAE; ties: lower RMSE, shorter mean processing time, lower complexity",
        "validation_metrics": {
            "mae": float(selected["validation_mae"]),
            "rmse": float(selected["validation_rmse"]),
            "bias": float(selected["validation_bias"]),
            "exact_count_accuracy": float(selected["exact_count_accuracy"]),
            "mean_processing_time_ms": float(selected["mean_processing_time_ms"]),
        },
        "pipeline": config,
        "baseline": BASELINE.to_dict(),
        "test_reference_policy": "Test references must not be read until test_predictions_locked.csv is written.",
    }
    FINAL_CONFIG_JSON.write_text(json.dumps(lock_record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(results[["pipeline", "validation_mae", "validation_rmse", "validation_bias", "exact_count_accuracy", "mean_processing_time_ms", "selection"]].to_string(index=False))
    print(f"Locked selected validation pipeline in {FINAL_CONFIG_JSON}")


if __name__ == "__main__":
    main()
