"""Classical image processing pipelines for fluorescent cell counting."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import cv2
import numpy as np


@dataclass(frozen=True)
class PipelineConfig:
    name: str
    intensity: str = "original"
    filter_name: str = "none"
    segmentation: str = "otsu"
    morphology: tuple[str, ...] = ()
    min_area: int = 100
    adaptive_block_size: int = 51
    adaptive_c: int = 2
    fixed_threshold: int = 20
    clahe_clip_limit: float = 2.0
    clahe_tile_size: int = 8
    watershed: bool = False
    watershed_peak_fraction: float = 0.40
    watershed_kernel_size: int = 3

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["morphology"] = list(self.morphology)
        return result


def transform_intensity(image: np.ndarray, method: str, config: PipelineConfig) -> np.ndarray:
    image = np.asarray(image, dtype=np.uint8)
    if method == "original":
        return image.copy()
    if method == "contrast_stretch":
        low, high = np.percentile(image, [1.0, 99.5])
        if high <= low:
            return image.copy()
        stretched = (image.astype(np.float32) - low) * (255.0 / (high - low))
        return np.clip(stretched, 0, 255).astype(np.uint8)
    if method == "histogram_equalization":
        return cv2.equalizeHist(image)
    if method == "clahe":
        clahe = cv2.createCLAHE(
            clipLimit=config.clahe_clip_limit,
            tileGridSize=(config.clahe_tile_size, config.clahe_tile_size),
        )
        return clahe.apply(image)
    raise ValueError(f"Unknown intensity transform: {method}")


def spatial_filter(image: np.ndarray, method: str) -> np.ndarray:
    if method == "none":
        return image.copy()
    if method == "gaussian3":
        return cv2.GaussianBlur(image, (3, 3), 0)
    if method == "gaussian5":
        return cv2.GaussianBlur(image, (5, 5), 0)
    if method == "median5":
        return cv2.medianBlur(image, 5)
    if method == "sharpen3":
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
        return cv2.filter2D(image, -1, kernel)
    raise ValueError(f"Unknown spatial filter: {method}")


def threshold_image(image: np.ndarray, config: PipelineConfig) -> tuple[np.ndarray, float | None]:
    method = config.segmentation
    if method == "otsu":
        threshold, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
        return binary, float(threshold)
    if method == "fixed":
        _, binary = cv2.threshold(image, config.fixed_threshold, 255, cv2.THRESH_BINARY)
        return binary, float(config.fixed_threshold)
    if method in {"adaptive_gaussian", "adaptive_mean"}:
        block_size = config.adaptive_block_size
        if block_size < 3 or block_size % 2 == 0:
            raise ValueError("Adaptive block size must be an odd integer >= 3")
        adaptive_method = (
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C if method == "adaptive_gaussian" else cv2.ADAPTIVE_THRESH_MEAN_C
        )
        binary = cv2.adaptiveThreshold(
            image,
            255,
            adaptive_method,
            cv2.THRESH_BINARY,
            block_size,
            config.adaptive_c,
        )
        return binary, None
    raise ValueError(f"Unknown segmentation method: {method}")


def apply_morphology(binary: np.ndarray, operations: tuple[str, ...]) -> np.ndarray:
    result = binary.copy()
    for operation in operations:
        parts = operation.split(":")
        if len(parts) != 2:
            raise ValueError(f"Morphology operation should look like 'open:3': {operation}")
        name, size_text = parts
        size = int(size_text)
        if size < 1 or size % 2 == 0:
            raise ValueError("Morphology kernel size must be a positive odd integer")
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
        if name == "erode":
            result = cv2.erode(result, kernel)
        elif name == "dilate":
            result = cv2.dilate(result, kernel)
        elif name == "open":
            result = cv2.morphologyEx(result, cv2.MORPH_OPEN, kernel)
        elif name == "close":
            result = cv2.morphologyEx(result, cv2.MORPH_CLOSE, kernel)
        else:
            raise ValueError(f"Unknown morphology operation: {name}")
    return result


def count_components(binary: np.ndarray, min_area: int) -> tuple[int, np.ndarray, np.ndarray]:
    component_count, labels, stats, _ = cv2.connectedComponentsWithStats(binary, connectivity=8)
    accepted = np.zeros(component_count, dtype=bool)
    if component_count > 1:
        accepted[1:] = stats[1:, cv2.CC_STAT_AREA] >= min_area
    mask = accepted[labels]
    return int(accepted.sum()), labels, mask


def count_watershed(binary: np.ndarray, image: np.ndarray, config: PipelineConfig) -> tuple[int, np.ndarray, np.ndarray]:
    """Split touching foreground blobs with OpenCV's distance-marker watershed."""
    distance = cv2.distanceTransform(binary, cv2.DIST_L2, 5)
    peak = float(distance.max())
    if peak <= 0:
        return 0, np.zeros(binary.shape, np.int32), np.zeros(binary.shape, np.uint8)

    seed_threshold = peak * config.watershed_peak_fraction
    sure_foreground = np.uint8(distance >= seed_threshold) * 255
    n_markers, markers = cv2.connectedComponents(sure_foreground, connectivity=8)
    if n_markers <= 1:
        return count_components(binary, config.min_area)

    kernel_size = config.watershed_kernel_size
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    sure_background = cv2.dilate(binary, kernel, iterations=2)
    unknown = cv2.subtract(sure_background, sure_foreground)

    watershed_markers = markers.astype(np.int32) + 1
    watershed_markers[unknown == 255] = 0
    watershed_markers[sure_background == 0] = 1
    color = cv2.cvtColor(image, cv2.COLOR_GRAY2BGR)
    cv2.watershed(color, watershed_markers)

    object_ids = np.unique(watershed_markers)
    object_ids = object_ids[object_ids > 1]
    accepted_ids: list[int] = []
    for object_id in object_ids:
        if int(np.count_nonzero(watershed_markers == object_id)) >= config.min_area:
            accepted_ids.append(int(object_id))
    kept = np.isin(watershed_markers, accepted_ids).astype(np.uint8) * 255
    return len(accepted_ids), watershed_markers, kept


def run_pipeline(image: np.ndarray, config: PipelineConfig) -> dict[str, Any]:
    transformed = transform_intensity(image, config.intensity, config)
    filtered = spatial_filter(transformed, config.filter_name)
    thresholded, threshold_value = threshold_image(filtered, config)
    cleaned = apply_morphology(thresholded, config.morphology)
    if config.watershed:
        count, labels, accepted_mask = count_watershed(cleaned, filtered, config)
    else:
        count, labels, accepted_mask = count_components(cleaned, config.min_area)
    return {
        "count": int(count),
        "transformed": transformed,
        "filtered": filtered,
        "thresholded": thresholded,
        "mask": cleaned,
        "labels": labels,
        "accepted_mask": accepted_mask,
        "threshold_value": threshold_value,
    }

