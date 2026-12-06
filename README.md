# Fluo-N2DH-GOWT1 Hücre Segmentasyonu ve Sayımı

Bu proje, Cell Tracking Challenge'ın Fluo-N2DH-GOWT1 mikroskopi sekanslarında klasik görüntü işleme yöntemleriyle hücreleri segmentleyip kare başına sayar. Çalışmada OpenCV, NumPy, pandas ve Matplotlib kullanılır; derin öğrenme modeli veya hazır nesne dedektörü kullanılmaz.

GitHub deposu: [sahingngrdu/goruntu-isleme](https://github.com/sahingngrdu/goruntu-isleme)

## Sonuç özeti

Seed `14037` ile Sequence 01'den 10 geliştirme ve 5 doğrulama karesi; Sequence 02'den üç ayrı beş karelik test bloğu seçilmiştir. Geliştirme aşamasında 21 kontrollü deney, doğrulamada üç aday pipeline karşılaştırılmıştır.

Doğrulamada seçilen son pipeline:

1. Orijinal gri seviye görüntü
2. Gaussian yumuşatma, 3×3
3. Adaptif ortalama eşikleme, blok 51×51, C=2
4. Bağlı bileşen analizi, minimum alan 30 piksel

| Küme / yöntem | MAE | RMSE | Bias | Tam doğru sayım | Ortalama süre |
|---|---:|---:|---:|---:|---:|
| Doğrulama, seçilen pipeline | 3,00 | 3,66 | +2,20 | %0,0 | 11,23 ms/kare |
| Test, Otsu baseline | 11,47 | 16,54 | +10,80 | %6,7 | 8,53 ms/kare |
| Test, seçilen pipeline | 4,40 | 4,94 | -4,40 | %0,0 | 9,51 ms/kare |

Test tahminleri referans etiketleri açılmadan kaydedilmiş ve ayrı bir commit'e alınmıştır. Test kümesi pipeline seçimi veya parametre ayarı için kullanılmamıştır. Sonuçlar sayım performansını ölçer; piksel düzeyinde maske doğruluğu ölçülmemiştir.

## Veri seti

- [Resmî veri seti açıklaması](https://celltrackingchallenge.net/2d-datasets/)
- [Resmî eğitim arşivi](https://data.celltrackingchallenge.net/training-datasets/Fluo-N2DH-GOWT1.zip)
- Beklenen arşiv yapısı: `01/`, `02/`, `01_GT/TRA/`, `02_GT/TRA/`
- Her sekans 92 adet 1024×1024, 8 bit TIFF görüntü içerir.

Arşivi `data/raw/` altına çıkarın. Görüntü ve anotasyon dosyalarını, bu görüntülerden üretilen PNG örneklerini ve örnek görüntüler içeren rapor PDF'ini GitHub'a yüklemeyin. Bunlar `.gitignore` içinde dışlanmıştır. Ödev yönergesi yalnızca sayısal CSV sonuçlarının, kodun, yapılandırmaların ve veriyi yeniden dağıtmayan grafiklerin depoda tutulmasına izin verir.

## Veri bölünmesi

Seed, ödevdeki kurala göre `14037` olarak sabitlenmiştir. `selected_frames.csv` dosyasında her karenin sekansı, kare numarası, grubu, dosya adı, seed'i ve test bloğu bulunur.

- **Geliştirme, Sequence 01:** t000, t001, t003, t007, t009, t034, t039, t049, t081, t082
- **Doğrulama, Sequence 01:** t021, t027, t058, t068, t073
- **Test, Sequence 02:** t001-t005, t042-t046, t069-t073

Geliştirme ve doğrulama kareleri arasında en az beş seçilmemiş kare bırakılmıştır. Test blokları çakışmaz ve aralarında en az beş seçilmemiş kare bulunur. Hücre referans sayıları, ilgili `TRA` etiket görüntüsündeki sıfırdan büyük farklı iz kimlikleri sayılarak elde edilir.

## Kurulum

Depoyu klonlayıp proje klasörüne geçin:

```bash
git clone https://github.com/sahingngrdu/goruntu-isleme.git
cd goruntu-isleme
```

Python 3.11 kullanın. Sanal ortam oluşturup bağımlılıkları yükleyin:

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

macOS veya Linux:

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Veri arşivini şu konuma çıkarın:

```text
data/raw/Fluo-N2DH-GOWT1/01/
data/raw/Fluo-N2DH-GOWT1/02/
data/raw/Fluo-N2DH-GOWT1/01_GT/TRA/
data/raw/Fluo-N2DH-GOWT1/02_GT/TRA/
```

`main.ipynb` notebook'unu JupyterLab, Jupyter Notebook veya Google Colab'da açabilirsiniz. Notebook çıktıları GitHub sürümünde temiz tutulmuştur.

## Deneyleri yeniden çalıştırma

Mevcut `main` dalı, kilitlenmiş test tahminleri ve nihai test sonuçlarını içerir. Geliştirme ve doğrulama aşamalarını baştan çalıştırmak için ayrı bir dal kullanın; bu adımlar CSV'leri ve seçilen yapılandırmayı yeniden yazar:

```bash
git switch -c reproduce 217c2e7
python src/select_frames.py
python src/inspect_development_validation.py
python src/run_experiments.py
python src/validate_and_select.py
```

Nihai pipeline seçildikten sonra test tahminlerini referansları açmadan üretin ve ayrı commit'e alın. `evaluate_test.py`, kilit dosyalarının commit edilmiş ve değiştirilmemiş olmasını ister:

```bash
python src/lock_test_predictions.py
git add final_pipeline.json test_predictions_locked.csv test_predictions_lock.json
git commit -m "Lock final test predictions"
python src/evaluate_test.py
```

Test sonuçları hesaplandıktan sonra parametreleri veya tahminleri değiştirmeyin. Kilit metadata dosyası tahmin CSV'si, seed bölünmesi ve pipeline yapılandırması için SHA-256 değerleri kaydeder.

Mevcut test sonuçlarından rapor grafikleri ve yerel PDF raporu yeniden üretmek için:

```bash
python src/create_figures.py
python src/build_report.py
```

Rapor `output/pdf/` altına yazılır. PDF ve grafikler yerel kalır; çünkü örnek veri görüntüleri içerir.

Grafik üretimi, geliştirme kümesindeki 10 karenin tamamı için `figures/development_inspection_contact_sheet.png` inceleme sayfasını da oluşturur. PDF'in ana metni 8 sayfadır; bu karelerin görsel inceleme sayfası ek bölümde sunulur. PNG ve PDF teslim için yerelde tutulur, GitHub'a eklenmez.

## Dosyalar

| Dosya | İçerik |
|---|---|
| `main.ipynb` | Aşamaları ve sonuçları gösteren notebook |
| `selected_frames.csv` | Seed ile seçilen geliştirme, doğrulama ve test kareleri |
| `development_validation_image_stats.csv` | Geliştirme/doğrulama görüntü boyutu ve yoğunluk özetleri |
| `development_validation_references.csv` | Geliştirme/doğrulama referans hücre sayıları |
| `baseline_area_sweep.csv` | Baseline minimum alan eşiği taraması |
| `experiments.csv` | 21 deneyin yöntemleri, parametreleri ve metrikleri |
| `validation_results.csv` | Baseline ve üç aday pipeline'ın doğrulama sonuçları |
| `final_pipeline.json` | Doğrulamada seçilen pipeline ve sabit parametreleri |
| `test_predictions_locked.csv` | Test referansları okunmadan kaydedilen tahminler |
| `test_predictions_lock.json` | Tahmin, seed bölünmesi ve parametre hash'leri |
| `test_results.csv`, `test_metrics.csv` | Test kareleri ve özet performans metrikleri |
| `src/` | Seçim, deney, değerlendirme, grafik ve rapor kodları |

## Ölçütler ve sınırlamalar

MAE ortalama mutlak sayım hatasını, RMSE büyük hataları daha fazla ağırlıklandıran karekök ortalama karesel hatayı, Bias tahmin ile gerçek sayım arasındaki farkın ortalamasını, tam doğru sayım oranı ise referansla eşleşen kare yüzdesini gösterir. İşlem süresi görüntü başına pipeline çağrısının ortalamasıdır; disk okuma süresi dahil değildir.

Adaptif eşikleme testte baseline'dan daha düşük MAE vermiştir, ancak tam doğru test sayımı elde etmemiştir. Bazı karelerde zayıf hücre sınırları ve birleşen parlak bölgeler sayım hatasına yol açar. Sonuçlar bu veri kümesindeki seçilmiş 15 test karesi için geçerlidir; başka mikroskop ayarlarına genellenebilirlik iddia edilmemektedir.
