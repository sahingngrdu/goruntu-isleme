"""Create the deterministic development, validation, and test frame split."""

from __future__ import annotations

import argparse
import csv
import itertools
import random
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_ROOT = PROJECT_ROOT / "data" / "raw" / "Fluo-N2DH-GOWT1"
STUDENT_SUFFIX = 12011
SEED = STUDENT_SUFFIX + 2026
SEQUENCE_LENGTH = 92
MIN_UNSELECTED_GAP = 5


def frame_indices(data_root: Path, sequence: str) -> list[int]:
    sequence_dir = data_root / sequence
    if not sequence_dir.is_dir():
        raise FileNotFoundError(f"Sequence directory not found: {sequence_dir}")
    found = sorted(
        int(match.group(1))
        for path in sequence_dir.glob("t*.tif")
        if (match := re.fullmatch(r"t(\d+)\.tif", path.name))
    )
    expected = list(range(SEQUENCE_LENGTH))
    if found != expected:
        raise ValueError(
            f"Expected frames t000..t{SEQUENCE_LENGTH - 1:03d} in {sequence}; "
            f"found {len(found)} files with indices {found[:3]}...{found[-3:]}"
        )
    return found


def select_sequence_01(rng: random.Random, indices: list[int]) -> tuple[list[int], list[int], int]:
    """Draw groups until every development/validation pair has five frames between."""
    max_attempts = 1_000_000
    for attempt in range(1, max_attempts + 1):
        sampled = rng.sample(indices, 15)
        validation = set(rng.sample(sampled, 5))
        development = set(sampled) - validation
        separated = all(
            abs(dev_frame - val_frame) >= MIN_UNSELECTED_GAP + 1
            for dev_frame in development
            for val_frame in validation
        )
        if separated:
            return sorted(development), sorted(validation), attempt
    raise RuntimeError("Could not find a valid Sequence 01 split after deterministic retries")


def select_sequence_02_blocks(rng: random.Random, indices: list[int]) -> list[int]:
    """Choose three starts with five unselected frames between 5-frame blocks."""
    block_length = 5
    last_start = len(indices) - block_length
    minimum_start_distance = block_length + MIN_UNSELECTED_GAP
    valid_starts = [
        starts
        for starts in itertools.combinations(range(last_start + 1), 3)
        if starts[1] - starts[0] >= minimum_start_distance
        and starts[2] - starts[1] >= minimum_start_distance
    ]
    starts = sorted(rng.choice(valid_starts))
    return [frame for start in starts for frame in range(start, start + block_length)]


def build_split(data_root: Path, seed: int = SEED) -> tuple[list[dict[str, object]], int]:
    seq01 = frame_indices(data_root, "01")
    seq02 = frame_indices(data_root, "02")
    rng = random.Random(seed)
    development, validation, attempts = select_sequence_01(rng, seq01)
    test = select_sequence_02_blocks(rng, seq02)

    rows: list[dict[str, object]] = []
    for group, sequence, frames in (
        ("Development", "01", development),
        ("Validation", "01", validation),
    ):
        for frame in frames:
            rows.append(
                {
                    "group": group,
                    "sequence": sequence,
                    "frame_index": frame,
                    "file_name": f"t{frame:03d}.tif",
                    "test_block": "",
                    "seed": seed,
                    "sequence01_attempt": attempts,
                }
            )

    block_starts = [test[i] for i in (0, 5, 10)]
    for block_number, start in enumerate(block_starts, start=1):
        for frame in range(start, start + 5):
            rows.append(
                {
                    "group": "Test",
                    "sequence": "02",
                    "frame_index": frame,
                    "file_name": f"t{frame:03d}.tif",
                    "test_block": block_number,
                    "seed": seed,
                    "sequence01_attempt": attempts,
                }
            )
    return rows, attempts


def validate_split(rows: list[dict[str, object]]) -> None:
    development = {int(r["frame_index"]) for r in rows if r["group"] == "Development"}
    validation = {int(r["frame_index"]) for r in rows if r["group"] == "Validation"}
    test = [r for r in rows if r["group"] == "Test"]
    assert len(development) == 10 and len(validation) == 5 and len(test) == 15
    assert all(abs(d - v) >= MIN_UNSELECTED_GAP + 1 for d in development for v in validation)
    blocks = [
        sorted(int(r["frame_index"]) for r in test if int(r["test_block"]) == block)
        for block in (1, 2, 3)
    ]
    assert all(len(block) == 5 and block == list(range(block[0], block[0] + 5)) for block in blocks)
    assert all(blocks[i + 1][0] - blocks[i][-1] - 1 >= MIN_UNSELECTED_GAP for i in range(2))
    all_keys = [(r["sequence"], r["frame_index"]) for r in rows]
    assert len(all_keys) == len(set(all_keys))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--output", type=Path, default=PROJECT_ROOT / "selected_frames.csv")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()

    rows, attempts = build_split(args.data_root, args.seed)
    validate_split(rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} frame selections to {args.output}")
    print(f"Seed: {args.seed}; Sequence 01 deterministic attempts: {attempts}")
    for group in ("Development", "Validation", "Test"):
        chosen = [str(r["frame_index"]) for r in rows if r["group"] == group]
        print(f"{group}: {', '.join(chosen)}")


if __name__ == "__main__":
    main()
