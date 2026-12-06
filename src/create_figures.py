"""Create report figures from the already locked experiment and test outputs."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from cell_counting import PipelineConfig, run_pipeline, transform_intensity
from select_frames import DEFAULT_DATA_ROOT, PROJECT_ROOT


FIGURES = PROJECT_ROOT / "figures"
FIGURES.mkdir(exist_ok=True)
FINAL_LOCK = json.loads((PROJECT_ROOT / "final_pipeline.json").read_text(encoding="utf-8"))


def image(sequence: str, frame: int) -> np.ndarray:
    path = DEFAULT_DATA_ROOT / sequence / f"t{frame:03d}.tif"
    result = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if result is None:
        raise FileNotFoundError(path)
    return result


def config_from_dict(values: dict[str, object]) -> PipelineConfig:
    config = dict(values)
    config["morphology"] = tuple(config.get("morphology", ()))
    return PipelineConfig(**config)


def pipeline_flow() -> None:
    fig, ax = plt.subplots(figsize=(12, 2.5))
    ax.axis("off")
    labels = ["Ham gri görüntü", "Gaussian\n3 × 3", "Adaptif ortalama\neşikleme (51, C=2)", "Bağlı bileşen\nanalizi", "Alan ≥ 30 px\nsayım"]
    xs = np.linspace(0.09, 0.91, len(labels))
    for x, label in zip(xs, labels):
        ax.text(x, 0.55, label, ha="center", va="center", fontsize=11,
                bbox={"boxstyle": "round,pad=0.55", "facecolor": "#edf3f8", "edgecolor": "#28536b", "linewidth": 1.4})
    for left, right in zip(xs[:-1], xs[1:]):
        ax.annotate("", xy=(right - 0.075, 0.55), xytext=(left + 0.075, 0.55),
                    arrowprops={"arrowstyle": "->", "color": "#28536b", "lw": 1.6})
    ax.set_title("Şekil 1. Doğrulama ile seçilen nihai sayım akışı", fontsize=13, pad=4)
    fig.tight_layout()
    fig.savefig(FIGURES / "figure1_pipeline.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def transformations_and_histograms(frame: int = 34) -> None:
    raw = image("01", frame)
    dummy = PipelineConfig(name="histogram")
    variants = [
        ("Orijinal", transform_intensity(raw, "original", dummy)),
        ("Contrast stretching", transform_intensity(raw, "contrast_stretch", dummy)),
        ("Histogram equalization", transform_intensity(raw, "histogram_equalization", dummy)),
        ("CLAHE (2.0, 8×8)", transform_intensity(raw, "clahe", dummy)),
    ]
    fig, axes = plt.subplots(2, 4, figsize=(14, 6.2))
    colors = ["#334e68", "#168aad", "#d1495b", "#f4a261"]
    for i, ((label, arr), color) in enumerate(zip(variants, colors)):
        axes[0, i].imshow(arr, cmap="gray", vmin=0, vmax=255)
        axes[0, i].set_title(label, fontsize=10)
        axes[0, i].axis("off")
        axes[1, i].hist(arr.ravel(), bins=256, range=(0, 255), color=color, log=True)
        axes[1, i].set_xlim(0, 255)
        axes[1, i].set_xlabel("Gri seviye")
        if i == 0:
            axes[1, i].set_ylabel("Piksel sayısı (log)")
        axes[1, i].grid(alpha=0.18)
    fig.suptitle(f"Şekil 2. 01/t{frame:03d} karesinde yoğunluk dönüşümleri ve histogramlar", y=1.01, fontsize=13)
    fig.tight_layout()
    fig.savefig(FIGURES / "figure2_intensity_histograms.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def segmentation_morphology_comparison(frame: int = 34) -> None:
    raw = image("01", frame)
    segment_configs = [
        PipelineConfig(name="Otsu", filter_name="gaussian3", segmentation="otsu", min_area=30),
        PipelineConfig(name="Sabit 32", filter_name="gaussian3", segmentation="fixed", fixed_threshold=32, min_area=30),
        PipelineConfig(name="Adaptif Gaussian", filter_name="gaussian3", segmentation="adaptive_gaussian", adaptive_block_size=51, adaptive_c=2, min_area=30),
        PipelineConfig(name="Adaptif ortalama", filter_name="gaussian3", segmentation="adaptive_mean", adaptive_block_size=51, adaptive_c=2, min_area=30),
    ]
    morphology_configs = [
        PipelineConfig(name="İşlem yok", filter_name="gaussian3", segmentation="otsu", min_area=30),
        PipelineConfig(name="Erosion 3×3", filter_name="gaussian3", segmentation="otsu", morphology=("erode:3",), min_area=30),
        PipelineConfig(name="Dilation 3×3", filter_name="gaussian3", segmentation="otsu", morphology=("dilate:3",), min_area=30),
        PipelineConfig(name="Opening 3×3", filter_name="gaussian3", segmentation="otsu", morphology=("open:3",), min_area=30),
        PipelineConfig(name="Closing 3×3", filter_name="gaussian3", segmentation="otsu", morphology=("close:3",), min_area=30),
        PipelineConfig(name="Opening → Closing 3×3", filter_name="gaussian3", segmentation="otsu", morphology=("open:3", "close:3"), min_area=30),
        PipelineConfig(name="Closing → Opening 3×3", filter_name="gaussian3", segmentation="otsu", morphology=("close:3", "open:3"), min_area=30),
        PipelineConfig(name="Opening → Closing 5×5", filter_name="gaussian3", segmentation="otsu", morphology=("open:5", "close:5"), min_area=30),
    ]
    fig, axes = plt.subplots(2, 4, figsize=(14, 7.2))
    for ax, config in zip(axes[0], segment_configs):
        result = run_pipeline(raw, config)
        ax.imshow(result["mask"], cmap="gray", vmin=0, vmax=255)
        ax.set_title(f"{config.name}\ncount={result['count']}", fontsize=9)
        ax.axis("off")
    for ax, config in zip(axes[1], morphology_configs):
        result = run_pipeline(raw, config)
        ax.imshow(result["mask"], cmap="gray", vmin=0, vmax=255)
        ax.set_title(f"{config.name}\ncount={result['count']}", fontsize=9)
        ax.axis("off")
    fig.suptitle(f"Şekil 3. 01/t{frame:03d} karesinde segmentasyon ve morfoloji karşılaştırması", y=1.01, fontsize=13)
    fig.tight_layout()
    fig.savefig(FIGURES / "figure3_segmentation_morphology.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def final_pipeline_stages(frame: int = 34) -> None:
    raw = image("01", frame)
    cfg = config_from_dict(FINAL_LOCK["pipeline"])
    result = run_pipeline(raw, cfg)
    accepted = result["accepted_mask"].astype(np.uint8)
    contours, _ = cv2.findContours(accepted, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    overlay = cv2.cvtColor(raw, cv2.COLOR_GRAY2RGB)
    cv2.drawContours(overlay, contours, -1, (40, 235, 115), 1)

    fig, axes = plt.subplots(1, 5, figsize=(16, 4))
    axes[0].imshow(raw, cmap="gray", vmin=0, vmax=255)
    axes[0].set_title("Orijinal")
    axes[1].imshow(result["filtered"], cmap="gray", vmin=0, vmax=255)
    axes[1].set_title("Gaussian 3×3")
    axes[2].imshow(result["mask"], cmap="gray", vmin=0, vmax=255)
    axes[2].set_title("Adaptif ortalama maskesi")
    axes[3].imshow(result["labels"], cmap="nipy_spectral")
    axes[3].set_title(f"Bağlı bileşen etiketleri ({result['count']})")
    axes[4].imshow(overlay)
    axes[4].set_title("Sayım sınırları")
    for ax in axes:
        ax.axis("off")
    fig.suptitle(f"Şekil 4. Nihai pipeline aşamaları: 01/t{frame:03d}", y=1.02, fontsize=13)
    fig.tight_layout()
    fig.savefig(FIGURES / "figure4_final_pipeline_stages.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def temporal_analysis() -> None:
    results = pd.read_csv(PROJECT_ROOT / "test_results.csv")
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.2), sharey=True)
    for block, ax in zip((1, 2, 3), axes):
        rows = results[results["test_block"] == block].sort_values("frame_index")
        x = rows["frame_index"].to_numpy()
        ax.plot(x, rows["reference_count"], "o-", label="Gerçek", linewidth=1.8, color="#173f5f")
        ax.plot(x, rows["baseline_prediction"], "s--", label="Baseline", linewidth=1.4, color="#ed553b")
        ax.plot(x, rows["final_pipeline_prediction"], "^--", label="Nihai pipeline", linewidth=1.4, color="#3caea3")
        ax.set_title(f"Test bloğu {block}")
        ax.set_xlabel("Kare numarası")
        ax.set_xticks(x)
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Hücre sayısı")
    axes[-1].legend(loc="best", fontsize=8)
    fig.suptitle("Şekil 5. Üç test bloğunda gerçek ve tahmin edilen hücre sayıları", y=1.02, fontsize=13)
    fig.tight_layout()
    fig.savefig(FIGURES / "figure5_temporal_counts.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def test_examples() -> None:
    results = pd.read_csv(PROJECT_ROOT / "test_results.csv")
    hardest = int(results.loc[results["final_absolute_error"].idxmax(), "frame_index"])
    baseline_extreme = int(results.loc[results["baseline_absolute_error"].idxmax(), "frame_index"])
    successes = results[results["baseline_absolute_error"] == 0]
    if successes.empty:
        raise ValueError("Test kümesinde baseline için tam doğru sayım örneği bulunamadı.")
    baseline_success = int(successes.sort_values("frame_index").iloc[0]["frame_index"])
    frames = [baseline_success, hardest, baseline_extreme]
    titles = ["Baseline tam doğru saydı", "Nihai yöntemin en büyük hatası", "Baseline'ın en büyük hatası"]
    cfg = config_from_dict(FINAL_LOCK["pipeline"])
    fig, axes = plt.subplots(2, 3, figsize=(13.5, 7.5))
    for col, (frame, descriptor) in enumerate(zip(frames, titles)):
        raw = image("02", frame)
        predicted = run_pipeline(raw, cfg)
        # Contrast stretch here is display-only; the predictions above use the locked pipeline.
        display = transform_intensity(raw, "contrast_stretch", cfg)
        row = results[results["frame_index"] == frame].iloc[0]
        axes[0, col].imshow(display, cmap="gray", vmin=0, vmax=255)
        axes[0, col].set_title(
            f"{descriptor}\n02/t{frame:03d}: gerçek {int(row.reference_count)}, "
            f"baseline {int(row.baseline_prediction)}, nihai {int(row.final_pipeline_prediction)}",
            fontsize=9,
        )
        axes[0, col].axis("off")
        axes[1, col].imshow(predicted["mask"], cmap="gray", vmin=0, vmax=255)
        axes[1, col].set_title("Nihai pipeline ikili maskesi", fontsize=9)
        axes[1, col].axis("off")
    fig.suptitle("Şekil 6. Başarılı, hatalı ve zorlayıcı test örnekleri", y=1.01, fontsize=13)
    fig.tight_layout()
    fig.savefig(FIGURES / "figure6_test_examples.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def development_inspection_contact_sheet() -> None:
    """Render all ten development frames with final-pipeline component contours."""
    selected = pd.read_csv(PROJECT_ROOT / "selected_frames.csv")
    development = selected[selected["group"] == "Development"].sort_values("frame_index")
    references = pd.read_csv(PROJECT_ROOT / "development_validation_references.csv")
    references = references[references["group"] == "Development"].set_index("frame_index")
    if len(development) != 10:
        raise ValueError(f"Expected 10 development frames; found {len(development)}")

    config = config_from_dict(FINAL_LOCK["pipeline"])
    fig, axes = plt.subplots(5, 2, figsize=(12, 18))
    for ax, row in zip(axes.flat, development.itertuples(index=False)):
        frame = int(row.frame_index)
        raw = image("01", frame)
        result = run_pipeline(raw, config)
        ax.imshow(raw, cmap="gray", vmin=0, vmax=255)
        ax.contour(result["accepted_mask"].astype(np.uint8), levels=[0.5], colors=["#42f57b"], linewidths=0.45)
        reference = int(references.loc[frame, "reference_cell_count"])
        error = int(result["count"]) - reference
        ax.set_title(f"01/t{frame:03d} | ref={reference}, tahmin={result['count']}, fark={error:+d}", fontsize=9)
        ax.axis("off")
    fig.suptitle("Geliştirme kümesi: tüm 10 kare, nihai pipeline bileşen sınırları", fontsize=13, y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(FIGURES / "development_inspection_contact_sheet.png", dpi=220, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    pipeline_flow()
    transformations_and_histograms()
    segmentation_morphology_comparison()
    final_pipeline_stages()
    temporal_analysis()
    test_examples()
    development_inspection_contact_sheet()
    for path in sorted(FIGURES.glob("figure*.png")):
        print(path.name, path.stat().st_size)


if __name__ == "__main__":
    main()
