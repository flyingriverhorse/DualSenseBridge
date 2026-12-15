# 007 First Light · CNN deneyleri

[Seçilen CNN](../cnn/README.md) eğitim, dışa aktarım ve uygulamada kullanılan modelin bulunduğu klasördür. Buradaki dosyalar veri toplama, görüntü çıkarımı ve karşılaştırma çalışmalarını açıklar. [Önceki çekirdekli regresyon](../../experiments/kernel_ridge/README.md) arşivinde kalır.

## 1. Kaynak görüntüleri toplama

İlk aşamada yürüyüş rehberleri ve oyun arayüzü galerilerindeki görüntü bağlantıları incelendi. Görüntülerin küçük önizlemeleri, tekrarlanan kapaklar ve yeterli çözünürlüğe ulaşmayan kareler ayıklandı. Sayfa bazında son sayılar [sources.csv](../cnn/csv/sources.csv) dosyasındadır. Kaynak sayfalar zamanla değişebileceği için asıl kayıt [inventory.csv](../cnn/csv/inventory.csv) dosyasıdır.

| Araç | Görev |
| --- | --- |
| [cnn_collect.py](collection/cnn_collect.py) | Envanterdeki yerel dosyaları doğrular. İstek üzerine eksik, elenmiş kareleri kaynak özetleriyle geri getirir. |
| [cnn_more.py](collection/cnn_more.py) ve [cnn_plus.py](collection/cnn_plus.py) | Kaydedilmiş HTML içindeki normal, tembel yüklenen ve tam boy görsel bağlantılarını inceler. |
| [cnn_more_frames.py](collection/cnn_more_frames.py) | QuestDuo, PowerPyx ve Interface In Game için sayfaya özgü bağlantıları seçer. |
| [cnn_ah.py](collection/cnn_ah.py), [cnn_extras.py](collection/cnn_extras.py) ve [cnn_gsc.py](collection/cnn_gsc.py) | All Things How, Raider King, The Review Geek ve Gamer Social Club sayfalarından adayları bulur. |
| [cnn_alternates.py](collection/cnn_alternates.py) | Into Indie Games için WordPress küçültme bağlantısından özgün görsel adresini çıkarır. |

İlk keşif betikleri bu klasöre taşınırken çevrimdışı çalışabilecek biçimde düzenlendi. Siteye özel seçicilerin yerel rehber sayfalarında bulduğu 2.129 farklı bağlantı arasında 2.015 envanter adresinin tamamı bulundu. HTML dosyaları geçici çalışma alanından kaldırıldı. Bu komutlar depo kökünde ve [eğitim ortamında](../cnn/README.md) çalışır.

```powershell
$python = "build/cnn/Scripts/python.exe"
& $python -m training.007_first_light.experiments.collection.cnn_collect
& $python -m training.007_first_light.experiments.collection.cnn_plus path/to/saved-guide.html
```

İlk komut 435 seçilmiş görüntüyle birlikte 30 elenmiş adayı, toplam 465 kaynağı çevrimdışı denetler. İkinci komuttaki yolu yerel bir rehber sayfasıyla değiştir. Aşağıdaki ilk komut tüm 2.015 kaynağın yerelde bulunmasını bekler. İkincisi internet kullanır ve yalnızca eksik `raw` karelerini geri getirmeyi dener. Adres veya içerik değişmişse özet kontrolü başarısız olur. Modeli yeniden eğitmek için bu 1.550 kare gerekmez.

```powershell
& $python -m training.007_first_light.experiments.collection.cnn_collect --all
& $python -m training.007_first_light.experiments.collection.cnn_collect --restore-raw
```

## 2. İlk ve ikinci simge taramaları

| Klasör | Ne görüyorum? |
| --- | --- |
| [v1](extraction/v1/) | İlk 1.480 görüntüde sabit parlaklık eşiği ve dar boyut sınırları kullanıldı. `sheet-*.png` sayfalarında 142 aday var. [Dosya listesi](extraction/csv/scan_v1.csv) korunuyor. Dört eski ek görüntü [other](extraction/v1/other/) altında. |
| [missed](extraction/missed/) | İlk taramada aday çıkmayan 1.338 kareden küçük kesitler ve kabul edilen şekiller için bir kontrol sayfası. Her boş sonuç bir algılama hatası anlamına gelmez. |
| [v2](extraction/v2/) | 2.015 görüntüde birden fazla eşikle bulunan 465 şekil. [Renkli yakınlaştırmalar](extraction/v2/cnn-review-rois.png) belirsiz etiketlerin kontrolü içindir. |

