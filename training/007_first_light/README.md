# 007 First Light · Görüntüden tetik profiline

DualSenseBridge 0.4.0 sağ alttaki oyun simgesini küçük bir CNN ile sınıflandırır. Model bir kontrolcü efekti seçer veya karar veremezse eşleşmeyi reddeder. Eğitim PyTorch ile yapılır. Uygulama kayıtlı ONNX dosyasını OpenCV ile çalıştırır.

**[435 örneği galeride incele](cnn/gallery/index.html)** · [Kaynak kareler](cnn/screenshots/) · [PGM dosyaları](cnn/images/) · [CSV kayıtları](cnn/csv/README.md) · [Eğitim kodu](cnn/train.py)

Galeriyi kullanmak için yerel `cnn/gallery/index.html` dosyasını tarayıcıda aç. Sunucu veya internet gerekmez. Kaynak görüntüde sarı dikdörtgeni bul, ardından yanındaki kesite ve gri tonlu PGM’ye bak. Sağ ve sol oklarla kare değiştir. **Test** ve **Sadece hatalar** seçenekleriyle dört hatalı kararı görebilirsin.

![Kaynak karelerin seçilmesi, veri bölümleri, PyTorch eğitimi ve ONNX ile canlı tahmin](diagrams/pipeline.svg)

[Diyagramı draw.io ile düzenle](diagrams/pipeline.drawio) · [SVG’yi tam boy aç](diagrams/pipeline.svg)

## Tek örnek üzerinden öğrenme

