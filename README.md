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
```

Ana deney notebook'u, CSV tabloları ve rapor bu depoda tutulacaktır. Pipeline geliştirme yalnızca geliştirme/doğrulama referansları üzerinden yapılır. Nihai parametreler ve 15 test tahmini kaydedildikten sonra test anotasyonları açılarak değerlendirme tamamlanır.

