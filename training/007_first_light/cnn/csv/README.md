# 007 First Light görüntü kayıtları

[Veri seti](../README.md) · [Kaynak kareler](../screenshots/) · [PGM girdileri](../images/)

Aynı örneği kaynaktan modele kadar takip etmek için dosya adının başındaki kodu kullan. Örneğin [qd03-106.jpg](../screenshots/qd03-106.jpg) dosyasının modele giren hali [qd03-106.pgm](../images/qd03-106.pgm). Sıra numarası rehberdeki yerel görüntü dizisinden gelir. Bir zaman damgası veya oyunun verdiği kimlik değildir.

| Dosya | Satır | İçerik |
| --- | ---: | --- |
| [inventory.csv](inventory.csv) | 2.015 | Taranan benzersiz kaynaklar, boyutlar, karar, sayfa, doğrudan görsel bağlantısı ve SHA-256 |
| [sources.csv](sources.csv) | 49 | Sayfa başına tarama, aday, eleme ve kabul sayıları ile yayıncı grubu |
| [excluded.csv](excluded.csv) | 30 | Belirsiz veya birbirine çok benzeyen adaylar, eşleşen örnek ve kaynak bilgisi |
| [samples.csv](samples.csv) | 435 | Etiketli PGM, veri bölümü, yayıncı, sayfa, kaynak adresi, iki SHA-256 özeti ve kırpım koordinatları |

## Seçim ve bölme

1. Rehberlerdeki yatay görüntüler en az 500 piksel genişlik ve 1,42–2,65 en-boy oranı ölçütleriyle tarandı. Tekrarlanan kapaklar alınmadı. 2.015 ayrı dosya özeti doğrulandı.
2. Tek bir uygun parlak bileşen çıkmayan 1.550 kare `no_candidate` olarak kaydedildi. Bu kareler yerel `../raw/` önbelleğinde bulunur. Kodun çalışması için gerekli değiller.
3. Kalan 465 kırpım görsel olarak incelendi. Belirsiz üç örnek ayrıldı. Eğitim, doğrulama ve test sırasıyla işlenirken mevcut bir 40 × 20 görüntüye göre ortalama mutlak piksel farkı 255'e bölündüğünde **0,006 veya daha az** olan 27 kopya elendi. Bu 30 görüntü [review](../review/) klasöründe kaldı.
4. 435 [kaynak kare](../screenshots/) ve 435 [PGM](../images/) bire bir eşleşir. Kaynak görüntülerde sol üst köşe (0, 0). `x` ve `y` tam karedeki başlangıç pikselidir. `width` ve `height` seçilen bileşenin boyutlarıdır. `threshold` her RGB kanalında gereken en düşük değerdir.
5. Her yayıncı yalnızca bir bölümde bulunur. Aynı oyunda aynı simge doğal olarak tekrar edebilir. Benzerlik denetimi birbirine yakın karelerin tamamını ayıramaz.

| Bölüm | Kaynak sayfalarından örnekler | Adet |
| --- | --- | ---: |
| Eğitim | [QuestDuo](https://questduo.com/007-first-light/chapter-10-for-england-walkthrough/) | 257 |
| Doğrulama | [Gamer Social Club](https://gamersocialclub.ca/2026/06/30/007-first-light-chapter-08-time-to-die-collectibles-guide/), [Raider King](https://raiderking.com/007-first-light-all-for-england-challenges-guide/), [The Review Geek](https://www.thereviewgeek.com/007firstlight-chapter3-walkthrough/) | 90 |
| Test | [PowerPyx](https://www.powerpyx.com/007-first-light-all-collectible-locations-guide/), [Into Indie Games](https://intoindiegames.com/walkthroughs/007-first-light-for-england-walkthrough/), [All Things How](https://allthings.how/007-first-light-wave-of-the-future-all-24-challenges-and-how-to-complete-them/), [Interface In Game](https://interfaceingame.com/games/007-first-light/) | 88 |

Görüntüler ilgili yayıncıların 007 First Light rehberlerinden ve arayüz galerisinden alındı. Kaynaklar ve oyun içeriği üçüncü taraflara aittir. Bu depo bu içerikler için ek bir lisans vermiyor. Görüntüler uygulama paketine girmez.

## Yeni kayıt ekleme

Önce güvenilir bir kaynaktan yerel kareyi al. `prepare` komutu PGM'yi, koordinatları ve iki dosya özetini üretir. Etiketi kaynak görüntüyü görerek seç. Aynı kaydın veya yayının karelerini tek bölümde tut. Envanter ve sayfa sayılarını güncelledikten sonra `python -m pytest -q training/007_first_light/cnn/test_data.py` çalıştır. Kaynak görselleri otomatik olarak internete gönderen bir adım yoktur.