İki yöntemi aynı çözümleyici ve aynı 2.015 kareyle de karşılaştırdık. [Sayım](extraction/counts.json) ilk yöntemde 153, ikinci yöntemde 465 aday gösterir. İkisi 151 karede ortak aday buldu. İkinci yöntemin 169 adayı 190 eşiğinde, 183’ü 130’da, 113’ü 100’de bulundu. Boyut ve doluluk sınırları da değişti. Bu deney, farkı yalnızca parlaklığa bağlamaya veya aday sayısını başarı oranı olarak yorumlamaya izin vermez.

[cnn_scan.py](extraction/cnn_scan.py), [cnn_scanv2.py](extraction/cnn_scanv2.py) ve [cnn_hud_review.py](extraction/cnn_hud_review.py) inceleme sayfalarını üretir. [cnn_check_labels.py](extraction/cnn_check_labels.py) isimleri verilen karelerin renkli kesitlerini gösterir. [curate.py](extraction/curate.py) inceleme kararlarından benzerlik elemesini tekrarlar. [export_frames.py](extraction/export_frames.py) düz bir arşivdeki kaynakları özetlerine göre klasörlere ayırır. Yeni çıktı için `build` altında ayrı bir yol seçebilirsin.

```powershell
& $python -m training.007_first_light.experiments.extraction.curate
& $python -m training.007_first_light.experiments.extraction.cnn_check_labels --output build/review/labels.png
& $python -m training.007_first_light.experiments.extraction.cnn_scanv2 --output build/review/v2
```

Tam karşılaştırma için `cnn/raw/` dosyaları gerekir.

```powershell
& $python -m training.007_first_light.experiments.extraction.cnn_scanv2 --all --output build/review/v2
& $python -m training.007_first_light.experiments.extraction.cnn_scan --output build/review/v1
& $python -m training.007_first_light.experiments.extraction.cnn_hud_review --output build/review/missed
```

## 3. Görüntüyü değiştirerek eğitim fayda sağladı mı?

Her iki çalışmada aynı 257 eğitim görüntüsü, ağırlık başlangıcı, örnek seçimi ve 60 tur kullanıldı. Model seçimi yalnızca 90 doğrulama görüntüsüne dayandı. Kontrol çalışmasında eğitim girdileri sabit kaldı. Seçilen çalışmada bir piksele kadar kaydırma ve parlaklık değişimi uygulandı.

| Ölçüm | [Sabit girdiler](no_augmentation/history.json) | [Artırılmış girdiler](../cnn/history.json) |
| --- | ---: | ---: |
| Seçilen tur | 15 | 24 |
| Doğrulamada doğru | 86/90 | 86/90 |
| Doğrulama makro F1 | 0,962521 | 0,962521 |
| Bir piksellik kaydırmalarda doğru | 317/360 | 343/360 |

İlk değerlendirmede iki model aynı dört örnekte yanıldı. İkinci kontrolde her doğrulama görüntüsünü sola, sağa, yukarı ve aşağı birer piksel kaydırdık. Bunlar aynı 90 örneğin ilişkili görünümleridir. Küçük hizalama farklarında daha çok doğru karar verdiği için artırılmış model seçildi. Son testte yalnızca bu sürüm değerlendirildi.

[Karşılaştırma kodu](compare.py) · [Kayıtlı sonuçlar](comparison.json) · [Kontrol modelinin ONNX dosyası](no_augmentation/model.onnx)

```powershell
& $python -m training.007_first_light.cnn.train --control
& $python -m training.007_first_light.experiments.compare
```

İlk komut yalnızca `no_augmentation/` altına yazar. İkincisi iki kayıtlı modeli karşılaştırır. `--write` eklenirse [comparison.json](comparison.json) güncellenir. Bu işlemler uygulamanın yüklediği modeli değiştirmez.
