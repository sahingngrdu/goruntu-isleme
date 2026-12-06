# Fluo-N2DH-GOWT1 Hücre Sayımı

Bu proje, Cell Tracking Challenge Fluo-N2DH-GOWT1 eğitim verisinde klasik görüntü işleme yöntemleriyle mikroskobik hücreleri segmentleyip saymayı inceler. Deneyler geliştirme ve doğrulama görüntüleriyle yürütülür; test etiketleri, nihai yöntem ve test tahminleri kilitlenmeden okunmaz.

## Veri

Resmî eğitim arşivi: [Fluo-N2DH-GOWT1.zip](https://data.celltrackingchallenge.net/training-datasets/Fluo-N2DH-GOWT1.zip). Arşivi `data/raw/` altına çıkarın. Görüntü ve anotasyon dosyaları GitHub'a eklenmez.

## Tekrarlanabilir veri seçimi

Ödevde istenen seed, öğrenci numarasının son beş hanesi `12011` + `2026` = `14037` olarak ayarlanmıştır. `src/select_frames.py` Sequence 01'den geliştirme/doğrulama karelerini, Sequence 02'den üç adet beş karelik test bloğunu kısıtları karşılayarak seçer ve `selected_frames.csv` üretir.

## Çalıştırma

Python 3.11 ortamında bağımlılıkları kurun:

```bash
python -m pip install -r requirements.txt
python src/select_frames.py
python src/inspect_development_validation.py
python src/run_experiments.py
python src/validate_and_select.py
```

`main.ipynb` aynı aşamaları hücre sırasıyla açıklar. Pipeline geliştirme yalnızca geliştirme/doğrulama referansları üzerinden yapılır. Teste geçerken tahminleri referansları açmadan kaydedin ve ayrı commit'e alın; ardından değerlendirmeyi çalıştırın:

```bash
python src/lock_test_predictions.py
git add final_pipeline.json test_predictions_locked.csv test_predictions_lock.json
git commit -m "Lock final test predictions"
python src/evaluate_test.py
python src/create_figures.py
python src/build_report.py
```

Test tahmini kilit dosyaları değişirse `src/evaluate_test.py` referansları açmayı reddeder. Kaynak görüntü ve etiketler, bunlardan oluşturulmuş PNG örnekleri ve rapor PDF'i Git deposuna eklenmez. Rapor `output/pdf/` altına yazılır. CSV sonuçları, kodlar, yapılandırma ve notebook Git'e eklenebilir.

