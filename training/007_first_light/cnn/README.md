# 007 HUD sınıflandırıcısı · PyTorch ve OpenCV

[Başlangıç rehberi ve diyagram](../README.md) · [Çevrimdışı galeri](gallery/index.html) · [CSV açıklamaları](csv/README.md) · [Deneyler](../experiments/README.md)

Bu klasör 0.4.0 için seçilen eğitim çalışmasını içerir. Eğitim [train.py](train.py) içinde, oyun sırasında çalışan görüntü çıkarımı ve tahmin [src/hud_cnn.py](../../../src/hud_cnn.py) içindedir. Her komutu depo kökünde çalıştır.

## 1. Ortamı hazırla

CPU eğitimi için Python 3.12 kullanıldı. PowerShell komutları ortamı etkinleştirmeyi gerektirmez.

```powershell
py -3.12 -m venv build/cnn
$python = "build/cnn/Scripts/python.exe"
& $python -m pip install -r training/requirements.txt pytest
& $python -m pip install -r training/007_first_light/cnn/requirements.txt
```

Linux üzerinde `python3.12 -m venv build/cnn` ve `build/cnn/bin/python` kullan. Çalışmanın kaydedildiği ortam Windows x64, Python 3.12.12, PyTorch 2.15.0+cpu, NumPy 2.5.5, OpenCV Headless 5.1.0.95, Pillow 13.0.0 ve ONNX 1.23.2. Grafik kartı gerekmiyor. Modeli kullanmak veya kayıtlı ONNX dosyasını değerlendirmek için PyTorch kurulumu gerekmez.

## 2. Kaynak görüntüyle PGM’yi doğrula

```powershell
& $python -m training.007_first_light.cnn.prepare --audit
& $python -m training.007_first_light.cnn.prepare training/007_first_light/cnn/screenshots/qd03-106.jpg --output build/qd03-106.pgm
```

İlk komut 435 kaynak dosyanın SHA-256 değerini, çıkarılan bileşenin konumunu, parlaklık eşiğini ve üretilen PGM’nin tüm piksellerini kontrol eder. İkincisi tek bir PGM üretir. Var olan bir çıktının üzerine yazmaz.

[prepare.py](prepare.py) önce [config.json](config.json) içindeki bölgeyi kırpar. Her pikselin en düşük RGB kanalına bakar. 190, 130 ve 100 eşiklerini sırayla dener. Boyut, konum, doluluk ve en-boy oranı ölçütlerini sağlayan ilk tek bağlantılı bileşeni alır. Aynı eşikte birden fazla uygun şekil varsa çekim belirsiz sayılır. Sınırların tamamı [candidate](../../../src/hud_cnn.py) fonksiyonundadır.

Model sınıflandırmayı tek bir gri tonlu şekil üzerinde yapar. [icon_grid](../../../src/hud_cnn.py) şekli oranını bozmadan 38 × 18 alana sığdırır ve 40 × 20 yüzeyin ortasına yerleştirir. Kenarlarda en az bir piksel boşluk kalır. PGM, başlık ve piksellerden oluşan metin tabanlı P2 biçimindedir. İlk üç satır aşağıdaki gibidir.

```text
P2
40 20
255
```

Sonra her birinde 40 sayı bulunan 20 satır gelir. Görüntüyü, etiketi ve veri bölümünü [data.py](data.py) birleştirir. Dosya adında klasör geçişi, yinelenen dosya özeti veya farklı bölümlere taşmış kaynak grubu saptanırsa çalışma durur.

## 3. CNN’i eğit

```powershell
& $python -m training.007_first_light.cnn.train
```

Bu komut seçilen ağın **bu klasördeki** [model.onnx](model.onnx) ve [history.json](history.json) dosyalarını yeniden üretir. Uygulama profilini değiştirmez. Kontrol deneyinin ayrı [çalıştırma komutu](../experiments/README.md) vardır.

### Ağ mimarisi

Bir görüntü 1 kanal × 20 satır × 40 sütun olarak temsil edilir. Evrişim her konumda 3 × 3 komşuluğa aynı öğrenilebilir ağırlıkları uygular. ReLU negatif sonuçları sıfırlar. Havuzlama 2 × 2 komşulukta en yüksek değeri alarak görüntünün her iki boyutunu küçültür. İlk katmanlar yerel kenarları, sonraki katmanlar bunların birlikte oluşturduğu biçimleri ayırt etmeyi öğrenebilir.

| Adım | Bir örnek için çıktı | Öğrenilen parametre |
| --- | --- | ---: |
| Gri görüntü, değerler 0–1 | 1 × 20 × 40 | 0 |
| Conv2d, ReLU, MaxPool2d | 8 × 10 × 20 | 80 |
| Conv2d, ReLU, MaxPool2d | 16 × 5 × 10 | 1.168 |
| Conv2d, ReLU, MaxPool2d | 24 × 2 × 5 | 3.480 |
| Flatten | 240 | 0 |
| Linear | 4 ham puan | 964 |
| **Toplam** | | **5.692** |

Çıktı sırası `gun_semi`, `gun_auto`, `gun_heavy` ve `unknown`. İlk üçü yapılandırmadaki profil sırasından gelir. Sonuncu sınıf, yazı ve arka plan gibi profil seçilmemesi gereken şekillerle öğrenilir.

### Bir eğitim turu

