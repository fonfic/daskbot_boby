#include <WiFi.h>
#include <esp_wifi.h>
#include <WiFiUdp.h>
#include <WebServer.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <Adafruit_BME280.h>

const char* WIFI_ADI    = "";
const char* WIFI_SIFRE  = "";

uint8_t PC_MAC[6] = {0x00, 0x00, 0x00, 0x00, 0x00, 0x00};

const int BUTON = 27;
const unsigned long UZUN_BASIS_MS = 1500;

Adafruit_SSD1306 ekran(128, 64, &Wire, -1);
Adafruit_BME280 bme;
WebServer sunucu(80);
WiFiUDP udp;

bool bmeVar = false;
bool sunucuAcik = false;

String agAdi;
volatile int kopmaSebebi = 0;
unsigned long sonDeneme = 0;
volatile bool agaGirdi = false;
int denemeSayisi = 0;
const unsigned long DENEME_ARASI_MS = 45000;
const unsigned long BILGI_ARASI_MS = 12000;

enum Ifade { NORMAL, MUTLU, UYKULU, DINLIYOR };
Ifade ifade = NORMAL;

int bakisX = 0, bakisY = 0;
int hedefX = 0, hedefY = 0;
unsigned long sonrakiKirpma = 2000;
unsigned long sonrakiBakis = 1500;
unsigned long kirpmaBaslangic = 0;
unsigned long mesajBitis = 0;
String mesajUst, mesajAlt;

void mesajGoster(const String& ust, const String& alt, unsigned long sure) {
  mesajUst = ust;
  mesajAlt = alt;
  mesajBitis = millis() + sure;
}

void gozCiz(int merkezX, int merkezY, int yukseklik) {
  const int genislik = 34;
  int r = min(9, yukseklik / 2);
  ekran.fillRoundRect(merkezX - genislik / 2, merkezY - yukseklik / 2,
                      genislik, yukseklik, r, SSD1306_WHITE);
  if (ifade == MUTLU && yukseklik > 12) {

    ekran.fillCircle(merkezX, merkezY + yukseklik / 2 + 8, 22, SSD1306_BLACK);
  }
}

void yuzCiz() {
  unsigned long t = millis();

  if (t > sonrakiBakis) {
    hedefX = random(-12, 13);
    hedefY = random(-6, 7);
    sonrakiBakis = t + random(1200, 4000);
  }
  if (ifade == DINLIYOR) { hedefX = 0; hedefY = 0; }
  bakisX += (hedefX - bakisX) / 2;
  bakisY += (hedefY - bakisY) / 2;

  int yukseklik = 38;
  if (ifade == UYKULU) yukseklik = 10;
  if (ifade == DINLIYOR) yukseklik = 42 + (int)(4 * sin(t / 150.0));

  if (kirpmaBaslangic == 0 && t > sonrakiKirpma) kirpmaBaslangic = t;
  if (kirpmaBaslangic != 0) {
    const unsigned long sure = 180;
    unsigned long gecen = t - kirpmaBaslangic;
    if (gecen >= sure) {
      kirpmaBaslangic = 0;
      sonrakiKirpma = t + random(2000, 5000);
    } else {
      float aciklik = fabs(gecen / (sure / 2.0) - 1.0);
      yukseklik = max(4, (int)(yukseklik * aciklik));
    }
  }

  gozCiz(38 + bakisX, 32 + bakisY, yukseklik);
  gozCiz(90 + bakisX, 32 + bakisY, yukseklik);
}

String wifiSorunu() {
  if (agAdi.length() == 0) return "Ag adi yok";
  if (agaGirdi) return "IP bekliyor, sinyal " + String((int)WiFi.RSSI());
  switch (kopmaSebebi) {
    case 0:   return "Deniyor...";
    case 201: return "Ag bulunamadi";
    case 2: case 15: case 202: case 204: return "Sifre yanlis?";
    case 210: case 211: return "Guvenlik turu";
    default:  return "Hata kodu " + String(kopmaSebebi);
  }
}