[qd03-106.jpg](cnn/screenshots/qd03-106.jpg) dosyası [QuestDuo’nun üçüncü bölüm rehberindeki](https://questduo.com/007-first-light/chapter-3-all-the-time-in-the-world-walkthrough/) bir 1024 × 576 oyun karesi. [Galeride bu örneği aç](cnn/gallery/index.html#qd03-106).

[![Kaynak kare, kırpım, 40 × 20 görüntü ve aynı örneğin model kararı](cnn/gallery/preview.png)](cnn/gallery/index.html#qd03-106)

1. Sağ alt köşeyi tara. Arama bölgesi pencere genişliğinin %70’inden ve yüksekliğinin %76’sından başlar. Genişliği %28, yüksekliği %23’tür.
2. Bu örnekte her renk kanalı en az 190 olan piksellerden bağlantılı bir şekil elde edildi. Sol üst köşesi (858, 502), boyutu 113 × 37 pikseldir. Soluk simgeler için aynı işlem gerekirse 130 ve 100 eşiğiyle tekrarlanır.
3. Şekli oranını koruyarak boş bir yüzeye ortala. [qd03-106.pgm](cnn/images/qd03-106.pgm) buna karşılık gelen 40 × 20 görüntüdür. Siyah 0, beyaz 255’tir. Küçültme sırasında kenarlarda ara değerler oluşur.
4. Görüntüyü inceleyip `gun_auto` etiketi ver. [samples.csv](cnn/csv/samples.csv) içinde dosya adı, etiket, veri bölümü, kaynak ve kırpım aynı satırdadır.
5. PyTorch bu 800 değeri 255’e böler. CNN küçük bölgeleri tarayarak dört sınıf için puan üretir. Doğru sınıfa az ağırlık verdiyse hata büyüktür. Geri yayılım bu hatanın modeldeki sayılara nasıl bağlı olduğunu hesaplar. AdamW sayıları küçük adımlarla değiştirir.
6. Eğitim tamamlandığında en iyi doğrulama turunun ağırlıkları saklanır. Oyun sırasında uygulama aynı görüntü hazırlama işlemini yapar ve yalnızca tahmin alır.

Kare ve etiketler rastgele üretilmedi. Görüntülerin hangi sınıfa ait olduğu görsel incelemeyle belirlendi. Rastgelelik modelin ilk ağırlıklarında, eğitim örneklerinin seçilmesinde ve küçük görsel değişikliklerde kullanıldı. Başlangıç değeri kaydedildi. Bu sayede aynı ortamda deneyi tekrarlamak mümkün.

## Ne kadar veri kullandık?

Sekiz yayıncının 49 sayfasındaki 2.015 farklı görüntü tarandı. Tek bileşen bulunan 465 adaydan 27 çok benzer görüntü ve 3 belirsiz kırpım ayrıldı. Birbirine benzeyen görüntülerin performansı olduğundan yüksek göstermesini azaltmak için her yayıncı tek bir bölüme ayrıldı.

| Etiket | Eğitim | Doğrulama | Test | Ne ifade ediyor? |
| --- | ---: | ---: | ---: | --- |
| `gun_semi` | 129 | 53 | 31 | Tabanca geri bildirimi |
| `gun_auto` | 48 | 9 | 6 | Otomatik geri bildirim |
| `gun_heavy` | 7 | 1 | 1 | Ağır geri bildirim |
| `unknown` | 73 | 27 | 50 | Bir profil seçilmemesi gereken şekiller |
| **Toplam** | **257** | **90** | **88** | **435 ayrı PGM** |

Eğitim sütunu ağırlıkları değiştirir. Doğrulama sütunu hangi turu ve hangi modeli kullanacağımızı belirler. Test sütunu model seçildikten sonra başarıyı ölçer. Eğitimdeki kaydırılmış kopyalar tabloda yeni bir görüntü olarak sayılmaz.

## Sonuçlar ve sınırlar

Seçilen model 60 turun 24’üncüsünde kaydedildi. Doğrulamada 86/90, ayrı testte **84/88 (%95,45)** doğru karar verdi. Sınıflara eşit ağırlık veren makro F1 testte 0,851 oldu. [Ayrıntılı ölçümler](cnn/metrics.json) ve [iki eğitimin karşılaştırması](experiments/README.md) ayrı dosyalarda.

- 50 bilinmeyen test örneğinin ikisinde yanlış efekt seçildi. Altı otomatik örneğin biri tabanca grubuna gitti, birinde karar verilmedi.
- Ağır grup için testte yalnızca bir örnek var. Bu grupta güvenilir bir başarı oranı çıkarmak için farklı oturumlar gerekir.
- Bu ölçüm önce simge adayı bulunan kareleri kapsar. Diğer 1.550 kareyi otomatik olarak doğru saymıyoruz. Onlar için doğru simgenin bulunup bulunmadığı tek tek etiketlenmedi.
- Benzer bölümler ve aynı arayüz çizimleri farklı yayıncılarda tekrar edebilir. Canlı oyunda farklı HUD ölçekleri, ışıklar, menüler ve pencere oranları sonucu değiştirebilir. Etiketler oyun motorunun bildirdiği durumlar yerine görsel incelemeye dayanır.

## Proje haritası

| Yol | İçerik |
| --- | --- |
| [cnn](cnn/README.md) | Kullanılan CNN, PyTorch eğitimi, ONNX dışa aktarımı ve değerlendirme |
| [cnn/csv](cnn/csv/README.md) | Kaynak bağlantıları, eleme gerekçeleri, etiketler, koordinatlar ve dosya özetleri |
| [cnn/screenshots](cnn/screenshots/) ve [cnn/images](cnn/images/) | Modelin eğitiminde, doğrulamasında ve testinde kullanılan 435 özgün kare ile 435 PGM |
| [cnn/review](cnn/review/) | Veri setinden çıkarılan 30 aday |
| `cnn/raw/` | Aday çıkmayan 1.550 yerel kaynak. Git bu önbelleği hariç tutar. [Envanter](cnn/csv/inventory.csv) ve [geri yükleme komutu](experiments/README.md) kayıtlıdır. |
| [experiments](experiments/README.md) | Kaynak toplama, iki görüntü taraması, inceleme sayfaları ve artırmasız CNN deneyi |
| [profiles/007_first_light](../../profiles/007_first_light/README.md) | Uygulamanın yüklediği profil ve seçilen model |

## Eski PGM’ler nereden geliyordu?

[Önceki 6 × 4 yöntem](../experiments/kernel_ridge/README.md) kendi yerinde duruyor. O deney ilk profildeki altı sayısal ölçümü PGM’ye aktarıp çekirdekli regresyonla eşleştiriyordu. İlk profil orijinal dosya adlarını saklamamıştı. Yeni CNN girdilerinde her PGM kendi kaynak karesine ve koordinatlarına bağlıdır.

2.015 kaynağa ilk yöntemin çıkarıcısını uygulayınca 153 aday bulundu. Bunların 24 hücre değeri ve iki ondalık basamağa yuvarlanan en-boy oranı, eski altı eğitim kaydıyla karşılaştırıldı.

| Eski ölçüm | Aynı 6 × 4 sayıları ve oranı veren kare |
| --- | --- |
| [semi_02.pgm](../experiments/kernel_ridge/007_first_light/images/semi_02.pgm) | [qd10-078.jpg](cnn/screenshots/qd10-078.jpg) |
| [auto_01.pgm](../experiments/kernel_ridge/007_first_light/images/auto_01.pgm) | [qd10-008.jpg](cnn/screenshots/qd10-008.jpg) |
| [heavy_01.pgm](../experiments/kernel_ridge/007_first_light/images/heavy_01.pgm) | [iface-002.png](cnn/screenshots/iface-002.png) |

Bu üç örnekte aynı ölçümün üretilebildiğini biliyoruz. Farklı karelerde aynı simge görünebildiğinden ilk dosyanın hangisi olduğunu kesin olarak bilmiyoruz. Geri kalan üç eğitim girdisinin tam eşleşmesi bulunamadı. İki kısmi örnekte 24 hücre aynıyken oran değişti. [pp-089.jpg](cnn/screenshots/pp-089.jpg) karesinde 2,42 ölçüldü, `semi_03.pgm` için kaydedilen oran 2,48 idi. [qd10-040.jpg](cnn/screenshots/qd10-040.jpg) karesinde 1,21 ölçüldü, `semi_01.pgm` için kaydedilen oran 1,25 idi.

Eski beş kontrol kaydının tamamı yeniden üretilebildi. Yeni modelin test grubu CNN eğitiminden bağımsızdır. Eski yöntemle bağımsız bir başarı karşılaştırması yapılmadı.

## Kapsam

Sürüş için [NanoDet](../../profiles/_models/README.md) ve kontrolcü girişi, yakın dövüş için düğmeye basma süresi kullanılır. Bu iki davranış CNN etiketlerine dahil edilmedi. Elle kaydedilen simgeler otomatik sınıflandırmadan önce kontrol edilir.
