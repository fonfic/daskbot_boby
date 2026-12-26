# Gövde ve montaj

> Bu gövde henüz basılmadı. Ölçüler satıcı bilgilerinden alındı. Basmadan önce kendi parçalarını ölç, elektrik ve pil kısmını bilen birine göster.

Yaklaşık 122 x 124 x 141 mm. İki aşamalı: 1. aşama masada duran robot, 2. aşama altına gizlenen paletler. Kafa ve paletler için kod henüz yok, o yüzden önce 1. aşamayı yap.

## Dosyalar

- `hardware/*.3mf`: basım tablaları, dolgu ve duvar ayarlarıyla (256 x 256 mm tabla)
- `hardware/stl/`: parça parça STL
- `hardware/boby.step`: tüm gövde, CAD programında değiştirmek için
- `hardware/face_glass.dxf` ve `.svg`: yüz camının lazer kesimi

## Önce ölç

| Parça | Çizimdeki ölçü |
| --- | --- |
| ESP32 kart | 28,2 x 51,8 mm |
| OLED kart | 27,4 x 27,8 mm |
| 2'li 18650 pil kartı | 62 x 99,5 mm |

Seninki farklıysa parça oturmaz.

## Parçalar

**1. aşama**

- ESP32, OLED, BME280, buton
- 2 yuvalı 18650 pil kartı (Battery Shield V8, 5 V çıkışlı)
- 2 adet düz kafalı, 65 mm, aynı marka ve model 18650 pil
- MG90S servo
- 470 µF 10 V kondansatör
- Füme yarı saydam pleksi, 2 mm, yaklaşık 82 x 62 mm
- M3 vida: 2 adet 6 mm, 12 adet 8 mm, 2 adet 16 mm
- 4 adet 6 x 2 mm neodyum mıknatıs
- 4 adet yapışkanlı lastik ayak, 12 mm çap, 6 mm yükseklik
- Jumper kablo, çift taraflı bant, Japon yapıştırıcısı, sıcak silikon

**2. aşama**

- 2 adet GA12-N20 6 V 100 dev/dk enkoderli motor, 3 mm D mil
- DRV8833 motor sürücü
- M3 vida: 10 adet 6 mm, 6 adet 16 mm
- 8 adet M3 geniş pul, dış çap 9 mm

## Basım

- PLA ya da PETG, 0,2 mm katman. Paletler (`belt_*`) TPU 95A olmalı.
- Önce `deck.stl` parçasını bas ve ESP32'yi içinde dene.
- 2. aşama için `sprocket.stl` 2 adet, `wheel.stl` 6 adet basılır.
- Vida deliklerinde destek kalmasın.

## 1. aşama

1. ESP32'yi pinleri yukarı, USB'si arkaya bakacak şekilde `deck` yuvasına koy. `esp_lock` ve 2 adet M3x8 ile kilitle. Çubuk bir lehime ya da parçaya basıyorsa vidalama.
2. Pil kartını **pilsiz** olarak `chassis` içine sür. Şarj girişi arkaya baksın.
3. `deck`'i `chassis`'e 4 adet M3x8 ile vidala. 5V ve GND kablolarını ön delikten çıkar.
4. `neck`'i `shell`'in içinden yukarı geçir, alttan 4 adet M3x8 ile vidala.
5. Servoyu arkadan `neck`'e tak, kendi vidalarıyla sabitle. Kolunu `head` içindeki yuvaya yapıştır.
6. `head`'i boyna geçir, servonun dişlisine oturt. `hinge`'i 2 adet M3x8 ile tak. Kafa elle rahat eğilmeli.
7. OLED'i `face_carrier`'a koy, `oled_lock` ve 2 adet M3x6 ile tuttur. Pleksiyi ince bantla yapıştır.
8. Mıknatısların 2'sini kafaya, 2'sini taşıyıcıya yapıştır. Önce çiftlerin yönünü işaretle. Mıknatıslar yutulursa çok tehlikelidir, çocuklardan uzak tut.
9. BME280'i kabuğun ön cebine, butonu `back_panel` yuvasına koy.
10. Kabloları piller takılı değilken bağla:

    | Nereden | Nereye |
    | --- | --- |
    | Pil kartı 5V, GND | VIN, GND |
    | OLED, BME280 | 3V3, GND, SDA GPIO21, SCL GPIO22 |
    | Buton | GPIO27, GND |
    | Servo | turuncu GPIO13, kırmızı VIN, kahverengi GND |
    | 470 µF kondansatör | VIN ile GND arası, şeritli bacak GND |

    Kondansatör ters takılırsa patlayabilir.
11. Yüzü kafaya oturt, `shell`'i `chassis`'e indir, lastik ayakları yapıştır.
12. Pil kartının düğmesini kapat. Pilleri + işaretine göre tak, iki kez kontrol et. Ters pil kartı yakar ve yangın çıkarabilir.
13. `back_panel`'i 2 adet M3x16 ile kapat. İlk şarjda başında dur. Pil ısınır, şişer ya da kokarsa fişi çek ve uzaklaş.

Kod yüklerken, yani USB takılıyken pil düğmesi kapalı olsun.

## 2. aşama

1. Motoru `plate_right`'a tak, üstten M3x6 ile hafifçe sabitle. `sprocket`'i mile geçir.
2. Pilleri çıkar, arka paneli ve kabuğu sök. Plakayı dıştan 4 adet M3x6 ve geniş pulla `chassis`'e vidala. Daha uzun vida pil kartına değer.
3. 3 adet `wheel`'i M3x16 ile tak, rahat dönsün. `belt_right`'ı geçir.
4. Diğer tarafı `plate_left` ve `belt_left` ile aynı şekilde kur.
5. Motor sürücü ve enkoderler:

    | Nereden | Nereye |
    | --- | --- |
    | DRV8833 VM, GND, EEP | pil kartı 5V, ortak GND, 3V3 |
    | IN1, IN2 (sağ motor) | GPIO16, GPIO17 |
    | IN3, IN4 (sol motor) | GPIO18, GPIO19 |
    | Sağ enkoder | GPIO25, GPIO26 |
    | Sol enkoder | GPIO32, GPIO33 |
    | Enkoder beslemesi | 3V3 ve GND |

    Sağ ve sol, robota arkadan bakınca.
6. İlk sürüşü paletler havadayken dene. Masa kenarından düşmeyi önleyen bir sensör yok.
