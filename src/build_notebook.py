"""Build the clean, reproducible main.ipynb deliverable."""

from pathlib import Path
from textwrap import dedent

import nbformat

from select_frames import PROJECT_ROOT


def markdown(source: str):
    return nbformat.v4.new_markdown_cell(dedent(source).strip())


def code(source: str):
    return nbformat.v4.new_code_cell(dedent(source).strip())


cells = [
    markdown("""
    # Fluo-N2DH-GOWT1 hücre segmentasyonu ve sayımı

    Bu notebook, klasik görüntü işleme ile hücre sayımını ve deneylerin değerlendirmesini yürütür. Görüntü ve anotasyonları `data/raw/Fluo-N2DH-GOWT1/` altına yerleştirin. Orijinal veri, görüntü çıktıları ve PDF raporu GitHub deposuna eklenmez.

    **Test güvenliği:** Nihai pipeline ve test tahminleri önceden kilitlenip commit edilmiştir. Notebook test tahminlerini yeniden oluşturmaz. Test anotasyonları yalnızca kilit dosyaları commit edilmiş ve değişmemişse değerlendirilir.
    """),
    markdown("## 1. Çalışma alanı ve veri seçimi"),
    code("""
    from pathlib import Path
    import sys
    import pandas as pd
    from IPython.display import Image, display

    ROOT = Path.cwd()
    if not (ROOT / "src" / "select_frames.py").is_file():
        raise FileNotFoundError("Notebooku proje kök klasöründe açın.")
    sys.path.insert(0, str(ROOT / "src"))
    DATA_ROOT = ROOT / "data" / "raw" / "Fluo-N2DH-GOWT1"
    if not DATA_ROOT.is_dir():
        raise FileNotFoundError(f"Veri seti bulunamadı: {DATA_ROOT}")
    print("Proje:", ROOT)
    print("Veri:", DATA_ROOT)
    print("Seed: 14037")
    """),
    code("""
    # Sabit bölünmeyi yeniden üretmek yerine depodaki seçim tablosunu göster.
    # Yeni bir tekrar deneyi başlatırken bu projeyi 217c2e7 öncesi aşamadan ayrı bir dala alın.
    selected = pd.read_csv(ROOT / "selected_frames.csv")
    display(selected)
    """),
    markdown("## 2. Geliştirme ve doğrulama verilerini inceleme"),
    code("""
    import inspect_development_validation

    # Yalnızca Sequence 01 görüntüleri ve anotasyonları okunur.
    inspect_development_validation.main()
    display(pd.read_csv(ROOT / "development_validation_image_stats.csv"))
    display(pd.read_csv(ROOT / "development_validation_references.csv"))
    """),
    markdown("## 3. Kontrollü geliştirme deneyleri"),
    code("""
    import run_experiments

    # 21 deneyin tamamı 10 geliştirme karesinde çalışır.
    run_experiments.main()
    experiments = pd.read_csv(ROOT / "experiments.csv")
    display(experiments[["experiment_id", "intensity", "filter", "segmentation", "morphology", "parameters_json", "development_mae", "development_rmse"]])
    """),
    markdown("## 4. Doğrulama ve pipeline seçimi"),
    code("""
    import validate_and_select

    # Üç aday pipeline 5 doğrulama karesinde karşılaştırılır.
    validate_and_select.main()
    display(pd.read_csv(ROOT / "validation_results.csv"))
    print((ROOT / "final_pipeline.json").read_text(encoding="utf-8"))
    """),
    markdown("""
    ## 5. Kilitli test tahminleri

    Test görüntülerine ait tahminler `test_predictions_locked.csv` dosyasına, test anotasyonları okunmadan önce yazılmış ve ayrı commit ile kaydedilmiştir. Burada kilitli tahminleri yeniden üretmeyin veya değiştirmeyin. Yeni bir deney tekrarı gerekiyorsa README'deki aşamalı Git talimatlarını izleyin.
    """),
    markdown("## 6. Kilitli test sonuçları"),
    code("""
    import evaluate_test

    # Değerlendirme koruması kilit dosyaları değiştirilmişse testi durdurur.
    try:
        evaluate_test.verify_locked_commit()
    except RuntimeError as error:
        print("Test anotasyonları okunmadı:", error)
    else:
        evaluate_test.main()
        display(pd.read_csv(ROOT / "test_metrics.csv"))
        display(pd.read_csv(ROOT / "test_results.csv"))
    """),
    markdown("## 7. Geliştirme karelerinin görsel incelemesi ve rapor şekilleri"),
    code("""
    import create_figures

    # Test ve geliştirme örnekleri dahil rapor şekilleri figures/ klasörüne yazılır.
    create_figures.main()
    for path in sorted((ROOT / "figures").glob("figure*.png")):
        print(path.name)
        display(Image(filename=str(path)))
    inspection_sheet = ROOT / "figures" / "development_inspection_contact_sheet.png"
    print("10 geliştirme karesinin inceleme sayfası:", inspection_sheet)
    display(Image(filename=str(inspection_sheet)))
    """),
    markdown("""
    ## Yorumlama notu

    Referans sayım, `TRA` anotasyonundaki sıfırdan büyük farklı iz kimliklerinin sayısıdır. Ölçütler hücre sayımını değerlendirir; piksel düzeyinde maske doğruluğu ölçülmemiştir. Nihai yöntemin test MAE'si baseline'dan düşüktür, ancak tam doğru sayım oranı sıfırdır. Raporun ekinde 10 geliştirme karesinin segmentasyon bindirmeleriyle görsel inceleme sayfası yer alır.
    """),
]

notebook = nbformat.v4.new_notebook(
    cells=cells,
    metadata={
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3.11"},
    },
)
notebook_path = PROJECT_ROOT / "main.ipynb"
nbformat.write(notebook, notebook_path)
print(f"Wrote clean notebook: {notebook_path}")
