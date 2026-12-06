"""Build the 6-8 page Turkish technical report as a PDF."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import statistics

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output" / "pdf" / "Fluo_N2DH_GOWT1_Technical_Report.pdf"
FONT_REGULAR_CANDIDATES = [
    Path(r"C:\Windows\Fonts\arial.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
]
FONT_BOLD_CANDIDATES = [
    Path(r"C:\Windows\Fonts\arialbd.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
]
FONT_REGULAR = next(path for path in FONT_REGULAR_CANDIDATES if path.exists())
FONT_BOLD = next(path for path in FONT_BOLD_CANDIDATES if path.exists())

pdfmetrics.registerFont(TTFont("Arial", str(FONT_REGULAR)))
pdfmetrics.registerFont(TTFont("Arial-Bold", str(FONT_BOLD)))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-Bold", italic="Arial", boldItalic="Arial-Bold")

NAVY = colors.HexColor("#173F5F")
BLUE = colors.HexColor("#20639B")
TEAL = colors.HexColor("#3CAEA3")
PALE = colors.HexColor("#EAF1F6")
GRID = colors.HexColor("#D6DEE5")
TEXT = colors.HexColor("#24323D")


def csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def p(text: str, style: ParagraphStyle):
    return Paragraph(text, style)


def make_styles():
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle("BodyTR", parent=styles["BodyText"], fontName="Arial", fontSize=9.2,
                              leading=12.2, textColor=TEXT, spaceAfter=5.2, alignment=TA_LEFT))
    styles.add(ParagraphStyle("SmallTR", parent=styles["BodyText"], fontName="Arial", fontSize=7.6,
                              leading=9.4, textColor=TEXT, spaceAfter=2.5))
    styles.add(ParagraphStyle("TinyTR", parent=styles["BodyText"], fontName="Arial", fontSize=6.3,
                              leading=7.5, textColor=TEXT, spaceAfter=0))
    styles.add(ParagraphStyle("TitleTR", parent=styles["Title"], fontName="Arial-Bold", fontSize=20,
                              leading=25, textColor=NAVY, alignment=TA_CENTER, spaceAfter=9))
    styles.add(ParagraphStyle("SubtitleTR", parent=styles["BodyText"], fontName="Arial", fontSize=11,
                              leading=15, textColor=BLUE, alignment=TA_CENTER, spaceAfter=5))
    styles.add(ParagraphStyle("H1TR", parent=styles["Heading1"], fontName="Arial-Bold", fontSize=14,
                              leading=17, textColor=NAVY, spaceBefore=5, spaceAfter=6, keepWithNext=True))
    styles.add(ParagraphStyle("H2TR", parent=styles["Heading2"], fontName="Arial-Bold", fontSize=10.5,
                              leading=13, textColor=BLUE, spaceBefore=4, spaceAfter=4, keepWithNext=True))
    styles.add(ParagraphStyle("CaptionTR", parent=styles["BodyText"], fontName="Arial", fontSize=7.4,
                              leading=9, textColor=TEXT, alignment=TA_CENTER, spaceBefore=3, spaceAfter=5))
    styles.add(ParagraphStyle("CellTR", parent=styles["BodyText"], fontName="Arial", fontSize=7.0,
                              leading=8.3, textColor=TEXT, spaceAfter=0))
    styles.add(ParagraphStyle("CellHeadTR", parent=styles["BodyText"], fontName="Arial-Bold", fontSize=7.0,
                              leading=8.3, textColor=colors.white, spaceAfter=0, alignment=TA_CENTER))
    styles.add(ParagraphStyle("RefTR", parent=styles["BodyText"], fontName="Arial", fontSize=8.0,
                              leading=10.3, textColor=TEXT, leftIndent=14, firstLineIndent=-14, spaceAfter=5))
    return styles


ST = make_styles()


def table(data, widths, header=True, font=7.4, row_bands=True, repeat=1):
    formatted = []
    for ri, row in enumerate(data):
        formatted.append([
            cell if isinstance(cell, (Paragraph, Image)) else p(str(cell), ST["CellHeadTR"] if header and ri == 0 else ST["CellTR"])
            for cell in row
        ])
    commands = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.35, GRID),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if header:
        commands.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if row_bands and header:
        for r in range(1, len(data)):
            if r % 2 == 0:
                commands.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#F5F8FA")))
    return Table(formatted, colWidths=widths, repeatRows=repeat if header else 0, hAlign="LEFT", style=TableStyle(commands))


def on_page(canvas, doc):
    canvas.saveState()
    width, height = A4
    if doc.page > 1:
        canvas.setStrokeColor(GRID)
        canvas.setLineWidth(0.45)
        canvas.line(17 * mm, height - 14 * mm, width - 17 * mm, height - 14 * mm)
        canvas.setFont("Arial", 7.4)
        canvas.setFillColor(colors.HexColor("#5C6B75"))
        canvas.drawString(17 * mm, height - 11.5 * mm, "Görüntü İşleme Yüksek Lisans Ara Sınav Projesi")
    canvas.setStrokeColor(GRID)
    canvas.line(17 * mm, 13 * mm, width - 17 * mm, 13 * mm)
    canvas.setFont("Arial", 7.4)
    canvas.setFillColor(colors.HexColor("#5C6B75"))
    canvas.drawString(17 * mm, 8.5 * mm, "Fluo-N2DH-GOWT1 | Seed 14037")
    canvas.drawRightString(width - 17 * mm, 8.5 * mm, f"{doc.page}")
    canvas.restoreState()


def image_flow(name: str, max_width: float, max_height: float):
    path = ROOT / "figures" / name
    img = Image(str(path))
    factor = min(max_width / img.imageWidth, max_height / img.imageHeight)
    img.drawWidth = img.imageWidth * factor
    img.drawHeight = img.imageHeight * factor
    img.hAlign = "CENTER"
    return img


def clean_text(value: str) -> str:
    return value.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    selected = csv_rows(ROOT / "selected_frames.csv")
    stats = csv_rows(ROOT / "development_validation_image_stats.csv")
    refs = csv_rows(ROOT / "development_validation_references.csv")
    experiments = csv_rows(ROOT / "experiments.csv")
    validation = csv_rows(ROOT / "validation_results.csv")
    test_results = csv_rows(ROOT / "test_results.csv")
    test_metrics = csv_rows(ROOT / "test_metrics.csv")
    final_lock = json.loads((ROOT / "final_pipeline.json").read_text(encoding="utf-8"))

    dev_ids = [int(r["frame_index"]) for r in selected if r["group"] == "Development"]
    val_ids = [int(r["frame_index"]) for r in selected if r["group"] == "Validation"]
    test_by_block = {
        b: [int(r["frame_index"]) for r in selected if r["group"] == "Test" and int(r["test_block"]) == b]
        for b in (1, 2, 3)
    }
    test_count_values = [int(r["reference_count"]) for r in test_results]
    dev_count_values = [int(r["reference_cell_count"]) for r in refs if r["group"] == "Development"]
    val_count_values = [int(r["reference_cell_count"]) for r in refs if r["group"] == "Validation"]
    mean_zero_fraction = statistics.mean(float(r["fraction_zero"]) for r in stats) * 100
    metrics_by_method = {r["method"]: r for r in test_metrics}
    baseline_test = metrics_by_method["Baseline"]
    final_test = metrics_by_method["Final pipeline"]
    improvement = (float(baseline_test["mae"]) - float(final_test["mae"])) / float(baseline_test["mae"]) * 100

    doc = SimpleDocTemplate(
        str(OUTPUT), pagesize=A4, rightMargin=17 * mm, leftMargin=17 * mm,
        topMargin=19 * mm, bottomMargin=19 * mm,
        title="Klasik Görüntü İşleme ile Mikroskobik Hücre Sayımı",
        author="", subject="Fluo-N2DH-GOWT1 hücre segmentasyonu, sayımı ve zamansal analizi",
    )
    story = []

    # Page 1: problem, data, and split.
    story += [Spacer(1, 8 * mm), p("KLASİK GÖRÜNTÜ İŞLEME YÖNTEMLERİYLE MİKROSKOBİK GÖRÜNTÜLERDE HÜCRE SEGMENTASYONU, SAYIMI VE ZAMANSAL ANALİZİ", ST["TitleTR"]),
              p("Görüntü İşleme Dersi | Yüksek Lisans Ara Sınav Projesi", ST["SubtitleTR"]),
              p("Teknik rapor | 6 Aralık 2026 | Veri seçimi seed'i: 14037", ST["CaptionTR"]), Spacer(1, 4 * mm),
              p("<b>Özet.</b> Bu çalışmada Fluo-N2DH-GOWT1 eğitim verisinden 30 kare tekrarlanabilir biçimde seçilmiş; yoğunluk dönüşümleri, filtreler, eşikleme yöntemleri ve morfolojik işlemler 10 geliştirme karesinde karşılaştırılmıştır. Beş doğrulama karesinde en düşük MAE'yi veren pipeline, 3×3 Gaussian yumuşatma, 51×51 adaptif ortalama eşikleme (C=2) ve 30 piksel minimum bağlı bileşen alanından oluşur. Kilitli 15 karelik testte nihai pipeline MAE=4,40; Otsu baseline MAE=11,47 üretmiştir. Nihai yöntem daha düşük mutlak hataya karşın testte hiçbir kareyi tam doğru saymamış ve negatif bias göstermiştir. Görsel inceleme, ikili maskelerde arka plan birleşmesi ve yoğun hücre kümelerinde eksik sayım bulunduğunu ortaya koymuştur.", ST["BodyTR"]),
              p("1. Giriş ve problem tanımı", ST["H1TR"]),
              p("Hücre sayımı, mikroskop görüntüsünde parlak hücre sinyallerini arka plandan ayırıp her karedeki nesne sayısını tahmin etmeyi gerektirir. Gürültü, hücre parlaklığındaki değişim, temas eden hücreler ve düzensiz arka plan tek bir eşik değerini yetersiz bırakabilir. Bu proje, derin öğrenme veya hazır nesne dedektörü kullanmadan klasik görüntü işleme adımlarını kontrollü deneylerle karşılaştırır. Başarı, piksel maskesi benzerliğiyle değil, kare başına hücre sayısının referans iz kimliği sayımıyla karşılaştırılmasıyla ölçülür.", ST["BodyTR"]),
              p("2. Veri seti ve deneysel tasarım", ST["H1TR"]),
              p("Cell Tracking Challenge sayfasında Fluo-N2DH-GOWT1, GFP-GOWT1 fare kök hücresi görüntülerinden oluşan bir 2D+zaman veri seti olarak listelenir; sayfa Leica TCS SP5 mikroskobu, 0,240 µm piksel boyutu ve 5 dakikalık zaman aralığı bildirir [1]. Bu çalışmadaki eğitim arşivi Sequence 01 ve 02'de 92'şer adet 1024×1024, 8 bit TIFF kare içerir. Referans sayımı, ilgili `TRA` görüntüsündeki sıfırdan büyük farklı iz kimliklerini sayar; bu sayı ikili bağlı bölge sayısı ile aynı olmak zorunda değildir.", ST["BodyTR"]),
              p(f"Seçilen Sequence 01 karelerinde piksellerin ortalama %{mean_zero_fraction:.1f}'i tam sıfırdır; medyan yoğunluk 0 iken üst yüzde 99 yoğunluk 64-71 aralığındadır. 01/t034 örneğinde hücreler yuvarlak/oval ve parlak çevreli, koyu merkezli görünür; parlaklık hücreden hücreye değişir. Seyrek arka plan ve düşük sinyal değerleri, global eşikleme ile gürültüyü ayırmayı zorlaştırır.", ST["BodyTR"])]

    split_table = [
        ["Veri grubu", "Sekans", "Seçilen kareler", "n"],
        ["Geliştirme", "01", ", ".join(f"t{x:03d}" for x in dev_ids), "10"],
        ["Doğrulama", "01", ", ".join(f"t{x:03d}" for x in val_ids), "5"],
        ["Test", "02", "B1: " + ", ".join(f"t{x:03d}" for x in test_by_block[1]) + "<br/>B2: " + ", ".join(f"t{x:03d}" for x in test_by_block[2]) + "<br/>B3: " + ", ".join(f"t{x:03d}" for x in test_by_block[3]), "15"],
    ]
    split_table = [[p(str(c), ST["CellHeadTR"] if i == 0 else ST["CellTR"]) for c in row] for i, row in enumerate(split_table)]
    story += [table(split_table, [70, 45, 355, 25]),
              p(f"Tablo 1. Seed = öğrenci numarası son beş hanesi (12011) + 2026 = 14037. Sequence 01 grupları arasında en az beş seçilmemiş kare, Sequence 02 test blokları arasında da en az beş seçilmemiş kare bırakılmıştır. Sequence 01 uygun bölünmeye 170 deterministik denemede ulaşmıştır. Referans sayıları geliştirmede {min(dev_count_values)}-{max(dev_count_values)}, doğrulamada {min(val_count_values)}-{max(val_count_values)}, testte {min(test_count_values)}-{max(test_count_values)} aralığındadır.", ST["CaptionTR"]), PageBreak()]

    # Page 2: method families and intensity figure.
    story += [p("3. Yöntem ve pipeline tasarımı", ST["H1TR"]),
              p("Baseline, gri seviyeli görüntüye Otsu global eşikleme uygular ve 8 komşuluklu bağlı bileşenleri sayar. Minimum alan eşiği geliştirme karelerinde 1-400 piksel arasında taranmış; MAE en düşük değerini 30 pikselde almıştır. Bu eşik deneylerin kalanında sabit tutulmuştur. Otsu, histogramdan otomatik tek global eşik seçer; adaptif eşikleme ise komşuluk alanına göre yerel eşik hesaplar [2].", ST["BodyTR"]),
              p("Yoğunluk aşamasında orijinal görüntü, yüzde 1-99,5 contrast stretching, histogram eşitleme ve CLAHE (clip limit 2, tile 8×8) karşılaştırılmıştır. Filtre deneyleri filtresiz, Gaussian 3×3 ve 5×5, median 5×5 ve 3×3 keskinleştirme çekirdeğini kapsar. Segmentasyon için sabit eşikler 16, 24 ve 32; Otsu; adaptif ortalama ve adaptif Gaussian (51×51, C=2) kullanılmıştır.", ST["BodyTR"]),
              p("Morfoloji deneylerinde eliptik 3×3 ve 5×5 yapı elemanlarıyla erosion, dilation, opening, closing ve iki işlem sırası değerlendirilmiştir. Erosion nesne sınırını küçültür; dilation büyütür; opening küçük beyaz gürültüyü azaltabilir, closing küçük boşlukları kapatabilir [3]. Bu veri örneklerinde temas etme az olduğu için distance transform destekli watershed de ayrı deney olarak denenmiştir. Bağlı bileşen alanı `connectedComponentsWithStats` çıktısındaki alan değerinden süzülür [4].", ST["BodyTR"]),
              p("Performans ölçütleri: MAE = ortalama mutlak sayım hatası; RMSE = büyük hatalara daha fazla ağırlık veren karekök ortalama karesel hata; Bias = tahmin eksi gerçek sayım ortalaması; Exact-count Accuracy = tam doğru kare oranı. Süre, görüntü başına pipeline çağrısıdır ve disk okumasını içermez.", ST["BodyTR"]),
              p("Çalıştırma ortamı: Python 3.11.9, OpenCV 5.0.0.93, NumPy 2.4.4, pandas 3.1.1 ve Matplotlib 3.11.1. Bağımlılıklar `requirements.txt` içinde sürüm kısıtlarıyla listelenmiştir.", ST["SmallTR"]),
              image_flow("figure2_intensity_histograms.png", 490, 250),
              p("Şekil 2. Geliştirme karesi 01/t034 için dönüşüm ve histogramlar. Histogram eşitleme arka plan gürültüsünü belirgin biçimde yükseltmiştir; contrast stretching hücre sinyalini görünür kılarken düşük yoğunluk bölgelerini de yaymıştır. Bu gözlem, sayım sonuçlarıyla birlikte yorumlanmalıdır.", ST["CaptionTR"]), PageBreak()]

    # Page 3: experiments.
    story += [p("4. Kontrollü deneyler ve parametre analizi", ST["H1TR"]),
              p("Tablo 2'de 21 konfigürasyonun tamamı aynı 10 geliştirme karesinde ölçülmüştür. E01 baseline'dır; E02-E08 yoğunluk/filtre etkilerini, E09-E13 segmentasyonu, E14-E21 morfoloji ve watershed'i karşılaştırır. Değerler yalnızca geliştirme referanslarından hesaplanmıştır.", ST["BodyTR"])]
    intensity_names = {"original": "Orijinal", "contrast_stretch": "Kontrast", "histogram_equalization": "Hist. eşit.", "clahe": "CLAHE"}
    filter_names = {"none": "Yok", "gaussian3": "Gauss3", "gaussian5": "Gauss5", "median5": "Median5", "sharpen3": "Keskin3"}
    seg_names = {"otsu": "Otsu", "fixed": "Sabit", "adaptive_gaussian": "Adaptif Gauss", "adaptive_mean": "Adaptif ort."}
    morph_names = {"erode": "Erozyon", "dilate": "Genişleme", "open": "Opening", "close": "Closing"}
    exp_data = [["ID", "Yoğunluk", "Filtre", "Segmentasyon", "Morfoloji", "Parametre", "MAE", "RMSE", "ms/kare"]]
    for row in experiments:
        config = json.loads(row["config_json"])
        morphology = "-".join(morph_names.get(op.split(":")[0], op) + op.split(":")[1] for op in config.get("morphology", [])) or "Yok"
        if config["segmentation"] == "fixed":
            parameter = f"T={config['fixed_threshold']}; A≥{config['min_area']}"
        elif config["segmentation"].startswith("adaptive"):
            parameter = f"b={config['adaptive_block_size']}; C={config['adaptive_c']}; A≥{config['min_area']}"
        elif config["watershed"]:
            parameter = f"peak={config['watershed_peak_fraction']}; A≥{config['min_area']}"
        elif config["intensity"] == "clahe":
            parameter = f"clip={config['clahe_clip_limit']}; tile={config['clahe_tile_size']}"
        else:
            parameter = f"A≥{config['min_area']}"
        exp_data.append([
            row["experiment_id"], intensity_names[config["intensity"]], filter_names[config["filter_name"]],
            seg_names[config["segmentation"]], morphology, parameter,
            f"{float(row['development_mae']):.1f}", f"{float(row['development_rmse']):.2f}", f"{float(row['mean_processing_time_ms']):.1f}",
        ])
    exp_table = [[p(str(c), ST["CellHeadTR"] if i == 0 else ST["TinyTR"]) for c in row] for i, row in enumerate(exp_data)]
    story += [table(exp_table, [24, 48, 42, 76, 72, 76, 35, 39, 43], repeat=1),
              p("Tablo 2. Kontrollü geliştirme deneyleri. A≥ minimum bağlı bileşen alanını; T sabit eşiği; b adaptif komşuluk boyutunu gösterir.", ST["CaptionTR"]),
              p("Histogram eşitleme (E07) MAE'yi 460'a çıkarmış ve yüzlerce küçük parlak bölge üretmiştir. Contrast stretching (E06, MAE 6,0) ile CLAHE (E08, 6,1), Gaussian3 + Otsu'ya (E02, 5,9) iyileşme getirmemiştir. Filtrelerde median5 en düşük hatayı (E04, 5,3) verirken keskinleştirme sayımı fazla artırmıştır (E05, 7,7). Eşikleme karşılaştırmasında adaptif ortalama E13 en düşük geliştirme MAE'sini (2,9), sabit T=32 E11 ise 3,5'i vermiştir. Adaptif Gaussian E12'nin MAE'si 4,0'dır.", ST["BodyTR"]),
              p("Morfoloji aynı Gaussian3 + Otsu tabanına uygulanmıştır. Dilation3 (MAE 4,7) ve closing3 (4,6) küçük iyileşme sağlarken erosion3 (9,0) hücre sinyalini kaybettirmiştir. Opening ve işlem sırası, sayım hatasını düşürmemiştir; 5×5 opening-closing (8,4) 3×3 sırasından (6,5) daha kötü olmuştur. Watershed deneyi 9,8 MAE ile fayda göstermemiştir. Bu veri örneklerinde morfolojik temizlik, eşikleme kaynaklı hücre/arka plan ayrımının yerini tutmamıştır.", ST["BodyTR"]), PageBreak()]

    # Page 4: validation and selected pipeline.
    story += [p("5. Doğrulama ve nihai pipeline seçimi", ST["H1TR"]),
              p("Üç aday pipeline, seçim ve parametre ayarı için kullanılmayan beş doğrulama karesinde karşılaştırılmıştır. MAE birincil ölçüt; eşitlikte RMSE, işlem süresi ve karmaşıklık sırasıyla kullanılmıştır. Baseline ayrıca kıyaslama satırı olarak verilmiştir.", ST["BodyTR"])]
    val_data = [["Pipeline", "Validation MAE", "RMSE", "Bias", "Exact", "ms/kare", "Seçim"]]
    for row in validation:
        val_data.append([
            row["pipeline"].replace("Pipeline ", ""), f"{float(row['validation_mae']):.2f}",
            f"{float(row['validation_rmse']):.2f}", f"{float(row['validation_bias']):+.2f}",
            f"{float(row['exact_count_accuracy'])*100:.0f}%", f"{float(row['mean_processing_time_ms']):.2f}",
            row.get("selection", ""),
        ])
    val_data = [[p(str(c), ST["CellHeadTR"] if i == 0 else ST["CellTR"]) for c in row] for i, row in enumerate(val_data)]
    story += [table(val_data, [175, 67, 55, 49, 44, 58, 44]),
              p("Tablo 3. Doğrulama performansı. Baseline bir aday olarak seçime dahil edilmemiştir.", ST["CaptionTR"]),
              p("Pipeline C doğrulama MAE=3,00 ile en düşük hata değerini almıştır. B'nin MAE'si 5,60, A'nın 6,80 ve baseline'ın 8,80'dir. C'nin ortalama işlem süresi 11,23 ms/kare olup B'den yaklaşık 1,6 ms daha yavaştır; öncelikli ölçüt MAE olduğu için C seçilmiştir. Nihai parametreler `final_pipeline.json` dosyasına kaydedilmiştir.", ST["BodyTR"]),
              image_flow("figure1_pipeline.png", 490, 105),
              p("Şekil 1. Nihai pipeline: orijinal gri görüntü, Gaussian 3×3, adaptif ortalama (51×51, C=2), bağlı bileşen analizi ve alanı en az 30 piksel olan bileşenlerin sayımı.", ST["CaptionTR"]),
              image_flow("figure4_final_pipeline_stages.png", 490, 145),
              p("Şekil 4. Geliştirme karesi 01/t034 için aşamalar. Koyu arka plan bölgelerinde adaptif eşik maskesinin genişlemesi ve bazı bileşenlerin birleşmesi, yalnızca sayım metriğinin maske kalitesini göstermediğini ortaya koyar. Bu karede sayım 24, iz kimliği referansı da 24'tür; sayısal eşleşme piksel maskesinin doğru olduğunu kanıtlamaz.", ST["CaptionTR"]), PageBreak()]

    # Page 5: independent test.
    story += [p("6. Bağımsız test sonuçları", ST["H1TR"]),
              p("Nihai pipeline ve baseline için test tahminleri, `02_GT/TRA` referans görüntüleri açılmadan üretilip `test_predictions_locked.csv` ve SHA-256 kilit kaydına yazılmış; dosyalar ayrı yerel commit'e alınmıştır. Test etiketleri bundan sonra okunmuştur. Tablo 4'te 15 kareye ait gerçek ve tahmin edilen sayılar ile mutlak hatalar yer alır.", ST["BodyTR"])]
    test_data = [["Blok", "Kare", "Gerçek", "Baseline", "Nihai", "Baseline |hata|", "Nihai |hata|"]]
    for row in test_results:
        test_data.append([
            row["test_block"], f"t{int(row['frame_index']):03d}", row["reference_count"],
            row["baseline_prediction"], row["final_pipeline_prediction"],
            row["baseline_absolute_error"], row["final_absolute_error"],
        ])
    test_data = [[p(str(c), ST["CellHeadTR"] if i == 0 else ST["CellTR"]) for c in row] for i, row in enumerate(test_data)]
    story += [table(test_data, [38, 55, 58, 66, 58, 94, 84]),
              p("Tablo 4. Test kareleri için referans ve tahminler. Kare numarası, `t` öneki olmadan sayısal gösterilmiştir.", ST["CaptionTR"])]
    metric_data = [["Yöntem", "MAE", "RMSE", "Bias", "Exact accuracy", "ms/kare"]]
    for row in test_metrics:
        metric_data.append([
            row["method"], f"{float(row['mae']):.2f}", f"{float(row['rmse']):.2f}", f"{float(row['bias']):+.2f}",
            f"{float(row['exact_count_accuracy'])*100:.1f}%", f"{float(row['mean_processing_time_ms']):.2f}",
        ])
    metric_data = [[p(str(c), ST["CellHeadTR"] if i == 0 else ST["CellTR"]) for c in row] for i, row in enumerate(metric_data)]
    story += [Spacer(1, 2 * mm), table(metric_data, [125, 62, 65, 60, 110, 75]),
              p("Tablo 5. Test kümesindeki özet performans ölçütleri.", ST["CaptionTR"]),
              p(f"Nihai pipeline test MAE'sini baseline'a göre %{improvement:.1f} azaltmıştır (4,40 karşı 11,47). RMSE 4,94'tür. Bununla birlikte nihai yöntemin Bias'ı -4,40 ve tam doğru sayım oranı %0'dır; baseline bir kareyi tam saymış (%6,7) ancak yoğun ikinci blokta ciddi fazla sayım yapmıştır. Böylece daha düşük ortalama hata, kare bazında güvenilir segmentasyon veya kusursuz tahmin anlamına gelmez.", ST["BodyTR"]), PageBreak()]

    # Page 6: temporal results.
    story += [p("7. Ardışık görüntülerde zamansal analiz", ST["H1TR"]),
              p("Test kareleri üç ayrı beş karelik blokta ele alınmıştır; bloklar arasında hücre eşlemesi yapılmamıştır. Şekil 5'te referans, baseline ve nihai sayımlar aynı eksende gösterilir. Her blok ayrı bir zaman segmentidir; bloklar arasındaki boşluklar nedeniyle aradaki karelerde değişim çıkarımı yapılmaz.", ST["BodyTR"]),
              image_flow("figure5_temporal_counts.png", 490, 220),
              p("Şekil 5. Gerçek ve tahmin edilen sayımlar. X ekseni kare indeksidir; çizgiler yalnızca aynı beş karelik blok içindeki ardışık kareleri birleştirir.", ST["CaptionTR"]),
              p("Blok 1'de referans 25'ten 24'e inerken nihai tahmin 23'ten 21'e düşer; eğilim doğru yönde olsa da sistematik eksik sayım görülür. Blok 2'de referans 26-28 aralığındadır. Baseline 49-62 aralığında aşırı sayım yaparken nihai pipeline 20-25 saymıştır; bu blokta nihai hata 1-7 hücre aralığına gerilemiştir. Blok 3'te referans 30'da sabit kalır. Nihai tahminler 22-29 arasında dalgalanır; dolayısıyla sabit gerçek sayıya rağmen maske ve eşik davranışı kareden kareye değişir.", ST["BodyTR"]),
              p("Bu deney bireysel hücre takibi yapmaz. Sayım farkları doğum/ölüm veya göç olarak yorumlanamaz; yalnızca kare bazındaki nesne sayısı tahminlerinin zamansal tutarlılığı değerlendirilebilir. Üç kısa blok, tüm sekansın popülasyon dinamiğini temsil etmez.", ST["BodyTR"]), PageBreak()]

    # Page 7: visual comparative evidence and discussion.
    story += [p("8. Görsel karşılaştırma ve hata analizi", ST["H1TR"]),
              p("Şekil 3'te aynı geliştirme karesinde sabit, global Otsu ve adaptif eşikleme maskeleri ile morfolojik işlemler karşılaştırılır. Adaptif ortalama doğrulama sayımında başarılı olmasına rağmen bazı koyu alanlarda arka planı da ön plana taşır. Erosion hücreleri küçültüp bazılarını minimum alanın altına düşürür; dilation temasları artırabilir. Bu sonuçlar, morfolojik işlem sırasının tek başına hücreleri güvenilir biçimde ayırmadığını gösterir.", ST["BodyTR"]),
              image_flow("figure3_segmentation_morphology.png", 460, 255),
              p("Şekil 3. 01/t034 karesinde segmentasyon ve morfoloji. İlk sıra eşikleme yöntemlerini; ikinci sıra 3×3 ve 5×5 morfolojik işlem/işlem sırası varyantlarını gösterir. Başlıklardaki count değeri aynı 30 piksel minimum alan filtresiyle elde edilmiştir.", ST["CaptionTR"]),
              p("Şekil 6 üç farklı sonucu yan yana gösterir: baseline'ın tam doğru saydığı t001 (25), nihai yöntemin en büyük hatası olan t072 (22 karşı 30) ve baseline'ın en büyük fazla sayımı olan t046 (62 karşı 28). Nihai yöntemin en yakın tahmini t044'tedir (25 karşı 26). Alt maskelerde geniş birleşik bölgeler görünür; zayıf sınırlar ve parlak gürültü bağlı bileşen sayımını bozabilir.", ST["BodyTR"]),
              image_flow("figure6_test_examples.png", 460, 250),
              p("Şekil 6. Başarılı, hatalı ve zorlayıcı üç test örneği. Üst sıra gösterim kontrastı artırılmış görüntüyü, alt sıra nihai pipeline maskesini gösterir; sayımlar orijinal piksellerden üretilmiştir.", ST["CaptionTR"]), PageBreak()]

    # Page 8: conclusion and references.
    story += [p("9. Tartışma ve sonuç", ST["H1TR"]),
              p("Deneyler, bu karelerde adaptif ortalama eşiklemenin geliştirme ve doğrulama sayım hatasını düşürdüğünü göstermiştir. Fakat histogram eşitleme gürültü bileşenlerini büyütmüş, keskinleştirme sayımı fazla artırmış, erosion ise eksik sayım üretmiştir. Watershed, seçilen global tepe oranı ve bu örneklerdeki yoğun sinyal yapısıyla beklenen iyileşmeyi sağlamamıştır. Bu nedenle sonuçlar, klasik yöntemler arasında en iyi sayım pipeline'ını gösterir; piksel maskesi kalitesi için ayrıca IoU/Dice hesabı yapılmamıştır.", ST["BodyTR"]),
              p("Nihai pipeline testte baseline'dan daha düşük MAE vermiş, ancak doğrulama MAE'si 3,00'dan test MAE'si 4,40'a yükselmiş ve hiçbir test karesinde tam doğru sayım elde etmemiştir. Negatif bias, test örneklerinde hücreleri kaçırma eğilimini; baseline'ın pozitif bias'ı ise gürültü veya birleşik parlak bölgeleri fazla sayma eğilimini gösterir. Pipeline'ın başka mikroskop ayarlarına, hücre tiplerine veya daha yoğun görüntülere aktarımı sınanmamıştır.", ST["BodyTR"]),
              p("Çalışmanın temel sınırlaması, tek eşik ve bağlı bileşen sayımının hücre merkezleri ile çevresindeki zayıf sinyal arasında kararlı bir ayrım kuramamasıdır. Bir sonraki bağımsız çalışma, adaptif eşik parametrelerini yeniden geliştirme/doğrulama verileri üzerinde ele almalı; ancak bu rapordaki kilitli test sonuçları değiştirilmemelidir. Daha fazla veri ve yeni, önceden belirlenmiş bir test örneklemi olmadan bu pipeline'ın genellenebilirliği ileri sürülemez.", ST["BodyTR"]),
              p("10. Kaynakça", ST["H1TR"]),
              p("[1] Cell Tracking Challenge. <i>2D+Time Datasets: Fluo-N2DH-GOWT1</i>. Veri kümesi tanımı ve resmi eğitim arşivi. <link href='https://celltrackingchallenge.net/2d-datasets/' color='#20639B'>celltrackingchallenge.net/2d-datasets</link> (erişim: 6 Aralık 2026).", ST["RefTR"]),
              p("[2] OpenCV. <i>Image Thresholding</i>. Sabit, adaptif ve Otsu eşikleme yöntemlerinin açıklaması. <link href='https://docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html' color='#20639B'>docs.opencv.org/4.x/d7/d4d/tutorial_py_thresholding.html</link> (erişim: 6 Aralık 2026).", ST["RefTR"]),
              p("[3] OpenCV. <i>Morphological Transformations</i>. Erosion, dilation, opening, closing ve yapı elemanları. <link href='https://docs.opencv.org/4.x/d9/d61/tutorial_py_morphological_ops.html' color='#20639B'>docs.opencv.org/4.x/d9/d61/tutorial_py_morphological_ops.html</link> (erişim: 6 Aralık 2026).", ST["RefTR"]),
              p("[4] OpenCV. <i>Structural Analysis and Shape Descriptors</i>. Connected components ve istatistik arayüzü. <link href='https://docs.opencv.org/4.x/d3/dc0/group__imgproc__shape.html' color='#20639B'>docs.opencv.org/4.x/d3/dc0/group__imgproc__shape.html</link> (erişim: 6 Aralık 2026).", ST["RefTR"]),
              p("Ek dosyalar: `main.ipynb`, `selected_frames.csv`, `experiments.csv`, `validation_results.csv`, `final_pipeline.json`, `test_predictions_locked.csv`, `test_results.csv` ve çalıştırma yönergeleri README'de bulunur. Orijinal veri seti ve görüntüleri kaynak deposuna dahil edilmemiştir.", ST["SmallTR"]),
              PageBreak(),
              p("Ek A. Geliştirme kümesinin görsel incelemesi", ST["H1TR"]),
              p("Seçilen 10 geliştirme karesinin her biri, orijinal görüntü üzerine nihai pipeline'ın kabul ettiği bağlı bileşen sınırları bindirilerek ayrı ayrı incelendi. Başlıkta kare indeksi, anotasyondan elde edilen referans sayım, tahmin ve işaretli fark verilir. Bu ek, geliştirme kümesinde kapsama ve tipik bölütleme hatalarını kare kare gözden geçirme kaydıdır.", ST["BodyTR"]),
              image_flow("development_inspection_contact_sheet.png", 470, 620),
              p("Ek Şekil A1. Geliştirme kümesindeki 10 karenin tamamı. Yeşil sınırlar nihai pipeline'ın saydığı bileşenleri gösterir; bu görseller yalnızca rapor/özel ders teslimi içindir ve GitHub'a konulmaz.", ST["CaptionTR"])]

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    build()