void wifiBaglan() {
  sonDeneme = millis();
  denemeSayisi++;
  if (denemeSayisi > 1) WiFi.disconnect();

  WiFi.setSleep(false);

  WiFi.setTxPower(denemeSayisi % 2 == 0 ? WIFI_POWER_8_5dBm : WIFI_POWER_19_5dBm);
  if (strlen(WIFI_ADI) > 0) WiFi.begin(WIFI_ADI, WIFI_SIFRE);
  else WiFi.begin();
}

void wifiBaslat() {
  WiFi.onEvent([](arduino_event_id_t, arduino_event_info_t bilgi) {
    int sebep = bilgi.wifi_sta_disconnected.reason;
    agaGirdi = false;
    if (sebep != 8 && sebep != 36) kopmaSebebi = sebep;
  }, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  WiFi.onEvent([](arduino_event_id_t, arduino_event_info_t) {
    agaGirdi = true;
    kopmaSebebi = 0;
  }, ARDUINO_EVENT_WIFI_STA_CONNECTED);
  WiFi.mode(WIFI_STA);

  agAdi = WIFI_ADI;
  if (agAdi.length() == 0) {
    wifi_config_t kayit = {};
    if (esp_wifi_get_config(WIFI_IF_STA, &kayit) == ESP_OK) {
      char ad[33] = {};
      memcpy(ad, kayit.sta.ssid, 32);
      agAdi = ad;
    }
  }
  Serial.println("Aranan ag: [" + agAdi + "]");

  int adet = WiFi.scanNetworks();
  Serial.println("Kartin gordugu aglar:");
  for (int i = 0; i < adet; i++) {
    Serial.printf("  [%s]  sinyal %d  kanal %d  guvenlik %d%s\n", WiFi.SSID(i).c_str(),
                  (int)WiFi.RSSI(i), (int)WiFi.channel(i), (int)WiFi.encryptionType(i),
                  WiFi.SSID(i) == agAdi ? "  <-- aranan" : "");
  }
  if (adet <= 0) Serial.println("  (hicbiri)");
  WiFi.scanDelete();
  if (agAdi.length() > 0) wifiBaglan();
}

bool pcAc() {
  if (WiFi.status() != WL_CONNECTED) {
    mesajGoster("Wi-Fi yok", wifiSorunu(), 4000);
    return false;
  }
  bool macVar = false;
  for (int i = 0; i < 6; i++) if (PC_MAC[i] != 0) macVar = true;
  if (!macVar) {
    mesajGoster("MAC adresi", "girilmedi", 2000);
    return false;
  }

  uint8_t paket[102];
  memset(paket, 0xFF, 6);
  for (int i = 0; i < 16; i++) memcpy(paket + 6 + i * 6, PC_MAC, 6);

  bool gonderildi = false;
  for (int i = 0; i < 3; i++) {
    udp.beginPacket(WiFi.broadcastIP(), 9);
    udp.write(paket, sizeof(paket));
    if (udp.endPacket()) gonderildi = true;
    delay(20);
  }
  mesajGoster("PC'ye", gonderildi ? "uyan dedim" : "ulasamadim", 2000);
  return gonderildi;
}

void sicaklikGoster() {
  if (!bmeVar) {
    mesajGoster("Sensor", "bulunamadi", 2000);
    return;
  }
  mesajGoster(String(bme.readTemperature(), 1) + " C",
              "Nem %" + String(bme.readHumidity(), 0), 3000);
}

void butonKontrol() {
  static bool basili = false, uzunYapildi = false;
  static unsigned long basisZamani = 0;
  bool simdi = digitalRead(BUTON) == LOW;
  unsigned long t = millis();

  if (simdi && !basili) {
    basili = true;
    uzunYapildi = false;
    basisZamani = t;
  } else if (simdi && !uzunYapildi && t - basisZamani > UZUN_BASIS_MS) {
    uzunYapildi = true;
    pcAc();
  } else if (!simdi && basili) {
    basili = false;
    if (!uzunYapildi && t - basisZamani > 40) sicaklikGoster();
  }
}

void sunucuKur() {
  sunucu.on("/", []() {
    sunucu.send(200, "text/plain", "Robot uyanik. /yuz?ifade=mutlu  /durum  /pcac");
  });
  sunucu.on("/yuz", []() {
    String i = sunucu.arg("ifade");
    if (i == "normal") ifade = NORMAL;
    else if (i == "mutlu") ifade = MUTLU;
    else if (i == "uykulu") ifade = UYKULU;
    else if (i == "dinliyor") ifade = DINLIYOR;
    else { sunucu.send(400, "text/plain", "Bilinmeyen ifade"); return; }
    sunucu.send(200, "text/plain", "Tamam");
  });
  sunucu.on("/durum", []() {
    String s = "{\"sensor\":";
    s += bmeVar ? "true" : "false";
    if (bmeVar) {
      s += ",\"sicaklik\":" + String(bme.readTemperature(), 1);
      s += ",\"nem\":" + String(bme.readHumidity(), 0);
    }
    s += "}";
    sunucu.send(200, "application/json", s);
  });
  sunucu.on("/pcac", []() {
    bool ok = pcAc();
    sunucu.send(ok ? 200 : 500, "text/plain", ok ? "Sinyal gonderildi" : "Gonderilemedi");
  });
  sunucu.begin();
}

void setup() {
  Serial.begin(115200);
  pinMode(BUTON, INPUT_PULLUP);
  Wire.begin(21, 22);

  if (!ekran.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("OLED bulunamadi: kablolari kontrol et, adres 0x3D olabilir.");
  }
  ekran.setTextColor(SSD1306_WHITE);

  bmeVar = bme.begin(0x76) || bme.begin(0x77);
  Serial.println(bmeVar ? "BME280 hazir" : "BME280 bulunamadi (BMP280 gelmis olabilir)");

  randomSeed(esp_random());
  ekran.clearDisplay();
  ekran.setTextSize(2);
  ekran.setCursor(4, 12);
  ekran.print("Merhaba");
  ekran.setCursor(4, 38);
  ekran.print("Ben Boby");
  ekran.display();
  wifiBaslat();
}

void loop() {
  if (!sunucuAcik && WiFi.status() == WL_CONNECTED) {
    sunucuKur();
    sunucuAcik = true;
    Serial.print("Robotun adresi: http://");
    Serial.println(WiFi.localIP());
    mesajGoster("Baglandim", WiFi.localIP().toString(), 20000);
  }
  static unsigned long sonBilgi = 0;
  if (agAdi.length() > 0 && WiFi.status() != WL_CONNECTED) {
    unsigned long t = millis();
    if (t - sonBilgi > BILGI_ARASI_MS && t - sonDeneme > 8000) {
      sonBilgi = t;
      Serial.println("Henuz baglanmadi: " + wifiSorunu() + " (kod " + String(kopmaSebebi) +
                     ", deneme " + String(denemeSayisi) + ")");
      if (!sunucuAcik) mesajGoster("Wi-Fi yok", wifiSorunu(), 5000);
    }
    if (t - sonDeneme > DENEME_ARASI_MS) wifiBaglan();
  }
  if (sunucuAcik) sunucu.handleClient();
  butonKontrol();

  ekran.clearDisplay();
  if (millis() < mesajBitis) {
    ekran.setTextSize(2);
    ekran.setCursor(4, 12);
    ekran.print(mesajUst);
    if (mesajAlt.length() > 10) ekran.setTextSize(1);
    ekran.setCursor(4, 38);
    ekran.print(mesajAlt);
  } else {
    yuzCiz();
  }
  ekran.display();
  delay(15);
}
