"""Summarize Sequence 01 development/validation images and reference counts.

This script deliberately never opens Sequence 02 pixels or labels.
"""

from __future__ import annotations

import csv
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from select_frames import DEFAULT_DATA_ROOT, PROJECT_ROOT


SPLIT_CSV = PROJECT_ROOT / "selected_frames.csv"
STATS_CSV = PROJECT_ROOT / "development_validation_image_stats.csv"
REFERENCES_CSV = PROJECT_ROOT / "development_validation_references.csv"


def main() -> None:
    split = pd.read_csv(SPLIT_CSV)
    selected = split[split["group"].isin(["Development", "Validation"])].copy()
    records: list[dict[str, object]] = []
    references: list[dict[str, object]] = []

    for row in selected.itertuples(index=False):
        frame = int(row.frame_index)
        image_path = DEFAULT_DATA_ROOT / "01" / f"t{frame:03d}.tif"
        label_path = DEFAULT_DATA_ROOT / "01_GT" / "TRA" / f"man_track{frame:03d}.tif"
        image = cv2.imread(str(image_path), cv2.IMREAD_UNCHANGED)
        labels = cv2.imread(str(label_path), cv2.IMREAD_UNCHANGED)
        if image is None or labels is None:
            raise FileNotFoundError(f"Could not read image/track label for 01/t{frame:03d}")
        if image.ndim != 2 or labels.ndim != 2 or image.shape != labels.shape:
            raise ValueError(f"Expected matching 2D arrays at frame {frame}: {image.shape}, {labels.shape}")

        q = np.percentile(image, [1, 25, 50, 75, 99])
        records.append(
            {
                "group": row.group,
                "sequence": "01",
                "frame_index": frame,
                "file_name": f"t{frame:03d}.tif",
                "height": int(image.shape[0]),
                "width": int(image.shape[1]),
                "dtype": str(image.dtype),
                "min": int(image.min()),
                "p01": float(q[0]),
                "p25": float(q[1]),
                "median": float(q[2]),
                "p75": float(q[3]),
                "p99": float(q[4]),
                "max": int(image.max()),
                "mean": float(image.mean()),
                "std": float(image.std()),
                "fraction_zero": float(np.mean(image == 0)),
            }
        )
        object_ids = np.unique(labels)
        object_ids = object_ids[object_ids > 0]
        references.append(
            {
                "group": row.group,
                "sequence": "01",
                "frame_index": frame,
                "file_name": f"t{frame:03d}.tif",
                "reference_cell_count": int(len(object_ids)),
                "source": "01_GT/TRA distinct positive track IDs",
            }
        )

    pd.DataFrame(records).sort_values(["group", "frame_index"]).to_csv(STATS_CSV, index=False)
    pd.DataFrame(references).sort_values(["group", "frame_index"]).to_csv(REFERENCES_CSV, index=False)
    print(f"Saved Sequence 01 image characteristics: {STATS_CSV}")
    print(f"Saved Sequence 01 reference counts: {REFERENCES_CSV}")
    print(pd.DataFrame(records).groupby("group").agg({"height": "first", "width": "first", "mean": "mean", "std": "mean"}))
    print(pd.DataFrame(references).groupby("group")["reference_cell_count"].agg(["min", "median", "max"]))


if __name__ == "__main__":
    main()
