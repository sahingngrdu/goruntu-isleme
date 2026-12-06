"""Run controlled classical image-processing experiments on development frames."""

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
AREA_SWEEP_CSV = PROJECT_ROOT / "baseline_area_sweep.csv"
EXPERIMENTS_CSV = PROJECT_ROOT / "experiments.csv"
PREDICTIONS_CSV = PROJECT_ROOT / "development_experiment_predictions.csv"


def load_development() -> tuple[pd.DataFrame, dict[int, np.ndarray], dict[int, int]]:
    split = pd.read_csv(SPLIT_CSV)
    development = split[split["group"] == "Development"].copy()
    refs = pd.read_csv(REFERENCE_CSV)
    refs = refs[refs["group"] == "Development"].set_index("frame_index")
    images: dict[int, np.ndarray] = {}
    reference_counts: dict[int, int] = {}
    for row in development.itertuples(index=False):
        frame = int(row.frame_index)
        image_path = DEFAULT_DATA_ROOT / "01" / f"t{frame:03d}.tif"
        image = cv2.imread(str(image_path), cv2.IMREAD_UNCHANGED)
        if image is None or image.ndim != 2:
            raise ValueError(f"Unable to read grayscale development frame: {image_path}")
        images[frame] = image
        reference_counts[frame] = int(refs.loc[frame, "reference_cell_count"])
    return development, images, reference_counts


def summarize_predictions(
    name: str,
    config_dict: dict[str, object],
    images: dict[int, np.ndarray],
    reference_counts: dict[int, int],
) -> tuple[dict[str, object], list[dict[str, object]]]:
    predictions: list[dict[str, object]] = []
    durations: list[float] = []
    for frame, image in images.items():
        start = time.perf_counter()
        result = run_pipeline(image, PipelineConfig(**config_dict))
        durations.append(time.perf_counter() - start)
        truth = reference_counts[frame]
        predictions.append(
            {
                "experiment_id": name,
                "frame_index": frame,
                "reference_count": truth,
                "predicted_count": result["count"],
                "signed_error": result["count"] - truth,
                "absolute_error": abs(result["count"] - truth),
            }
        )
    errors = np.array([p["predicted_count"] - p["reference_count"] for p in predictions], dtype=float)
    summary = {
        "experiment_id": name,
        "intensity": config_dict["intensity"],
        "filter": config_dict["filter_name"],
        "segmentation": config_dict["segmentation"],
        "morphology": " → ".join(config_dict.get("morphology", [])) or "none",
        "parameters_json": json.dumps(
            {
                key: config_dict[key]
                for key in (
                    "min_area", "adaptive_block_size", "adaptive_c", "fixed_threshold",
                    "clahe_clip_limit", "clahe_tile_size", "watershed", "watershed_peak_fraction",
                    "watershed_kernel_size",
                )
            },
            sort_keys=True,
        ),
        "development_mae": float(np.mean(np.abs(errors))),
        "development_rmse": float(np.sqrt(np.mean(errors**2))),
        "development_bias": float(np.mean(errors)),
        "development_exact_count_accuracy": float(np.mean(errors == 0)),
        "mean_processing_time_ms": float(np.mean(durations) * 1000),
        "config_json": json.dumps(config_dict, sort_keys=True),
    }
    return summary, predictions


def config_from_dict(data: dict[str, object]) -> PipelineConfig:
    normalized = dict(data)
    normalized["morphology"] = tuple(normalized.get("morphology", ()))
    return PipelineConfig(**normalized)


def main() -> None:
    _, images, reference_counts = load_development()

    area_rows = []
    for min_area in [1, 2, 5, 10, 15, 20, 25, 30, 50, 75, 100, 125, 150, 200, 250, 300, 400]:
        config = PipelineConfig(name=f"area_{min_area}", min_area=min_area)
        summary, _ = summarize_predictions(config.name, config.to_dict(), images, reference_counts)
        area_rows.append({"min_area": min_area, **{k: v for k, v in summary.items() if k != "experiment_id"}})
    area_frame = pd.DataFrame(area_rows).sort_values(
        ["development_mae", "development_rmse", "min_area"], kind="stable"
    )
    area_frame.to_csv(AREA_SWEEP_CSV, index=False)
    chosen_area = int(area_frame.iloc[0]["min_area"])
    print(f"Development-only baseline minimum area selection: {chosen_area} pixels")
    print(area_frame[["min_area", "development_mae", "development_rmse", "development_bias"]].to_string(index=False))

    specs: list[tuple[str, dict[str, object]]] = []

    def add(
        code: str,
        intensity: str = "original",
        filter_name: str = "none",
        segmentation: str = "otsu",
        morphology: tuple[str, ...] = (),
        **extra: object,
    ) -> None:
        config = PipelineConfig(
            name=code,
            intensity=intensity,
            filter_name=filter_name,
            segmentation=segmentation,
            morphology=morphology,
            min_area=chosen_area,
            **extra,
        )
        specs.append((code, config.to_dict()))

    # Contrast experiments; each row changes one operation from the baseline.
    add("E01", "original", "none", "otsu")
    add("E02", "original", "gaussian3", "otsu")
    add("E03", "original", "gaussian5", "otsu")
    add("E04", "original", "median5", "otsu")
    add("E05", "original", "sharpen3", "otsu")
    add("E06", "contrast_stretch", "gaussian3", "otsu")
    add("E07", "histogram_equalization", "gaussian3", "otsu")
    add("E08", "clahe", "gaussian3", "otsu")
    add("E09", "original", "gaussian3", "fixed", fixed_threshold=16)
    add("E10", "original", "gaussian3", "fixed", fixed_threshold=24)
    add("E11", "original", "gaussian3", "fixed", fixed_threshold=32)
    add("E12", "original", "gaussian3", "adaptive_gaussian", adaptive_block_size=51, adaptive_c=2)
    add("E13", "original", "gaussian3", "adaptive_mean", adaptive_block_size=51, adaptive_c=2)
    add("E14", "original", "gaussian3", "otsu", ("erode:3",))
    add("E15", "original", "gaussian3", "otsu", ("dilate:3",))
    add("E16", "original", "gaussian3", "otsu", ("open:3",))
    add("E17", "original", "gaussian3", "otsu", ("close:3",))
    add("E18", "original", "gaussian3", "otsu", ("open:3", "close:3"))
    add("E19", "original", "gaussian3", "otsu", ("close:3", "open:3"))
    add("E20", "original", "gaussian3", "otsu", ("open:5", "close:5"))
    add("E21", "original", "gaussian3", "otsu", (), watershed=True, watershed_peak_fraction=0.45)

    summaries: list[dict[str, object]] = []
    all_predictions: list[dict[str, object]] = []
    for code, config in specs:
        summary, predictions = summarize_predictions(code, config, images, reference_counts)
        summaries.append(summary)
        all_predictions.extend(predictions)

    results = pd.DataFrame(summaries)
    results.to_csv(EXPERIMENTS_CSV, index=False)
    pd.DataFrame(all_predictions).to_csv(PREDICTIONS_CSV, index=False)
    print(f"Saved {len(results)} development experiments to {EXPERIMENTS_CSV}")
    print(results[["experiment_id", "development_mae", "development_rmse", "development_bias", "mean_processing_time_ms"]].to_string(index=False))


if __name__ == "__main__":
    main()
