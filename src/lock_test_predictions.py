"""Apply already-selected methods to test images without reading test labels."""

from __future__ import annotations

import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np

from cell_counting import PipelineConfig, run_pipeline
from select_frames import DEFAULT_DATA_ROOT, PROJECT_ROOT


FINAL_CONFIG = PROJECT_ROOT / "final_pipeline.json"
SPLIT_CSV = PROJECT_ROOT / "selected_frames.csv"
PREDICTIONS_CSV = PROJECT_ROOT / "test_predictions_locked.csv"
LOCK_METADATA = PROJECT_ROOT / "test_predictions_lock.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def config_from_dict(data: dict[str, object]) -> PipelineConfig:
    normalized = dict(data)
    normalized["morphology"] = tuple(normalized.get("morphology", ()))
    return PipelineConfig(**normalized)


def main() -> None:
    if PREDICTIONS_CSV.exists() or LOCK_METADATA.exists():
        raise FileExistsError("Locked test prediction files already exist; refusing to overwrite them")
    lock = json.loads(FINAL_CONFIG.read_text(encoding="utf-8"))
    pipeline = config_from_dict(lock["pipeline"])
    baseline = config_from_dict(lock["baseline"])
    split_rows = []
    with SPLIT_CSV.open(newline="", encoding="utf-8") as stream:
        split_rows = [row for row in csv.DictReader(stream) if row["group"] == "Test"]

    records = []
    for row in split_rows:
        frame = int(row["frame_index"])
        image_path = DEFAULT_DATA_ROOT / "02" / f"t{frame:03d}.tif"
        image = cv2.imread(str(image_path), cv2.IMREAD_UNCHANGED)
        if image is None or image.ndim != 2:
            raise ValueError(f"Unable to read test image 02/t{frame:03d}.tif")

        start = time.perf_counter()
        baseline_count = int(run_pipeline(image, baseline)["count"])
        baseline_ms = (time.perf_counter() - start) * 1000
        start = time.perf_counter()
        final_count = int(run_pipeline(image, pipeline)["count"])
        final_ms = (time.perf_counter() - start) * 1000
        records.append(
            {
                "sequence": "02",
                "test_block": row["test_block"],
                "frame_index": frame,
                "file_name": f"t{frame:03d}.tif",
                "baseline_prediction": baseline_count,
                "final_pipeline_prediction": final_count,
                "baseline_time_ms": baseline_ms,
                "final_pipeline_time_ms": final_ms,
                "selected_pipeline": lock["selected_pipeline"],
            }
        )

    fields = list(records[0])
    with PREDICTIONS_CSV.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)

    metadata = {
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "selected_pipeline": lock["selected_pipeline"],
        "pipeline_config_sha256": sha256(FINAL_CONFIG),
        "selected_frames_sha256": sha256(SPLIT_CSV),
        "predictions_sha256": sha256(PREDICTIONS_CSV),
        "row_count": len(records),
        "test_reference_files_opened": False,
        "test_reference_values_read": False,
        "test_frames": [record["file_name"] for record in records],
    }
    LOCK_METADATA.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Locked {len(records)} baseline and final predictions without opening 02_GT/TRA")
    print(f"Predictions: {PREDICTIONS_CSV}")
    print(f"Lock record: {LOCK_METADATA}")


if __name__ == "__main__":
    main()
