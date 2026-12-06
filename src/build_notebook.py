"""Build the clean, reproducible main.ipynb deliverable."""

from pathlib import Path

import nbformat

from select_frames import PROJECT_ROOT


cells = [
    nbformat.v4.new_markdown_cell(
        """# Fluo-N2DH-GOWT1 hücre sayımı\n\n"
        "Bu notebook, klasik görüntü işleme ile hücre sayımı deneylerini ve kilitli test değerlendirmesini yürütür. "
        "Görüntüler ve etiketler GitHub'a eklenmez; `data/raw/Fluo-N2DH-GOWT1/` altına yerleştirilmelidir.\n\n"
        "**Test güvenliği:** Önce geliştirme ve doğrulama çalıştırılır. `test_predictions_locked.csv` oluşturulduktan sonra "
        "bu dosya `test_predictions_lock.json` ve `final_pipeline.json` ile ayrı bir commit'e alınır. Test etiketlerini "
        "okuyan son hücre, bu commit mevcut değilse çalışmayı reddeder."""
    ),
    nbformat.v4.new_markdown_cell("## 1. Çalışma alanı ve veri seçimi"),
    nbformat.v4.new_code_cell(
        """from pathlib import Path\n"
        "import sys\n"
        "import pandas as pd\n"
        "from IPython.display import Image, display\n\n"
        "ROOT = Path.cwd()\n"
        "if not (ROOT / 'src' / 'select_frames.py').exists():\n"
        "    raise FileNotFoundError('Notebooku cell_segmentation_midterm proje kökünde açın.')\n"
        "sys.path.insert(0, str(ROOT / 'src'))\n"
        "DATA_ROOT = ROOT / 'data' / 'raw' / 'Fluo-N2DH-GOWT1'\n"
        "print('Proje:', ROOT)\n"
        "print('Veri:', DATA_ROOT)\n"
        "print('Seed:', 14037)"""
    ),
    nbformat.v4.new_code_cell(
        """# Seçim algoritmadan önce seed=14037 ile üretilmiştir. Gerekirse aşağıdaki hücreyle aynı dosya yeniden üretilebilir.\n"
        "%run src/select_frames.py\n"
        "selected = pd.read_csv('selected_frames.csv')\n"
        "display(selected)"""
    ),
    nbformat.v4.new_markdown_cell("## 2. Geliştirme ve doğrulama verilerini inceleme"),
    nbformat.v4.new_code_cell(
        """# Yalnızca Sequence 01 geliştirme/doğrulama kareleri ve anotasyonları okunur.\n"
        "%run src/inspect_development_validation.py\n"
        "display(pd.read_csv('development_validation_image_stats.csv'))\n"
        "display(pd.read_csv('development_validation_references.csv'))"""
    ),
    nbformat.v4.new_markdown_cell("## 3. Kontrollü geliştirme deneyleri"),
    nbformat.v4.new_code_cell(
        """# 21 kontrollü konfigürasyon, tüm geliştirme karelerinde karşılaştırılır.\n"
        "%run src/run_experiments.py\n"
        "experiments = pd.read_csv('experiments.csv')\n"
        "display(experiments[['experiment_id','intensity','filter','segmentation','morphology','parameters_json','development_mae','development_rmse']])"""
    ),
    nbformat.v4.new_markdown_cell("## 4. Doğrulama ve pipeline kilidi"),
    nbformat.v4.new_code_cell(
        """# Üç önceden tanımlı aday 5 doğrulama karesinde karşılaştırılır; en düşük MAE seçilir.\n"
        "%run src/validate_and_select.py\n"
        "display(pd.read_csv('validation_results.csv'))\n"
        "print(Path('final_pipeline.json').read_text(encoding='utf-8'))"""
    ),
    nbformat.v4.new_markdown_cell(
        """## 5. Referansları açmadan test tahminlerini kilitleme\n\n"
        "Bu aşama 15 Sequence 02 test görüntüsünü okur, fakat `02_GT/TRA` klasörünü okumaz. Tahmin CSV'sini ve hash kilidini ayrı bir commit'e alın. "
        "Bu ödev çalışmasında bu adım zaten tamamlandı; var olan kilit dosyaları korunmalıdır."""
    ),
    nbformat.v4.new_code_cell(
        """# Yalnızca yeni/temiz bir deney akışında çalıştırın; var olan kilit dosyalarını ezmez.\n"
        "%run src/lock_test_predictions.py\n"
        "# Commit işlemini notebook dışında yapın:\n"
        "# git add final_pipeline.json test_predictions_locked.csv test_predictions_lock.json\n"
        "# git commit -m \"Lock final test predictions\""""
    ),
    nbformat.v4.new_markdown_cell("## 6. Kilitli test sonuçları"),
    nbformat.v4.new_code_cell(
        """# Bu hücre kilitli dosyalar Git commit'inde ve değişmemişse test anotasyonlarını okur.\n"
        "%run src/evaluate_test.py\n"
        "display(pd.read_csv('test_metrics.csv'))\n"
        "display(pd.read_csv('test_results.csv'))"""
    ),
    nbformat.v4.new_markdown_cell("## 7. Rapor şekilleri"),
    nbformat.v4.new_code_cell(
        """# Şekiller rapor için PNG olarak kaydedilir; notebook çıktıları GitHub sürümünde temiz tutulmalıdır.\n"
        "%run src/create_figures.py\n"
        "for path in sorted(Path('figures').glob('figure*.png')):\n"
        "    print(path.name)\n"
        "    display(Image(filename=str(path)))"""
    ),
    nbformat.v4.new_markdown_cell(
        """## Yorumlama notu\n\n"
        "Hücre sayısı, her karedeki `TRA` etiket görüntüsünde sıfırdan büyük farklı iz kimlikleri sayılarak elde edilir. "
        "Piksel düzeyinde segmentasyon maskesi doğruluğu ölçülmez. Nihai test MAE'si baseline'dan düşüktür; buna karşın "
        "tam doğru sayım oranı sıfırdır ve bazı maskelerde arka plan birleşmeleri görülür. Rapor bu sınırlamayı açıklar."""
    ),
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