1. 257 eğitim görüntüsünden 257 seçim yapılır. Örnek ağırlığı kendi sınıfının büyüklüğüyle ters orantılıdır. Bu yüzden az sayıda örneği olan sınıflar da sık görülür. Bir görüntü aynı turda birkaç kez seçilebilir.
2. En fazla 32 görüntü birlikte işlenir. Her seçimin içeriği yatay ve dikey en fazla bir piksel kaydırılır. Parlaklığı 0,85–1,00 arasında bir katsayıyla çarpılır. Bunlar yalnızca eğitim sırasında bellekte uygulanır.
3. Dört ham puan ile etiket arasındaki hatayı çapraz entropi ölçer. Geri yayılımın ürettiği türevler AdamW’ye verilir. Öğrenme hızı 0,002 ve ağırlık azaltma katsayısı 0,01’dir.
4. Her turdan sonra 90 doğrulama görüntüsü değiştirilmeden değerlendirilir. En yüksek makro F1 puanı korunur. Eşitlikte daha düşük doğrulama kaybı tercih edilir. 60 tur içinden 24. turun ağırlıkları seçildi.

Ağın başlangıç değeri 704, örnek seçiminin 705, görüntü değişimlerinin 706’dır. Hesaplama tek CPU iş parçacığında deterministik algoritmalarla yapıldı. Farklı işlemci ve kütüphanelerde küçük sayısal farklar olabilir.

## 4. Tahmini dışa aktar ve ölç

[export.py](export.py) eğitim sonunda katmanları ve katsayıları ONNX grafiğine aktarır. Girdi boyutları `[1, 1, 20, 40]`, çıktı boyutları `[1, 4]`. Opset 13 ve IR 8 kullanılır. Dosya kaydedilmeden önce PyTorch ve OpenCV’nin 90 doğrulama görüntüsündeki kararları karşılaştırılır. En büyük mutlak ham puan farkı yaklaşık 0,00000572 idi. Tüm kararlar eşleşti.

```powershell
& $python -m training.007_first_light.cnn.evaluate
& $python -m training.007_first_light.cnn.evaluate --write
& $python -m training.007_first_light.cnn.make_gallery
```

İlk komut sonuçları yazdırır. `--write` seçeneği [metrics.json](metrics.json) dosyasını yeniler. [make_gallery.py](make_gallery.py) gerçek PGM piksellerini ve OpenCV’nin kararını yerel [galeriye](gallery/index.html) hazırlar. `records.js` bu komutun çıktısıdır.

### Test kararları

Satırlarda elle atanmış sınıflar, sütunlarda uygulamanın kararları bulunur. Köşegen doğru kararları gösterir.

| Etiket / Tahmin | Tabanca | Otomatik | Ağır | Bilinmeyen |
| --- | ---: | ---: | ---: | ---: |
| Tabanca | 31 | 0 | 0 | 0 |
| Otomatik | 1 | 4 | 0 | 1 |
| Ağır | 0 | 0 | 1 | 0 |
| Bilinmeyen | 1 | 0 | 1 | 48 |

84/88 kararda sonuç etikete uydu. Makro F1, her sınıfın kesinlik ve duyarlılığını birleştiren F1 puanlarını eşit ağırlıkla ortalar. Otomatik grubunda 4/6 doğru karar olduğu ve ağır grubunda yalnızca tek test örneği bulunduğu için toplam doğruluk tek başına yeterli değildir.

Hataları [arka plan 1](gallery/index.html#extraigx04-055), [arka plan 2](gallery/index.html#extraigx09-009), [yanlış profil](gallery/index.html#pp-085) ve [reddedilen örnek](gallery/index.html#pp-102) üzerinden inceleyebilirsin. Bu örnekler gelecekte ayar seçimi için kullanılırsa yeni bağımsız test verisi ayırmak gerekir.

## 5. Uygulamada kullan

[007 profili](../../../profiles/007_first_light/profile.json) `classifier` alanında `cnn` kullanır. Yanındaki [model.onnx](../../../profiles/007_first_light/model.onnx) bu çalışmanın doğrulanmış kopyasıdır. Yeniden eğitim yapıp modeli değiştirmek istersen önce yeni sonuçları değerlendir. Seçilen modeli açıkça kopyala ve testleri çalıştır.

```powershell
Copy-Item -LiteralPath training/007_first_light/cnn/model.onnx -Destination profiles/007_first_light/model.onnx
& $python -m training.007_first_light.experiments.compare --write
& $python -m pytest -q training tests
```

Canlı kullanımda [Detector](../../../src/dynamic.py) önce kullanıcının kaydettiği simgeleri kontrol eder. Ardından aynı kırpımı CNN’e verir. Softmax dört ham puanı toplamı 1 olan değerlere çevirir. Bilinen bir profilin puanı en az 0,80 olmalı ve iki ardışık kare aynı sonucu vermelidir. Eski eşleşme bir saniye yenilenmezse geçici etki bırakılır. Puanlar bir doğruluk garantisi sunmaz. Profilde kişisel bir bölge seçilmişse o alandaki elle öğretilmiş şablonlar kullanılır.

Uygulamaya yeni görüntü öğretme işlemi kişisel eşleştirme kaydeder. Bu işlem PyTorch eğitimini başlatmaz. Yeni bir CNN sürümü için veri setine görsel ve etiket eklemek, eğitmek, değerlendirmek ve doğrulanmış modeli paketlemek gerekir.
