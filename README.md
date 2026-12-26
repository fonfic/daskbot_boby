# Boby

Masanda duran, seni duyan, Türkçe cevap veren küçük bir robot. Gözleri ESP32'ye bağlı bir OLED ekran, beyni kendi bilgisayarında çalışan ücretsiz bir yapay zekâ modeli.

**English:** Boby is a DIY desktop voice robot. An ESP32 drives the OLED eyes and a room sensor, and a single Python file on your Windows PC does speech recognition, thinking (a local Ollama model) and speech. The interface and voice commands are in Turkish. Issues and pull requests in English are welcome.

![Boby'nin gövdesi, 3D çizim](docs/govde.png)

## Neler yapar

- "Hey Boby" deyince dinler, sesli cevap verir.
- Yerel modelle (Ollama) çalışır. Bilgisayarında Claude Code kurulu ve girişliyse ilk açılışta Claude'a geçer, menüden geri alabilirsin.
- Odanın sıcaklığını ve nemini okur.
- "Günaydın" deyince ışığı yavaşça açar, havayı ve ders programını söyler. "İyi geceler" deyince ışığı ve sesi kapatır.
- Bilgisayarda çalan müziğe göre gözleriyle ve lambayla dans eder.
- Tapo renkli lambayı (L530E ile denendi) ve bilgisayarın sesini yönetir.
- Bilgisayarı uyutur, kilitler, kapatır. Robotun düğmesine uzun basınca bilgisayarı uyandırır.
- iPhone'dan, aynı Wi-Fi üzerinden kumanda edilir.

| Bilgisayar | Telefon |
| --- | --- |
| ![Boby penceresi](docs/pencere.png) | <img src="docs/telefon.png" alt="Telefon ekranı" width="280"> |

## Ne kadarı denendi

| Parça | Durum |
| --- | --- |
| ESP32 gözler, sıcaklık, bilgisayarı uyandırma | Gerçek kartta çalıştı |
| Sesli konuşma, Tapo lamba | Önceki sürümlerle Windows'ta çalıştı |
| `boby.py`'nin bu son sürümü | Yalnız Linux'ta denendi, Windows'ta henüz denenmedi |
| Telefon kumandası | Gerçek iPhone'da henüz denenmedi |
| 3D gövde | Yalnız çizim. Henüz basılmadı, ölçüler doğrulanmadı |
| Motor, palet ve kafa hareketi | Gövdede yeri var, **kodu henüz yok** |

Denersen sonucu bir issue ile yaz, bu tabloyu birlikte dolduralım.

## Gerekenler

**Bilgisayar:** Windows, Python 3.13, [Ollama](https://ollama.com/download). `gemma4:12b` için 12 GB belleğe sahip bir ekran kartı önerilir, 8 GB için `gemma4:e4b` seç. Mikrofon ve hoparlör gerekir.

**Robot:** ESP32 geliştirme kartı (30 pin), SSD1306 128x64 I2C OLED, BME280, bir buton, breadboard ve jumper kablo. Robot olmadan da bilgisayarda sohbet edebilirsin.

## Kurulum

### 1. Bilgisayar

1. [Python 3.13](https://www.python.org/downloads/) kur. Ses paketleri için bu sürüm gerekli.
2. Ollama'yı kur ve modeli indir:
   ```
   ollama pull gemma4:12b
   ```
3. Bu sayfada **Code > Download ZIP** ile dosyaları indir, bir klasöre çıkar.
4. O klasörde bir kez çalıştır:
   ```
   py -V:3.13 -m pip install -r requirements.txt
   ```
5. `boby.py` dosyasına çift tıkla. Pencerede **Hey Boby**'yi açınca ses paketleri ve modelleri kendisi iner. İlk seferde birkaç GB inebilir.

### 2. Robot

| Parça | ESP32 |
| --- | --- |
| OLED ve BME280 VCC | 3V3 |
| OLED ve BME280 GND | GND |
| OLED ve BME280 SCL | GPIO22 |
| OLED ve BME280 SDA | GPIO21 |
| Buton, çapraz iki bacağı | GPIO27 ve GND |

1. Arduino IDE'de ESP32 kart paketini, **Adafruit SSD1306** ve **Adafruit BME280** kütüphanelerini kur.
2. `firmware/boby_yuz/boby_yuz.ino` dosyasını aç. `WIFI_ADI` ve `WIFI_SIFRE` satırlarını doldur. ESP32 yalnız 2.4 GHz ağa bağlanır.
3. Bilgisayarı robottan uyandırmak istersen `PC_MAC` satırına bilgisayarın Ethernet MAC adresini yaz.
4. Kart olarak **ESP32 Dev Module** seç ve yükle. "Wrong boot mode" çıkarsa yüklerken BOOT düğmesini basılı tut.
5. Ekranda çıkan IP adresini Boby penceresindeki robot adresi kutusuna yaz.

Butona kısa basınca sıcaklık görünür, 1,5 saniye basılı tutunca bilgisayara uyanma sinyali gider.

### 3. Gövde

Parça listesi, basım ve montaj: [docs/MONTAJ.md](docs/MONTAJ.md)

## Ayarlar

`boby.py` dosyasının başındaki satırlar:

| Ayar | Anlamı |
| --- | --- |
| `MODEL` | Ollama modeli |
| `CLAUDE_MODEL` | Claude seçiliyse kullanılan model: `opus`, `sonnet` |
| `CLAUDE_CABA` | Düşünme seviyesi: `low`, `medium`, `high` |
| `KADIN_SESI` | Edge'in Türkçe sesi: `Emel`, erkek sesi için `Ahmet` |
| `SES` | İnternet yokken kullanılan yedek ses |
| `WHISPER` | Yedek konuşma tanıma modeli |

Şehir, ders programı ve lamba girişi dosyaya değil, pencereden yazılır.

## Gizlilik

- Notların, sohbetlerin, ayarların ve telefon sertifikan `boby.py`'nin yanındaki dosyalarda, senin bilgisayarında durur. `.gitignore` bunları dışarıda bırakır. Yine de projeyi paylaşmadan önce `robot_*` ve `hafiza.txt` dosyalarının gitmediğine bak.
- Wi-Fi şifreni yazdığın `.ino` dosyasını paylaşma.
- İnternete giden şeyler: hava durumu için seçtiğin şehrin konumu (Open-Meteo), Edge'in doğal sesi kullanılırken okunan metin, Claude seçiliyse soruların ve model indirmeleri.
- Telefon bağlantısı kapalı gelir ve yalnız ev ağında çalışır.

## Katkı

Hata, fikir ya da denediğin parça için issue aç. En çok işe yarayacak konular: Windows ve iPhone denemeleri, motor ve servo kodu, gövde ölçüleri, başka diller.

## Lisans

[MIT](LICENSE). Boby'nin sonradan indirdiği paketlerin ve modellerin kendi lisansları vardır. Boby bağımsız bir projedir, Anthropic, Ollama, TP-Link ya da Microsoft ile bağlantısı yoktur.
