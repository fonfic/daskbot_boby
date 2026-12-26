#!/usr/bin/env python3.13

import sys
if __name__ == "__main__" and sys.path and not sys.flags.safe_path:
    del sys.path[0]

import asyncio
import base64
import collections
import ctypes
import email
import hashlib
import html
import importlib
import importlib.util
import io
import ipaddress
import json
import math
import os
import plistlib
import queue
import random
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import sys
import threading
import time
import traceback
import unicodedata
import urllib.parse
import uuid
import warnings
import wave
import webbrowser
import zlib
from collections import deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

if sys.stdout is None or sys.stderr is None:
    sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")


def hata_kutusu(metin):
    if os.name == "nt":
        ctypes.windll.user32.MessageBoxW(None, metin, "Boby", 0x10)
    else:
        print(metin)


if os.name == "nt" and sys.version_info[:2] != (3, 13) and "ROBOT_TEKRAR" not in os.environ:
    try:
        sonuc = subprocess.call(["py", "-V:3.13", os.path.abspath(__file__)],
                                env={**os.environ, "ROBOT_TEKRAR": "1"})
    except OSError:
        sonuc = 1
    if sonuc == 0:
        sys.exit(0)

try:
    import requests
except ImportError:
    hata_kutusu("Eksik parça var: requests")
    sys.exit(1)

MODEL = "gemma4:12b"
CLAUDE_MODEL = "opus"
CLAUDE_CABA = "low"
ROBOT_ADRES = ""
SES = "tr_TR-dfki-medium"
KADIN_SESI = "Emel"
WHISPER = "small"
MIKROFON_HZ = 16000

OLLAMA = "http://localhost:11434/api/chat"
KLASOR = Path(__file__).resolve().parent
HAFIZA = KLASOR / "hafiza.txt"
IFADELER = ["normal", "mutlu", "uykulu", "dinliyor"]

KURALLAR = """Nasıl konuşursun:
- Yalnız sorulanı cevapla. Çoğu zaman 1-2 kısa cümle, bazen tek kelime yeter. Yalnız kullanıcı açıklama, anlatım ya da hikâye isterse uzat.
- Cevap ilk kelimede başlar. Selam, hitap, giriş sözü, soruyu tekrar etme, övgü, şaka, yorum, yeni teklif ve kapanış sözü ekleme. Karşı soru yalnız sözü anlamadıysan sorulur.
- Günlük, doğal Türkçe konuş; sıcak ama sakin ol, "sen" de.
- Cevabın sesli okunur: emoji, liste, başlık, yıldız, parantez, bağlantı ve kaynak yazma. Birimleri söylendiği gibi yaz: 23,4 derece, yüzde 40.
- Bilmediğini uydurma, "Bilmiyorum" de.
Duyduğun söz:
- Kullanıcının sözü konuşma tanımadan gelir. Kelimeler yanlış, eksik ya da bölünmüş olabilir. Önceki konuşmaya ve cümlenin gelişine bakıp en düz anlamı bul, yazım hatasından söz etmeden ona cevap ver.
- Hiçbir anlam çıkmıyorsa tahmin yürütme, tek kısa soru sor.
Örnekler:
"beş kere yedi kaç" → Otuz beş.
"kir şof akım yasasın nedir" → Bir düğüme giren akımların toplamı, çıkanların toplamına eşittir.
"teşekkürler" → Rica ederim.
"masa kedi yarın ondan" → Tam anlayamadım, ne demek istedin?
Sana verilen arka plan bilgisi, notlar ve önceki konuşma yalnız anlaman içindir. Sorulmadıkça sıcaklıktan, nemden, lambadan, saatten ya da notlardan söz etme; eski cevapların uzunluğunu ve üslubunu örnek alma."""

ISLER = """Program şunları kendisi yapar, sen başlatamazsın: "Hey Boby" deyince dinlemek; "günaydın" deyince ışığı yavaşça açıp havayı ve dersleri söylemek; "iyi geceler" deyince ışığı ve bilgisayarın sesini kapatmak; "dans et" ve "dansı bırak"; "bilgisayarı uyut", "kilitle", "yeniden başlat" ve "kapat". Şehir ve ders programı bilgisayardaki pencerede Günaydın ayarları'na yazılır. Kullanıcı bunlardan birini başka sözle isterse yaptım deme, o sözü tek başına söylemesini iste.
Bunların dışında bilgisayarda ya da odada bir şey yapamazsın, yapmış gibi söyleme."""

KARAKTER = f"""Sen Boby'sin ("Bobi" diye okunur): Kullanıcının masasında duran, onun kendi yaptığı küçük robot.

{KURALLAR}

Araçlar:
- Kullanıcı oda sıcaklığını ya da nemi sorarsa oda_durumu aracını kullan.
- Kullanıcı bir şeyi hatırlamanı isterse not_al aracını kullan.
- Lambayı ve bilgisayarın sesini yalnız kullanıcı isterse lamba ve pc_sesi araçlarıyla değiştir.
{ISLER}"""

CLAUDE_KARAKTER = f"""Sen Boby'sin ("Bobi" diye okunur): Kullanıcının masasında duran, onun kendi yaptığı küçük robot. Düşünen kısmın Anthropic'in Claude Opus modeli, gövden ESP32, gözlerin OLED ekran, sıcaklık sensörün BME280.

{KURALLAR}

Güncel bilgi gerekiyorsa WebSearch ile ara, sonucu kendi cümlenle kısaca söyle.
Program için satırlar: gerekirse cevabın en sonuna, ayrı satıra yazılır, okunmaz.
[GEREK: oda] ya da [GEREK: lamba]: cevap için odanın sıcaklığı, nemi ya da lambanın hali şart ama sana verilmemişse yalnız bunu yaz, bilgiyle birlikte tekrar sorulur.
[NOT: kısa bilgi]: yalnız kullanıcı bir şeyi hatırlamanı isterse.
[PC_SES: kapat], [PC_SES: ac], [PC_SES: artir], [PC_SES: azalt], yüzde için [PC_SES: 40]: yalnız kullanıcı bilgisayarın sesini değiştirmeni isterse.
[LAMBA: ac], [LAMBA: kapat], [LAMBA: artir], [LAMBA: azalt], parlaklık için [LAMBA: 40], renk için [LAMBA: mavi]: yalnız kullanıcı lambayı değiştirmeni isterse. Renkler: kirmizi, turuncu, yesil, mavi, mor, pembe, sari, beyaz, soguk. Sonucu sen söyleme, program söyler.
[YUZ: mutlu] ya da [YUZ: uykulu]: yalnız yüzün gerçekten değişmesi gerekiyorsa.
{ISLER}"""


ADRES_DOSYASI = KLASOR / "robot_adres.txt"
son_ifade = "normal"


def robota_baglan(adres):
    global ROBOT_ADRES
    adres = adres.strip().removeprefix("http://").rstrip("/")
    if not adres:
        return False
    try:
        c = requests.get(f"http://{adres}/", timeout=4, proxies={"http": None})
        if not (c.ok and c.text.startswith("Robot uyanik")):
            return False
    except requests.RequestException:
        return False
    ROBOT_ADRES = f"http://{adres}"
    ADRES_DOSYASI.write_text(adres, encoding="utf-8")
    return True


def robota_sor(yol, **parametre):
    if not ROBOT_ADRES:
        return None
    try:
        c = requests.get(ROBOT_ADRES.rstrip("/") + yol, params=parametre, timeout=3,
                         proxies={"http": None})
        c.raise_for_status()
        return c.text
    except requests.RequestException:
        return None


def yuz_degistir(ifade):
    if ifade not in IFADELER:
        return "Böyle bir ifade yok."
    global son_ifade
    if not robota_sor("/yuz", ifade=ifade):
        return "Robot bağlı değil."
    son_ifade = ifade
    return "Tamam."


def oda_durumu():
    return robota_sor("/durum") or "Robot bağlı değil, sıcaklık okunamadı."


def not_al(metin):
    metin = " ".join(str(metin).split())
    with HAFIZA.open("a", encoding="utf-8") as f:
        f.write(f"- {metin}\n")
    return "Not alındı."


def com_kimligi(metin):
    return (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(metin).bytes_le)


def com_cagir(nesne, sira, *degerler):
    tablo = ctypes.cast(nesne, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    turler = [type(d) if isinstance(d, ctypes._SimpleCData) else ctypes.c_void_p for d in degerler]
    islev = ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p, *turler)(tablo[sira])
    return islev(nesne, *degerler)


def pc_sesi_uygula(komut):
    ole = ctypes.windll.ole32
    basladi = ole.CoInitializeEx(None, 0) >= 0
    nesneler = []

    def yeni_nesne():
        nesneler.append(ctypes.c_void_p())
        return ctypes.byref(nesneler[-1])
    try:
        if ole.CoCreateInstance(com_kimligi("BCDE0395-E52F-467C-8E3D-C4579291692E"), None, 23,
                                com_kimligi("A95664D2-9614-4F35-A746-DE8DB63617E6"), yeni_nesne()) < 0:
            raise OSError("ses sistemi acilamadi")
        com_cagir(nesneler[0], 4, ctypes.c_int(0), ctypes.c_int(1), yeni_nesne())
        com_cagir(nesneler[1], 3, com_kimligi("5CDF2C82-841E-4546-9722-0CF74078229A"), ctypes.c_uint(23), None,
                  yeni_nesne())
        ses = nesneler[2]
        duzey, kapali = ctypes.c_float(), ctypes.c_int()
        com_cagir(ses, 9, ctypes.byref(duzey))
        com_cagir(ses, 15, ctypes.byref(kapali))
        yuzde = round(duzey.value * 100)
        if komut == "oku":
            return yuzde, bool(kapali.value)
        if komut == "kapat":
            com_cagir(ses, 14, ctypes.c_int(1), None)
            return yuzde, True
        yeni = {"ac": yuzde or 30, "artir": yuzde + 10, "azalt": yuzde - 10}.get(komut, komut)
        yeni = max(0, min(100, int(yeni)))
        com_cagir(ses, 7, ctypes.c_float(yeni / 100), None)
        if komut != "azalt":
            com_cagir(ses, 14, ctypes.c_int(0), None)
        return yeni, bool(kapali.value) and komut == "azalt"
    finally:
        for nesne in reversed(nesneler):
            if nesne:
                com_cagir(nesne, 2)
        if basladi:
            ole.CoUninitialize()


def pc_sesi(komut):
    komut = str(komut).strip().lower()
    if komut not in ("kapat", "ac", "artir", "azalt") and not (komut.isdecimal() and int(komut) <= 100):
        return "Böyle bir ses komutu yok."
    if os.name != "nt":
        return "Bilgisayarın sesini sadece Windows'ta ayarlayabilirim."
    try:
        yuzde, kapali = pc_sesi_uygula(komut)
    except OSError as hata:
        return f"Bilgisayarın sesini ayarlayamadım: {hata}"
    if komut == "kapat":
        return "Bilgisayarın sesini kapattım."
    if kapali:
        return f"Sesi yüzde {yuzde} yaptım ama bilgisayarın sesi hâlâ kapalı."
    return f"Bilgisayarın sesi açık, yüzde {yuzde}."


def pc_sesi_oku():
    if os.name != "nt":
        return None
    try:
        return pc_sesi_uygula("oku")
    except OSError:
        return None


MEDYA_TUSLARI = {"oynat": 0xB3, "sonraki": 0xB0, "onceki": 0xB1}


def medya_tusu(ad):
    if ad not in MEDYA_TUSLARI:
        return False, "Böyle bir müzik tuşu yok."
    if os.name != "nt":
        return False, "Müzik tuşları sadece Windows'ta çalışır."
    for basili in (0, 2):
        ctypes.windll.user32.keybd_event(MEDYA_TUSLARI[ad], 0, 1 | basili, 0)
    return True, ""


def pc_sesi_kapali():
    if os.name != "nt":
        return False
    try:
        return pc_sesi_uygula("oku")[1]
    except OSError:
        return False


LAMBA_DOSYASI = KLASOR / "robot_lamba.json"
LAMBA_KASASI = "MiniRobot Tapo"
LAMBA_PAKETLERI = {"kasa": "python-kasa", "keyring": "keyring"}
RENKLER = {"kirmizi": (0, 100), "turuncu": (28, 100), "yesil": (120, 100), "mavi": (230, 100),
           "mor": (280, 100), "pembe": (330, 70)}
BEYAZLAR = {"sari": 2700, "sicak": 2700, "beyaz": 4500, "soguk": 6500}


def sade(metin):
    return metin.lower().translate(str.maketrans("çğıöşü", "cgiosu"))


class Lamba:

    def __init__(self):
        self.kilit = threading.Lock()
        self.acik = None
        self.parlaklik, self.renk, self.okundu = None, "", 0.0
        self.degisince = lambda: None
        self.once = lambda: None
        try:
            self.kayitlar = json.loads(LAMBA_DOSYASI.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.kayitlar = []

    def yap(self, is_):
        with self.kilit:
            try:
                return asyncio.run(is_)
            finally:
                self.degisince()

    def bagla(self, eposta, sifre):
        eksik = eksik_paketler(LAMBA_PAKETLERI)
        if eksik:
            paketleri_kur(eksik)
            importlib.invalidate_caches()
        self.yap(self._bagla(eposta, sifre))

    async def _bagla(self, eposta, sifre):
        import kasa
        import keyring
        bulunan = await kasa.Discover.discover(credentials=kasa.Credentials(eposta, sifre))
        kayitlar, hata, ret = [], None, False
        for dev in bulunan.values():
            try:
                await dev.update()
                if dev.modules.get(kasa.Module.Light):
                    keyring.set_password(LAMBA_KASASI, dev.mac, dev.credentials_hash or "")
                    kayitlar.append(self._kayit(dev))
                    self.acik = dev.is_on
            except kasa.AuthenticationError:
                ret = True
            except kasa.KasaException as e:
                hata = e
            finally:
                await dev.disconnect()
        if kayitlar:
            self.kayitlar = kayitlar
            self._sakla()
        elif ret:
            raise RuntimeError("Lambayı buldum ama e-posta ya da şifreyi kabul etmedi. "
                               "Tapo'da Üçüncü Taraf Uyumluluğu açık mı?")
        elif hata:
            raise RuntimeError(f"Lambayı buldum ama konuşamadım: {hata}")
        else:
            raise RuntimeError("Lambayı bulamadım. Duvar anahtarı açık mı, bilgisayarla aynı ağda mı?")

    @staticmethod
    def _kayit(dev):
        ayar = dev.config.to_dict_control_credentials(credentials_hash="")
        return {"mac": dev.mac, "ad": dev.alias or dev.model, "ayar": ayar}

    def _sakla(self):
        LAMBA_DOSYASI.write_text(json.dumps(self.kayitlar, ensure_ascii=False), encoding="utf-8")

    async def _ac_baglanti(self, kayit):
        import kasa
        import keyring
        anahtar = keyring.get_password(LAMBA_KASASI, kayit["mac"])
        ayar = kasa.DeviceConfig.from_dict({**kayit["ayar"], "credentials_hash": anahtar})
        try:
            return await kasa.Device.connect(config=ayar)
        except kasa.AuthenticationError:
            raise
        except kasa.KasaException:
            bulunan = await kasa.Discover.discover()
            sonuc = None
            for dev in bulunan.values():
                if sonuc is None and dev.mac.upper() == kayit["mac"].upper():
                    sonuc = dev.config
                await dev.disconnect()
            if sonuc is None:
                raise
            sonuc.credentials, sonuc.credentials_hash = None, anahtar
            dev = await kasa.Device.connect(config=sonuc)
            kayit.update(self._kayit(dev))
            self._sakla()
            return dev

    async def _uygula(self, komut):
        import kasa
        for kayit in self.kayitlar:
            dev = await self._ac_baglanti(kayit)
            try:
                isik = dev.modules[kasa.Module.Light]
                if komut == "kapat":
                    await dev.turn_off()
                elif komut != "oku":
                    if not dev.is_on:
                        await dev.turn_on()
                    if komut in RENKLER:
                        await isik.set_hsv(*RENKLER[komut], isik.brightness or 100)
                    elif komut in BEYAZLAR:
                        await isik.set_color_temp(BEYAZLAR[komut])
                    elif komut != "ac":
                        yuzde = {"artir": isik.brightness + 25, "azalt": isik.brightness - 25}.get(komut, komut)
                        await isik.set_brightness(max(1, min(100, int(yuzde))))
                await dev.update()
                self.acik, parlaklik = dev.is_on, isik.brightness
                self.parlaklik, self.renk, self.okundu = parlaklik, self._renk_adi(isik), time.monotonic()
            finally:
                await dev.disconnect()
        return parlaklik

    @staticmethod
    def _renk_adi(isik):
        beyaz = isik.color_temp if isik.has_feature("color_temp") else 0
        if beyaz:
            return min(("sicak", "beyaz", "soguk"), key=lambda ad: abs(BEYAZLAR[ad] - beyaz))
        if not isik.has_feature("hsv"):
            return ""
        ton = isik.hsv[0]
        fark, ad = min((min(abs(ton - r[0]), 360 - abs(ton - r[0])), ad) for ad, r in RENKLER.items())
        return ad if fark <= 12 else ""

    def komut(self, komut):
        komut = sade(str(komut).strip())
        if komut == "0":
            komut = "kapat"
        if komut not in ("ac", "kapat", "artir", "azalt", *RENKLER, *BEYAZLAR) and not (
                komut.isdecimal() and int(komut) <= 100):
            return "Böyle bir lamba komutu yok."
        if not self.kayitlar:
            return "Lamba henüz bağlı değil. Soldaki Lambayı bağla yazısına tıkla."
        try:
            parlaklik = self.yap(self._uygula(komut))
        except Exception as hata:
            self.acik = None
            self.degisince()
            if type(hata).__name__ == "AuthenticationError":
                return "Lamba beni tanımadı. Soldaki Lamba yazısına sağ tıklayıp yeniden bağla."
            return "Lambaya ulaşamadım. Duvar anahtarı kapalı olabilir."
        if komut in ("ac", "kapat"):
            return "Lambayı açtım." if komut == "ac" else "Lambayı kapattım."
        if komut in RENKLER or komut in BEYAZLAR:
            return "Lambanın rengini değiştirdim."
        return f"Lambanın parlaklığı yüzde {parlaklik}."

    def oku(self):
        if self.kayitlar and not eksik_paketler(LAMBA_PAKETLERI):
            try:
                self.yap(self._uygula("oku"))
            except Exception:
                self.acik = None
                self.degisince()

    def durum(self):
        if not self.kayitlar:
            return "bağlı değil"
        return {True: "açık", False: "kapalı", None: "ulaşılamıyor"}[self.acik]


lamba = Lamba()


def lamba_komutu(komut):
    lamba.once()
    return lamba.komut(komut)


FIILLER = {
    "kapat": "kapat kapa kapatır kapatsana kapatabilir",
    "ac": "aç açar açsana açabilir",
    "artir": "artır arttır yükselt artırır yükseltir çoğalt",
    "azalt": "kıs azalt düşür kısar kıssana azaltır düşürür alçalt",
    "ayarla": "yap ayarla getir yapar",
}
FIIL_KOMUTU = {fiil: komut for komut, fiiller in FIILLER.items() for fiil in fiiller.split()}
NESNELER = {
    "ses": {"adlar": set("ses sesi sesini".split()), "fiiller": {"sustur": "kapat"},
            "dolgu": set("bilgisayarın bilgisayarımın bilgisayar pc nin pc'nin seviyesini düzeyini".split())},
    "lamba": {"adlar": set("lamba lambayı lambamı lambanın lambamın ışık ışığı ışığımı ışığın ışıkları ampul ampulü".split()),
              "fiiller": {"yak": "ac", "yakar": "ac", "yaksana": "ac", "söndür": "kapat", "söndürür": "kapat"},
              "dolgu": set("oda odanın odamın odadaki odamdaki masa parlaklığını parlaklığı rengini renge renk".split())},
}
DOLGU = set("biraz lütfen kanka robot hadi mısın misin musun müsün yüzde tamamen komple bana şu şimdi hemen daha".split())


def tek_komut_bul(metin):
    kelimeler = re.findall(r"[a-zçğıöşüâ']+|\d+", metin)
    turler = [ad for ad, n in NESNELER.items() if n["adlar"] & set(kelimeler)]
    if len(turler) != 1:
        return None
    nesne = NESNELER[turler[0]]
    fiiller = {**FIIL_KOMUTU, **nesne["fiiller"]}
    komutlar, sayilar, renkler = set(), [], []
    for k in kelimeler:
        kok = re.sub(r"'.*", "", k)
        renk = re.sub(r"(ya|ye)$", "", sade(k))
        if k.isdecimal():
            sayilar.append(int(k))
        elif k in fiiller:
            komutlar.add(fiiller[k])
        elif turler[0] == "lamba" and (renk in RENKLER or renk in BEYAZLAR):
            renkler.append(renk)
        elif not ({k, kok} & (DOLGU | nesne["dolgu"] | nesne["adlar"]) or re.fullmatch(r"'?(ye|ya|e|a)", k)):
            return None
    if len(komutlar) != 1:
        return None
    komut = komutlar.pop()
    if renkler:
        return (turler[0], renkler[0]) if len(renkler) == 1 and not sayilar and komut in ("ayarla", "ac") else None
    if sayilar:
        net = len(sayilar) == 1 and sayilar[0] <= 100 and komut != "kapat" and (
            "yüzde" in kelimeler or komut == "ayarla")
        return (turler[0], str(sayilar[0])) if net else None
    return None if komut == "ayarla" else (turler[0], komut)


def komutlari_bul(soru):
    metin = soru.replace("İ", "i").replace("I", "ı").lower().replace("’", "'").replace("%", " yüzde ")
    parcalar = [p for p in re.split(r"[,.!?;]+|\bve\b|\bsonra\b", metin) if p.strip()]
    komutlar = [tek_komut_bul(p) for p in parcalar]
    return komutlar if komutlar and all(komutlar) else []


def komutlari_yap(komutlar):
    return " ".join({"ses": pc_sesi, "lamba": lamba_komutu}[tur](komut) for tur, komut in komutlar)


ARACLAR = {"yuz_degistir": yuz_degistir, "oda_durumu": oda_durumu, "not_al": not_al, "pc_sesi": pc_sesi,
           "lamba": lamba_komutu}


def arac(ad, aciklama, ozellik=None):
    ozellik = ozellik or {}
    return {"type": "function", "function": {
        "name": ad, "description": aciklama,
        "parameters": {"type": "object", "properties": ozellik, "required": list(ozellik)}}}


ARAC_TANIMLARI = [
    arac("yuz_degistir", "Robotun yüz ifadesini değiştirir. Yalnız yüzün gerçekten değişmesi gerekiyorsa.",
         {"ifade": {"type": "string", "enum": IFADELER}}),
    arac("oda_durumu", "Odanın sıcaklığını ve nemini okur. Yalnız kullanıcı bunları sorarsa."),
    arac("not_al", "Kalıcı bir not kaydeder. Yalnız kullanıcı hatırlamanı isterse.",
         {"metin": {"type": "string", "description": "Kaydedilecek kısa bilgi"}}),
    arac("pc_sesi", "Bilgisayarın sesini ayarlar. Yalnız kullanıcı isterse.",
         {"komut": {"type": "string", "description": "kapat, ac, artir, azalt veya 0-100 arası yüzde"}}),
    arac("lamba", "Odanın lambasını yönetir. Yalnız kullanıcı isterse.",
         {"komut": {"type": "string", "description": "ac, kapat, artir, azalt, 1-100 arası parlaklık veya renk: "
                                                     + ", ".join([*RENKLER, *BEYAZLAR])}}),
]


GUNLER = "Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar".split()
AYLAR = "Ocak Şubat Mart Nisan Mayıs Haziran Temmuz Ağustos Eylül Ekim Kasım Aralık".split()
HATIRLANAN = 12

OLCU_SOZU = re.compile(r"sicak(?:lik|ligi|liginin|ligini|mis|ti|sa)?|derece(?:si|de|dir|ydi)?|isi(?:si|sini)?|soguk(?:mu|mus|sa|tu)?|serin\w*|"
                       r"usu(?:dum|yorum|r|yor)\w*|havasiz\w*|bunal\w*|terle\w*")
NEM_SOZU = re.compile(r"nem(?:i|in|li|liligi|lilik|den|mi|se)?|rutubet\w*")
SENSOR_SOZU = re.compile(r"sensor\w*|termometre\w*")
YER_SOZU = re.compile(r"oda(?:m|n|nin|min|da|dan|mda|daki|mdaki|yi|mi|miz|mizda)?|iceri(?:de|si|sinin|nin|deki)?|bura(?:si|da|sinin|nin|daki)?")
BASKA_YER = re.compile(r"disari\w*|yarin\w*|hafta\w*|gunes\w*|deniz\w*|firin\w*|vucut\w*|ates\w*|hava")
LAMBA_SOZU = re.compile(r"lamba(?!da\b)\w*|ampul\w*")
ISIK_SOZU = re.compile(r"isi[kg](?:i|in|im|imi|imin|lar|lari|larin)?")
ISIK_HALI = re.compile(r"aci[kg]\w*|kapali\w*|yaniyor\w*|yanik\w*|sonuk\w*|ren[kg]\w*|parlak\w*|yuzde|hali|durumu\w*")
DOLGU_SOZU = re.compile(r"kac|kacta|su|an|anda|simdi|suan|cok|az|biraz|m[iu]|m[iu]y\w+|acaba|ne|nasil|kadar|bugun|sence|hala|peki|ya|oyle|bir|"
                        r"boby|bobi|hey|o|da|de|var|durum\w*|oldu|oran\w*|seviye\w*|soyle\w*|soyler|bana|misin|hava|degil|artik|yine|burada")


def konulari_bul(soru):
    kelimeler = re.findall(r"\w+", re.sub(r"(\w)['’]\w+", r"\1", cagri_sade(soru)))

    def var(kalip):
        return any(kalip.fullmatch(k) for k in kelimeler)
    konular = {}
    olcu, nem, yer = var(OLCU_SOZU), var(NEM_SOZU), var(YER_SOZU)
    kalan = [k for k in kelimeler if not any(p.fullmatch(k) for p in (OLCU_SOZU, NEM_SOZU, YER_SOZU, DOLGU_SOZU))]
    if var(SENSOR_SOZU) or yer and (olcu or nem):
        konular["oda"] = True
    elif not kalan and not var(BASKA_YER) and (olcu or nem or (yer and len(kelimeler) <= 4)):
        konular["oda"] = bool(nem) or len(kelimeler) <= 2 and olcu
    if var(LAMBA_SOZU) or (var(ISIK_SOZU) and var(ISIK_HALI)):
        konular["lamba"] = True
    return konular


def devam_mi(soru):
    kelimeler = re.findall(r"\w+", cagri_sade(soru))
    return 0 < len(kelimeler) <= 4 and all(DOLGU_SOZU.fullmatch(k) for k in kelimeler)


def konular_ve_devam(soru, gecmis):
    konular = konulari_bul(soru)
    if not konular and devam_mi(soru):
        onceki = next((m["content"] for m in reversed(gecmis) if m["role"] == "user"), "")
        konular = {ad: False for ad in konulari_bul(onceki)}
    return konular


def simdi_yazisi(an=None):
    an = an or datetime.now()
    return f"{an.day} {AYLAR[an.month - 1]} {an.year} {GUNLER[an.weekday()]}, saat {an:%H:%M}"


def oda_yazisi():
    try:
        veri = json.loads(oda_durumu())
        if not veri["sensor"]:
            return "sensör okunamıyor"
        return f"{veri['sicaklik']:.1f} derece, nem yüzde {veri['nem']:.0f}".replace(".", ",")
    except (ValueError, KeyError, TypeError):
        return "ölçülemiyor, robotun gövdesi bilgisayara bağlı değil"


def lamba_yazisi():
    parca = [lamba.durum()]
    if lamba.acik and lamba.parlaklik:
        parca.append(f"parlaklık yüzde {lamba.parlaklik}")
    return ", ".join(parca + ([f"renk {lamba.renk}"] if lamba.acik and lamba.renk else []))


def arka_plan(konular):
    satirlar = [f"Şu an: {simdi_yazisi()}"]
    for ad, baslik, oku in (("oda", "Odanın şu anki ölçümü", oda_yazisi), ("lamba", "Lamba", lamba_yazisi)):
        if ad in konular:
            satirlar.append(f"{baslik}{'' if konular[ad] else ' (belki bunu soruyor, sormuyorsa söz etme)'}: {oku()}")
    return "[Arka plan. Yalnız cevap için gerekiyorsa kullan, kendiliğinden söyleme]\n" + "\n".join(satirlar)


def kisalt(metin, en_cok):
    metin = " ".join(metin.split())
    if len(metin) <= en_cok:
        return metin
    son = max(metin.rfind(i, 0, en_cok) for i in (". ", "! ", "? "))
    return metin[:son + 1] if son > 0 else metin[:en_cok].rsplit(" ", 1)[0] + "..."


def hatirlanan(gecmis):
    son = gecmis[-HATIRLANAN:]
    return [{"role": m["role"], "content": m["content"] if m["role"] == "user" else kisalt(
        m["content"], 100 if "v" not in m else 700 if i == len(son) - 1 else 200)} for i, m in enumerate(son)]


def hatirla(gecmis, soru, cevap):
    gecmis += [{"role": "user", "content": soru}, {"role": "assistant", "content": str(cevap), "v": 2}]
    del gecmis[:-20]


def notlar():
    try:
        yazi = HAFIZA.read_text(encoding="utf-8").strip()[-4000:]
    except OSError:
        yazi = ""
    return ("Kullanıcının sana not ettirdikleri. Yalnız soru bunlarla ilgiliyse kullan; bunlar cevabı uzatma, konu açma "
            f"ya da şaka yapma sebebi değildir:\n{yazi or '(not yok)'}")


TEKLIF = re.compile(r"(?:başka|yardımcı ol|daha fazla (?:bilgi|detay|ayrıntı)|ist(?:er|iyor)\s?sen|merak ettiğin)", re.I)
TEKLIF_SONU = re.compile(r"(?:ister misin|var mı|olabilirim|sorabilirsin|söylemen yeterli|çekinme|yardımcı olay(?:ı|i)m|anlatabilirim|"
                         r"anlatay(?:ı|i)m mı|buraday(?:ı|i)m)\W*$", re.I)


def teklifi_at(metin):
    parca = re.match(r"(.+[.!?…])\s+([^.!?…]+[.!?…]*)\s*$", metin, re.S)
    if parca and TEKLIF.search(parca[2]) and TEKLIF_SONU.search(parca[2]):
        return parca[1].strip()
    return metin


class Cevap(str):
    beyin = ek = ""

    def __new__(cls, metin, beyin="", ek=""):
        cevap = super().__new__(cls, metin)
        cevap.beyin, cevap.ek = beyin, ek
        return cevap


class BeyinYok(Exception):
    pass


BEYIN_YOK = {
    "kurulu_degil": "Claude bu bilgisayarda kurulu değil, o yüzden cevap veremiyorum. Bilgisayardaki pencerede Claude'u kur düğmesine bas.",
    "giris_yok": "Claude hesabına giriş yapılmamış, o yüzden cevap veremiyorum. Bilgisayardaki pencerede Giriş yap düğmesine bas."}


def arac_calistir(cagri):
    f = cagri.get("function", {})
    fonksiyon = ARACLAR.get(f.get("name"))
    if fonksiyon is None:
        return "Böyle bir araç yok."
    deger = f.get("arguments") or {}
    try:
        if isinstance(deger, str):
            deger = json.loads(deger)
        return fonksiyon(**deger)
    except (TypeError, ValueError):
        return "Araç yanlış kullanıldı."


def dusun(gecmis, soru):
    konular = konular_ve_devam(soru, gecmis)
    sistem = {"role": "system", "content": f"{KARAKTER}\n\n{notlar()}\n\n{arka_plan(konular)}"}
    araclar = [a for a in ARAC_TANIMLARI if "oda" in konular or a["function"]["name"] != "oda_durumu"]
    yeni = [{"role": "user", "content": soru}]

    for _ in range(4):
        c = requests.post(OLLAMA, timeout=180, json={
            "model": MODEL, "messages": [sistem, *hatirlanan(gecmis), *yeni],
            "tools": araclar, "stream": False, "think": False,
            "options": {"num_ctx": 8192, "temperature": 0.4}})
        if not c.ok:
            raise RuntimeError(f"Ollama hatası: {c.text[:200]}")
        mesaj = c.json()["message"]
        yeni.append(mesaj)
        cagrilar = mesaj.get("tool_calls") or []
        if not cagrilar:
            break
        for cagri in cagrilar:
            yeni.append({"role": "tool", "tool_name": cagri["function"]["name"],
                         "content": arac_calistir(cagri)})

    cevap = (yeni[-1].get("content") or "").strip() if yeni[-1]["role"] == "assistant" else ""
    cevap = teklifi_at(cevap) or "Bir an kafam karıştı, tekrar sorar mısın?"
    hatirla(gecmis, soru, cevap)
    return Cevap(cevap, f"Bilgisayarım, {MODEL}")


def yerel_beyni_bosalt():
    kok = OLLAMA.rsplit("/api/", 1)[0]
    try:
        for model in requests.get(f"{kok}/api/ps", timeout=3).json().get("models", []):
            if model.get("name", "").startswith(MODEL):
                requests.post(f"{kok}/api/generate", timeout=10, json={"model": model["name"], "keep_alive": 0})
    except (requests.RequestException, ValueError, AttributeError):
        pass


PENCERESIZ = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CLAUDE_KLASORU = KLASOR / "robot_claude"
BEYIN_DOSYASI = KLASOR / "robot_beyin_secimi.txt"
OPUS_DOSYASI = KLASOR / "robot_opus.txt"
CABA_ADI = {"low": "düşük seviye", "medium": "orta seviye", "high": "yüksek seviye"}


def claude_bul():
    ev = Path.home()
    yollar = [shutil.which("claude.exe"), ev / ".local/bin/claude.exe",
              Path(os.environ.get("LOCALAPPDATA", ev)) / "Microsoft/WinGet/Links/claude.exe"]
    return next((str(y) for y in yollar if y and Path(y).exists()), None)


def claude_ortami():
    atilan = ("ANTHROPIC_", "CLAUDE_CODE_", "CLAUDECODE", "CLAUDE_EFFORT", "MAX_THINKING_TOKENS", "FALLBACK_FOR_ALL")
    return {**{k: v for k, v in os.environ.items() if not k.upper().startswith(atilan)},
            "CLAUDE_CODE_EFFORT_LEVEL": CLAUDE_CABA, "CLAUDE_CODE_DISABLE_ENVIRONMENT_INFO": "1"}


def claude_calistir(*secenekler, girdi=None, sure=60):
    program = claude_bul()
    if not program:
        raise BeyinYok("kurulu_degil")
    CLAUDE_KLASORU.mkdir(exist_ok=True)
    return subprocess.run([program, *secenekler], input=girdi, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=sure, cwd=CLAUDE_KLASORU,
                          env=claude_ortami(), creationflags=PENCERESIZ)


def claude_kur():
    c = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                        "irm https://claude.ai/install.ps1 | iex"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=PENCERESIZ)
    if not claude_bul():
        (KLASOR / "robot_hata.txt").write_text(c.stdout + c.stderr, encoding="utf-8")
        raise RuntimeError("Claude Code kurulamadı. Ayrıntı robot_hata.txt dosyasında.")


def claude_girisli():
    c = claude_calistir("auth", "status")
    try:
        return c.returncode == 0 and json.loads(c.stdout).get("authMethod") == "claude.ai"
    except ValueError:
        return False


def claude_durumu():
    if not claude_bul():
        return "kurulu_degil"
    try:
        return "hazir" if claude_girisli() else "giris_yok"
    except (OSError, subprocess.TimeoutExpired):
        return "bilinmiyor"


def claude_giris():
    CLAUDE_KLASORU.mkdir(exist_ok=True)
    subprocess.run([claude_bul(), "auth", "login", "--claudeai"], cwd=CLAUDE_KLASORU, env=claude_ortami(),
                   creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0))


def cevaplayan_model(sonuc):
    kullanim = sonuc.get("modelUsage")
    if not isinstance(kullanim, dict):
        return ""
    yazan = {ad: k.get("outputTokens") or 0 for ad, k in kullanim.items() if isinstance(k, dict) and k.get("outputTokens")}
    istenen = [ad for ad in yazan if CLAUDE_MODEL in ad.lower()]
    digerleri = [ad for ad in yazan if ad not in istenen and "haiku" not in ad.lower()]
    if istenen and not any(yazan[ad] > sum(yazan[i] for i in istenen) for ad in digerleri):
        return istenen[0]
    return max(digerleri or yazan, key=yazan.get, default="")


def beyin_etiketi(model):
    adlar = {"opus": "Opus", "sonnet": "Sonnet", "haiku": "Haiku", "fable": "Fable"}
    istenen = adlar.get(CLAUDE_MODEL, CLAUDE_MODEL)
    if not model:
        return "Claude, model bilinmiyor", ""
    ad = next((a for k, a in adlar.items() if k in model.lower()), model)
    if CLAUDE_MODEL in model.lower():
        return f"{ad}, {CABA_ADI.get(CLAUDE_CABA, CLAUDE_CABA)}", ""
    return (f"{ad}, {istenen} değil", f"Dikkat: bu cevabı {istenen} değil {ad} verdi. {istenen} sınırın dolmuş ya da şu an "
            f"yoğun olabilir. Hep böyle olursa Claude hesabında {istenen} açık mı bak.")


def claude_sor(gecmis, soru, konular):
    onceki = "\n".join(f"{'Kullanıcı' if m['role'] == 'user' else 'Boby'}: {m['content']}" for m in hatirlanan(gecmis))
    girdi = (f"{arka_plan(konular)}\n\n[Önceki konuşma. Yalnız konuyu anlamak için]\n{onceki or '(yok)'}\n\n"
             f"[Kullanıcının yeni sözü]\n{soru}")
    c = claude_calistir("-p", "--output-format", "json", "--model", CLAUDE_MODEL, "--effort", CLAUDE_CABA,
                        "--tools", "WebSearch", "--allowedTools", "WebSearch", "--setting-sources", "",
                        "--system-prompt-file", str(CLAUDE_KLASORU / "karakter.txt"), "--safe-mode",
                        "--strict-mcp-config", "--no-session-persistence", girdi=girdi, sure=180)
    try:
        sonuc = json.loads(c.stdout)
        metin = str(sonuc.get("result") or "").strip()
    except (ValueError, AttributeError):
        raise RuntimeError((c.stderr or c.stdout).strip()[:300] or "Claude cevap vermedi.") from None
    return sonuc, metin


def claude_dusun(gecmis, soru):
    CLAUDE_KLASORU.mkdir(exist_ok=True)
    (CLAUDE_KLASORU / "karakter.txt").write_text(f"{CLAUDE_KARAKTER}\n\n{notlar()}", encoding="utf-8")
    konular = konular_ve_devam(soru, gecmis)
    for _ in range(2):
        sonuc, metin = claude_sor(gecmis, soru, konular)
        gerek = {g.lower() for g in re.findall(r"\[GEREK:\s*(oda|lamba)\]", metin, re.I)} - set(konular)
        if sonuc.get("is_error") or not gerek:
            break
        konular = {**konular, **{g: True for g in gerek}}
    if sonuc.get("is_error") or not metin:
        kucuk = metin.lower()
        if "limit" in kucuk and "time limit" not in kucuk:
            return Cevap("Claude Pro sınırın şimdilik dolmuş. Açılınca yine cevap veririm.",
                         ek=f"Claude'un mesajı: {metin[:150]}. Beklemek istemezsen alttaki menüden Bilgisayarım'ı seçebilirsin.")
        if "login" in kucuk or "logged in" in kucuk or "authenticat" in kucuk:
            raise BeyinYok("giris_yok")
        raise RuntimeError(metin[:300] or "Claude boş cevap verdi.")

    yeni_notlar = [" ".join(n.split())[:200] for n in re.findall(r"\[NOT:\s*(.+?)\]", metin)[:1]]
    for bilgi in yeni_notlar:
        not_al(bilgi)
    yuz = re.findall(r"\[YUZ:\s*(\w+)\]", metin)
    if yuz:
        yuz_degistir(yuz[-1].lower())
    komutlar = [("ses" if ad == "PC_SES" else "lamba", k)
                for ad, k in re.findall(r"\[(PC_SES|LAMBA):\s*(\w+)\]", metin)]
    cevap = teklifi_at(re.sub(r"\s*\[(?:NOT|YUZ|PC_SES|LAMBA|GEREK):[^\]]*\]", "", metin).strip())
    cevap = " ".join([cevap, komutlari_yap(komutlar), *(f"Not aldım: {n}." for n in yeni_notlar)]).strip() or "Tamam."
    hatirla(gecmis, soru, cevap)
    return Cevap(cevap, *beyin_etiketi(cevaplayan_model(sonuc)))


PAKETLER = {"faster_whisper": "faster-whisper", "sounddevice": "sounddevice",
            "numpy": "numpy", "piper_tts": "piper-tts"}
SES_KLASORU = KLASOR / "robot_ses"


def eksik_paketler(liste=PAKETLER):
    importlib.invalidate_caches()
    return [paket for modul, paket in liste.items() if importlib.util.find_spec(modul) is None]


def paketleri_kur(paketler):
    c = subprocess.run([sys.executable, "-P", "-m", "pip", "install", "--disable-pip-version-check", *paketler],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if c.returncode != 0:
        (KLASOR / "robot_hata.txt").write_text(c.stdout + c.stderr, encoding="utf-8")
        raise RuntimeError("Paketler kurulamadı. Ayrıntı robot_hata.txt dosyasında.")


KAYNAK_LISTESI = re.compile(r"\n\s*[*_#\s]*(?:kaynak(?:lar|ça)?|sources?|referanslar)\b[*_\s]*:?[*_\s]*(?:\n.*|(?:\[|\(|https?:|www\.).*|-\s.*)?$", re.I | re.S)


def okunacak_hale_getir(metin):
    metin = KAYNAK_LISTESI.sub("", metin)
    metin = re.sub(r"!?\[([^\]\n]*)\]\([^)\s]*\)", lambda m: "" if re.match(r"https?:|www\.|\d+$|(?:kaynak|source)\w*$", m[1], re.I) else m[1], metin)
    metin = re.sub(r"\[[^\]]*\]", "", metin)
    metin = re.sub(r"</?[a-zA-Z][^<>]*>", "", metin)
    metin = re.sub(r"(?:https?://|www\.)[^\s)]*[^\s).,!?;:]", "", metin)
    metin = re.sub(r"\s*\(\s*[.,;:]*\s*\)", "", metin)
    metin = re.sub(r"\s*\(([^()\n]*)\)(?=\s*([.,!?;:]|$))?", lambda m: f", {m[1].strip()}" + ("" if m[2] is not None else ","), metin)
    metin = re.sub(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+)(?![\d.]\d)", lambda m: m[1].replace(".", ""), metin)
    metin = re.sub(r"(?<![\d.])(\d+)\.(\d+)(?!\.?\d)", r"\1,\2", metin)
    metin = re.sub(r"%\s*(\d)", r"yüzde \1", metin)
    metin = metin.replace("°C", " derece").replace("°", " derece")
    metin = re.sub(r"(?m)^\s*(?:[-•–]|\d+[.)])\s+", "", metin)
    metin = re.sub(r"[*_#`|~^<>{}\[\]]", "", metin)
    metin = "".join(h for h in metin if ord(h) < 0x2190 or unicodedata.category(h)[0] in "LNPZ")
    metin = re.sub(r"[ \t]+", " ", metin)
    metin = re.sub(r"\s+([.,!?;:])", r"\1", metin)
    metin = re.sub(r",(?=[.,!?;:])|,\s*$", "", metin)
    return re.sub(r"\s*\n\s*", "\n", metin).strip()


class Ses:
    def __init__(self, bilgi):
        import numpy as np
        import sounddevice as sd
        from faster_whisper import WhisperModel
        try:
            from piper_tts import PiperVoice
            from piper_tts.download_voices import download_voice
        except ImportError:
            from piper import PiperVoice
            from piper.download_voices import download_voice
        self.np, self.sd = np, sd
        self.parcalar, self.kayit = [], None

        SES_KLASORU.mkdir(exist_ok=True)
        ad = SES
        if not (SES_KLASORU / f"{ad}.onnx.json").exists() or not (SES_KLASORU / f"{ad}.onnx").exists():
            bilgi("Türkçe ses indiriliyor (yaklaşık 60 MB)...")
            ad = download_voice(ad, SES_KLASORU) or ad
        self.agiz = PiperVoice.load(SES_KLASORU / f"{ad}.onnx")
        bilgi("Kulak hazırlanıyor (ilk seferde yaklaşık 500 MB iner)...")
        self.kulak = WhisperModel(WHISPER, device="cpu", compute_type="int8",
                                  download_root=str(SES_KLASORU))
        self.guclu, self.guclu_sinir, self.guclu_hata = None, 0, 0
        self.guclu_birakildi = lambda: None

    def kayda_basla(self):
        self.parcalar = []

        def ekle(veri, *_):
            self.parcalar.append(veri.copy())

        def ac():
            kayit = self.sd.InputStream(samplerate=MIKROFON_HZ, channels=1, dtype="float32", callback=ekle)
            kayit.start()
            return kayit
        try:
            self.kayit = ac()
        except Exception:
            self.sd._terminate()
            self.sd._initialize()
            self.kayit = ac()

    def kaydi_bitir(self):
        self.kayit.stop()
        self.kayit.close()
        self.kayit = None
        if not self.parcalar:
            return self.np.zeros(0, dtype="float32")
        return self.np.concatenate(self.parcalar).flatten()

    def kucuk_hizi(self):
        ses = self.np.random.default_rng(1).normal(0, 0.01, MIKROFON_HZ * 2).astype("float32")
        sureler = []
        for _ in range(2):
            an = time.perf_counter()
            list(self.kulak.transcribe(ses, language="tr", beam_size=5, temperature=0, max_new_tokens=16)[0])
            sureler.append(time.perf_counter() - an)
        return min(sureler)

    def guclu_kulak(self, model, sinir):
        self.guclu, self.guclu_sinir, self.guclu_hata = model, sinir, 0

    def yaziya_cevir(self, ses):
        if len(ses) < MIKROFON_HZ // 3:
            return ""
        sure, guclu = len(ses) / MIKROFON_HZ, self.guclu
        if guclu:
            try:
                an = time.perf_counter()
                yazi = duyulani_sec(list(guclu.transcribe(ses, **KULAK_AYARI)[0]), sure)
                self.guclu_hata = self.guclu_hata + 1 if time.perf_counter() - an > self.guclu_sinir + sure / 3 else 0
            except Exception:
                self.guclu_hata, yazi = self.guclu_hata + 1, None
            if self.guclu_hata >= 3:
                self.guclu = None
                self.guclu_birakildi()
            if yazi is not None:
                return yazi
        return duyulani_sec(list(self.kulak.transcribe(ses, **KULAK_AYARI)[0]), sure)

    def sus(self):
        self.susturuldu = True
        self.sd.stop()

    def soyle(self, metin):
        self.susturuldu = False
        for parca in self.agiz.synthesize(okunacak_hale_getir(metin)):
            if self.susturuldu:
                break
            self.sd.play(parca.audio_float_array, parca.sample_rate)
            self.sd.wait()


WHISPER_GUCLU = "mobiuslabsgmbh/faster-whisper-large-v3-turbo"
GUCLU_BOYU = 1_620_000_000
KULAK_DOSYASI = KLASOR / "robot_kulak.json"
GPU_PAKETI, GPU_PAKETI_ESKI = "nvidia-cublas-cu12>=12.8,<13", "nvidia-cudnn-cu12>=9,<10"
KULAK_DENEME_SECENEGI = "--kulak-dene"
ISLEMCI_SINIRI = 3.5
KART_SINIRI = 4.0
BUYUK_KAT = 7
DUYAMADIM = "Seni duyamadım, tekrar söyler misin?"
KULAK_ORNEGI = "Boby, lambayı aç. Işığın parlaklığını yüzde 40 yap. Bugün hava nasıl? Dans et. Bilgisayarı uyut."
KULAK_AYARI = {"language": "tr", "vad_filter": True, "beam_size": 5, "temperature": [0, 0.2, 0.4],
               "condition_on_previous_text": False, "without_timestamps": True, "initial_prompt": KULAK_ORNEGI}

UYDURMA = re.compile(
    r"(?:(?:\w+ ){0,2}altyazi(?:lar|lari)?(?: \w+){0,2} m ?k|(?:sesli betimleme|ceviri|altyazi)(?: ve (?:ceviri|altyazi|sesli betimleme))*(?: ekleme)?(?: m ?k)?|"
    r"(?:beni |bizi )?(?:izle|dinle)(?:diginiz|yen herkese)(?: icin)?(?: cok)? tesekkur\w*(?: eder\w*)?|"
    r"(?:bu |videoyu |kanali\w* |kanalima |begenmeyi |begenip |yorum yapmayi |ve )*(?:abone ol\w*|begenmeyi)(?: ve \w+)?(?: unutmayin\w*)?|"
    r"(?:bir )?sonraki (?:video|bolum)\w*(?: \w+)? gorus\w*(?: uzere)?|gorusmek uzere hosca ?kalin|"
    r"thanks? (?:you )?for watching|subtitles? by .*|muzik(?: muzik)*|alkis\w*|gulusme\w*|kahkaha\w*|trt)")
KISA_UYDURMA = re.compile(r"tesekkur(?:ler| ederim| ederiz)|hosca ?kalin|gorusuruz|evet|hayir|tamam|you|bye|the end")


def soz_sade(metin):
    return " ".join(re.findall(r"\w+", cagri_sade(metin)))


def dongu_mu(sade):
    return bool(re.search(r"\b(\w+(?: \w+){0,7}?)(?: \1){3,}\b", sade) or re.search(r"(\w{1,4})\1{6,}", sade))


def uydurma_mi(metin, guven=0.0, konusma_yok=0.0, sikisma=1.0, sure=30.0):
    sade = soz_sade(metin)
    if not sade or UYDURMA.fullmatch(sade) or dongu_mu(sade):
        return True
    if len(sade) > 45 and sade in soz_sade(KULAK_ORNEGI):
        return True
    if KISA_UYDURMA.fullmatch(sade) and (guven < -0.7 or konusma_yok > 0.5):
        return True
    return (guven < -1.3 or (konusma_yok > 0.6 and guven < -0.8) or sikisma > 2.4
            or len(sade) > 12 + 32 * sure)


def duyulani_sec(bolumler, sure):
    secilen = []
    for b in bolumler:
        cumleler = [c for c in re.split(r"(?<=[.!?…])\s+", b.text.strip()) if not UYDURMA.fullmatch(soz_sade(c))]
        if not uydurma_mi(" ".join(cumleler), b.avg_logprob, b.no_speech_prob, b.compression_ratio, sure):
            secilen.append(" ".join(cumleler))
    yazi = " ".join(secilen).strip()
    return "" if dongu_mu(soz_sade(yazi)) else yazi


def surum_sayisi(paket):
    from importlib.metadata import PackageNotFoundError, version
    try:
        return tuple(int(x) for x in re.findall(r"\d+", version(paket))[:3])
    except PackageNotFoundError:
        return ()


def gpu_dll_yukle():
    if os.name != "nt":
        return True
    try:
        kokler = list(importlib.util.find_spec("nvidia").submodule_search_locations)
    except (AttributeError, ImportError, ValueError):
        kokler = []
    klasorler = [k for kok in kokler for k in (Path(kok) / "cublas" / "bin", Path(kok) / "cudnn" / "bin") if k.is_dir()]
    for klasor in klasorler:
        os.add_dll_directory(str(klasor))
        if str(klasor) not in os.environ.get("PATH", ""):
            os.environ["PATH"] = f"{klasor}{os.pathsep}{os.environ.get('PATH', '')}"
        for dll in sorted(klasor.glob("*.dll"), key=lambda d: (not d.name.lower().startswith("cublaslt"), d.name)):
            if not dll.name.lower().startswith("nvblas"):
                ctypes.WinDLL(str(dll))
    try:
        ctypes.WinDLL("cublas64_12.dll")
        return True
    except OSError:
        return False


def kart_var():
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


def kulak_yukle(model, aygit):
    import ctranslate2
    import numpy as np
    from faster_whisper import WhisperModel
    if aygit == "cuda":
        if not gpu_dll_yukle():
            raise RuntimeError("cublas64_12.dll yüklenemedi")
        turler = ctranslate2.get_supported_compute_types("cuda")
        tur = next((t for t in ("int8_float16", "int8_float32", "float16") if t in turler), "default")
    else:
        tur = "int8"
    kulak = WhisperModel(model, device=aygit, compute_type=tur, download_root=str(SES_KLASORU), local_files_only=True)
    ses = np.random.default_rng(1).normal(0, 0.01, MIKROFON_HZ * 2).astype("float32")
    for _ in range(2):
        an = time.perf_counter()
        list(kulak.transcribe(ses, language="tr", beam_size=5, temperature=0, max_new_tokens=16)[0])
        sure = time.perf_counter() - an
    return kulak, sure


def kulak_deneme_sureci():
    try:
        kulak_yukle(WHISPER, "cuda")
        kod = 0
    except Exception as hata:
        print(str(hata)[:300], file=sys.stderr, flush=True)
        kod = 3
    os._exit(kod)


def kart_calisiyor_mu(calistir=subprocess.run):
    try:
        c = calistir([sys.executable, os.path.abspath(__file__), KULAK_DENEME_SECENEGI], capture_output=True, text=True,
                     errors="replace", timeout=180, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.TimeoutExpired) as hata:
        return False, type(hata).__name__
    return c.returncode == 0, (c.stderr or "").strip()[-300:] or f"çıkış kodu {c.returncode}"


def guclu_yerel():
    from faster_whisper import download_model
    try:
        return download_model(WHISPER_GUCLU, local_files_only=True, cache_dir=str(SES_KLASORU))
    except Exception:
        return None


def guclu_indir(bilgi):
    from faster_whisper import download_model
    bitti = threading.Event()
    klasor = SES_KLASORU / f"models--{WHISPER_GUCLU.replace('/', '--')}" / "blobs"

    def izle():
        while True:
            try:
                inen = sum(d.stat().st_size for d in klasor.glob("*"))
            except OSError:
                inen = 0
            bilgi(f"Daha iyi duyan kulak iniyor: yüzde {min(99, inen * 100 // GUCLU_BOYU)} (1,6 GB, bir kez)")
            if bitti.wait(2):
                return
    threading.Thread(target=izle, daemon=True).start()
    try:
        return download_model(WHISPER_GUCLU, cache_dir=str(SES_KLASORU))
    finally:
        bitti.set()


class KulakSecici:

    def __init__(self, ses, bilgi):
        self.ses, self.bilgi = ses, bilgi
        try:
            self.kayit = json.loads(KULAK_DOSYASI.read_text(encoding="utf-8"))
            if not isinstance(self.kayit, dict):
                self.kayit = {}
        except (OSError, ValueError):
            self.kayit = {}

    def yaz(self, **yeni):
        self.kayit.update(yeni)
        try:
            KULAK_DOSYASI.write_text(json.dumps(self.kayit, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass

    def hazirla(self):
        try:
            neden = self.kartta() if kart_var() else "NVIDIA ekran kartı bulunamadı"
            if neden:
                self.yaz(neden=neden)
                neden = self.islemcide()
            if neden:
                self.bilgi("Küçük model, işlemcide", False)
        except Exception as hata:
            self.yaz(neden=f"{type(hata).__name__}: {str(hata)[:200]}")
            self.bilgi("Küçük model, işlemcide. İyisi hazırlanamadı, sonraki açılışta yine denerim.", False)

    def modeli_getir(self):
        yer = guclu_yerel()
        if yer:
            return yer
        if shutil.disk_usage(KLASOR).free < 4 * 10**9:
            raise RuntimeError("diskte 4 GB boş yer yok")
        return guclu_indir(lambda yazi: self.bilgi(yazi, True))

    def kartta(self):
        surum = surum_sayisi("ctranslate2")
        anahtar = ".".join(map(str, surum))
        if self.kayit.get("deneniyor"):
            kez = self.kayit.get("kapanma", 0) + 1
            self.yaz(deneniyor=False, kapanma=kez, **({"coken": anahtar} if kez > 1 else {}))
        if self.kayit.get("coken") == anahtar:
            return "ekran kartında yüklenirken kapanmıştı"
        if surum < (4, 5):
            return "ctranslate2 eski"
        if self.kayit.get("kart") != anahtar:
            if not gpu_dll_yukle():
                self.bilgi("Ekran kartı parçası iniyor (yaklaşık 550 MB, bir kez)...", True)
                try:
                    paketleri_kur([GPU_PAKETI] if surum >= (4, 6, 3) else [GPU_PAKETI, GPU_PAKETI_ESKI])
                except RuntimeError:
                    return "ekran kartı parçası kurulamadı"
                importlib.invalidate_caches()
            self.bilgi("Ekran kartı deneniyor...", True)
            calisti, neden = kart_calisiyor_mu()
            if not calisti:
                return f"ekran kartı denemesi: {neden}"
            self.yaz(kart=anahtar)
        model = self.modeli_getir()
        self.bilgi("Daha iyi duyan kulak yükleniyor...", True)
        self.yaz(deneniyor=True)
        try:
            kulak, sure = kulak_yukle(model, "cuda")
        except Exception as hata:
            self.yaz(kart="")
            return f"ekran kartında açılamadı: {str(hata)[:200]}"
        finally:
            self.yaz(deneniyor=False)
        if sure > KART_SINIRI:
            return f"ekran kartında yavaş ({sure:.1f} sn)"
        self.ses.guclu_kulak(kulak, KART_SINIRI)
        self.yaz(neden="", kapanma=0, aygit="cuda", saniye=round(sure, 2))
        self.bilgi("Güçlü model, ekran kartında", False)
        return ""

    def islemcide(self):
        tahmin = self.ses.kucuk_hizi() * BUYUK_KAT
        if tahmin > ISLEMCI_SINIRI:
            self.yaz(aygit="küçük")
            return "işlemci yavaş"
        kulak, sure = kulak_yukle(self.modeli_getir(), "cpu")
        if sure > ISLEMCI_SINIRI * 1.5:
            self.yaz(aygit="küçük", saniye=round(sure, 2))
            return "işlemci yavaş"
        self.ses.guclu_kulak(kulak, 15)
        self.yaz(aygit="cpu", saniye=round(sure, 2))
        self.bilgi("Güçlü model, işlemcide", False)
        return ""


UYANMA_WHISPER = "base"
UYANMA_SOZLERI = "Hey Bobi, Hey Robot, hey baba, hey abi, hey bebeğim"
BLOK = 800
ON_KAYIT = 6
BOLUM_SONU = 8
ILK_BAKIS = 32
KUYRUK = 20
SORU_SONU = 20
SORU_BEKLE = 120
SORU_EN_UZUN = 300
KISA_SES = 4
UZUN_SES = 10
VERI_YOK = 2.0

ROBOT_KELIMESI = r"(?:r[oau]+[bp][oau]+|[bdgz]ob[oa](?=[tdp]))[tdpbk]?(?:u|um|un)?|robot(?!ik)\w{0,4}"
BOBY_KELIMESI = r"(?:[bp][ou]+[bp]+(?:i+|y|ie|iy|ey)|[bp]ab+i|bod+y)(?:m|nin|cim|cigim)?"
AD = f"(?:{BOBY_KELIMESI}|{ROBOT_KELIMESI})"
HEY = r"(?:he+y+|hei|hay|e+y+)"


def cagri_sade(metin):
    metin = metin.replace("İ", "i").replace("I", "i").lower()
    return metin.translate(str.maketrans("çğıöşüâ", "cgiosua"))


def cagri_bul(metin):
    kelimeler = [(cagri_sade(k.group()), k) for k in re.finditer(r"\w+(?:['’]\w+)?", metin)]
    for i, (kelime, yer) in enumerate(kelimeler):
        kelime, bas = re.sub(r"['’]", "", kelime), yer.start()
        if not re.fullmatch(HEY + AD, kelime):
            hey = re.fullmatch(HEY, kelime) or (i == 0 and kelime == "he")
            if not hey or i + 1 == len(kelimeler):
                continue
            kelime, yer = kelimeler[i + 1]
            if not re.fullmatch(AD, re.sub(r"['’]", "", kelime)):
                continue
        return bas, yer.end()
    return None


def cagri_ayir(metin):
    yer = cagri_bul(metin)
    return metin[yer[1]:].lstrip(" \t\n.,!?;:-…").rstrip() if yer else None


def cagriyi_at(metin):
    kalan = cagri_ayir(metin)
    if kalan is not None:
        return kalan
    kalip = r"\W*(?:h?e[yj]\w*[bp]\w*|(?:h?ey|he|her|hay|hadi|haydi)\W+\w*(?:[oau][bp]|[bp][oau])\w*)\W*"
    bas = re.match(kalip, cagri_sade(metin))
    return metin[bas.end():].rstrip() if bas else metin


BOBY_DENEN = ["Hey Bobi", "Hey Boby", "Hey Bobby", "Hey Bobbi", "Ey Bobi", "Hey Babi"]
ROBOT_DENEN = ["Hey Robot", "Ey Robot"]
BENZERLER = ["Hey baba", "Hey babam", "Hey babacığım", "Hey babaanne", "Hey bebeğim", "Hey baby", "Hey abi", "Hey bak",
             "Hey Burak", "Hey Barbi", "Hey Rabia", "Hey kapı", "Hayır Bobi", "Ebabil", "Ey babalar", "Hobi"]


def cagri_mi(puan):
    boby, robot, benzer = (max(puan[s] for s in liste) for liste in (BOBY_DENEN, ROBOT_DENEN, BENZERLER))
    return boby > max(-11, benzer - 2) or robot > max(-16, benzer - 5)


def hizli_kulak(klasor=None, ad=UYANMA_WHISPER, inecek=lambda: None):
    import numpy as np
    from faster_whisper import WhisperModel

    def yukle(**ek):
        return WhisperModel(ad, device="cpu", compute_type="int8", cpu_threads=2,
                            download_root=str(klasor) if klasor else None, **ek)
    try:
        model = yukle(local_files_only=True)
    except Exception:
        inecek()
        model = yukle()
    son, kodla = {}, model.encode

    def sakla(ozellik):
        son["ses"] = kodla(ozellik)
        return son["ses"]
    model.encode = sakla

    def puanla(once):
        from ctranslate2 import StorageView
        from faster_whisper.tokenizer import Tokenizer
        parcala = Tokenizer(model.hf_tokenizer, True, task="transcribe", language="tr")
        ses = StorageView.from_array(np.ascontiguousarray(np.array(son["ses"])[:, :400]))
        puan = {}
        for soz in BOBY_DENEN + ROBOT_DENEN + BENZERLER:
            uyum = model.model.align(ses, parcala.sot_sequence, [parcala.encode(f" {once}{soz}")], [800])[0]
            puan[soz] = float(np.log(np.maximum(uyum.text_token_probs, 1e-9)).sum())
        return puan

    def cevir(ses):
        bolumler, _ = model.transcribe(ses, language="tr", vad_filter=True, beam_size=1, temperature=0,
                                       without_timestamps=True, condition_on_previous_text=False,
                                       max_new_tokens=32, hotwords=UYANMA_SOZLERI)
        yazi = " ".join(b.text.strip() for b in bolumler).strip()
        yer = cagri_bul(yazi)
        if yer:
            try:
                if not cagri_mi(puanla(yazi[:yer[0]])):
                    return ""
            except (AttributeError, TypeError, ValueError, RuntimeError):
                pass
        return yazi
    return cevir


class MikrofonYok(Exception):
    pass


class Kesildi(Exception):
    pass


class Mikrofon:

    def __init__(self):
        self.kayit = None
        self.kuyruk = queue.Queue(maxsize=400)

    def ac(self):
        import sounddevice as sd
        self.kuyruk = kuyruk = queue.Queue(maxsize=400)

        def ekle(veri, *_):
            try:
                kuyruk.put_nowait(veri[:, 0].copy())
            except queue.Full:
                try:
                    kuyruk.get_nowait()
                    kuyruk.put_nowait(veri[:, 0].copy())
                except (queue.Empty, queue.Full):
                    pass

        def dene():
            kayit = sd.InputStream(samplerate=MIKROFON_HZ, channels=1, dtype="float32",
                                   blocksize=BLOK, callback=ekle)
            try:
                kayit.start()
            except Exception:
                kayit.close()
                raise
            return kayit
        try:
            self.kayit = dene()
        except Exception:
            sd._terminate()
            sd._initialize()
            self.kayit = dene()

    def oku(self, sure):
        try:
            return self.kuyruk.get(timeout=sure)
        except queue.Empty:
            return None

    def kapat(self):
        kayit, self.kayit = self.kayit, None
        if kayit:
            try:
                kayit.abort()
            finally:
                kayit.close()


class SesEsigi:

    def __init__(self, np):
        self.np = np
        self.gecmis = deque(maxlen=160)
        self.taban = None
        self.konusuyor = False

    def bak(self, blok, ogren=True):
        duzey = float(self.np.sqrt(self.np.mean((blok - blok.mean()) ** 2)))
        if ogren or self.taban is None or duzey < self.taban:
            self.gecmis.append(duzey)
            self.taban = sorted(self.gecmis)[len(self.gecmis) // 10]
        kat, en_az = (1.8, 0.0014) if self.konusuyor else (2.5, 0.002)
        self.konusuyor = duzey > max(self.taban * kat, en_az)
        return self.konusuyor


class Uyanma:
    YAZILAR = {"kapali": "", "bekliyor": "\"Hey Boby\" demeni bekliyorum.", "soru": "Dinliyorum...",
               "anliyor": "Dediğini anlamaya çalışıyorum...", "duraklatildi": "",
               "mikrofon_yok": "Mikrofonu bulamıyorum, takılınca devam ederim."}

    def __init__(self, yaziya_cevir_hizli, yaziya_cevir_tam, uyandi, soru_geldi, durum, kaynak=None):
        import numpy as np
        self.np = np
        self.hizli, self.tam = yaziya_cevir_hizli, yaziya_cevir_tam
        self.uyandi, self.soru_geldi, self.durum = uyandi, soru_geldi, durum
        self.kaynak = kaynak or Mikrofon()
        self.en_uzun = lambda: SORU_EN_UZUN
        self.duyulmadi = lambda: None
        self.hal = "kapali"
        self.kilit = threading.RLock()
        self.uyar = threading.Event()
        self.nesil = 0
        self.duraklatildi = False
        self.parcacik = None
        self.hemen = False
        self.yalniz_soru = False

    def basla(self, yalniz_soru=False):
        with self.kilit:
            if self.parcacik:
                self.yalniz_soru = self.yalniz_soru and yalniz_soru
                return
            self.yalniz_soru = yalniz_soru
            self.nesil += 1
            self.uyar.clear()
            self.parcacik = threading.Thread(target=self._calis, daemon=True)
            self.parcacik.start()

    def dur(self):
        with self.kilit:
            eski, self.parcacik, self.hemen = self.parcacik, None, False
            self._birak()
        if eski and eski is not threading.current_thread():
            eski.join(3)
        self._hal_degis("kapali")

    def hemen_dinle(self):
        with self.kilit:
            if self.parcacik and self.hal in ("soru", "anliyor"):
                return
            self.hemen = True
            self.basla(yalniz_soru=True)
            self.uyar.set()

    def vazgec(self):
        with self.kilit:
            self.hemen = False
            if self.parcacik and self.hal in ("soru", "anliyor"):
                self._birak()

    def duraklat(self):
        with self.kilit:
            if not self.duraklatildi:
                self.duraklatildi = True
                self._birak()

    def devam(self):
        with self.kilit:
            self.duraklatildi = False
            self.uyar.set()

    def _birak(self):
        self.nesil += 1
        self._kapat()
        self.uyar.set()

    def _kapat(self):
        try:
            self.kaynak.kapat()
        except Exception:
            pass

    def _benim(self):
        return self.parcacik is threading.current_thread()

    def _cagir(self, is_, *deger):
        try:
            return is_(*deger)
        except Exception as hata:
            if is_ is not self.durum:
                self._cagir(self.durum, f"Dinlerken bir hata oldu: {hata}")

    def _hal_degis(self, hal):
        if hal != self.hal:
            self.hal = hal
            self._cagir(self.durum, self.YAZILAR[hal])

    def _calis(self):
        bekleme = 1
        while self._benim():
            if self._tek_soru_bitti():
                return
            self.geldi = False
            self.uyar.clear()
            if self.duraklatildi:
                self._hal_degis("duraklatildi")
                self.uyar.wait()
                continue
            try:
                with self.kilit:
                    if self.duraklatildi or not self._benim():
                        continue
                    nesil = self.nesil
                    self.kaynak.ac()
                self._dinle(nesil)
            except Kesildi:
                bekleme = 1
            except Exception:
                with self.kilit:
                    if self._benim() and nesil == self.nesil:
                        self._kapat()
                if self.geldi:
                    bekleme = 1
                self._hal_degis("mikrofon_yok")
                if self.yalniz_soru:
                    self.hemen = False
                    continue
                self.uyar.wait(bekleme)
                bekleme = min(bekleme * 2, 30)

    def _tek_soru_bitti(self):
        with self.kilit:
            if not self.yalniz_soru or self.hemen or not self._benim():
                return False
            self.parcacik = None
            self._birak()
        self._hal_degis("kapali")
        return True

    def _oku(self, nesil, ogren=True):
        kalan = VERI_YOK
        while True:
            blok = self.kaynak.oku(0.25)
            if nesil != self.nesil:
                raise Kesildi
            if blok is not None:
                self.geldi = True
                return blok, self.esik.bak(blok, ogren)
            kalan -= 0.25
            if kalan <= 0:
                raise MikrofonYok

    def _yaziya(self, cevir, bloklar, nesil):
        yazi = self._cagir(cevir, self.np.concatenate(bloklar)) or ""
        if nesil != self.nesil:
            raise Kesildi
        return yazi

    def _dinle(self, nesil):
        self.esik = SesEsigi(self.np)
        for _ in range(ON_KAYIT):
            self._oku(nesil)
        if not self.hemen:
            self._hal_degis("bekliyor")
        son = deque(maxlen=ON_KAYIT)
        while True:
            if self.hemen:
                self.hemen = False
                self._cagir(self.uyandi)
                self._hal_degis("soru")
                self._soruyu_al(None, False, 0, nesil)
                if self.yalniz_soru:
                    return
                son.clear()
                self._hal_degis("bekliyor")
            blok, var = self._oku(nesil)
            son.append(blok)
            if var:
                self._bolum(list(son), nesil)
                son.clear()
                self._hal_degis("bekliyor")

    def _bolum(self, bloklar, nesil):
        sesli, sessiz, bakis = 1, 0, ILK_BAKIS
        while not self.hemen:
            blok, var = self._oku(nesil)
            bloklar.append(blok)
            sesli, sessiz = sesli + var, 0 if var else sessiz + 1
            bitti = sessiz >= BOLUM_SONU
            if not bitti and len(bloklar) < bakis:
                continue
            if sesli >= KISA_SES:
                kalan = cagri_ayir(self._yaziya(self.hizli, bloklar, nesil))
                if kalan is not None:
                    self.hemen = False
                    self._cagir(self.uyandi)
                    self._hal_degis("soru")
                    self._soruyu_al(None if bitti and not kalan else bloklar, bool(kalan), sessiz, nesil)
                    return
            if bitti:
                return
            bloklar = bloklar[-KUYRUK:]
            sesli, bakis = KISA_SES, KUYRUK + ILK_BAKIS

    def _soruyu_al(self, bloklar, soru_var, sessiz, nesil):
        self.anlasilmayan = 0
        if bloklar:
            soru = self._cumle(bloklar, KISA_SES if soru_var else 0, sessiz, nesil, cagriyi_at)
            if soru:
                return self._cagir(self.soru_geldi, soru)
            self._hal_degis("soru")
        son, kalan = deque(maxlen=ON_KAYIT), SORU_BEKLE
        while kalan > 0:
            blok, var = self._oku(nesil, ogren=False)
            son.append(blok)
            kalan -= 1
            if var:
                soru = self._cumle(list(son), 1, 0, nesil)
                if soru:
                    return self._cagir(self.soru_geldi, soru)
                if self.anlasilmayan >= UZUN_SES:
                    break
                self._hal_degis("soru")
                son.clear()
        if self.anlasilmayan:
            self._cagir(self.duyulmadi)

    def _cumle(self, bloklar, sesli, sessiz, nesil, ayikla=cagri_ayir):
        while sessiz < SORU_SONU and len(bloklar) < self.en_uzun():
            blok, var = self._oku(nesil, ogren=False)
            bloklar.append(blok)
            sesli, sessiz = sesli + var, 0 if var else sessiz + 1
        if sesli < KISA_SES:
            return ""
        self._hal_degis("anliyor")
        yazi = self._yaziya(self.tam, bloklar, nesil).strip()
        if not yazi:
            self.anlasilmayan = max(self.anlasilmayan, sesli)
        kalan = ayikla(yazi)
        return yazi if kalan is None else kalan


GUNLUK_DOSYASI = KLASOR / "robot_gunluk.json"
HAVA_ADRESI = "https://api.open-meteo.com/v1/forecast"
SEHIR_ADRESI = "https://geocoding-api.open-meteo.com/v1/search"
HAVA_SURESI = 8
SAFAK_BASAMAKLARI = [5, 10, 15, 20, 28, 36, 45, 54, 63, 72, 81, 90, 100]
SAFAK_ARASI = 5
GUNLUK_GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
GUNLUK_AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
                "Ekim", "Kasım", "Aralık"]
GUN_KISALTMALARI = {ad: sira for sira, adlar in enumerate([
    "pazartesi pzt pts pt", "sali sal sa", "carsamba car crs cars cs", "persembe per prs pers pe",
    "cuma cum cu", "cumartesi cmt cts ct", "pazar paz pz"]) for ad in adlar.split()}
HAVA_KODLARI = {
    0: "açık", 1: "çoğunlukla açık", 2: "parçalı bulutlu", 3: "kapalı", 45: "sisli", 48: "kırağılı sisli",
    51: "hafif çiseli", 53: "çiseli", 55: "yoğun çiseli", 56: "hafif dondurucu çiseli", 57: "dondurucu çiseli",
    61: "hafif yağmurlu", 63: "yağmurlu", 65: "kuvvetli yağmurlu",
    66: "hafif dondurucu yağmurlu", 67: "dondurucu yağmurlu",
    71: "hafif karlı", 73: "karlı", 75: "yoğun kar yağışlı", 77: "hafif karlı",
    80: "hafif sağanak yağışlı", 81: "sağanak yağışlı", 82: "şiddetli sağanak yağışlı",
    85: "hafif kar sağanaklı", 86: "yoğun kar sağanaklı",
    95: "gök gürültülü fırtınalı", 96: "fırtınalı ve dolu yağışlı", 97: "kuvvetli fırtınalı",
    99: "fırtınalı ve kuvvetli dolu yağışlı"}


def gunluk_sade(metin):
    metin = metin.replace("İ", "i").replace("I", "ı").lower()
    return metin.translate(str.maketrans("çğıöşüâîû", "cgiosuaiu", "\u0307"))


def sayi_yaz(sayi):
    onlar = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
    birler = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
    return f"{onlar[sayi // 10]} {birler[sayi % 10]}".strip() or "sıfır"


def de_eki(kelime):
    harfler = re.findall(r"[a-zçğıöşü]", kelime.replace("İ", "i").replace("I", "ı").lower()
                         .translate(str.maketrans("âîû", "aiu")))
    unlu = next((h for h in reversed(harfler) if h in "aeıioöuü"), "e")
    return ("t" if harfler and harfler[-1] in "fstkçşhp" else "d") + ("a" if unlu in "aıou" else "e")


def saat_yaz(saat):
    s, d = map(int, saat.split(":"))
    return sayi_yaz(s) + (f" {'sıfır ' if d < 10 else ''}{sayi_yaz(d)}" if d else "")


def derece_yaz(derece, hane=0):
    metin = f"{abs(derece):.{hane}f}"
    metin = metin.removesuffix(".0").replace(".", ",")
    return ("eksi " if derece < 0 and metin != "0" else "") + metin


def gunluk_sayi_mi(deger, en_az, en_cok):
    return (isinstance(deger, (int, float)) and not isinstance(deger, bool)
            and math.isfinite(deger) and en_az <= deger <= en_cok)


SABAH_SOZLERI = ["gunaydin", "gunaydinlar", "gun aydin", "iyi sabahlar", "hayirli sabahlar", "uyandim"]
GECE_SOZLERI = ["iyi geceler", "hayirli geceler", "iyi uykular", "tatli ruyalar", "yatiyorum", "uyuyorum",
                "yatmaya gidiyorum", "uyumaya gidiyorum", "yatayim", "uyuyayim", "yatiyom", "uyuyom"]
GUNLUK_DOLGU = set("ben robot robotum robotcum robotcuk minik kanka kankam canim dostum hadi haydi artik simdi "
                   "sana size hepinize herkese de da tamam peki selam merhaba ya lutfen".split())
SABAH_DOLGUSU = GUNLUK_DOLGU | set("nasilsin yeni".split())
GECE_DOLGUSU = GUNLUK_DOLGU | set("gorusuruz yarin kactim uykum geldi yatacagim uyuyacagim".split())


def gunluk_komut_bul(soru):
    metin = " ".join(re.findall(r"\w+", re.sub(r"['’]", "", gunluk_sade(str(soru or "")))))
    for ad, sozler, dolgu in (("gunaydin", SABAH_SOZLERI, SABAH_DOLGUSU),
                              ("iyigeceler", GECE_SOZLERI, GECE_DOLGUSU)):
        kalan, sayi = re.subn(rf"\b(?:{'|'.join(sozler)})\b", " ", metin)
        if sayi and set(kalan.split()) <= dolgu:
            return ad
    return None


SAAT_KALIBI = r"(\d{1,2})[:.](\d{2})(?!\d)"
YER_KALIBI = re.compile(
    r"\(?((?:(?:derslik|sınıf|amfi|salon)\s+\w+)|(?:[a-zçğıöşü]{1,4}\d?[-./]?\d{2,4}[a-z]?)|\d{3,4})\)?$",
    re.IGNORECASE)


def ders_hatasi(ders):
    if not isinstance(ders, dict):
        return "ders kaydı bozuk"
    if type(ders.get("gun")) is not int or not 0 <= ders["gun"] <= 6:
        return "gün bozuk"
    for alan in ("baslangic", "bitis"):
        saat = ders.get(alan) or ""
        if alan == "bitis" and saat == "":
            continue
        if not isinstance(saat, str) or not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", saat):
            return f"\"{saat}\" diye bir saat yok"
        if saat < "07:00":
            return f"{saat} ders için çok erken, öğleden sonraysa 13:30 gibi yaz"
    if ders.get("bitis") and ders["bitis"] <= ders["baslangic"]:
        return "bitiş saati başlangıçtan sonra olmalı"
    if not isinstance(ders.get("ad"), str) or not ders["ad"].strip():
        return "dersin adı yok"
    if not isinstance(ders.get("yer", ""), str):
        return "dersin yeri bozuk"
    if len(ders["ad"]) > 80:
        return "dersin adı çok uzun"
    return ""


def dersleri_ayikla(metin):
    dersler, hatalar = [], []
    for no, satir in enumerate(str(metin).splitlines(), 1):
        satir = " ".join(satir.replace("\ufeff", "").split()).lstrip("-*•· ")
        if not satir:
            continue
        ders, hata = ders_satiri(satir)
        if not hata and ders in dersler:
            hata = "bu ders zaten yazılı"
        if hata:
            hatalar.append(f"{no}. satırı okuyamadım ({satir[:60]}): {hata}.")
        else:
            dersler.append(ders)
    return sorted(dersler, key=lambda d: (d["gun"], d["baslangic"])), hatalar


def ders_satiri(satir):
    gun = re.match(r"([^\W\d_]+)[\s.,:;-]*(?:g[üu]n[üu]\b|g[üu]nleri\b)?[\s.,:;-]*", satir, re.IGNORECASE)
    if not gun:
        return None, "satır gün adıyla başlamalı, örneğin Pazartesi 09:00 Kontrol"
    sira = GUN_KISALTMALARI.get(gunluk_sade(gun[1]))
    if sira is None:
        return None, f"\"{gun[1]}\" diye bir gün tanımıyorum"
    kalan = satir[gun.end():]
    saat = re.match(rf"{SAAT_KALIBI}(?:\s*[-–—/~]?\s*{SAAT_KALIBI})?[\s,:;–—-]*", kalan)
    if not saat:
        return None, "günden sonra saat gelmeli, örneğin 9:00 ya da 13.30-15.20"
    s1, d1, s2, d2 = saat.groups()
    ad = kalan[saat.end():].strip()
    if re.search(SAAT_KALIBI, ad):
        return None, "ikinci bir saat gördüm, her satıra tek ders yaz"
    yer = YER_KALIBI.search(ad)
    if yer and yer.start() and ad[yer.start() - 1] in " ,;-(" and ad[:yer.start()].strip(" ,;-–—("):
        ad, yer = ad[:yer.start()].rstrip(" ,;-–—("), yer[1]
        if any(h.isdigit() for h in yer.split()[0]):
            yer = yer.replace("i", "İ").upper()
    else:
        yer = ""
    ders = {"gun": sira, "baslangic": f"{int(s1):02d}:{d1}", "bitis": f"{int(s2):02d}:{d2}" if s2 else "",
            "ad": ad.strip(" ,;"), "yer": yer}
    return ders, ders_hatasi(ders)


def dersleri_yaz(dersler):
    return "\n".join(" ".join(p for p in (
        GUNLUK_GUNLER[d["gun"]], d["baslangic"] + (f"-{d['bitis']}" if d.get("bitis") else ""),
        d["ad"], d.get("yer")) if p) for d in dersler)


def sehir_gecerli(sehir):
    return (isinstance(sehir, dict) and isinstance(sehir.get("ad"), str) and bool(sehir["ad"].strip())
            and gunluk_sayi_mi(sehir.get("enlem"), -90, 90) and gunluk_sayi_mi(sehir.get("boylam"), -180, 180))


def gunluk_oku(dosya=None):
    bos = {"sehir": None, "dersler": []}
    try:
        ham = json.loads(Path(dosya or GUNLUK_DOSYASI).read_text(encoding="utf-8-sig"))
        if not isinstance(ham, dict):
            raise ValueError
    except FileNotFoundError:
        return bos, []
    except (OSError, ValueError):
        return bos, ["robot_gunluk.json dosyasını okuyamadım."]
    hatalar, dersler, sehir = [], [], ham.get("sehir")
    if sehir is not None and not sehir_gecerli(sehir):
        sehir = None
        hatalar.append("Kayıtlı şehir bozuk.")
    liste = ham.get("dersler") or []
    if not isinstance(liste, list):
        liste = []
        hatalar.append("Kayıtlı ders programı bozuk.")
    for no, ders in enumerate(liste, 1):
        hata = ders_hatasi(ders)
        if hata:
            hatalar.append(f"Kayıtlı {no}. ders bozuk: {hata}.")
        else:
            dersler.append(ders)
    return {"sehir": sehir, "dersler": sorted(dersler, key=lambda d: (d["gun"], d["baslangic"]))}, hatalar


def gunluk_yaz(alan, deger, dosya=None):
    dosya = Path(dosya or GUNLUK_DOSYASI)
    try:
        ham = json.loads(dosya.read_text(encoding="utf-8-sig"))
        if not isinstance(ham, dict):
            raise ValueError
    except FileNotFoundError:
        ham = {}
    except ValueError:
        dosya.replace(dosya.with_suffix(".bozuk"))
        ham = {}
    ham[alan] = deger
    gecici = dosya.with_suffix(".tmp")
    gecici.write_text(json.dumps(ham, ensure_ascii=False, indent=1), encoding="utf-8")
    gecici.replace(dosya)


def dersleri_kaydet(dersler, dosya=None):
    for ders in dersler:
        hata = ders_hatasi(ders)
        if hata:
            raise ValueError(f"Ders programını kaydetmedim: {hata}.")
    gunluk_yaz("dersler", dersler, dosya)


def sehir_kaydet(sehir, dosya=None):
    if sehir is not None and not sehir_gecerli(sehir):
        raise ValueError("Şehri kaydetmedim: bilgisi eksik.")
    gunluk_yaz("sehir", sehir, dosya)


def sehir_bul(ad):
    ad = " ".join(str(ad or "").split())
    if len(ad) < 2:
        raise ValueError("Şehir adını yazar mısın?")
    aranan = gunluk_sade(ad.split(",")[0].strip())
    oneriler = []
    for ulke in ([{}] if "," in ad else [{"countryCode": "TR"}, {}]):
        try:
            c = requests.get(SEHIR_ADRESI, params={"name": ad, "count": 10, "language": "tr", **ulke},
                             timeout=(4, 6))
            c.raise_for_status()
            sonuclar = c.json().get("results") or []
            bulunan = [{"ad": s["name"], "enlem": s["latitude"], "boylam": s["longitude"],
                        "bolge": ", ".join(dict.fromkeys(b for b in (s.get("admin1"), s.get("country")) if b))}
                       for s in sonuclar]
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
            raise ValueError("Hava durumu servisine ulaşamadım, biraz sonra tekrar dene.") from None
        bulunan = [s for s in bulunan if sehir_gecerli(s)]
        for s in bulunan:
            if gunluk_sade(s["ad"]) == aranan:
                return s
        oneriler += [s["ad"] for s in bulunan]
    oneriler = list(dict.fromkeys(oneriler))[:3]
    raise ValueError(f"{ad} diye bir şehir bulamadım."
                     + (f" Şunlardan biri mi: {', '.join(oneriler)}?" if oneriler else ""))


def hava_getir(sehir, gun):
    c = requests.get(HAVA_ADRESI, timeout=(3, 5), params={
        "latitude": sehir["enlem"], "longitude": sehir["boylam"], "timezone": "auto", "forecast_days": 2,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"})
    c.raise_for_status()
    gunluk = c.json()["daily"]
    sira = gunluk["time"].index(gun.isoformat())

    def al(alan, en_az, en_cok):
        deger = (gunluk.get(alan) or [None] * 2)[sira]
        return deger if gunluk_sayi_mi(deger, en_az, en_cok) else None
    return hava_cumlesi(sehir["ad"], al("weather_code", 0, 99), al("temperature_2m_max", -90, 60),
                        al("temperature_2m_min", -90, 60), al("precipitation_probability_max", 0, 100))


def hava_cumlesi(sehir, kod, en_yuksek, en_dusuk, ihtimal=None):
    parcalar = [f"hava {HAVA_KODLARI[kod]}"] if kod in HAVA_KODLARI else []
    if en_yuksek is not None and en_dusuk is not None:
        parcalar.append(f"en yüksek {derece_yaz(en_yuksek)}, en düşük {derece_yaz(en_dusuk)} derece")
    if not parcalar:
        return ""
    yagisli = kod in HAVA_KODLARI and kod >= 51
    karli = kod in (71, 73, 75, 77, 85, 86)
    if yagisli and ihtimal is not None:
        parcalar.append(f"yağış ihtimali yüzde {ihtimal:.0f}")
    cumle = f"{sehir}'{de_eki(sehir)} bugün {', '.join(parcalar)}."
    if yagisli and (ihtimal is None or ihtimal >= 40):
        cumle += " Sıkı giyin." if karli else " Şemsiyeni unutma."
    return cumle


class Gunluk:

    def __init__(self, lamba_komut=None, pc_sesi=None, yuz=None, oda=None, simdi=None, bekle=None,
                 lamba_acik=None, dosya=None, ad=""):
        self.lamba_komut, self.pc_sesi, self.yuz, self.oda = lamba_komut, pc_sesi, yuz, oda
        self.simdi, self.bekle, self.lamba_acik = simdi or datetime.now, bekle, lamba_acik
        self.dosya, self.ad = dosya, ad
        self.hatalar = []
        self.kilit = threading.Lock()
        self.dur = threading.Event()
        self.is_parcasi = None

    def dene(self, ne, islev, *degerler):
        if islev is None:
            return None
        try:
            return islev(*degerler)
        except Exception as hata:
            self.hatalar.append(f"{ne}: {hata}")
            return None

    def saat(self):
        an = self.dene("saat", self.simdi)
        return an if isinstance(an, datetime) else datetime.now()

    def ses_ayarla(self, komut):
        cevap = str(self.dene("ses", self.pc_sesi, komut) or "")
        yuzde = re.search(r"yüzde (\d+)", cevap)
        if cevap and not yuzde and "kapattım" not in cevap:
            self.hatalar.append(f"ses: {cevap}")
        return int(yuzde[1]) if yuzde else None

    def lamba_yap(self, komut, dur):
        with self.kilit:
            if dur.is_set():
                return False, None
            try:
                cevap = str(self.lamba_komut(komut) or "")
            except Exception as hata:
                self.hatalar.append(f"lamba: {hata}")
                return False, None
        yuzde = re.search(r"yüzde (\d+)", cevap)
        if cevap and not yuzde and not re.search(r"kapattım|açtım", cevap):
            self.hatalar.append(f"lamba: {cevap}")
            return False, None
        return True, int(yuzde[1]) if yuzde else None

    def dinlen(self, saniye, dur):
        if self.bekle is None:
            dur.wait(saniye)
            return
        try:
            self.bekle(saniye)
        except Exception as hata:
            self.hatalar.append(f"bekleme: {hata}")
            dur.wait(saniye)

    def lamba_isi(self, is_):
        self.dur.set()
        self.dur = dur = threading.Event()
        if self.lamba_komut:
            self.is_parcasi = threading.Thread(target=is_, args=(dur,), daemon=True)
            self.is_parcasi.start()

    def iptal(self):
        self.dur.set()
        if threading.current_thread() is not self.is_parcasi and self.kilit.acquire(timeout=20):
            self.kilit.release()

    def safak(self, dur):
        hata = 0
        for sira, yuzde in enumerate(SAFAK_BASAMAKLARI):
            if sira:
                self.dinlen(SAFAK_ARASI, dur)
            hata = 0 if self.lamba_yap(str(yuzde), dur)[0] else hata + 1
            if hata == 2 or dur.is_set():
                return

    def karart(self, dur):
        if self.lamba_acik is None or self.dene("lamba", self.lamba_acik):
            for _ in range(3):
                oldu, yuzde = self.lamba_yap("azalt", dur)
                if not oldu:
                    break
                self.dinlen(2, dur)
                if yuzde is not None and yuzde <= 30:
                    break
        if not self.lamba_yap("kapat", dur)[0] and not dur.is_set():
            self.dinlen(5, dur)
            self.lamba_yap("kapat", dur)

    def hava(self, sehir, gun):
        sonuc = []
        t = threading.Thread(target=lambda: sonuc.append(self.dene("hava", hava_getir, sehir, gun)), daemon=True)
        t.start()
        t.join(HAVA_SURESI)
        return sonuc[0] or "" if sonuc else ""

    def oda_cumlesi(self):
        veri = self.dene("oda", self.oda)
        if not isinstance(veri, dict) or not veri.get("sensor", True):
            return ""
        derece = veri.get("sicaklik")
        return f"Odan {derece_yaz(derece, 1)} derece." if gunluk_sayi_mi(derece, -30, 60) else ""

    @staticmethod
    def ders_cumlesi(dersler, gun):
        bugun = [d for d in dersler if d["gun"] == gun]
        if not bugun:
            return "Bugün dersin yok, hafta sonunun tadını çıkar." if gun >= 5 else "Bugün dersin yok."

        def anlat(d):
            bas = saat_yaz(d["baslangic"])
            ne_zaman = (f"{bas} ile {saat_yaz(d['bitis'])} arasında" if d.get("bitis")
                        else f"saat {bas}{de_eki(bas)}")
            return f"{ne_zaman} {d['ad']}" + (f", {d['yer']}" if d.get("yer") else "")
        return f"Bugün {sayi_yaz(min(len(bugun), 99))} dersin var: {'; '.join(map(anlat, bugun))}."

    def gunaydin(self):
        self.hatalar = []
        yuzde = self.ses_ayarla("ac")
        if yuzde is not None and yuzde < 30:
            self.ses_ayarla("40")
        self.lamba_isi(self.safak)
        self.dene("yuz", self.yuz, "mutlu")
        an = self.saat()
        veri, bozuk = gunluk_oku(self.dosya)
        self.hatalar += bozuk
        cumleler = [f"Günaydın{' ' + self.ad if self.ad else ''}!",
                    f"Bugün {an.day} {GUNLUK_AYLAR[an.month - 1]} {GUNLUK_GUNLER[an.weekday()]}."]
        if veri["sehir"]:
            cumleler.append(self.hava(veri["sehir"], an.date()))
        elif not bozuk:
            cumleler.append("Hangi şehirde olduğunu henüz bilmiyorum, öğrenince havayı da anlatırım.")
        cumleler.append(self.oda_cumlesi())
        if bozuk:
            cumleler.append("Şehir ve ders kayıtlarının bir kısmını okuyamadım, bir bakar mısın?")
        if veri["dersler"]:
            cumleler.append(self.ders_cumlesi(veri["dersler"], an.weekday()))
        elif not bozuk:
            cumleler.append("Ders programını da girersen derslerini her sabah hatırlatırım.")
        return " ".join(c for c in cumleler if c), lambda: None

    def iyi_geceler(self):
        self.hatalar = []
        self.lamba_isi(self.karart)
        self.dene("yuz", self.yuz, "uykulu")
        ad = f" {self.ad}" if self.ad else ""
        sozler = [f"İyi geceler{ad}, tatlı rüyalar.", f"İyi geceler{ad}, güzelce dinlen.",
                  f"İyi uykular{ad}, sabah görüşürüz."]
        return sozler[self.saat().day % 3], lambda: self.ses_ayarla("kapat") and None


DANS_PAKETLERI = {"soundcard": "soundcard", "numpy": "numpy"}
DANS_HZ = 48000
DANS_PARCA = 960
SESSIZ_ESIK = 0.0002
SESSIZ_SURE = 20
HOPARLOR_GECIKME = 0.03
YUZ_GECIKME = 0.08
LAMBA_GECIKME = 0.20
HAREKET_GECIKME = 0.10
DONUS_SINIR, BAS_SINIR = 30, 12
DONUS_HIZ, BAS_HIZ = 28, 80
DANS_RENKLERI = [(280, 80), (230, 80), (180, 70), (130, 70), (45, 80), (320, 60)]
DANS_YUZLERI = ["mutlu", "normal", "mutlu", "dinliyor"]


class PcSesi:

    def __init__(self):
        self.kayit = self.sc = self.kimlik = None
        self.com = False
        self.bakma = self.deneme = 0

    def ac(self):
        import numpy as np
        self.np = np
        if os.name == "nt":
            self.com = ctypes.windll.ole32.CoInitializeEx(None, 0) >= 0
        import soundcard as sc
        if hasattr(sc, "SoundcardRuntimeWarning"):
            warnings.simplefilter("ignore", sc.SoundcardRuntimeWarning)
        self.sc = sc
        self._baglan()

    def _baglan(self):
        self._birak()
        hoparlor = self.sc.default_speaker()
        kaynak = self.sc.get_microphone(hoparlor.id, include_loopback=True)
        kayit = kaynak.recorder(DANS_HZ, channels=max(2, kaynak.channels), blocksize=DANS_PARCA * 4)
        kayit.__enter__()
        self.kayit, self.kimlik = kayit, hoparlor.id

    def _birak(self):
        kayit, self.kayit = self.kayit, None
        if kayit:
            try:
                kayit.__exit__(None, None, None)
            except Exception:
                pass

    def oku(self):
        simdi = time.monotonic()
        try:
            if self.kayit is None:
                if simdi - self.deneme < 1:
                    time.sleep(DANS_PARCA / DANS_HZ)
                    return self.np.zeros(DANS_PARCA, "float32")
                self.deneme = simdi
                self._baglan()
            elif simdi - self.bakma > 2:
                self.bakma = simdi
                if self.sc.default_speaker().id != self.kimlik:
                    self._baglan()
            time.sleep(0.012)
            ses = self.kayit.record(DANS_PARCA)
            return ses.mean(axis=1)
        except Exception:
            self._birak()
            return self.np.zeros(DANS_PARCA, "float32")

    def kapat(self):
        self._birak()
        if self.com:
            ctypes.windll.ole32.CoUninitialize()
            self.com = False


class Ritim:
    KARE = 480
    PENCERE = 1024
    HAFIZA = 700
    SAPMA = 0.007

    def __init__(self, hz=DANS_HZ):
        import numpy as np
        self.np, self.hz = np, hz
        self.kare_sn = self.KARE / hz
        self.pencere = np.hanning(self.PENCERE).astype("float32")
        sinir = np.geomspace(40, 11000, 21) * self.PENCERE / hz
        sinir = np.maximum.accumulate(np.maximum(sinir.round().astype(int), np.arange(21) + 1))
        self.sinir = sinir
        self.agirlik = np.where(sinir[:-1] * hz / self.PENCERE < 180, 3.0, 1.0)
        self.agirlik /= self.agirlik.sum()
        bpm = np.geomspace(68, 186, 200)
        self.bpmler = bpm
        self.gecikmeler = 60 / bpm / self.kare_sn
        self.tercih = np.exp(-0.5 * (np.log2(bpm / 130) / 0.9) ** 2)
        self.sifirla()

    def sifirla(self):
        np = self.np
        self.artan = np.zeros(self.PENCERE, "float32")
        self.bekleyen = np.zeros(0, "float32")
        self.onceki = [np.zeros(20), np.zeros(20)]
        self.duzey = 0.0
        self.vurgu = np.zeros(self.HAFIZA)
        self.sayi = 0
        self.puan = np.zeros(len(self.bpmler))
        self.guven = 0.0
        self.kilitli = False
        self.T = 0.5
        self.t0 = 0.0
        self.no = 0
        self.kotu = self.farkli = 0

    @property
    def bpm(self):
        return 60 / self.T

    def besle(self, ses):
        np = self.np
        ses = np.concatenate([self.bekleyen, ses])
        adet = len(ses) // self.KARE
        self.bekleyen = ses[adet * self.KARE:]
        for i in range(adet):
            self._kare(ses[i * self.KARE:(i + 1) * self.KARE])
            if self.sayi % 25 == 0 and self.sayi >= 200:
                self._coz()

    def _kare(self, yeni):
        np = self.np
        self.artan = np.concatenate([self.artan[self.KARE:], yeni])
        guc = np.abs(np.fft.rfft(self.artan * self.pencere)) ** 2
        bant = np.sqrt(np.add.reduceat(guc, self.sinir)[:20])
        self.duzey = max(self.duzey * 0.997, float(bant.mean()) * 0.5, 1e-6)
        bant = np.log1p(8 * bant / self.duzey)
        artis = np.maximum(bant - np.maximum(*self.onceki), 0)
        self.onceki = [self.onceki[1], bant]
        self.vurgu[self.sayi % self.HAFIZA] = artis @ self.agirlik
        self.sayi += 1

    def _coz(self):
        np = self.np
        n = min(self.sayi, self.HAFIZA)
        x = np.roll(self.vurgu, -(self.sayi % self.HAFIZA))[-n:]
        x = np.convolve(x, [0.25, 0.5, 0.25], "same")
        x = np.maximum(x - np.convolve(x, np.ones(41) / 41, "same"), 0)
        y = x - x.mean()
        ac = np.fft.irfft(np.abs(np.fft.rfft(y, 2048)) ** 2)[:n]
        if ac[0] < 1e-9 or np.percentile(x, 97) < 0.05:
            self.guven *= 0.6
            self.kilitli = self.kilitli and self.guven > 0.2
            return
        ac = ac / ac[0] * n / (n - np.arange(n) * 0.8)
        yer = np.arange(n)

        def bak(gecikme):
            return np.interp(gecikme, yer, ac)
        katlar = [k for k in (1, 2, 3, 4) if self.gecikmeler[0] * k < n * 0.8]
        tarak = sum(bak(self.gecikmeler * k) for k in katlar) / len(katlar)
        self.puan = 0.65 * self.puan + 0.35 * np.maximum(tarak, 0) * self.tercih
        i = int(np.argmax(self.puan))
        kaba = self.gecikmeler[i]
        aday = np.linspace(kaba * 0.985, kaba * 1.015, 61)
        ince = sum(bak(aday * j) * j for j in katlar)
        ince = aday[ince >= ince.max() - 0.005 * abs(ince.max())].mean()
        yeni_T = ince * self.kare_sn
        guc = float(np.mean([bak(np.arange(ince * j - 1, ince * j + 1.1)).max() for j in katlar[:2]]))
        self.guven += 0.35 * (guc - self.guven)

        zipla = False
        if abs(yeni_T / self.T - 1) < 0.04:
            self.T += 0.3 * (yeni_T - self.T)
            self.farkli = 0
        else:
            self.farkli += 1
            if self.farkli >= 3 or not self.kilitli:
                self._tasi(self.sayi * self.kare_sn)
                self.T, self.farkli, zipla = yeni_T, 0, True

        P = self.T / self.kare_sn
        kayma = np.arange(0, P, 0.5)
        toplam = np.zeros(len(kayma))
        for j in range(5):
            toplam += 0.85 ** j * np.interp(n - 1 - kayma - j * P, yer, x, left=0)
        son = self.sayi * self.kare_sn - self.SAPMA
        beklenen = ((son - self.t0) % self.T) / self.kare_sn
        uzak = np.abs((kayma - beklenen + P / 2) % P - P / 2) / P
        if self.kilitli and not zipla:
            toplam = toplam * (1 + 0.4 * np.exp(-0.5 * (uzak / 0.08) ** 2))
        m = int(np.argmax(toplam))
        a, b, c = toplam[m - 1], toplam[m], toplam[(m + 1) % len(toplam)]
        tepe = kayma[m] + (0.25 * (a - c) / (a - 2 * b + c) if a - 2 * b + c < -1e-9 else 0)
        vurus = son - tepe * self.kare_sn
        hata = (vurus - self.t0 + self.T / 2) % self.T - self.T / 2
        self._tasi(vurus)
        if zipla or not self.kilitli:
            self.t0 += hata
            self.kotu = 0
        elif abs(hata) < 0.12 * self.T:
            self.t0 += 0.3 * hata
            self.kotu = 0
        else:
            self.kotu += 1
            if self.kotu >= 5:
                self.t0 += hata
                self.kotu = 0
        self.kilitli = self.guven > (0.22 if self.kilitli else 0.32) and self.sayi >= 300

    def _tasi(self, zaman):
        adim = round((zaman - self.t0) / self.T)
        self.t0 += adim * self.T
        self.no += adim

    def vurus_no(self, zaman):
        return self.no + math.floor((zaman - self.t0) / self.T)


class Cikis:

    def __init__(self, islev, en_az_ara, saat=time.monotonic, basta=None, sonda=None, once=None):
        self.islev, self.en_az_ara, self.saat = islev, en_az_ara, saat
        self.basta, self.sonda, self.once = basta, sonda, once
        self.is_, self.biten, self.hazir = None, False, False
        self.son = -1e9
        self.gonderilen = self.atilan = self.hata = self.ust_uste = 0
        self.var = threading.Condition()
        self.parcacik = threading.Thread(target=self._calis, daemon=True)
        self.parcacik.start()

    def gonder(self, *degerler):
        with self.var:
            ara = max(self.en_az_ara, min(8, 2 ** self.ust_uste) if self.ust_uste else 0)
            if not self.hazir or self.biten or self.is_ or self.saat() - self.son < ara - 0.005:
                self.atilan += 1
                return False
            self.is_, self.son = degerler, self.saat()
            self.var.notify()
            return True

    def bitir(self):
        with self.var:
            self.biten = True
            self.var.notify()

    def _calis(self):
        if self.once:
            self.once.join(30)
        durum = None
        try:
            if self.basta:
                durum = self.basta()
            self.hazir = True
        except Exception:
            return
        while True:
            with self.var:
                while not self.is_ and not self.biten:
                    self.var.wait()
                if self.biten:
                    break
                degerler = self.is_
            try:
                self.islev(*degerler)
                self.ust_uste = 0
                self.gonderilen += 1
            except Exception:
                self.hata += 1
                self.ust_uste += 1
            with self.var:
                self.is_ = None
        for _ in range(3 if self.sonda else 0):
            try:
                self.sonda(durum) if self.basta else self.sonda()
                break
            except Exception:
                time.sleep(1)


class Dans:

    def __init__(self, yuz=None, lamba=None, hareket=None, lamba_oku=None, lamba_geri=None,
                 bitince=None, kaynak=None, saat=time.monotonic, hoparlor_gecikme=HOPARLOR_GECIKME):
        self.yuz, self.lamba, self.hareket = yuz, lamba, hareket
        self.lamba_oku, self.lamba_geri = lamba_oku, lamba_geri
        self.bitince = bitince or (lambda neden, cumle: None)
        self.kaynak_yap = kaynak or PcSesi
        self.saat, self.hoparlor_gecikme = saat, hoparlor_gecikme
        self.kilit = threading.Lock()
        self.parcacik = None
        self.durdur = threading.Event()
        self.cikislar = {}
        self.ritim = None
        self.mod = "sessiz"

    @property
    def calisiyor(self):
        return bool(self.parcacik and self.parcacik.is_alive() and not self.durdur.is_set())

    def basla(self):
        with self.kilit:
            if self.calisiyor:
                return False
            onceki, self.durdur = self.parcacik, threading.Event()
            self.parcacik = threading.Thread(target=self._calis, args=(self.durdur, onceki), daemon=True)
            self.parcacik.start()
            return True

    def dur(self, bekle=0):
        self.durdur.set()
        son = time.monotonic() + bekle
        for p in [self.parcacik, *(c.parcacik for c in list(self.cikislar.values()))]:
            if bekle and p and p is not threading.current_thread():
                p.join(max(0, son - time.monotonic()))

    def _calis(self, durdur, onceki):
        if onceki:
            onceki.join(10)
        neden, cumle, kaynak = "istek", "", None
        try:
            eski = {ad: c.parcacik for ad, c in self.cikislar.items()}
            self.cikislar = {}
            if self.yuz:
                self.cikislar["yuz"] = Cikis(self.yuz, 0.45, self.saat, once=eski.get("yuz"),
                                             sonda=lambda: self.yuz("normal"))
            if self.lamba:
                self.cikislar["lamba"] = Cikis(self.lamba, 0.9, self.saat, self.lamba_oku or (lambda: None),
                                               self.lamba_geri or (lambda hal: None), eski.get("lamba"))
            if self.hareket:
                self.konum, self.konum_an = [0.0, 0.0], self.saat()
                self.cikislar["hareket"] = Cikis(self._hareket_yap, 0.3, self.saat, once=eski.get("hareket"),
                                                 sonda=lambda: self.hareket(0, 0))
            self.ritim = Ritim()
            self.mod = "sessiz"
            self.son_no, self.son_yumusak, self.adim = {}, {}, {}
            kaynak = self.kaynak_yap()
            kaynak.ac()
            neden, cumle = self._dinle(kaynak, durdur)
        except Exception:
            traceback.print_exc()
            neden, cumle = "hata", "Bilgisayarın sesini dinleyemedim, o yüzden dans edemiyorum."
        finally:
            durdur.set()
            for c in self.cikislar.values():
                c.bitir()
            if kaynak:
                try:
                    kaynak.kapat()
                except Exception:
                    pass
        self.bitince(neden, cumle)

    def _dinle(self, kaynak, durdur):
        np = self.ritim.np
        sesli = self.saat()
        duydu = False
        okunan = 0
        farklar = collections.deque(maxlen=100)
        while not durdur.is_set():
            ses = kaynak.oku()
            simdi = self.saat()
            okunan += len(ses)
            farklar.append(simdi - okunan / DANS_HZ)
            fark = min(farklar)
            if len(ses) > DANS_HZ * 2:
                ses = ses[-DANS_HZ:]
                self.ritim.sifirla()
                farklar.clear()
                okunan = 0
                continue
            if len(ses) and float(np.sqrt(np.mean(ses * ses))) > SESSIZ_ESIK:
                sesli, duydu = simdi, True
            self.ritim.besle(ses)
            if simdi - sesli > SESSIZ_SURE:
                return "sessiz", ("Müzik bitti galiba, ben de biraz dinleneyim." if duydu else
                                  "Hiç müzik duymadım. Bir şarkı açınca yine dans ederim.")
            self._dans_et(simdi, simdi - fark, simdi - sesli)
        return "istek", ""

    def _dans_et(self, simdi, ses_ani, sessiz):
        r = self.ritim
        self.mod = "sessiz" if sessiz > 1.5 else "ritim" if r.kilitli else "yumusak"
        if self.mod == "sessiz":
            return
        for ad, gecikme in (("yuz", YUZ_GECIKME), ("lamba", LAMBA_GECIKME), ("hareket", HAREKET_GECIKME)):
            if ad not in self.cikislar:
                continue
            if self.mod == "yumusak":
                ara = {"yuz": 4, "lamba": 5, "hareket": 2.5}[ad]
                if simdi - self.son_yumusak.get(ad, -1e9) >= ara and self._gonder(ad, ara, True):
                    self.son_yumusak[ad] = simdi
                continue
            no = r.vurus_no(ses_ani + gecikme - self.hoparlor_gecikme + DANS_PARCA / DANS_HZ / 2)
            kat = {"yuz": 1 if r.T >= 0.5 else 2, "lamba": 2 if r.T >= 0.5 else 4,
                   "hareket": 1 if r.T >= 0.5 else 2}[ad]
            son = self.son_no.get(ad)
            if son is None or no > son or no < son - 1:
                self.son_no[ad] = no
                if no % kat == 0:
                    self._gonder(ad, kat * r.T, False)

    def _gonder(self, ad, sure, yumusak):
        i = self.adim.get(ad, 0)
        if ad == "yuz":
            yuzler = ["normal", "mutlu"] if yumusak else DANS_YUZLERI
            deger = (yuzler[i % len(yuzler)],)
        elif ad == "lamba":
            deger = (*DANS_RENKLERI[i % len(DANS_RENKLERI)], 55 if yumusak else (70, 55)[i % 2])
        else:
            yon = 1 if i % 2 == 0 else -1
            genis = min(DONUS_SINIR, DONUS_HIZ * sure * 0.45) * (0.5 if yumusak else 1)
            bas = min(BAS_SINIR, BAS_HIZ * sure * 0.45) * (0.4 if yumusak else 1)
            deger = (yon * genis, yon * bas)
        if not self.cikislar[ad].gonder(*deger):
            return False
        self.adim[ad] = i + 1
        return True

    def _hareket_yap(self, donus, bas):
        simdi = self.saat()
        gecen, self.konum_an = simdi - self.konum_an, simdi
        hedef = []
        for eski, yeni, hiz, sinir in zip(self.konum, (donus, bas), (DONUS_HIZ, BAS_HIZ), (DONUS_SINIR, BAS_SINIR)):
            yol = hiz * max(0.3, min(gecen, 3))
            hedef.append(max(-sinir, min(sinir, max(eski - yol, min(eski + yol, yeni)))))
        self.konum = hedef
        self.hareket(round(hedef[0], 1), round(hedef[1], 1))


class LambaDans:

    def __init__(self, lamba):
        self.lamba = lamba
        self.dongu, self.cihazlar = None, []

    def _yap(self, is_, sure=5):
        async def sureli():
            return await asyncio.wait_for(is_, sure)
        with self.lamba.kilit:
            return self.dongu.run_until_complete(sureli())

    def oku(self):
        if not self.lamba.kayitlar:
            raise RuntimeError("lamba bagli degil")
        self.dongu = asyncio.new_event_loop()
        try:
            return self._yap(self._oku(), 15)
        except BaseException:
            self._kapat()
            raise

    async def _oku(self):
        import kasa
        haller = []
        for kayit in self.lamba.kayitlar:
            dev = await self.lamba._ac_baglanti(kayit)
            self.cihazlar.append(dev)
            isik, efekt = dev.modules[kasa.Module.Light], dev.modules.get(kasa.Module.LightEffect)
            hal = {"acik": dev.is_on, "parlaklik": isik.brightness, "beyaz": 0, "renk": None, "efekt": None}
            if efekt and efekt.effect != efekt.LIGHT_EFFECTS_OFF:
                hal["efekt"] = efekt.effect
            if isik.has_feature("color_temp"):
                hal["beyaz"] = isik.color_temp
            if isik.has_feature("hsv") and not hal["beyaz"]:
                hal["renk"] = tuple(isik.hsv)[:2]
            haller.append(hal)
        return haller

    def renk(self, ton, doygunluk, parlaklik):
        self._yap(self._renk(ton, doygunluk, parlaklik), 3)

    async def _renk(self, ton, doygunluk, parlaklik):
        import kasa
        for dev in self.cihazlar:
            if not dev.is_on:
                await dev.turn_on()
                await dev.update()
            isik = dev.modules[kasa.Module.Light]
            if isik.has_feature("hsv"):
                await isik.set_hsv(ton, doygunluk, parlaklik)
            else:
                await isik.set_brightness(parlaklik)

    def geri(self, haller):
        self._yap(self._geri(haller), 15)
        self._kapat()
        self.lamba.degisince()

    async def _geri(self, haller):
        import kasa
        for dev, hal in zip(self.cihazlar, haller):
            isik, efekt = dev.modules[kasa.Module.Light], dev.modules.get(kasa.Module.LightEffect)
            if hal["efekt"]:
                await efekt.set_effect(hal["efekt"])
            elif hal["beyaz"]:
                await isik.set_color_temp(hal["beyaz"], brightness=hal["parlaklik"])
            elif hal["renk"]:
                await isik.set_hsv(*hal["renk"], hal["parlaklik"])
            else:
                await isik.set_brightness(hal["parlaklik"])
            if not hal["acik"]:
                await dev.turn_off()
            self.lamba.acik = hal["acik"]

    def _kapat(self):
        for dev in self.cihazlar:
            try:
                self._yap(dev.disconnect())
            except Exception:
                pass
        self.cihazlar = []
        self.dongu.close()


DANS_BASLAT = set("et eder etsene edelim edebilir edersin etmeni etmeye etsek edelimmi başla başlat başlayalım yap "
                  "yapalım yapsana yapar kalk".split())
DANS_BITIR = set("dur durdur bırak bırakabilir bırakır bıraksana bitir bitirelim kes kesebilir kapat yeter sus".split())
DANS_DOLGU = set("hadi haydi hade robot robotum kanka lütfen biraz bana benimle bizimle birlikte beraber şimdi hemen "
                 "bir bu şu şarkıya şarkıyla şarkı müzik müziğe müzikle müziğin çalan eşliğinde göre ritme ritmine "
                 "ile mısın misin musun müsün mi mı istiyorum tamam artık bakalım yeterli oldu daha da de".split())


def dans_komut_bul(soru, dans_ediyor=False):
    metin = soru.replace("İ", "i").replace("I", "ı").lower().replace("’", "'")
    kelimeler = re.findall(r"[a-zçğıöşüâ0-9']+", metin)
    konu = [k for k in kelimeler if k in ("dans", "dansa", "dansı", "dansını", "dansın")]
    kalan = [k for k in kelimeler if k not in konu]
    olumsuz = {"etme", "etmeyi", "etmesen"} & set(kalan)
    kalan = [k for k in kalan if k not in ("etme", "etmeyi", "etmesen")]
    if any(k not in DANS_BASLAT | DANS_BITIR | DANS_DOLGU for k in kalan):
        return None
    basla, bitir = DANS_BASLAT & set(kalan), DANS_BITIR & set(kalan)
    if konu:
        if bitir or olumsuz:
            return None if basla else "dur"
        return "dans" if basla or konu == ["dans"] and not {"mi", "mı"} & set(kalan) else None
    return "dur" if dans_ediyor and bitir and not basla and not olumsuz else None


def dur_sozu_mu(metin):
    kelimeler = [cagri_sade(k) for k in re.findall(r"[^\W\d_]+", cagriyi_at(metin))]
    return (len(kelimeler) < 2 or kelimeler[0] in ("dur", "durdur", "yeter", "birak", "tamam")
            or any(re.match(r"dans|tans|birak|burak", k) for k in kelimeler))


GUC_BEKLEME = {"kapat": 30, "yeniden": 30, "uyut": 5}
ONAY_SURESI = 20
GUC_GEC_KALDI = 5
GUC_ADLARI = {"kapat": "kapatma", "yeniden": "yeniden başlatma", "uyut": "uyutma"}


def kapatma_izni(dll):
    class Izin(ctypes.Structure):
        _pack_ = 4
        _fields_ = [("adet", ctypes.c_uint32), ("kimlik", ctypes.c_int64), ("durum", ctypes.c_uint32)]

    k, a = dll.kernel32, dll.advapi32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    a.OpenProcessToken.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p]
    a.LookupPrivilegeValueW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_void_p]
    a.AdjustTokenPrivileges.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_uint32,
                                        ctypes.c_void_p, ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    jeton, izin = ctypes.c_void_p(), Izin(1, 0, 2)
    kimlik = ctypes.c_int64()
    if not a.OpenProcessToken(k.GetCurrentProcess(), 0x28, ctypes.byref(jeton)):
        raise RuntimeError(f"Windows izin vermedi (hata {dll.hata()}).")
    try:
        tamam = a.LookupPrivilegeValueW(None, "SeShutdownPrivilege", ctypes.byref(kimlik))
        izin.kimlik = kimlik.value
        tamam = tamam and a.AdjustTokenPrivileges(jeton, 0, ctypes.byref(izin), 0, None, None)
        kod = dll.hata()
        if not tamam or kod:
            raise RuntimeError(f"Windows izin vermedi (hata {kod}).")
    finally:
        k.CloseHandle(jeton)


class WindowsDll:
    def __init__(self):
        for ad in ("user32", "kernel32", "advapi32", "powrprof"):
            setattr(self, ad, ctypes.WinDLL(ad, use_last_error=True))
        self.hata = ctypes.get_last_error


def windows_guc(ad, dll=None):
    if dll is None:
        if os.name != "nt":
            raise RuntimeError("Bu yalnızca Windows'ta çalışır.")
        dll = WindowsDll()
    if ad == "kilitle":
        if not dll.user32.LockWorkStation():
            raise RuntimeError(f"Windows kilitlemedi (hata {dll.hata()}).")
        return
    if ad in ("kapat", "yeniden"):
        kapatma_izni(dll)
        dll.user32.ExitWindowsEx.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
        if not dll.user32.ExitWindowsEx(8 if ad == "kapat" else 2, 0x80000000):
            raise RuntimeError(f"Windows kabul etmedi (hata {dll.hata()}).")
        return
    if ad != "uyut":
        raise ValueError(f"Bilinmeyen iş: {ad}")
    bilgi = (ctypes.c_ubyte * 256)()
    if not dll.powrprof.GetPwrCapabilities(ctypes.byref(bilgi)) or any(bilgi[3:6]):
        kapatma_izni(dll)
        uyu = dll.powrprof.SetSuspendState
        uyu.argtypes, uyu.restype = [ctypes.c_ubyte] * 3, ctypes.c_ubyte
        if not uyu(0, 0, 0):
            raise RuntimeError(f"Windows uyutmadı (hata {dll.hata()}).")
    elif bilgi[20]:
        dll.user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_size_t, ctypes.c_ssize_t]
        if not dll.user32.PostMessageW(0xFFFF, 0x112, 0xF170, 2):
            raise RuntimeError(f"Windows uyutmadı (hata {dll.hata()}).")
    else:
        raise RuntimeError("Bu bilgisayarda uyku modu kapalı.")


GUC_PC = (r"(?:bu |benim )?(?:bilgisayar(?:i|imi|im)?|pc(?: ?y?i|mi)?|pisi ?yi|laptop(?:u|umu)?|"
          r"komp[iy]uter(?:i|imi)?)")
GUC_DOLGU = (r"(?:robot|robotum|robotcum|bob+[iy]|hey|hadi|haydi|lutfen|kanka|kankam|simdi|hemen|artik|bana|benim icin|"
             r"tamam|peki|bi|bir|zahmet|ya)")
GUC_RICA = r" ?m[iu]s[iu]n(?:[iu]z)?"
GUC_KALIPLARI = {
    "kapat": rf"{GUC_PC} (?:tamamen |komple )?(?:kapat|kapa|kapatsana|kapativer|kapatalim|kapatin|"
             rf"(?:kapatir|kapatabilir|kapativerir){GUC_RICA})",
    "uyut": rf"{GUC_PC} (?:(?:uyut|uyutsana|uyutuver|uyutalim|(?:uyutur|uyutabilir){GUC_RICA})|"
            rf"(?:uyku moduna|uykuya) (?:al|alsana|gecir|gecirsene|sok|gonder|"
            rf"(?:alir|alabilir|gecirir|gecirebilir){GUC_RICA}))",
    "yeniden": rf"{GUC_PC} (?:(?:yeniden|tekrar|bastan) (?:baslat|baslatsana|baslatalim|"
               rf"(?:baslatir|baslatabilir){GUC_RICA})|resetle|resetlesene|restart (?:et|at|la)|restartla|"
               rf"kapatip (?:geri |tekrar |yeniden )?ac|kapat ac)",
    "kilitle": rf"(?:{GUC_PC}|ekrani(?:mi)?|oturumu(?:mu)?) (?:kilitle|kitle|kilitlesene|kitlesene|kilitleyiver|"
               rf"(?:kilitler|kilitleyebilir){GUC_RICA})",
}
GUC_TERS = {"kapat": "kapat|kapa|kapatsana", "uyut": "uyut|uyutsana", "yeniden": "(?:yeniden|tekrar) baslat|resetle",
            "kilitle": "kilitle|kitle|kilitlesene"}
GUC_VAZGEC = (rf"(?:(?:{GUC_PC}|kapatmaktan|uyutmaktan|yeniden baslatmaktan|onu|bunu|onda[nm]) )*"
              r"(?:vazgec|vazgectim|vazgecelim|vazgecsene|iptal|iptal et|iptal etsene|iptal edelim|iptal ediyorum|"
              r"iptal ettim|dur|durdur|dursana|bekle|bosver|bos ver|hayir|yok|yapma|kapatma|uyutma|istemiyorum|"
              r"(?:yeniden |tekrar )?baslatma|gerek yok)")
EVET = r"(?:evet|eminim|onayliyorum|kesinlikle eminim)"
EVET_FIIL = {"kapat": "kapat|kapatabilirsin", "yeniden": "yeniden baslat|tekrar baslat|baslat|yeniden baslatabilirsin"}


def guc_sade(metin):
    metin = str(metin or "").replace("İ", "i").replace("I", "ı").lower()
    metin = metin.translate(str.maketrans("çğıöşüâîû", "cgiosuaiu", "\u0307'’‘`"))
    return " ".join(re.findall(r"\w+", metin))


def guc_uyar(kalip, metin):
    return re.fullmatch(rf"(?:{GUC_DOLGU} )*(?:{kalip})(?: {GUC_DOLGU})*", metin) is not None


def guc_komut_bul(soru, bekleyen=None):
    metin = guc_sade(soru)
    if len(metin) > 120:
        return None
    if bekleyen and guc_uyar(rf"{GUC_VAZGEC}(?: {GUC_VAZGEC})*", metin):
        return "vazgec"
    for ad, kalip in GUC_KALIPLARI.items():
        if guc_uyar(kalip, metin) or guc_uyar(rf"(?:{GUC_TERS[ad]}) {GUC_PC}", metin):
            return ad
    return None


def guc_evet_mi(metin, ad):
    return guc_uyar(rf"{EVET}(?: {EVET})*(?: (?:{GUC_PC} )?(?:{EVET_FIIL[ad]}))?", guc_sade(metin))


class Guc:

    def __init__(self, calistir=None, saat=None, degisti=None, iplik=True):
        self.calistir, self.saat = calistir or windows_guc, saat or time.monotonic
        self.degisti, self.iplik = degisti, iplik
        self.kilit = threading.Lock()
        self.uyandir = threading.Event()
        self.bekleyen = self.bitis = None
        self.yapilan = None
        self.baslayan = (None, 0)
        self.onay = None
        self.gecen_onay = (None, 0)
        self.hata = ""

    def durum(self):
        with self.kilit:
            self.onayi_yokla()
            return {"bekleyen": self.bekleyen, "kalan": self.kalan(),
                    "onay": self.onay[0] if self.onay else None,
                    "onay_kalan": self.yukari(self.onay[1] - self.saat()) if self.onay else 0, "hata": self.hata}

    @property
    def onay_bekliyor(self):
        return self.durum()["onay"]

    @staticmethod
    def yukari(saniye):
        return max(0, int(-(-saniye // 1)))

    def kalan(self):
        return self.yukari(self.bitis - self.saat()) if self.bekleyen else 0

    def onayi_yokla(self):
        if self.onay and self.saat() > self.onay[1]:
            self.gecen_onay, self.onay = (self.onay[0], self.onay[1]), None

    def haber(self):
        if self.degisti:
            try:
                self.degisti()
            except Exception:
                pass

    def engel(self, ad):
        if self.yapilan:
            return f"Şu an {GUC_ADLARI[self.yapilan]} işini yapıyorum."
        if self.bekleyen == ad:
            return f"Zaten sayıyorum, {self.kalan()} saniye kaldı. Durdurmak için vazgeç de."
        if self.bekleyen:
            return f"Şu an {GUC_ADLARI[self.bekleyen]} için sayıyorum. Önce vazgeç de, sonra tekrar iste."
        return None

    def komut(self, ad):
        if ad == "vazgec":
            return self.vazgec()
        if ad == "kilitle":
            try:
                self.calistir("kilitle")
                return "Tamam, bilgisayarı kilitledim."
            except Exception as hata:
                return f"Bilgisayarı kilitleyemedim: {hata}"
        if ad not in GUC_BEKLEME:
            return "Böyle bir güç komutu bilmiyorum."
        with self.kilit:
            engel = self.engel(ad)
            if engel:
                return engel
            self.bekleyen, self.bitis = ad, self.saat() + GUC_BEKLEME[ad]
            self.onay, self.gecen_onay, self.hata = None, (None, 0), ""
            self.uyandir = uyandir = threading.Event()
        if self.iplik:
            threading.Thread(target=self.say, args=(uyandir,), daemon=True).start()
        self.haber()
        if ad == "uyut":
            return "Tamam, uyutuyorum."
        ne = "kapatıyorum" if ad == "kapat" else "yeniden başlatıyorum"
        return (f"Tamam, bilgisayarı {GUC_BEKLEME[ad]} saniye sonra {ne}. "
                "Açık dosyaların varsa kaydet. Durdurmak için vazgeç de.")

    def vazgec(self):
        with self.kilit:
            self.onayi_yokla()
            ad = self.bekleyen or (self.onay[0] if self.onay else None)
            self.bekleyen = self.bitis = self.onay = None
            self.gecen_onay = (None, 0)
            self.uyandir.set()
            gec = self.yapilan or (self.baslayan[0] if self.saat() - self.baslayan[1] < 60 else None)
        if ad:
            self.haber()
            return f"Tamam, {GUC_ADLARI[ad]} işinden vazgeçtim."
        if gec == "uyut":
            return "Geç kaldım, bilgisayar uyumaya başladı."
        if gec:
            return "Geç kaldım, Windows kapanmaya başladı. Ekranda soru çıktıysa oradan iptal edebilirsin."
        return "Bekleyen bir iş yok."

    def say(self, uyandir):
        while not uyandir.is_set() and self.tik(uyandir):
            uyandir.wait(0.2)

    def tik(self, uyandir=None):
        with self.kilit:
            if not self.bekleyen or (uyandir is not None and uyandir is not self.uyandir):
                return False
            gecikme = self.saat() - self.bitis
            if gecikme < 0:
                return True
            ad, self.bekleyen, self.bitis = self.bekleyen, None, None
            yap = gecikme <= GUC_GEC_KALDI
            if not yap:
                self.hata = f"Bilgisayar arada uyuduğu için {GUC_ADLARI[ad]} işini yapmadım."
            else:
                self.yapilan = ad
        if yap:
            self.haber()
            hata = ""
            try:
                self.calistir(ad)
            except Exception as sorun:
                hata = f"{GUC_ADLARI[ad].capitalize()} olmadı: {sorun}"
            with self.kilit:
                self.yapilan, self.hata = None, hata
                if not hata and ad != "uyut":
                    self.baslayan = (ad, self.saat())
        self.haber()
        return False

    def soz(self, metin, kim="pc"):
        if not guc_sade(metin):
            return None
        with self.kilit:
            self.onayi_yokla()
            onay, mesgul = self.onay, bool(self.bekleyen or self.yapilan)
            gecen, an = self.gecen_onay
            if onay and onay[2] == kim and guc_evet_mi(metin, onay[0]):
                self.onay = None
                evet = onay[0]
            else:
                evet = None
                if gecen and guc_evet_mi(metin, gecen):
                    self.gecen_onay = (None, 0)
                    if self.saat() - an < 60:
                        return "Süre doldu, bir şey yapmadım. İstersen baştan söyle."
            yeni_basladi = self.saat() - self.baslayan[1] < 60 and self.baslayan[0]
        if evet:
            return self.komut(evet)
        ad = guc_komut_bul(metin, onay or mesgul or yeni_basladi)
        if ad == "vazgec":
            return self.vazgec()
        if onay and onay[2] == kim:
            with self.kilit:
                if self.onay is onay:
                    self.onay = None
            if ad is None:
                self.haber()
        if ad in ("kapat", "yeniden"):
            with self.kilit:
                engel = self.engel(ad)
                if engel:
                    return engel
                self.onay, self.gecen_onay = [ad, self.saat() + ONAY_SURESI, kim], (None, 0)
            self.haber()
            return f"Bilgisayarı {'kapatacağım' if ad == 'kapat' else 'yeniden başlatacağım'}. Emin misin?"
        return self.komut(ad) if ad else None

    def onay_tazele(self):
        with self.kilit:
            self.onayi_yokla()
            if self.onay:
                self.onay[1] = self.saat() + ONAY_SURESI


def ac_adresi(robot_adres):
    adres = re.sub(r"^https?://", "", str(robot_adres or "").strip(), flags=re.I).split("/")[0]
    gecerli = re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?(?::\d{1,5})?", adres)
    return f"http://{adres}/pcac" if gecerli else ""


ACILIS_ADI = "Boby.lnk"
ACILIS_KAYDI = KLASOR / "robot_acilis.txt"
ACILIS_SECENEGI = "--acilista"


def acilis_klasoru():
    if os.name == "nt":
        yol = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 7, None, 0, yol) == 0:
            return Path(yol.value)
    return Path(os.environ.get("APPDATA", KLASOR)) / "Microsoft/Windows/Start Menu/Programs/Startup"


def acilista_baslar_mi(klasor=None):
    return (Path(klasor or acilis_klasoru()) / ACILIS_ADI).exists()


def acilista_baslat(ac, klasor=None, calistir=subprocess.run, kod=None, kayit=None):
    yol = Path(klasor or acilis_klasoru()) / ACILIS_ADI
    kod, kayit = str(kod or Path(__file__).resolve()), Path(kayit or ACILIS_KAYDI)
    if not ac:
        yol.unlink(missing_ok=True)
        kayit.unlink(missing_ok=True)
        return "Tamam, artık bilgisayar açılınca kendiliğimden başlamam."
    yol.parent.mkdir(parents=True, exist_ok=True)
    komut = ("$ErrorActionPreference = 'Stop'; $q = [char]34; "
             "$k = (New-Object -ComObject WScript.Shell).CreateShortcut($env:ROBOT_YOL); "
             "$k.TargetPath = $env:ROBOT_PY; $k.Arguments = $q + $env:ROBOT_KOD + $q + ' ' + $env:ROBOT_SECENEK; "
             "$k.WorkingDirectory = $env:ROBOT_KLASOR; "
             "if (Test-Path -LiteralPath $env:ROBOT_IKON) { $k.IconLocation = $env:ROBOT_IKON + ',0' }; $k.Save()")
    c = calistir(["powershell", "-NoProfile", "-Command", komut], capture_output=True, text=True,
                 errors="replace", timeout=60, creationflags=PENCERESIZ,
                 env={**os.environ, "ROBOT_YOL": str(yol), "ROBOT_PY": penceresiz_python(), "ROBOT_KOD": kod,
                      "ROBOT_SECENEK": ACILIS_SECENEGI, "ROBOT_KLASOR": str(Path(kod).parent),
                      "ROBOT_IKON": str(IKON_DOSYASI)})
    if c.returncode != 0:
        raise RuntimeError((c.stderr or "").strip()[:200] or "PowerShell hatası")
    if not yol.exists():
        raise RuntimeError("Kısayol oluşmadı.")
    kayit.write_text(kod, encoding="utf-8")
    return "Tamam, bilgisayar açılınca ben de başlarım."


def acilista_tazele(klasor=None, calistir=subprocess.run, kod=None, kayit=None):
    kod, kayit = str(kod or Path(__file__).resolve()), Path(kayit or ACILIS_KAYDI)
    if not acilista_baslar_mi(klasor) or (kayit.exists() and kayit.read_text(encoding="utf-8") == kod):
        return False
    acilista_baslat(True, klasor, calistir, kod, kayit)
    return True


SOHBET_DOSYASI = KLASOR / "robot_sohbetler.json"
IKON_DOSYASI = KLASOR / "boby_logo.ico"
KISAYOL_KAYDI = KLASOR / "robot_kisayol.txt"
UYANMA_DOSYASI = KLASOR / "robot_hey.txt"
DANS_SORU_SURESI = 100
KISAYOL_TUSU = "Ctrl+Alt+R"
PENCERE_ADI = "Boby"
PENCERE_SURUMU = '<meta name="boby-surum" content="2">'
KAPI = 48731


class Uygulama:

    def __init__(self):
        self.kilit = threading.Condition(threading.RLock())
        self.surum = 0
        self.ses = None
        self.dogal_ses = False
        self.okuma_bitti = threading.Event()
        self.okuma_sonucu = ""
        self.son_istek = 0.0
        self.pencere_yok = False
        self.gece = False
        self.uyanma = None
        self.kulak = None
        self.uyanma_kilidi = threading.Lock()
        self.dinleme_kilidi = threading.Lock()
        self.dinleme_engeli = set()
        self.sohbetler = self.sohbetleri_oku()
        self.aktif = None
        self.calisan = None
        self.hal = {"durum": "", "mesgul": False, "dusunuyor": False, "konusuyor": False, "kayitta": False,
                    "ses": "yok", "beyin": "yerel", "claude_hal": "bilinmiyor", "beyin_hazirlaniyor": False,
                    "kulak": {"yazi": "", "iniyor": False}, "claude_kurulu": bool(claude_bul()),
                    "robot": {"durum": "adres", "yazi": "Robot bağlı değil", "adres": ""}, "oda": "", "sesli": True, "okunan": None, "lamba": {}, "lamba_hazirlaniyor": False,
                    "hey": {"acik": not (UYANMA_DOSYASI.exists() and UYANMA_DOSYASI.read_text(encoding="utf-8") == "kapali"),
                            "hal": "kapali", "yazi": ""},
                    "dans": "yok", "gunluk": {}, "telefon": {}, "guc": {}}
        self.oda = None
        self.son_konusma = ("", "")
        self.konusma_no = self.no_sayaci = int(time.time()) % 10**6 * 1000
        self.konusma_yeri = "pc"
        self.son_beyin = ""
        self.son_duyamadim = -99.0
        self.kulak_secici = None
        self.telefon_anliyor = False
        self.telefon_zamanlayici, self.telefon_kilidi = None, threading.Lock()
        self.guc = Guc(degisti=self.gucu_goster)
        self.gunluk = Gunluk(lamba.komut, pc_sesi, yuz_degistir, lambda: json.loads(robota_sor("/durum") or "null"),
                             lamba_acik=lambda: lamba.acik, ad="")
        self.sehir_adayi = None
        self.gunlugu_goster()
        self.lamba_dansi = LambaDans(lamba)
        self.dans = Dans(yuz=self.dans_yuzu, lamba_oku=self.lamba_dansi.oku, lamba_geri=self.lamba_dansi.geri,
                         bitince=self.dans_bitti)
        self.dans_istendi = False
        self.uyaninca_durdu = False
        self.dans_kilidi = threading.Lock()
        lamba.once = self.lambayi_birak
        lamba.degisince = self.lambayi_goster
        self.lambayi_goster()
        self.islemler = {"sor": self.gonder, "konus": self.konus, "sus": self.sus, "yeni": self.yeni,
                         "lamba": self.lambayi_degistir, "lamba_bagla": self.lamba_bagla,
                         "okundu": self.okundu, "dogal_ses": self.dogal_ses_var,
                         "sohbet_ac": self.sohbet_ac, "sohbet_sil": self.sohbet_sil, "beyin": self.beyin_sec,
                         "baglan": self.baglan, "sesli": lambda d: self.degis(sesli=bool(d)),
                         "kisayol": lambda _: self.arkada(self.kisayol_yap),
                         "hey": self.hey_sec, "dans": self.dans_dugmesi, "gunluk": self.gunluk_kaydet,
                         "kapandi": lambda _: self.arkada(self.pencere_kapandi),
                         "telefon": lambda ne: self.telefon.iste(ne),
                         "guc": lambda ne: self.arkada(lambda: self.guc_yap(ne)), "acilis": self.acilisi_sec}
        self.telefon_isleri = {
            "dinle": lambda _, y: self.dinle(), "vazgec": lambda _, y: self.dinlemekten_vazgec(),
            "sus": lambda _, y: (True, self.sus() or ""), "sor": self.telefon_sorusu,
            "gunaydin": lambda _, y: self.telefon_sorusu("Günaydın", y),
            "iyigeceler": lambda _, y: self.telefon_sorusu("İyi geceler", y),
            "dans": self.telefon_dansi, "lamba": lambda d, y: self.telefon_lamba_ayari(d),
            "ses": lambda d, y: self.telefon_sesi(d), "medya": lambda d, y: medya_tusu(d if isinstance(d, str) else ""),
            "hey": lambda d, y: self.telefon_heyi(d), "sesli": lambda d, y: (True, self.degis(sesli=d is True) or ""),
            "beyin": lambda d, y: self.telefon_beyni(d), "yeni": lambda _, y: (True, self.yeni() or ""),
            "sohbet_ac": lambda d, y: self.telefon_sohbet_ac(d), "gunluk": lambda d, y: self.telefon_gunlugu(d),
            "guc": lambda d, y: self.telefon_gucu(d), "sessizlik": lambda d, y: self.telefon_sessizligi(d)}
        self.telefon = Telefon(self)

    def basla(self):
        if BEYIN_DOSYASI.exists() or not OPUS_DOSYASI.exists():
            self.degis(beyin="claude", claude_hal="bilinmiyor" if claude_bul() else "kurulu_degil")
            self.arkada(yerel_beyni_bosalt)
        self.arkada(self.claude_yokla)
        if not eksik_paketler():
            self.sesi_hazirla()
        if ADRES_DOSYASI.exists():
            self.baglan(ADRES_DOSYASI.read_text(encoding="utf-8"))
        if os.name == "nt" and not kisayol_guncel():
            self.arkada(self.kisayol_yap)
        self.arkada(self.odayi_izle)
        self.telefon.basla()
        self.arkada(self.acilisi_yokla)

    def pencere_kapandi(self):
        time.sleep(2)
        an = time.monotonic()
        self.degis()
        time.sleep(3)
        self.pencere_yok = self.son_istek < an
        if self.pencere_yok:
            self.heyi_ayarla()

    def kapan(self):
        self.dans_istendi = False
        if self.kulak_secici:
            self.kulak_secici.yaz(deneniyor=False)
        if self.uyanma:
            self.uyanma.dur()
        self.dans.dur(bekle=8)
        if self.gece and self.gunluk.is_parcasi:
            self.gunluk.is_parcasi.join(15)
        self.gunluk.iptal()

    def degis(self, **yeni):
        with self.kilit:
            self.hal.update(yeni)
            self.surum += 1
            self.kilit.notify_all()

    def bekle(self, bilinen, sure=25):
        with self.kilit:
            self.kilit.wait_for(lambda: self.surum != bilinen, sure)
            acik = self.sohbet_bul(self.aktif)
            return {**self.hal, "guc": {**self.hal["guc"], **self.guc.durum()}, "v": self.surum, "aktif": self.aktif, "calisan": self.calisan,
                    "mesajlar": list(acik["mesajlar"]) if acik else [],
                    "sohbetler": [{"id": x["id"], "baslik": x["baslik"]} for x in self.sohbetler]}

    def arkada(self, is_):
        threading.Thread(target=is_, daemon=True).start()

    def sohbetleri_oku(self):
        try:
            return json.loads(SOHBET_DOSYASI.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []

    def sohbetleri_yaz(self):
        gecici = SOHBET_DOSYASI.with_suffix(".tmp")
        gecici.write_text(json.dumps(self.sohbetler, ensure_ascii=False), encoding="utf-8")
        gecici.replace(SOHBET_DOSYASI)

    def sohbet_bul(self, kimlik):
        return next((x for x in self.sohbetler if x["id"] == kimlik), None)

    def yaz(self, sohbet, kim, metin, beyin=""):
        with self.kilit:
            sohbet["mesajlar"].append({"kim": kim, "metin": metin, **({"beyin": beyin} if beyin else {})})
            self.sohbetleri_yaz()
            self.degis()

    def sohbete_basla(self, soru):
        with self.kilit:
            sohbet = self.sohbet_bul(self.aktif)
            if sohbet is None:
                sohbet = {"id": secrets.token_hex(6), "baslik": " ".join(soru.split())[:60],
                          "mesajlar": [], "gecmis": []}
            else:
                self.sohbetler.remove(sohbet)
            self.sohbetler.insert(0, sohbet)
            self.aktif = self.calisan = sohbet["id"]
            self.yaz(sohbet, "sen", soru)
            return sohbet

    def yeni(self, _=None):
        self.aktif = None
        self.degis()

    def sohbet_ac(self, kimlik):
        if self.sohbet_bul(kimlik):
            self.aktif = kimlik
            self.degis()

    def sohbet_sil(self, kimlik):
        with self.kilit:
            self.sohbetler = [x for x in self.sohbetler if x["id"] != kimlik]
            if self.aktif == kimlik:
                self.aktif = None
            self.sohbetleri_yaz()
            self.degis()

    def mesgul_ol(self, durum=""):
        with self.kilit:
            if self.hal["mesgul"]:
                return False
            self.degis(mesgul=True, durum=durum)
            return True

    def bosal(self):
        self.calisan = None
        self.dinlemeye_don("is")
        self.degis(mesgul=False, dusunuyor=False, konusuyor=False, durum="")

    def gonder(self, soru):
        soru = str(soru or "").strip()
        if soru and not self.hal["kayitta"] and self.mesgul_ol():
            self.arkada(lambda: self.sor(soru))

    def sor(self, soru, kim="pc", yer="pc", haber=lambda cevap: None, no=None):
        global son_ifade
        sonra = None
        self.konusma_no = no or self.yeni_no()
        self.konusma_yeri = yer
        self.son_konusma, self.son_beyin = (soru, ""), ""
        try:
            self.dinlemeyi_kes("is")
            sohbet = self.sohbete_basla(soru)
            self.degis(dusunuyor=True, durum="")
            son_ifade = "normal"
            robota_sor("/yuz", ifade="dinliyor")
            kim, ek, beyin = "bilgi", "", ""
            dansta = self.dans.calisiyor
            try:
                cevap, sonra, ek = self.hazir_cevap(soru, kim)
                if cevap is None:
                    cevap = (claude_dusun if self.hal["beyin"] == "claude" else dusun)(sohbet["gecmis"], soru)
                    beyin, ek = getattr(cevap, "beyin", ""), getattr(cevap, "ek", "")
                    if self.hal["beyin"] == "claude" and self.hal["claude_hal"] != "hazir":
                        self.degis(claude_hal="hazir")
                if dansta and sonra is None and not self.dans.calisiyor and not dans_komut_bul(soru, True):
                    cevap += " Dansı da bıraktım."
                kim = "robot"
            except BeyinYok as hata:
                cevap = BEYIN_YOK[str(hata)]
                self.degis(claude_hal=str(hata), claude_kurulu=str(hata) != "kurulu_degil")
            except requests.ConnectionError:
                cevap = "Beynime ulaşamıyorum. Başlat menüsünden Ollama'yı açıp tekrar sor."
            except (requests.Timeout, subprocess.TimeoutExpired):
                cevap = "Çok uzun düşündüm, tekrar sorar mısın?"
            except Exception as hata:
                cevap = f"Bir hata oldu: {hata}"
                self.son_konusma = (soru, "Bir hata oldu. Ayrıntısı bilgisayardaki pencerede.")
            robota_sor("/yuz", ifade=son_ifade)
            self.son_konusma, self.son_beyin = (soru, self.son_konusma[1] or str(cevap)), beyin
            self.yaz(sohbet, kim, str(cevap), beyin)
            if ek:
                self.yaz(sohbet, "bilgi", ek)
            if yer == "telefon" and self.hal["sesli"]:
                self.telefon_sessizligi(5 + len(cevap) / 10)
            haber(self.son_konusma[1])
            self.degis(dusunuyor=False)
            if yer == "pc":
                self.konusarak_soyle(sohbet, cevap)
                self.guc.onay_tazele()
        finally:
            haber("Bir hata oldu, tekrar dener misin?")
            try:
                if sonra:
                    sonra()
            finally:
                self.bosal()

    def duyamadim(self):
        try:
            robota_sor("/yuz", ifade="normal")
            self.konusarak_soyle(None, DUYAMADIM)
        finally:
            self.bosal()
            self.degis(durum=DUYAMADIM)

    def hey_duyulmadi(self):
        an = time.monotonic()
        ilk, self.son_duyamadim = an - self.son_duyamadim > 30, an
        if not ilk or not self.mesgul_ol():
            self.degis(durum=DUYAMADIM)
            return
        self.dinlemeyi_kes("is")
        self.duyamadim()
        if self.uyanma and not self.hal["mesgul"] and not self.hal["kayitta"]:
            self.uyanma.hemen_dinle()

    def yeni_no(self):
        with self.kilit:
            self.no_sayaci += 1
            return self.no_sayaci

    def hazir_cevap(self, soru, kim="pc"):
        guc = self.guc.soz(soru, kim)
        if guc is not None:
            return guc, None, ""
        vardi = self.dans.calisiyor or self.dans_istendi or self.uyaninca_durdu
        self.uyaninca_durdu = False
        dans = dans_komut_bul(soru, vardi)
        if dans == "dur":
            self.dansi_durdur()
            return "Tamam, durdum." if vardi else "Şu an dans etmiyorum ki.", None, ""
        if dans:
            if self.dans.calisiyor:
                return "Zaten dans ediyorum!", None, ""
            self.dans_istendi, self.dans_sohbeti = True, self.calisan
            self.dansi_goster()
            if eksik_paketler(DANS_PAKETLERI):
                cevap = "Dans etmek için küçük bir parça kurmam lazım, bir iki dakika sürebilir. Hazır olunca başlıyorum!"
            else:
                cevap = random.choice(["Aç bakalım müziği, başlıyorum!", "Hadi dans edelim!", "Müzik benden sorulur, izle!"])
            return cevap, lambda: self.arkada(self.dansi_baslat), ""
        gunluk = gunluk_komut_bul(soru)
        if gunluk:
            self.dans_istendi = False
            self.lambayi_birak()
            self.gece = gunluk == "iyigeceler"
            cevap, sonra = self.gunluk.iyi_geceler() if self.gece else self.gunluk.gunaydin()
            havasiz = any(h.startswith("hava:") for h in self.gunluk.hatalar)
            return cevap, sonra, "Hava durumunu alamadım, internet olmayabilir." if havasiz else ""
        komutlar = komutlari_bul(soru)
        return komutlari_yap(komutlar) if komutlar else None, None, ""

    def konusarak_soyle(self, sohbet, cevap):
        if not self.hal["sesli"] or not (self.dogal_ses or self.ses):
            return
        if self.gece:
            if pc_sesi_kapali() and not sohbet:
                return
            if pc_sesi_kapali():
                self.yaz(sohbet, "bilgi", "Bilgisayarın sesi kapalı olduğu için sesli söylemedim. \"Sesi aç\" ya da "
                                          "\"günaydın\" deyince sesim geri gelir.")
                return
        self.degis(konusuyor=True, durum="Konuşuyor...")
        try:
            self.seslendir(cevap)
        except Exception as hata:
            if sohbet:
                self.yaz(sohbet, "bilgi", f"Sesimi çıkaramadım: {hata}")
        yanki = object()
        self.dinlemeyi_kes(yanki)
        threading.Timer(0.6, self.dinlemeye_don, [yanki]).start()

    def haber_ver(self, cumle, kim="robot"):
        sohbet = self.sohbet_bul(self.dans_sohbeti)
        if sohbet:
            self.yaz(sohbet, kim, cumle)
        else:
            self.degis(durum=cumle)
        son = time.monotonic() + 15
        while kim == "robot" and sohbet and time.monotonic() < son:
            if not self.hal["kayitta"] and self.hal["hey"]["hal"] not in ("soru", "anliyor") and self.mesgul_ol():
                try:
                    self.dinlemeyi_kes("is")
                    self.konusarak_soyle(sohbet, cumle)
                finally:
                    self.bosal()
                return
            time.sleep(0.3)

    def seslendir(self, metin):
        if self.dogal_ses:
            self.okuma_bitti.clear()
            self.okuma_sonucu = ""
            okunan = {"id": secrets.token_hex(6), "metin": okunacak_hale_getir(metin)}
            self.degis(okunan=okunan)
            self.okuma_bitti.wait(15 + len(metin) / 6)
            self.degis(okunan=None)
            if self.okuma_sonucu in ("tamam", "sus"):
                return
        if self.ses:
            self.ses.soyle(metin)

    def okundu(self, deger):
        okunan = self.hal["okunan"]
        if okunan and isinstance(deger, dict) and deger.get("id") == okunan["id"]:
            self.okuma_sonucu = "tamam" if deger.get("tamam") else "hata"
            self.okuma_bitti.set()

    def dogal_ses_var(self, var):
        self.dogal_ses = bool(var)

    def sus(self, _=None):
        if self.hal["okunan"]:
            self.okuma_sonucu = "sus"
            self.okuma_bitti.set()
        elif self.ses and self.hal["konusuyor"]:
            self.ses.sus()

    def sesi_hazirla(self):
        self.degis(ses="hazirlaniyor")
        self.arkada(self.ses_yukle)

    def ses_yukle(self):
        try:
            eksik = eksik_paketler()
            if eksik:
                self.degis(durum="Ses parçaları kuruluyor, birkaç dakika sürebilir...")
                paketleri_kur(eksik)
                importlib.invalidate_caches()
            self.degis(durum="Ses yükleniyor...")
            self.ses = Ses(lambda m: self.degis(durum=m))
        except Exception as hata:
            self.degis(ses="yok", durum=f"Sesimi hazırlayamadım: {hata}")
        else:
            self.degis(ses="hazir", durum="", kulak={"yazi": "Küçük model, işlemcide", "iniyor": False})
            self.heyi_ayarla()
            if hasattr(self.ses, "guclu_kulak") and not self.kulak_secici:
                self.kulak_secici = KulakSecici(self.ses, self.kulagi_goster)
                self.ses.guclu_birakildi = lambda: self.kulagi_goster("Küçük model, işlemcide. Ekran kartı dolu, sonraki açılışta yine denerim.")
                self.kulak_secici.hazirla()

    def kulagi_goster(self, yazi, iniyor=False):
        self.degis(kulak={"yazi": yazi, "iniyor": iniyor})

    def konus(self, _=None):
        with self.kilit:
            if self.hal["ses"] == "yok":
                self.sesi_hazirla()
            elif self.hal["kayitta"]:
                self.degis(kayitta=False)
                if self.mesgul_ol("Dediğini anlamaya çalışıyorum..."):
                    self.dinlemeyi_kes("is")
                    self.arkada(self.dinlediklerini_sor)
                self.dinlemeye_don("kayit")
            elif self.ses and not self.hal["mesgul"]:
                self.dinlemeyi_kes("kayit")
                try:
                    self.ses.kayda_basla()
                except Exception as hata:
                    self.dinlemeye_don("kayit")
                    self.degis(durum=f"Mikrofonu açamadım. Takılı mı, Windows izni var mı? ({hata})")
                    return
                self.degis(kayitta=True, durum="Dinliyorum... Bitince mikrofona tekrar bas.")
                self.arkada(lambda: robota_sor("/yuz", ifade="dinliyor"))

    def dinlediklerini_sor(self):
        try:
            soru, uyari = self.ses.yaziya_cevir(self.ses.kaydi_bitir()), ""
        except Exception as hata:
            soru, uyari = "", f"Dinlerken bir hata oldu: {hata}"
        if soru:
            self.sor(soru)
        elif not uyari:
            self.duyamadim()
        else:
            robota_sor("/yuz", ifade="normal")
            self.bosal()
            self.degis(durum=uyari)

    def dinlemeyi_kes(self, neden):
        with self.dinleme_kilidi:
            self.dinleme_engeli.add(neden)
            if self.uyanma:
                if neden in ("is", "kayit"):
                    self.uyanma.hemen = False
                self.uyanma.duraklat()

    def dinlemeye_don(self, neden):
        with self.dinleme_kilidi:
            self.dinleme_engeli.discard(neden)
            if self.uyanma and not self.dinleme_engeli:
                self.uyanma.devam()

    def heyi_goster(self, **yeni):
        with self.kilit:
            self.degis(hey={**self.hal["hey"], **yeni})

    def hey_sec(self, ac):
        ac = bool(ac)
        UYANMA_DOSYASI.write_text("acik" if ac else "kapali", encoding="utf-8")
        self.heyi_goster(acik=ac)
        with self.kilit:
            if ac and self.hal["ses"] == "yok":
                self.sesi_hazirla()
                return
        self.arkada(self.heyi_ayarla)

    def heyi_ayarla(self):
        with self.uyanma_kilidi:
            if self.kulak is None and self.hal["hey"]["acik"] and self.ses:
                self.heyi_goster(hal="hazirlaniyor", yazi="Hey Boby hazırlanıyor...")
                try:
                    self.kulak = hizli_kulak(SES_KLASORU, inecek=lambda: self.heyi_goster(
                        yazi="Hey Boby için kulak iniyor (145 MB, sadece ilk seferde)..."))
                    self.uyanmayi_kur()
                except Exception as hata:
                    self.heyi_goster(hal="hata", yazi=f"Hey Boby hazırlanamadı, internet olunca tekrar aç. ({str(hata)[:120]})")
                    return
            if self.kulak and self.hal["hey"]["acik"] and not self.pencere_yok:
                self.uyanma.basla()
            else:
                if self.uyanma:
                    self.uyanma.dur()
                self.heyi_goster(hal="kapali", yazi="")

    def uyanmayi_kur(self):
        with self.dinleme_kilidi:
            if self.uyanma is None:
                uyanma = Uyanma(lambda ses: self.kulak(ses) if self.kulak else "", self.soruyu_yaz, self.uyandi,
                                self.soru_duyuldu, self.hey_durumu)
                uyanma.duyulmadi = lambda: self.arkada(self.hey_duyulmadi)
                uyanma.en_uzun = lambda: DANS_SORU_SURESI if self.uyaninca_durdu else SORU_EN_UZUN
                if self.dinleme_engeli:
                    uyanma.duraklat()
                self.uyanma = uyanma

    def uyandi(self):
        self.uyaninca_durdu = durdu = self.dans.calisiyor
        if durdu:
            self.dansi_durdur()

        def bak():
            if durdu:
                self.dans.dur(bekle=1)
            robota_sor("/yuz", ifade="dinliyor")
        self.arkada(bak)

    def soruyu_yaz(self, ses):
        yazi = self.ses.yaziya_cevir(ses)
        return "Dur" if self.uyaninca_durdu and dur_sozu_mu(yazi) else yazi

    def soru_duyuldu(self, soru):
        self.gonder(soru)

    def hey_durumu(self, yazi):
        hal, onceki = self.uyanma.hal, self.hal["hey"]["hal"]
        self.heyi_goster(hal=hal, yazi=yazi)
        if hal in ("bekliyor", "kapali", "mikrofon_yok") and onceki in ("soru", "anliyor") and not self.hal["mesgul"]:
            self.uyaninca_durdu = False
            self.arkada(lambda: robota_sor("/yuz", ifade=son_ifade))

    dans_sohbeti = None

    def dans_yuzu(self, ifade):
        if self.hal["mesgul"] or self.hal["hey"]["hal"] in ("soru", "anliyor"):
            return
        if not robota_sor("/yuz", ifade=ifade):
            raise OSError("robot bagli degil")

    def dansi_goster(self):
        self.degis(dans="ediyor" if self.dans.calisiyor else "hazirlaniyor" if self.dans_istendi else "yok")

    def dans_dugmesi(self, basla):
        if basla:
            self.gonder("Dans et")
        else:
            self.arkada(self.dansi_durdur)

    def dansi_baslat(self):
        with self.dans_kilidi:
            if not self.dans_istendi or self.dans.calisiyor:
                return
            try:
                eksik = eksik_paketler(DANS_PAKETLERI)
                if eksik:
                    paketleri_kur(eksik)
                    importlib.invalidate_caches()
                self.gunluk.iptal()
                self.dans.lamba = self.lamba_dansi.renk if lamba.kayitlar else None
                if self.dans_istendi:
                    self.dans.basla()
            except Exception as hata:
                self.haber_ver(f"Dans edemedim: {hata}", "bilgi")
            finally:
                self.dans_istendi = False
                self.dansi_goster()

    def dansi_durdur(self, bekle=0):
        self.dans_istendi = False
        self.dans.dur(bekle)
        self.dansi_goster()

    def dans_bitti(self, neden, cumle):
        self.dansi_goster()
        if cumle:
            self.arkada(lambda: self.haber_ver(cumle))

    def gunlugu_goster(self, **ek):
        veri, hatalar = gunluk_oku()
        sehir = veri["sehir"] or {}
        self.degis(gunluk={"sehir": sehir.get("ad", ""), "bolge": sehir.get("bolge") or "", "dersler": dersleri_yaz(veri["dersler"]),
                           "mesaj": " ".join(hatalar), "bekliyor": False, "aday": "", "kayit": self.hal["gunluk"].get("kayit", 0), **ek})

    def gunluk_kaydet(self, bilgi):
        if self.hal["gunluk"].get("bekliyor"):
            return
        if not isinstance(bilgi, dict):
            self.sehir_adayi = None
            self.gunlugu_goster()
            return
        ad, program = " ".join(str(bilgi.get("sehir") or "").split())[:80], str(bilgi.get("dersler") or "")[:8000]
        self.degis(gunluk={**self.hal["gunluk"], "bekliyor": True, "mesaj": "Kaydediyorum..."})

        def yap():
            mesajlar, aday = [], ""
            try:
                dersler, hatalar = dersleri_ayikla(program)
                if hatalar:
                    mesajlar += ["Ders programını henüz kaydetmedim, şunları düzeltir misin?", *hatalar[:5]]
                else:
                    dersleri_kaydet(dersler)
                eski = gunluk_oku()[0]["sehir"]
                if not ad:
                    sehir_kaydet(None)
                elif self.sehir_adayi and self.sehir_adayi[0] == ad:
                    sehir_kaydet(self.sehir_adayi[1])
                elif not eski or gunluk_sade(ad) != gunluk_sade(eski["ad"]):
                    bulunan = sehir_bul(ad)
                    self.sehir_adayi = (ad, bulunan)
                    aday = ad
                    mesajlar.insert(0, f"Bulduğum yer: {bulunan['ad']} ({bulunan['bolge'] or 'bölge bilgisi yok'}). "
                                       "Doğruysa \"Evet, doğru\" düğmesine bas.")
            except (OSError, ValueError) as hata:
                mesajlar.append(str(hata))
            self.gunlugu_goster(mesaj="\n".join(mesajlar), aday=aday,
                                kayit=self.hal["gunluk"].get("kayit", 0) + (not mesajlar))
        self.arkada(yap)

    def claude_yokla(self):
        hal = claude_durumu()
        with self.kilit:
            if self.hal["beyin_hazirlaniyor"]:
                return
            ilk = hal == "hazir" and not OPUS_DOSYASI.exists()
            if ilk:
                self.opusu_sec()
            if ilk or hal != self.hal["claude_hal"]:
                self.degis(claude_hal=hal, claude_kurulu=hal != "kurulu_degil",
                           **({"beyin": "claude", "durum": "Artık Opus ile cevap veriyorum."} if ilk else {}))

    def opusu_sec(self):
        BEYIN_DOSYASI.write_text("claude", encoding="utf-8")
        OPUS_DOSYASI.write_text("secildi", encoding="utf-8")

    def beyin_sec(self, ad):
        if ad == "yerel":
            BEYIN_DOSYASI.unlink(missing_ok=True)
            OPUS_DOSYASI.write_text("secildi", encoding="utf-8")
            self.degis(beyin="yerel", durum="")
        elif ad == "claude" and not self.hal["beyin_hazirlaniyor"]:
            self.degis(beyin_hazirlaniyor=True)
            self.arkada(self.claude_hazirla)

    def claude_hazirla(self):
        try:
            if not claude_bul():
                self.degis(durum="Claude kuruluyor, birkaç dakika sürebilir...")
                claude_kur()
            self.degis(claude_kurulu=True, durum="Claude girişi kontrol ediliyor...")
            if not claude_girisli():
                self.degis(durum="Açılan tarayıcıda Pro hesabınla giriş yap...")
                claude_giris()
                if not claude_girisli():
                    raise RuntimeError("Giriş tamamlanmadı, menüden tekrar dene.")
            self.opusu_sec()
            self.degis(beyin="claude", claude_hal="hazir", durum="Artık Opus ile cevap veriyorum.")
            self.arkada(yerel_beyni_bosalt)
        except Exception as hata:
            self.degis(durum=f"Claude'a bağlanamadım: {hata}", claude_hal=claude_durumu())
        finally:
            self.degis(beyin_hazirlaniyor=False)

    def lambayi_goster(self):
        self.degis(lamba={"var": bool(lamba.kayitlar), "acik": lamba.acik, "durum": lamba.durum(),
                          "parlaklik": lamba.parlaklik, "renk": lamba.renk})

    def lambayi_birak(self):
        self.gunluk.iptal()
        self.dans.dur(bekle=5)
        self.dansi_goster()

    def lambayi_degistir(self, ac):
        def yap():
            sonuc = lamba_komutu("ac" if ac else "kapat")
            if lamba.acik is None:
                self.degis(durum=sonuc)
        self.arkada(yap)

    def lamba_bagla(self, bilgi):
        eposta, sifre = str(bilgi.get("eposta", "")).strip(), str(bilgi.get("sifre", ""))
        if not eposta or not sifre or self.hal["lamba_hazirlaniyor"]:
            return
        self.degis(lamba_hazirlaniyor=True, durum="Lamba aranıyor, ilk seferde bir iki dakika sürebilir...")

        def yap():
            try:
                self.lambayi_birak()
                lamba.bagla(eposta, sifre)
                durum = f"{lamba.kayitlar[0]['ad']} bağlandı. Işığı aç de bakalım!"
            except Exception as hata:
                durum = f"Lambayı bağlayamadım: {hata}"
            self.degis(lamba_hazirlaniyor=False, durum=durum)
        self.arkada(yap)

    def sira_al(self, sure=8):
        son = time.monotonic() + sure
        while not self.hal["kayitta"]:
            if self.mesgul_ol():
                return True
            if self.hal["konusuyor"]:
                self.sus()
            if time.monotonic() > son:
                break
            time.sleep(0.1)
        return False

    def dinle(self):
        if self.hal["ses"] != "hazir" or not self.ses:
            return False, ("Sesim hazırlanıyor, birazdan tekrar dene." if self.hal["ses"] == "hazirlaniyor" else
                           "Önce bilgisayardaki pencerede mikrofona basıp sesi kur.")
        if self.hal["kayitta"] or self.hal["hey"]["hal"] in ("soru", "anliyor"):
            return True, "Zaten dinliyorum."
        self.telefon_sessizligi(0)
        if not self.sira_al(4):
            return False, "Şu an bir soruyu düşünüyorum, birazdan tekrar dene."
        self.bosal()
        self.uyanmayi_kur()
        self.uyanma.hemen_dinle()
        son = time.monotonic() + 4
        while time.monotonic() < son:
            if self.uyanma.hal in ("soru", "anliyor") or self.hal["mesgul"]:
                return True, "Dinliyorum."
            if not self.uyanma.hemen and self.uyanma.hal in ("kapali", "mikrofon_yok"):
                break
            time.sleep(0.05)
        self.uyanma.vazgec()
        return False, "Mikrofonu açamadım. Bilgisayara takılı mı?"

    def dinlemekten_vazgec(self, _=None):
        if self.hal["kayitta"]:
            self.konus()
        elif self.uyanma:
            self.uyanma.vazgec()
        return True, ""

    def telefon_engeli(self, soru):
        if dans_komut_bul(soru) not in (None, "dur") and eksik_paketler(DANS_PAKETLERI):
            return "Dans için önce bilgisayardaki pencerede bir kez Dans et'e bas, küçük bir parça kurulacak."
        return ""

    def telefon_metni(self, soru):
        return " ".join(soru.split()) if isinstance(soru, str) else ""

    def telefon_baslat(self, soru, yer, haber=lambda cevap: None):
        no = self.yeni_no()
        self.arkada(lambda: self.sor(soru, "telefon", yer, haber, no))
        return no

    def telefon_sorusu(self, soru, yer="telefon"):
        soru = self.telefon_metni(soru)
        if not soru or len(soru) > TELEFON_SORU:
            return False, "Soru boş." if not soru else "Bu soru çok uzun."
        engel = self.telefon_engeli(soru)
        if engel:
            return False, engel
        if not self.sira_al():
            return False, "Şu an başka bir işim var, birazdan tekrar dene."
        return True, {"no": self.telefon_baslat(soru, yer)}

    def telefon_konusmasi(self, ses, yer="telefon"):
        if self.hal["ses"] != "hazir" or not self.ses:
            return False, ("Sesim hazırlanıyor, birazdan tekrar dene." if self.hal["ses"] == "hazirlaniyor" else
                           "Önce bilgisayardaki pencerede mikrofona basıp sesi kur.")
        if not self.sira_al():
            return False, "Şu an başka bir işim var, birazdan tekrar dene."
        soru, uyari = "", DUYAMADIM
        try:
            self.dinlemeyi_kes("is")
            self.telefon_anliyor = True
            self.degis(durum="Telefondan geleni anlamaya çalışıyorum...")
            soru = self.telefon_metni(self.ses.yaziya_cevir(ses))
            kalan = cagri_ayir(soru)
            soru = (soru if kalan is None else kalan)[:TELEFON_SORU]
            uyari = self.telefon_engeli(soru) if soru else uyari
        except Exception as hata:
            soru, uyari = "", "Sesi yazıya çeviremedim, tekrar dener misin?"
            self.degis(durum=f"Telefondan gelen sesi çeviremedim: {hata}")
        finally:
            self.telefon_anliyor = False
        if uyari == DUYAMADIM and yer == "pc":
            self.arkada(self.duyamadim)
            return False, uyari
        if not soru or uyari:
            self.bosal()
            self.arkada(lambda: robota_sor("/yuz", ifade=son_ifade))
            return False, {"mesaj": uyari, "oku": self.hal["sesli"] and yer == "telefon"}
        self.degis(durum="")
        return True, {"no": self.telefon_baslat(soru, yer), "soru": soru}

    def telefon_sor(self, soru):
        soru = self.telefon_metni(soru)
        if not soru:
            return "Soruyu duyamadım, tekrar dener misin?"
        if len(soru) > TELEFON_SORU:
            return "Bu soru çok uzun, biraz kısaltır mısın?"
        engel = self.telefon_engeli(soru)
        if engel:
            return engel
        if not self.sira_al():
            return "Şu an başka bir işim var, birazdan tekrar sorar mısın?"
        kutu = queue.Queue()
        self.telefon_baslat(soru, "telefon", kutu.put)
        try:
            return okunacak_hale_getir(kutu.get(timeout=TELEFON_CEVAP_SURESI))
        except queue.Empty:
            return "Hâlâ düşünüyorum. Cevabı telefondaki Boby sayfasında göreceksin."

    def telefon_sessizligi(self, saniye):
        if isinstance(saniye, bool) or not isinstance(saniye, (int, float)):
            return False, "Süre anlaşılmadı."
        with self.telefon_kilidi:
            if self.telefon_zamanlayici:
                self.telefon_zamanlayici.cancel()
            self.telefon_zamanlayici = None
            if saniye > 0:
                self.dinlemeyi_kes("telefon")
                self.telefon_zamanlayici = threading.Timer(min(saniye, 90), self.dinlemeye_don, ["telefon"])
                self.telefon_zamanlayici.daemon = True
                self.telefon_zamanlayici.start()
            else:
                self.dinlemeye_don("telefon")
                self.guc.onay_tazele()
        return True, ""

    def telefon_beyni(self, ad):
        if ad == "claude":
            if self.hal["beyin_hazirlaniyor"]:
                return False, "Bilgisayarda Claude hazırlanıyor."
            try:
                hazir = bool(claude_bul()) and claude_girisli()
            except (OSError, subprocess.TimeoutExpired):
                hazir = False
            if not hazir and self.hal["beyin"] == "claude":
                return False, BEYIN_YOK["giris_yok" if claude_bul() else "kurulu_degil"]
            if not hazir:
                return False, "Claude'a önce bilgisayardaki pencereden giriş yapman lazım."
            self.opusu_sec()
            self.degis(beyin="claude", claude_hal="hazir", durum="")
            self.arkada(yerel_beyni_bosalt)
        elif ad == "yerel":
            self.beyin_sec("yerel")
        else:
            return False, "Böyle bir beyin yok."
        return True, ""

    def telefon_sohbetleri(self):
        with self.kilit:
            return {"aktif": self.aktif, "liste": [{"id": x["id"], "baslik": x["baslik"]} for x in self.sohbetler]}

    def telefon_sohbeti(self, kimlik):
        with self.kilit:
            sohbet = self.sohbet_bul(kimlik)
            return sohbet and {"id": sohbet["id"], "baslik": sohbet["baslik"], "mesajlar": sohbet["mesajlar"][-200:]}

    def telefon_sohbet_ac(self, kimlik):
        if not isinstance(kimlik, str) or not self.sohbet_bul(kimlik):
            return False, "Bu sohbet artık yok."
        self.sohbet_ac(kimlik)
        return True, ""

    def telefon_gunlugu(self, bilgi):
        if bilgi is not None and not (isinstance(bilgi, dict) and isinstance(bilgi.get("sehir"), str) and
                                      isinstance(bilgi.get("dersler"), str)):
            return False, "Bunu anlayamadım."
        self.gunluk_kaydet(bilgi)
        return True, ""

    def gucu_goster(self):
        self.degis()

    def guc_yap(self, ad):
        cevap = self.guc.komut(ad if isinstance(ad, str) else "")
        self.gucu_goster()
        if not self.hal["mesgul"]:
            self.degis(durum=cevap)
        return cevap

    def telefon_gucu(self, ad):
        cevap = self.guc_yap(ad)
        tamam = cevap.startswith("Tamam")
        return tamam, "" if tamam and ad != "kilitle" else cevap

    def acilisi_yokla(self):
        try:
            acilista_tazele()
            acik = acilista_baslar_mi()
        except Exception:
            acik = False
        self.degis(guc={"acilis": acik})

    def acilisi_sec(self, ac):
        def yap():
            try:
                mesaj = acilista_baslat(ac is True)
            except Exception as hata:
                mesaj = f"Ayarlayamadım: {hata}"
            self.degis(durum=mesaj, guc={"acilis": acilista_baslar_mi()})
        self.arkada(yap)

    def telefon_dansi(self, basla, yer="telefon"):
        if not basla:
            self.dansi_durdur()
            return True, ""
        return self.telefon_sorusu("Dans et", yer)

    def telefon_lamba_ayari(self, komut):
        if not isinstance(komut, str) or not lamba.kayitlar:
            return False, "Lamba henüz bağlı değil, önce bilgisayardan bağla."
        cevap = lamba_komutu(komut)
        return (False, cevap) if lamba.acik is None else (True, "")

    def telefon_lambasi(self):
        if not lamba.kayitlar:
            return "Lamba henüz bağlı değil, önce bilgisayardan bağla."
        if lamba.acik is None or time.monotonic() - lamba.okundu > 5:
            lamba.oku()
        if lamba.acik is None:
            return "Lambaya ulaşamadım. Duvar anahtarı kapalı olabilir."
        return lamba_komutu("kapat" if lamba.acik else "ac")

    def telefon_sesi(self, komut):
        cevap = pc_sesi(komut if isinstance(komut, str) else "")
        self.degis()
        return (True, "") if pc_sesi_oku() else (False, cevap)

    def telefon_heyi(self, ac):
        if self.hal["ses"] != "hazir":
            return False, "Önce bilgisayardaki pencerede ses hazır olmalı."
        self.hey_sec(ac is True)
        return True, ""

    def telefon_hali(self, bilinen):
        with self.kilit:
            self.kilit.wait_for(lambda: self.surum != bilinen, TELEFON_BEKLE)
            h, surum, (soru, cevap) = self.hal, self.surum, self.son_konusma
            beyin = self.son_beyin
            no, yer, acik = self.konusma_no, self.konusma_yeri, self.sohbet_bul(self.aktif)
        hey = h["hey"]["hal"]
        durum = ("dinliyor" if h["kayitta"] or hey == "soru" else "anliyor" if hey == "anliyor" or self.telefon_anliyor else
                 "konusuyor" if h["konusuyor"] else "dusunuyor" if h["dusunuyor"] else "mesgul" if h["mesgul"] else
                 "dans" if h["dans"] == "ediyor" else "uykuda" if self.gece else "hazir")
        ses = pc_sesi_oku()
        return {"v": surum, "durum": durum, "soru": soru, "cevap": cevap, "no": no,
                "okunacak": okunacak_hale_getir(cevap) if yer == "telefon" and h["sesli"] else "", "oda": self.oda,
                "temiz": okunacak_hale_getir(cevap), "cevaplayan": beyin, "claude_hal": h["claude_hal"], "kulak": h["kulak"]["yazi"],
                "robot": h["robot"]["durum"] == "bagli", "dans": h["dans"], "dans_hazir": not eksik_paketler(DANS_PAKETLERI),
                "lamba": {ad: h["lamba"].get(ad) for ad in ("var", "acik", "parlaklik", "renk")},
                "ses": {"yuzde": ses[0], "kapali": ses[1]} if ses else None, "ses_hazir": h["ses"] == "hazir",
                "hey": {"acik": h["hey"]["acik"], "hal": hey}, "sesli": h["sesli"], "beyin": h["beyin"],
                "beyin_hazirlaniyor": h["beyin_hazirlaniyor"], "claude": h["claude_kurulu"],
                "sohbet": acik["baslik"] if acik else "", "sehir": h["gunluk"].get("sehir", ""),
                "guc": self.guc.durum(), "ac": ac_adresi(ROBOT_ADRES)}

    def robot_yaz(self, durum, yazi, adres):
        self.degis(robot={"durum": durum, "yazi": yazi, "adres": adres})

    def baglan(self, adres):
        adres = str(adres or "").strip()
        if not adres:
            return
        self.robot_yaz("bekle", "Robota bağlanıyor...", adres)

        def dene():
            oldu = robota_baglan(adres)
            self.robot_yaz(*(("bagli", "Robot bağlı") if oldu else ("yok", "Robot bulunamadı")), adres)
            self.odayi_oku()
        self.arkada(dene)

    def odayi_oku(self):
        cevap = robota_sor("/durum")
        self.oda = None
        try:
            veri = json.loads(cevap or "")
            oda = f"Oda {veri['sicaklik']:.1f} °C, nem %{veri['nem']:.0f}".replace(".", ",") if veri["sensor"] else ""
            self.oda = (float(veri["sicaklik"]), float(veri["nem"])) if oda else None
        except (ValueError, KeyError, TypeError):
            oda = ""
        if oda != self.hal["oda"]:
            self.degis(oda=oda)
        robot = self.hal["robot"]
        if ROBOT_ADRES and robot["durum"] in ("bagli", "yok"):
            yeni = ("bagli", "Robot bağlı") if cevap else ("yok", "Robot cevap vermiyor")
            if yeni[0] != robot["durum"]:
                self.robot_yaz(*yeni, robot["adres"])

    def odayi_izle(self):
        while True:
            if not self.dans.calisiyor:
                lamba.oku()
            time.sleep(60)
            self.odayi_oku()
            if self.hal["beyin"] == "claude" and self.hal["claude_hal"] != "hazir":
                self.claude_yokla()

    def kisayol_yap(self):
        if os.name != "nt":
            return
        try:
            kisayol_olustur()
            self.degis(durum=f"Masaüstüne kısayol koydum, {KISAYOL_TUSU} ile de açılırım.")
        except Exception as hata:
            self.degis(durum=f"Kısayolu oluşturamadım: {hata}")


def penceresiz_python():
    yol = Path(sys.executable).with_name("pythonw.exe")
    return str(yol if yol.exists() else sys.executable)


def kisayol_guncel():
    return KISAYOL_KAYDI.exists() and KISAYOL_KAYDI.read_text(encoding="utf-8") == str(Path(__file__).resolve())


def kisayol_olustur():
    IKON_DOSYASI.write_bytes(zlib.decompress(base64.b64decode(LOGO_ICO)))
    komut = ("$ErrorActionPreference = 'Stop'; $q = [char]34; "
             "$yol = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Boby.lnk'; "
             "$w = New-Object -ComObject WScript.Shell; $k = $w.CreateShortcut($yol); "
             "$k.TargetPath = $env:ROBOT_PY; $k.Arguments = $q + $env:ROBOT_KOD + $q; "
             "$k.WorkingDirectory = $env:ROBOT_KLASOR; $k.IconLocation = $env:ROBOT_IKON + ',0'; "
             "$k.Hotkey = $env:ROBOT_TUS; "
             "$e = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Robot.lnk'; "
             "if ((Test-Path -LiteralPath $e) -and ($w.CreateShortcut($e).Arguments -match "
             "'[\\\\/]robot\\d*( \\(\\d+\\))?\\.pyw?')) { Remove-Item -LiteralPath $e }; $k.Save()")
    c = subprocess.run(["powershell", "-NoProfile", "-Command", komut], capture_output=True, text=True,
                       errors="replace", timeout=60, creationflags=PENCERESIZ,
                       env={**os.environ, "ROBOT_PY": penceresiz_python(), "ROBOT_KOD": str(Path(__file__).resolve()),
                            "ROBOT_KLASOR": str(KLASOR), "ROBOT_IKON": str(IKON_DOSYASI), "ROBOT_TUS": KISAYOL_TUSU})
    if c.returncode != 0:
        raise RuntimeError(c.stderr.strip()[:200] or "PowerShell hatası")
    KISAYOL_KAYDI.write_text(str(Path(__file__).resolve()), encoding="utf-8")


LOGO_PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAQAAAAEACAYAAABccqhmAACEnUlEQVR42u29aZRl2VUe+O1zX0ROVZk1qFSDJBeTVBooSUiAEBZtQCBhIYztFq"
    "ht2tBMXg3Gs9vG3e3utr1suRubZdy9TLttzPKAjcFgDEIgtTHNEpYQEpoFAolJU0lIyqpKcorMd8/uH/cMe5+zz7n3vYjMjJDirYrKiDfcd++5"
    "Z0/f/vbehKP/oOIHAMbwL+P4cfw4mD0GAIPYV/LnyF/YUTtnF/714af1cE9+8pPv6B/uLIALxt9zz58Vr7Wetx7Te86eBS5caJyReK33vrnP3o"
    "jHzTmfpevc+3fuPs89Pz0+9KEPPTa3x8IPh/fxsQK4Mec5WAL/5Cc/+RQRPXD9unvqasVP9R4PAO5hwA/OuTuY8ZB1yUT2Ujg3/eV9/F2/MX/O"
    "fp6Zwu+s3qO/r172/HmA1Jt7x4nH4pt4O7nxvQzmZZ+ZrhHi/ayOV7+unTn78+3n4yPeU+/t75vOjdTniPDrzHiMmUeA38WMjzDT+3Z2/PuY+S"
    "Mf+tCHrjQUwngUlAEdNaG/6667zu7unv5i59znE+FhZvoCAPcR4RSRAxGBww6Qm2G6wZQ2W08glwt5+Zq9nL3X4vcQ9V5j8zv7S8cHdHu5EPaZ"
    "dych7H+OmdO9ygKoXy8Vhjyf6fO1EmEuFUVcu3wc76fnSyXQut78/dPz3nsw4wqAjxLxm5nxLu/9W65du/yG8+fPXzhKyuAwKoC4aOv4xAMPPP"
    "AUZvcSwL2EiF9A5B6MVpL1nYsuGIXXKewzYflLYdpM+K3na6tdPs8d5dC/BZOQoKsgrOPn79+H6JuWeLlSkEK+/evt768/N68c5jwPw3Ng5vhE"
    "0koxBIXch8z+d4noTd7jdUTr133kIx/5oDjOakHI+mmtAAYhxLj33nufCOx8zTDQy5jxYufcOXFHGMBIRMQMF+4B2dZ2usG2IJHhJexPKWjBo6"
    "bAc9ZMDWFun7N0qaMlk8JKN/iu2vLKM++fM4AxhLAUix1eZAvfPh9beVjhhQxjasVjPM/h+733YCIMk9VJXsLjAH4O4Nd4f/2nPvaxj/2eMHCE"
    "DFR/2iuAQYInT3rSk54zjvTNAL5uGIYHxOYZ9QK23fBaALmI/WlRjN567zK3v/1+W/i1QpIv681oKYcqbu3E4zdSGSwRcppRFjzjKcjPS8ElIa"
    "Cs1jlb/mVYQU9p5ef1ecRDA/Dh+EO8x96PH2HGjw4D/+CHP/zhdxRg9vjpqgCUJrz//ie/FKBvZ8bLhsGdmlwqDotDjiieaxaAeXeZDOFvPV+D"
    "aZaAa49hE7dexqG2cpiP82sAcz48OEjgb4ki4FklxDyvAFquv1YgrO6lFvRNFMAckCjDBE73ylAApX/iwzkMRIRx9FeI8BqA/+kjj3zotZbn++"
    "mgAJTmu//+p7yEGX+JCC8V8eA6LAz1Y+taoGuvgAwXv/28FLIIHi2z/tkCtd7fE37tuSwT/lopLbudLeGc9xzmgL15y7osLJh3+XsCvMzlbyuY"
    "HFbUGY8WLmFfs/IMRgArAXy+lgjf+8gjH3yd5Ql/qiqAIQr+3Xff//TVavhu5+ibiAjeeyYiHz2DFviVta+26Da4xw1Bp0aGwIrhuRL0SSlg0f"
    "PSAtXLXcfwPXDPPrf+rdwvHiDXqC/Y1BU2S3H0lIAdChyUAkAH+NNYwJynM68AFK7DzOwBOOccMTO853+xXo9/75OffOS9pYzcLIG82cK/e999"
    "T/lu5+ifDIP7Ymb2zOyJyEl01XanSQnwMgtpufNkHH8ZwGcpjO0xAZq1/PFz8rvtFObc+7a0ENS6xvKHq8/o97JxbNu7mvOUbE/FWgepXMvndf"
    "gklapUsnJ/SL6AHYaVz1NxfFDY5xTD22FwnzcM9Mrbbju3e/HihTcJ75c/VRRAoNbA33PPA1989uy5H3LOfRMRn2HmNUADEdwSNzvfxG2VAnVj"
    "/FLYWiCh/P7W8/OYADoov97sS1OAxWabcfjkWtAih7BWBMsUyPw52Mdup0hpA5yEGve2911ScLmpYFvKSV8Xm9cy7XnQJAO43Tn35WfO3P7iU6"
    "due+/ly7//AREq81FWADGuwX33Pfl/IaJ/7hx9Rrhokt+/RKj1ItuKQv9uo/n2RiZjM5CJ0lub2E7pYQbtp2ZMP+fRZOVAC4SeFgh863VaqAgI"
    "80So2hMg0mGahf43BKjrsUhMJHIx9PNkeBRchHJtZTG59uXac9NjlNcXPb/w/S7EBiMRPQjgG2+//RxdvHjhF8IBb6g3QDdY+Me77nrSk3d2+J"
    "86N3zVFP5gBGjoW8l+TN+ypKWw20oFzfjfUhb1ObYwgZayaFl97oKIdliwlOxzkEzAZdmAzYG/km3XAtyoQRjaJv8vj9GK+TUXY/uY38I09LXV"
    "68BBNgjM/mevX8e3nz//4Q/dSFxguEFKZQAw3nPPfV+1WtF/dG54nvd+nFJ55Obdr2WWurSkFsrfCwv68X8fE+i5/tniUNNtt7IYS4S/dEF1rI"
    "2uOy/XSMbpOmbvWdi+lZ+jPLc8gRyjl1gCKSB1me2yrp+bHl0d82+i+HhReDP3/eLv6A14Ivc05/zX3377mV+7ePHi+26Ut+5ugPA7AON99z3w"
    "ncOw+hki9+RJ+Gmw7xrNWBQ0NPoyp6b8XM917IGBm6TZ7HPNpKRebNsS/h7YGLMi1rkvF+62kqg/s1TIDxZPaHuNtMhLaWdNlgjrpsrGul6t3O"
    "q15fjSwOxHIvdkYPUz9933wHcGD8AdtFs3HLDwEwD/xCfe/z1Ew98JlN0YxxjpNmqk+fqxcw8A2wz9Zyyj/dIstfcgnl8u/GiGNvNA4HaZgGWb"
    "v6csqIjRqSGgdcyv9wMVGIFlucs4PmZbSqHrx/zLswHUyCrIbAA1DUVjzzlgipmJ3FefPn3mtkuXLr72oI32cAOE/x87N/z5kOaggHY2wboyFm"
    "6DPtRAy6m56VrovwRilnkBtFgp6NCiBfzYwGZP+O36gqVZADIAwSU/QDsNulQJ0AaKhjphVd9DW/p989dAJgi9PBtAptJuEa9mPJB4971zw4vO"
    "nDlz76VLF199kEpguAHC/x3e+zURrfIF2Oh5CzxrZwVaC74Z+m8VBFmCbuX9+8+T0PhtC9j3bGAcb06o51/fznPsK4H5HgfUDMuWofgWVsQNJb"
    "7EDV+KI/CMt1ZmA2pl0Qo9tWdjezDFZ0NYzWsi94LTp287UCUw3Bjhx6oWomUa3Qbh5uv4S1DOEsDtFMBy9z+78S3ltfnzteWn6lrs1zfPAszX"
    "ISx19+fj9WWpziU4T59+PW9ceGZ/WLgGzWBAVIQq83wD/ZwZ/jpmXjt3sEpg2KfwDwDGSfjdd3jPSvj7woKOsFBF851zn+di6ZYw1am0bTEB6g"
    "J8PeCvny7cDBBs5fDn0H/r9aWKYK65is6/80Kl0Yr562PYrMB2zL8sFNkkm7BMsdqeDS0IbZKidMwolcAK++AJDPtUHuMTn3j/9zjn/rz3vAaw"
    "aqXL7BCAmje+L8CteJs6SDMdmPtvubZLYvyWl9MiO22GCbSLluaU3PJ4GYvWepPjt70s7uIx+h7Q7DXU3iTMmH+Zw8vd9bBARSuLpIlONvhoHC"
    "N4AsMLBDC4NVlo2I/w33PPA9/hnPs7gdk35PtC3dinD/y0yT6t/P98VoC6m7S9eclUAMuyFPrz29Uu2M/3Sp6tjIBmDc4Bgloo+rUFLXeW1bE0"
    "ak6mwJQCks+XTSWuLSmb59eK+du1AdRA8TGDL2ynVHrXMwOuhloC96LTp8/83uXLF395WyUwbC/8932Vc+7fhlRFqtdvV73NI79tT8FKGdJWln"
    "4T67UJ+t/7noMoaGrTb9kMg3rhwPL4em6tWi4sNa7JbsXW501YlnSpl0EN5WRnA+x04FKOwVJvpwYCe55GA/ROb3DOvfz06TNvunw5kYU2OslN"
    "QQQHYLz77qc8QEQ/EMobIdF+Wyh4FhHVAAoK60DNtlh1M8n2Jmq1nCo3lezcUysaXuTKt4C43ibrgXDtJiQ95bAt+o+uUPfc6vo1LmJg7ljM2k"
    "VuX4eV528LrJ1VmCN4ZSHs8wGW8i6WyibDaksm999kcHmSGKIfuPvuux9AJgvdEAUQ79BANP4AkXtgqm2eqL02v92+6Ha5J3U0/jKEt/Xd873y"
    "StS2x+ii2fOzlNly67YU1YaBCbTX3a64W0IgogVKYJNswrL3W9fTpnBz5zhshAHUZZu2jiVrAOowYc5bIJTNTHNoWxur+vyqk3KBNvwA0e4PxD"
    "B8E62/SQgwABif8IT7/pdhoG8LpbyrJdZoCWIuiz76rnU/1rddOywEAG2AKluL/aL/tOH1lICgtLQ9TGA+C2ADrUuEeB47WcagW1Jn34rJl6Lx"
    "vcpHnlXum1nsEmNoK7FtMYSG5+KYeT0M7mlnzpzxly5d/PlNQoGlmsIB8Hfffd/nO0f/ZUr1xbPsx/Dt/nfLgLR22ezS9l+bN/6c68+3RHG10o"
    "etKsVlBCEd889da9wk7V6E3PWc2m3B9XvK53Uf/gzwyd58ssmnbLMVQ766355VSWdZaDbPtdcRSJYD65Zgco246kJcftY+l7negdZ5W9WI7etj"
    "Zg7LuR4G/oMf/ehH3xJl9iBCgLBDHjzpHH0/Ee3Gvo1LGlHkcoAlwl8Lad/FxiI3fT62ZQNl51k3ug/iWC4bG9fEhsvXwy6owATmQFE2sihz+p"
    "+U9bYtIzWnGOXvtF3mrKipeJ47YVPpNpMJqC2LyZdaYjYN1xIPyDqerAnoz4Ogjc6bCMQMOEe740jfDzx4cqmBX6IAHAB/zz3X/qJz9PnMvM78"
    "/lKLzjsUWXuyYVWXWqglCoEXxc/leWynVMi0OJvmxm0F2hbynvBbBTTbtQqnWfyhLxC0aENrBciF4qNOTM7md9q9/noKtg5ByjZhOs5fhj+0sA"
    "je6ma0O0QRkZuIePT599xz7S8G6+/2qwCC6//AQwD/ldDQcOgDZ7RIcCy02KqvXoauzqPo7TBkKTDYqx6cVzYlGl6edxkr2u76Ei4DbUX6mV9f"
    "buAM3BB63kKRt3kFS+SllWHJ3Z0Pal1qfoK0+m1ltaz0fbssAmMqI2YP8F+ZZHZeCbglV0rkv9s5d1fI+dEmysuOj2jxBUu3rm1RWp11TdBkw+"
    "xCW8u34uP2jaYmKFS6/3Nr3I4l5611ycCL4cG2jUR1z4Rl4JlFydZAIBeezCYU623bkVM3K9Dy0ErPs033ba/F0qzKTKqTAGbn3F1E/ruXaF43"
    "h/rfffe9X05E3+A9jzHlV5IqlsWUB+fa97S5VYW1ybisXl64rTTamMLcxqwpztz1oDQfwMIEeAYTIJQ98frvLy1p6flYXXetbICl4DbLi9trx7"
    "PGoYV9zOfxaQujhW5VYGtfbT/JqeKFuNCA5xvuvvveL8fEDRi2UQAMgJyjv05EO9v4TZtalKUglT2Agk0gy54BtwQkotlz6aHjraxFmetf5onw"
    "LPA0Bwj2gNdagGgLT6AVCpQxryWwbKwJdZRRFBruAIXzgtsvKEIXEFy2x2mxR2ThCrYn0gYq9YxM2iGiv46ZKa6uY/35rrvu+UqAXhxj/9rVo0"
    "5c1NNsmwgTbeTqzmEKy5UQb6GwWtfTbnLa2gjtvvf19fUrGWmh8NfrXgK7GsSqhbRMifXINNnd35RbvwwLqgd7Lvf2NqMb90egLWUILmcU9rJO"
    "6e+B2XsievEkw7kr11IFwAB4GIbvnGZzhdu6cey/OSh3MG7QvFLQN5kWKBZeENO3Ac5WHnpZ7EczmIMNRkYF3Ku6nF9DNgDGOUtFXYBwM8sLWJ"
    "yDVuelzfceb6zcl89m7Fv2OU9oeWjClvFiIiLnhu9sxlANBeAA8J13PvFhZnwFs6+0R1tAljZl4IWCvIlg7+ezSyzDss3WVmSb039btQt97KNf"
    "e1AzCnsu/CYo9HzMbpNbWo0z9nsvl9GWW0r5IKYrL/WIWu7+Mmyg+YZhkl36ijvvfOLD4Y1uiQKgyfrTNzrnzjC32EQH23O+x78/2Ad1Y+wlrt"
    "bmiocWWhpevDna39NX1HpDZsJPiwZbjiavY1DqekObKJCDTV3euMeSlJ9lHPqFRwzso7txXdtAAOCdozPDQN/YstDO2EHj6dNPuJ+ZvoHZQzb1"
    "3HaTL4/raaMN0/9uXqBwNsEFeOHm4I0AtE0yFJus/9wwz/mS1IOz7JushaTZbrcPNv1ML5beTpFtgxlZ71m+L5qy5yYZpm94whOecD+mjAD1FM"
    "AAAKdPDy8bBro/WH/aBiSrAcP9L84B6e+FColmXfH2c8uV3iZe1bLCkiXrHEdUcxL+Oi3Xs+xUKYVlGZ/5EHGTpqkHs5doH4LMW4QKmxQELVV0"
    "zfUnZngiuh8YXiZlvKUAgrtPL59ABPDSfHa5yduWrecpbE8Y2hQD6MV5m1j8ZeSgfgjQstStXgd2Sk3z6FtsQB1qWZ2C6uPWYNUyYGppDtyOmb"
    "evytss68FbKJBNm6ssp2IvyV70vsO4LgaIg0wLGa8VAAHwd91115MA/jJmJma4tltJWwlI3xXeNgRYqmkJcwqtX/1mNytZphyXxYnLY8ZlXlmL"
    "iRmVXM6nc/PcSr6Fzb+v5+jV2QJevPmtjEadPdjWYOzPa1jSNyDujxpwPWgMoFVpKBuJegL4yybZ1l69K91/51Z/mMidY67jBTs+68eg9Y3qYQ"
    "BLhKfV328paHdwMbm1CdtgmG0FeilH3cmWKze+ZLSVisCuSuMFMb+NoGtOgPU9yyoxyy7B8rOtlnLL8aW6yKuVgpXXxDcAfy73Qo9J2hocsn0t"
    "TLo3xIzROXfOudUfLsMAV7r/zO4lc1pyExd5v5p5mfvOCzcNNYRjDoy0j9fioVshQIu+vKzceX4y7aRsqWvJLepwD8zcLzBZdr5pn39Z0sumkt"
    "2UY98G1rZJEc4Dl9Y6lG3lWmtdyxR1PB+a2dNoKPAk275UAATAnzt37g4ifmE4oFvmEi7BAOYR+l7MVmo2W2vPs8+WuHxt5VZX6OWGFvMC3Gs0"
    "YYUpLf5EfxY9o8WH10qNu+fbsp5lMwx5TjWYqKnPZcntJgLcD93qis1aaErFZ3sKB4MDbe5KtDyAZYZ0EZvUBcX6wnPnzt0hwwCpALCzc+qFRP"
    "RkZrmymzQu4K3d6ZYLby8OLwbgWl5Lz7ouVSKtEKXVDsq6jmWsw5aW50Xxc473I/pPKp7PGEAvPNgszbppvC89spJm3O64U+I3WQHW95cX3E9u"
    "YlKtCs9lpKFtgEbbkLQ8BWu/kXI3mQF68s7OqRfKDzrtCfjnhc021lYFs+CZLVCbcAb201iDTIyi39YKZj/6NgOvpaRqNN6uBCODp26VCOsKwW"
    "zBdKxnYxDcwTU0YCS7CvU3saV8CNuj9UuAr2XAaQuj6Atp2e23tb+4q0B6hm/u3LdvzkIL8Csy5IDGSSH450mZdzr+x8MkuvtvksNvv5cX3PhW"
    "/Gqlk1rcc15g7XuTbtvxch955oU9ASylsL1l14qLF4CTS63xEuHnRZt12TXJPbSs207fIDCs+oW+pbcVaNmRKK9rHwvqkXk2ZzvWYef8vTTTxF"
    "GmH5Yy72L8f//9958G8ELvPQB2vbimVaPeBiHmq/+WtYZuvaabRbZ763HlWbTr0lvI+5Lri9bFztO30XobRCs9sYz6tzoU9TbCphZ6jtfAheVh"
    "g/9eYyUtMo0FePULkOwUbnkO801lsIGnWnqcFnDZx1CWdZHa9t6ZB3NhrV4YZN0jNPggALh82d8L0F3LCTQtII+6780NIuZd18176/XbaPWHiP"
    "RDmbbGpaaX0+tEaz7fcK/7lpSV5WtbNMaSXHz5vqWdiTZr8LHsu21XvKXg+3ulTsm1h4a08INyFmMdfvR5D72emTbab+/PJbMa26/TXZOsT38k"
    "BeAcPUSE28JXUw+EarsxPBvvLIvJyxtSZxvsY3ATfNOxPTVcz3kGncVrIFgnU26I4Eo24jpdY8ON9ayVgpWCKtfYXqf6pxSKubDOtmZUtNnWXl"
    "F9TqS6BEtBkvdGcxDI1DX9wTTLY/jy3pRtwPuKqE2Ym2YYLuczzCsLnlW+Yv2n1STc5px/qFIAw+CfHtys0bY6tABBJxMYXNJKe7Pabl4Y07bO"
    "mTvafg6TqIdoMk286alTelTRsWu6+J3Ev8XzjNbgzvnuRxq05A4u0f+ZF/z5sAXgwpOJIHTxtxUsqw2T14fk2oo1r76jiTuUKUDusFrJQNPnBV"
    "a2kZ/DZ+pCLDaU4nKW6AaYw0jkMAz0dKkAJkTA497+PLklDSyWA081W4sbvevngZzKki50neo+elqjKlCKcizKSdDlaC1B+ZQbh9T2zN9H6uqm"
    "n9KCkbDomBsNxgtjV8wq6OXCz/b3cfR0hBJ0uR/+ZAmzN0TEaX2mZc0IfSxHie+ZPiD2ilKoEEpXKgVeMIiVldfSSs/a4QItaiC6vJbCtuhLQs"
    "p2OJMfk6znVEBM+T1bquslY5+WAhJLG3VaCKdNyKBmW/E5PvnyFlCF1RbnUttrublFXz25yQjF8+XILxKfiO/n9P36W+1hGPZ1ty32spTUQkyA"
    "kwhP5xsVZBRYeV6k3f/K0lcboJiHIJxSqTigHCz5jTJk6GV27Bi+tT+WcUZq76NkSNp0+Rr4lAZ2idK2HO0g21HWR1e+aMfqDJuYQTPgSTxxMl"
    "NYNijCZp7cst7LO7e0GYulcMpdljrdgoW1EjemmFATrZryZlGEBEGYJy+gCAPE9yZRZ66OaSnYOr6mfWQBaqG3BndAirXoSEnCq1G4h2w8Etci"
    "gsLRPyrc/bympIBmdRwxoU74Hvn+pBCtFd5RI4tghwTzoUGvmnI+2yWZri0acM3EhImTZQPK5rcFBfD8HYDuKM+yNcKqjUj30lnURXbbOMC8Bb"
    "Nduk3cJ9GTLfbIFwKY41HZNZeUUgCn6BK1uSoVjOVdsdy6+fuceK7aS9QEBUtvSuew537mFKuReiQuIS8loFEVmMXFBDAV/cBMSKRefxKeExEZ"
    "8DVrr4BIhQnteH+Zp1BWUvbQ+6WTpJe3aWMju1CHs3KUZTiHO57//OfvRAXAt9/+yFkiPJMNH7nVxbbdbcaeSrvJnL12HXxpxWtuvBw0WaL+No"
    "+elKeSIw4KZdSk9g1FFzc7VAkTyHEpJXiFxPPTvy6QL5z2HsRxWaEJpENc5QJ3wIEOmj+XgZEeRT2DEJUiM1Ps0uJGVzdaZeH6R+F1cHCQa63f"
    "l7IFClMs4n55rmWbM5YYTA9b2s6C1ylHXmDp55mPNUfC9lzmJ1ypuP2ZjzzyyFkAHAZ9OA7lv700QsPCWsLFs3F3rwBiWWsp7jTfaJRGVhZfAH"
    "nVek3+KRVIPqvNTWKzSms09VFzJOP6sNGl9Ql/UzFAwxU3lMUOYHnHxaauwDADoLXQfisLYK1rSs8RJcVDRjyvdbRWcI4QhJzEZ0lPW1bYCZWo"
    "SVakhZeVgFmx1vI4aW1CSFXJRKcsuBWjW3u73wmLF82B6MnF/HHrtKlBChsvXnQMAKvpyQsATlI9240q4K8FfMiNY4NSJXecZ7IDZFh7Mt0mnR"
    "elIqPAhRUQz0SrztqakIytiik6cfNxsmRivYo4NC+lS4g2g1LuhVljEMTG4BImlDSDfLp5t6WCn4a/uV1L9zIrwenaspMUFAKHb4+KKaJL7MTa"
    "kLidlKpRmJ1m0gkMNHtAlLIh0y9uWk+ViAjpQc5rkca360XNylN4FeDeVCfpNbAaYzaXPai5JSyMoFXqzCaGs6xmY9EwknQ2QQGcBXDdBBHqph"
    "JU5DPZBCbq2IcXbbI2s44aC9kfwa1ypCF/nNJL8bjRRZcbQMACjopNGywZKx/YVd+VTtHl47oUDwtrEY+djVQWM1LGNF0biw0cRzcwF9mDjcdv"
    "kREeReXGOewQeA0L60kglUCR7jkXyRV26VCTsmCSO0kdhNOfHIRcKPS4PnHRmAAXCrKUUooIjeAQsCU6VHmxmZDU6x/JyuC0hNUaMW57HcuqLX"
    "vTo5cofekBoDUc0eKi6xSUtFzc8AzIICnQwi66LLQldZQUlLdQpsY5xvlJAl3e5jwBUSR3L1Nwx6l2syVORVmsJzeYa/RYfpchbsqiE2eBoCwo"
    "2frHm+9A7KHiGM9CsXAh/2x8ey8/TRrcSwacjP0h3OsUMrFUvTpm5ZQ5NNcl/ZWEPLgVNLW4iZ5OOodkmTkppOyZiPeK0+IEdBThTPIsc68Dma"
    "5r5f+luy0NmWwd1xfsuQa13PVILEMrPWqr8ciq7SFYIQDPpjL6PQDmG4e2Byq2+PYdBiHprSUvgUWqLW6G5Oar9A8hOb4idqUqZJDvEUGAq62V"
    "zBzYY0UpuducrG64BpYLLaSSM/jF4JQ+1A5VKzVogKLRxY3ZDcoxeHyi7nlH0JxmGQw5cR2FlyDxgGilUWjHqOg43CvmIs0cdZBOjSXlntz9EI"
    "YxF9kUTl5V9MjQ2fOWwLW7R5dGDIXQNngoVdNXy9Bx0XpvCVhPcwqAi5O2hbhdFUjm+KRa4OVitEMLecy20qhjfuIc5CtmWhR+lv59KcgSxEKh"
    "AOTzVOe4rZQmCRwjWkpn0KdT/EpKUcBwQ5Nai5aOs0JKbnFYLx/XzVP2hliH5WDtbpDI8ZNQuEQV5FrRnqlQJtN3OVvZieuFXB8RZji4At/Ibg"
    "QzB88glFxLwRILGNm6TOH7mIt1zNkCJoZg9840iq0tfS1wS9uBs5li1/MXuYHHUdOwtjJyq7kPt+rX83u5gdYz7Omwy3KjLTBx2SjuMAWJ6niU"
    "QNnyOtKbWBBIkCweCbRakoNIKYSIgJPcxAVJO292ly1seJ6FReKQRUg55kRDnq5LgW1x0wUlJy0BiwV2KnUp4nKpBIh1yC+UJQsUXq9Wkm5Nfi"
    "rNvCsLobI3QSnj4jMmI/gjBA8mlwDAEq9LMXr0Hjl4EkRgDp8NSkKALrE8JigPHRbE6+e0YH4DULUsl67d/3q0eZnXnyccSQC6HwKU4CUsBcDY"
    "ZB56v68+d7yFGjS0+QB11qD2ArQmVDRlgnI5GQQnrYfLCBw5Emk2CqFmRp8r114piGzZXE5Cy0wd9Dg+l6ySk4UzVFgkZjia2JJsUbOZE8Duwk"
    "bmHKwkwEuDim0+TzFXsjhSbU1Rpu4qZh6lNWGiChSs/p5K0sTXSO9zyAqB8lrlBATBgeGD4Mc05bQfHOABdqIfQxTKqFRT9sBP6oZIsT+5irW5"
    "QeGlhhGz3H+qQl7JH2hhW2WYYWcRrHoW7oGAc+AbTLek5d700yF299hlMwG4Qx82kOuEp1EA4qXJmFbKOe3CpyDAyd5+lJ6Tuf/pPyf2OykQMd"
    "t8fd0StY0uPyGCh1y5wuk1zqEpR8uYKLScQp4ovJJYlV1eLtBuA2SiSOZl7XVxq/uNripSzAcqvaUydBDnIUMQoT3TtbgM2qXrID89lekJYJ+Z"
    "H5ywwxj/63CMEz4QYzKflBa8rBykhY1Cl0yP2iSF1wbKa84GLzbSE/DfUADZ3aRuXl9qwx420Es15bip5OjTRjyBEkWPMS2rCsO8EUsyCcUkXV"
    "m0k8v91BSdHB7oMECCcTnmzzhYvk8uuaE5ly+Q5mCFmYQii+AVhY0c8+dyExeU7wk7Y5Urz2mu8ndSUTkX3hk5maFTaRCh+OoiJyjadIkTFKEC"
    "U0Vgm/L4OQxiCKpzcgMyIAYXQb5pHT3rhh7Jk2ANrnIhsCxTqeHYZKD/rU7PLfRfGtXacve6KrXJQ7bCscvzc+r/guQBXOtoM2pU79n+pJU16A"
    "2qbCGttWdA7TRKtAJWQR/zFAcW5a+JzCNjfSqE21El9FQUqsC5CiQkaWnK9UmxLKXf2U3WhySFObinxH5yS2NmjKNrLUwfXNrYJDe2A9iLPHXl"
    "uhbElBSWUIqSJECqmZOkQwCSrD6RVXHGcw2wULKAWAKjAbzLeT0EbICE8DMAL8DL6dod+ckrCBmVCQzNAGrEhRgcMgyZNM9UsAeDEuYNWoZzo3"
    "lJq8lqWZSk8YJWb44eocvyzC9YPABbs5QnY1nkGrk3EGNqx0k5x0ozYYFeoMyAE2BU4YBHACkD+07xxbNiCIw9coWgh1gyUVol91/TTZXbC4uk"
    "wcJOhPP1HATPJcILM8TGdmlTesohAYUN7QWLkCt2C4OcwBKYqy5Iir9a3UYqCiUzEzIxG5xu5CGBU0c6VCo9hJojksMmxHx/IvZwugYEjyi1NW"
    "eGJwb5sAbkAU8gx/DsQAMDo8+xtvPTHuOoojkBr1wIvgRTLXREesvLagcsph9103WbfL5dKVsb2lUfgaeuxW7FH+0hjzq80Iiw3UPPHrVVYhPZ"
    "dSWFUZXjDcoq/ngrXfb0hTUHEVwU/Pi709mBpCwi4ES5Ko06NzGl6cDAQGnjxaRudMEZfrpWDzD5wFacngshKhxDAYUx3qcAIoJ88jZ8BUpmRe"
    "HjGjrKaDppoE6xBYTSIyHo0zrKsMAF+ISUR5CUZMJFCRXeGIUyKnofQ6AJ8/A+W3/HDAwM74Pn5BgeHi5a/8GFuN5PSjWuBnnFaFR9C5glNpqp"
    "wwuGePbnGbQtdruRaAkAtpWC7SlTHwRsd92RcbawX9znA9SVei2lYHcDsunCue8+lQlprhFqxc8XSLXsJqOsfnjROdLPuWzxp83tRIWfiHVJg1"
    "+sYl/OCH4KvyfBdxxi1ZTK8pM99wMYPvr8yVZNWYIo0Jzj1RQnU6oRUJX5JOYWqKVzoetODvdKfC8qlKlgiQK4WoREUjFCKkUneh1ocDCpYxf5"
    "CnqDk4yJCXm0ORjDgCnVF9ePGc5xeA5wTJH6oHgSWZgZxA4ML8DA+H5S+EyMv9gwlLXbvin6X4cM0rOu8/9s4gZWsZ5kAJYg+mo5arhk0o9F3u"
    "FFqH8ZApSpD1M5SFe74I8rz4BQxapK8F3RgMI5UcYbSnhd/MwA5+LmddnFJZc3tribrig3TpqZp9RUqQTAk9UiHsDeA45BPEzPwWV67zTJIdUW"
    "OEbICVDK6SuyCxUgf5nVq1bNAOhA4topVTtGq56FO1v8aW2nUl8JpFJBHor4w1CGS5EJmZB9nyYaR54Ee8AzY+Bg/ZOfE/w7NykH8gyCh6cAno"
    "6CFCV7LkTiYWxHJgI2haXuq+nKEqbrMp6BFT7YPINaxle2y0Jm66+6nj674qVbX6P11glY2YCeqw9FjuDGKDwqAEFSvaLKenMB/IXNSsLlj8pg"
    "cv+FQoibO3gCTlg6Sl1/NPuVRZXcBORxSkMR5zFdQ0xZuRjjejgewAnJYsB5MA9is/vJKnuvrIRnnR1BWWxFwsoWDTwyV0qDeyJeSkLtBEaSFa"
    "jwrJzhJcisCwk6M3RmMIYoHCP1sE6eQ0jgaBJ+9nDEYD95Kp49iB28Zzh4sAO8n1z/Ka0YaikE3TqGFrKOINdAkQoLJDi/hPvfRv/ZQP/JmLnY"
    "6lzERRit8/92pyOVBZjzAKyUYC8OmXve5g704yijFLhsSCGq61TrKEk+oSi0ufDeJXArWnQp+GFDC0UQlUDKEESFoMAvTRPWblQGmxKgxdGyTf"
    "Eo+cklZe/h/RCsYLTwHiFbnVgCPuSwEXjyMSRwhJQGk7h95BXIegIqEvWuSA0iXHfczE4g/1LIndNrMq21U1iBS4G/TMmSMmYMToWU0eVPv7MP"
    "1zkRgOB9ypAwjWDvQJ4mz8l5wLtJSYasiKdMQZZudGRXpPvmZX2ALm7iRGFmtOZk1Oj9wXkKukpxiafQ4QHovGMZa7RKgQ0QmWrMgFXhSJtjkJ"
    "+XoUCOg2pAkAw2myo/geLmp5gd2ZoHZl62WkGwY5w/SE9g+tcFTMCRg3MZJIxxLNiBXCjVFYqKC23HnHP4zNGyEdgzeCB478P3TGksuAEje4Ad"
    "nPeBnDrFrxNCTqlyThYCOqKgBMimVFNxI0mX8ZQIvRJ6EilTcpWnFEMqpzwsYf1d9sTYmJuQ6NBB8H1M6/Kk8LznfO2Y1m70AJyfMiAjMNAUHr"
    "GfgE44hvNuEnSePAPyDoxRk7c4l2PnkmdMmEy58WfAtpuB/s9/vgMClqj/ksGWm1l2WmjZO62RWq2apYsqqvO4YORlr8CJzrwkLFW06kNy8R0N"
    "0waOGzkpCCdCgbypoYAwgkzVczm2i3OHWPaTVfNBWXrv4YbJpWdP4JC2cozJK3AO5H2MzOGdn+LkUHQTMww5T654L7MRpqY/C2wjrUsOlxDXhS"
    "ZOhJMYSlKYwqMip3kDEhgUUUqsXcqZEaRQCX5K703oyMQH8KKewDOBeQQwgD2BaJzOwcc6EQaxBwcklQhwPCmFVGGHmqioc2w24cai5/YWvuT+"
    "2zMxe9kC+/P6/dRPA7JCX1sTa61sQNlf38oGaC/CBvz6tQHNMdpcsPrKxCDpllCTFYIi+ai4PgB+5IaQCSA4uanT8y4IghNZgZwZUFa0rIOIaT"
    "6PxLnzNKHRxB7sY5pv2vSeYsprhPMup8Qc4H0IGdhNuMAYhD14N5zCgswIZOnFMVeov0Ln47WE9GhO74VwKaxNUoRRqbohYQDOiTVypEInQlGG"
    "XUy0dhF+E2HAlBacSFPeAYMnePJT6t8DbphAw8mBYnjHcHDh7xEMN73fEZyfDIWPzVUS6Fy5bYUo55ZsbIDbFginp0sdFPpfV9ta9f+SZWqCgN"
    "oDaMf8Labf/PPcpRzP1wZQooTqoTr9Nk4Zp9ZEFSdIPcn9dzned8n6CwUQX5ObmpwCBaN3oVBxMYOZJYrtMvBHgdMOBnwQfuf95D2Mk5VzboCn"
    "4Pizh+epwaj3PkHTzrkJ8Q65bYfg/kdvBLlXf6ZBc9XToAqbQsKeJBkqrgWJdUihkg6dstIsMixyrSTgmJST/PHpd+8c4CdehCcP52niMRAlz2"
    "iy2lP8H42gR8BSiKYU4QSSTLUCwnuMUuKVgY25pqJgR3AYeCOUf34o7ebZg/nPS9Fa2VaWmtmAFsNIV0dZtEabQVgrgRYtWLbf1hY/leKabaUz"
    "Yp03WUDsXWb0RYF2yaK5ZMmcEvyQBnRD2uBxcw/DlMTyo8foGd6P8H6KU508tnMYVlOFm/d+ik39GOLUKeanYNm9J/iBQH4CuhwA7ybTR+xDrc"
    "Nk/RHwA8fRdSZdTJMAwgz8VTuCykaaGVGJwCa5HOdLwY6/57UckoeE5CUMKWswrcUAZsboR/gx/Ot9MgJOeBirnR2AgXEcJwVIFFJ7oYKPKAB/"
    "03k6zpRg7yZyIDmkWJ8xvZ9TGDKK5qeiMsBDNCXpiB7lZGE3lFWyYXP/Dxb9p+b0oFULIGhV3bW6lrS687Y+b7ebtujFtgtGJaMuFeIUVGBJ/k"
    "HRohtR0MWPE5ZMWH43DBjK54gwDCuQc1iv17h6+QpWw4Bz587h3Lnbcccd53DHuXO47bYzuHLlKh57/HE8/tgFPH5h+rl69RpO7O5gtVrBDcO0"
    "+WkEgjXzNCmDiER7TCktclP6z0WvgiaWADNNrq7zIO8C6Ycj1zGj20WLrhJMkuyFDORFxVmHTNmqZ2U5BKFXIRMRBufghhVAwPr6GpevXMXJky"
    "enNTt7O86dO4s7zp3DqVMncfHiJTz22ON47PGwZo9dwHpcY3d3B6vVDpz3GMcxCL7uWkQ0gaTROSKv6rpQzWshH67PB/fe5boCigNaCJ5E56DF"
    "qXzeqCnrXExvk47an29xAgoFYFXY1dkA+YWlkOY4RLMFW9mAlsvC3PECDCXDVecPqOk+TjFfpo0bLbzEAgan8//DMCRl4JyDG1xCuodhhWEYcO"
    "3aNTAD9z9wHx5+1jPx3Gc/E8959rNw7uxZrHZW+bvDda3Xa1y5ehXvfs+v453veg/e/s734AMf+BDW44iTJ0+A/aRMnCPQmFlsIwCX2DB+ympx"
    "ILkES0ZEAdEWeWzS5cQ6OGKV84+AohxFRIIFSEIhROGPKdPsMYkwahCgKQ1YrSZA9eqVq1jt7ODBB5+C5z77WXjOs5+FZz3zIZw6eRKr1UrtKc"
    "+M9fU1Hr9wAe9453vw9nf+Kt717l/FI498FCDgxIldjOs1aARGT1O+3yO1ZueYDYq/hA3snQv5kwkYdEQYmQVJKfYJ4NSwRZqgqBQSMIncw7GM"
    "5euCHjs9J/td3PjswcQDIAA4e/bsXavVyfcT4U55dAk0tMIAGYPXRTqowgB7hDPMmN9kBpJsxaWr0PJ0GFnU43JeWqTu8gYdlLV3bsAwODi3ml"
    "4PVmxwkweAwWFntYP1esS169fx1M/5LHzdf/1H8Ae/6Atw6tRJk/WYQDbD3bl2/Tre8Y5340d+/Kfwzne+B+QcdndWGNdrjMzw4zjFvqPPIcXo"
    "MbIH+xHsw++jn7IIfgIRPU+hRQLNYp5c0Vlle7GiyYlzKkZ3UtAdwQ1D9p4GhyG4+26YvKUcFkzrNuyssLc3VZw+9zmfi1f80Zfjuc95FnZ2dj"
    "Zes8tXruANb3wLfvTHfxLv+83fwu5qB8NqwHp9vVinGIJ5jOM6/D7mNSr/Vus3rVnGHjLlWK1jZHJGr5VrUFD+W7oL2jXnWQVQZ8+4MJrcodJz"
    "1FePrtdXP+fChQvnhQI48X4iutMih9Z9x8qut5YXQA3gwWYGWqxDrXzyC0RGSy4YeWlHKlUXNyiJ+DML+BSfDqvVFKNH93UYMAxxcw/Y2dnB5S"
    "tXcf/99+IVf+zl+Kqv/HKcPHkiWavYycdWarJTS3DNXe6T9wuvfyN+5N//JH7j/b+J0ydPYu1HjOt1EOZJ8P04wnPctCPGkdPvzB5j2MAcFQD7"
    "xJFP1NlUXpsJgiA0cvwZ7HQVCDrADREnmVz9STFMf5MjDKsVVsOAy5ev4ukPPRWv/LqvxYu++AuzhY+pTGpPd45r5SMuEN509eoefuZ1P4cf+w"
    "8/jUc++jGcPnUC16+vMfpxWpt1WKMg6OMY12wU+Mz0nB99XudAwor4TBb8WHMAXReQshNlerCFBcismlVfw2YWzJoBGeP/jANYnYuSsgn9VPnR"
    "9Xrvcy5cuHB+AIATJ06ccm7154jolGbYGIMqStoN2TlGq0lIq+FnW0HIfuuicw9QN+OIaLLk80MqgYxQT5szb+jJ4g9BEUR3fwjewAAKSmC1s8"
    "LFS5fxgs9/Hv63//l/wPM/7zlYrVZpEzvFKWg3NKHiPT6k/T7jwafgy7/0Rbhw4SLe82u/gd2dnQlAS26VaHQi3TpBlZW3g5nNxj/FfE4l/HFN"
    "I8qfQqKgOAcaQIMIiwRIGtcqA50rOHK4fPkqvvplX4n/6a/9eXzWZz6orln/tFBrzdeImYCdnR0846Gn4kVf/AL87gc/hN/+nQ/i5IkTqkFqTh"
    "fHxioM3YxWWkqv2CVQbEk2hwjLr6AuXoYZjK1lNLiu3zCafCiqdvW8eo4AXPV+/Ed7e3tXKgUQwWLpvtepwp53IDEC6/MwmIFAqze9Hhldt+mK"
    "tF+XilJEaW9IyTkRx5NzCo1P1mtwSfiz0AdvYFhhWA24cmUPX/Oyl+Cv/ZU/i7Nnb58AKCfwhC0f8bPj6LG7u4MvesHzsbOzwtve/u50zrGBSN"
    "6chbVh1q3Dcio9D80odoEas0VFt6RQ26Bdf2v9ssIchilUisJPIIzjiG/+pj+Bb/+Wb8BqtcI4+sSv2M96RUXgvcftt9+GP/SiL8Kjjz2OX33v"
    "b2D3xK6mX6hSHknECjQyz3qGQIE5MXJLckmxlNW+svFTqjTk1oyMzVJ/rZmW88NHzN4blgK455RzY/IAtAKw3H0d85deQCvm18/D8A4sIEN0bS"
    "kVQNmwI1kuwdkvOP0y3ZdwgCFbMjesUhw7uAFuNWBntcLVq3v4k6/84/gz//23YBim1JVzziCvbv9wqfgHePbnPgP3PvEJeMMvvWVSSMhVg7IO"
    "Qu5CLplpaRgiQ81GEJwIFso0rW0i9Di4gVTIpFKlyUtycBSVpQuKc4D3Hn/5L3wHvvblLw1Vejrk2e8jpgmZGavVCl/8RV+Avb3rePs73o0TJ3"
    "Ynlz473KlxCMt1Y2iev3DvUQz5kOlUAT3X9t6cJyCB9U5Wf+EU7HooCS9KSZQKwMnCAAs86HUVmaMqWszASVjt5/UI6+JCGu3HxIDsulmDGC4p"
    "cQKXClIE6k8iZeVymLBarXDx0hW85MVfim/75m+A99wgKh3kpp4s51e++A/hv/tTr8Tly1cndHyIAkhFuOHE5GES9fekrHnZtBNk+FzxPa4k5j"
    "jdAIUkoWcQSnXAaljh8pUr+KY/9d/gK778v5ry9vu0+nNrFqsD//S3/rd4yVd+KS5euozVzu6UsXFUpG8lXRm5VDkxRfV8CCI9IwHQ7eMhagV6"
    "2cC64lW3DtdEOi4qCWEAgXYL/1JhaHksjM5SxlI9mZRnOALtPoC2oLfTGNWEK4Fhl61mrU7/JIuAIDv9OJGfLrwEIqyC5X/2w8/En/0z35Zixh"
    "u1kbU34DB6j1e+4mvxVV/5Zbh0+cqkBNwUg09kHElRnoaOQ3TiSUQn6HHbJfgHEUoRdPvzTNmF4vfnPgkBJAzntFpNwv+HX/pivPIVf2SqaThA"
    "q98NC4KF/nPf+W149sPPxNWreyGtmBW6rOKMmQqIojAVapKeXZabyMwYQUa3PdjBb59l3X+sc3W25W7H9aWw2wVCLcXABY+gJBLZbb9ZxXKtFS"
    "yaVqqbJ1t/FyW8kpee8tlTPOu9xx133IG/+pe+C6dPnbqhlt/0BIJl+67v+BY89NDnYG/vOlbDoDwXiArF3J+AqjSp6uuXGnAUbc4lOFB0PabA"
    "oUh/R4tPmQ48DAP2rl3DQw89Fd/1Hd8iOj3dvDVjZpw+dQp/9S9/F+684xy89yGLIxSW7OyUfs/Yh+5UZAgwG1WABRpIaFlme2KQ7oJEsLoM1S"
    "G2HgveZulajMCztQKwqxu54+5zty9Zr2c5b8OaIq4RguoeFJWBlMFBmUIkyd1XVX0TX2BYrXB1bw+v+GMvx5OfdH9wYx1u5oNo6nl36tRJfOOf"
    "/LpUlONIViVmQXVxzoG8zlQU7YpUG6kiKsmeJDX8NAvJtITRaxqUIKXSaDj8qT/xCpw8cSL066ObumbOOYzjiCc/cD/++Ne+LHsBspKzKuCSzW"
    "GgFCnKTtAoRi0mb4r7XJyZeX12P8wNfIBFtET53AWtAGKBiq0IyNBSvfbE1CAi9KsHbePOBeuveLU12BaaxVYqiDjRJ8VyQ+C6O8LgBuztXcNn"
    "PPgH8LUvf2kC/G7FYxgcvPd4wRc8Dy/4gufhypWrE8LuMp6hPBnE+SVOVfIZzpAS8KJtsihthioVjGuULGZkUa5WuHzlKr7oC5+HF3zh5wXLe2"
    "vWLAKDX/PVL8WDD/4B7F27NpGTZEGSbAQruhyRxkj1AFYz/R33YcafSAepndgfRuwPI/YvOSToMgqXhQhFCKAviJsapadp5rug8uzzkkapVSqb"
    "15oGOJZurnRlkXv4kWrpPVm0wYU0oqgHYM/4+ld8LU6fPn1TXf/e45Vf90dx8uTJqZ2Yq+sYktVKiq1I+0HuakmMh8GmLNYvpTqlxcyhCDNw8t"
    "Qp/Imv/6MAbu1axVDg9ttvw9e/4o9g9JzWykF3eUJZxUkOxWwjHWFKg8J2xL2/nj/cONryCr8lsX+lAKTwZrRen1TNzGtNHbEGG9r8ZWae2TBs"
    "RfqW+knxmRpgmdW8AANdrg4UXWqmOJawHkfce98T8Yde9MIGOeNWWDTgWc94Gp71jKdh79p1YdEgyDtIG1hlQKp1EOO0oWcpQCHfZS/FIoSK6c"
    "HVgL1r1/HMpz8VT3/oqUlB3WolAABf+iUvxL333IO1n0I4GkiPcqOyPFmQzOTcwqJLUrltrfmLul5/aexfsv3IjP0tZaGZhSjwATaNu7MFmLrW"
    "flm8whUAUnoIRO2sgCyJ7AGcFlpbvbHyBIKwwClQcNrQK1y7dh3PfPpDOHPm8Fj/yDZ87nMexjiuJ0YedHedOM9QtStvAKJpjBmofl2O7yrZei"
    "63/5IVlX4c8fznPlud62HwAs6cOYNnPuMhXN+7nou7hPLXXBI9w1ANfimnZ1NRREVsmCqetdx23n/zTsP9yVttb8HVX5r/rgWUmhqm7D5qMfty"
    "zF+OIm+09y08/9JroIZm4EIZyBQWHFKxq+4IlLsFDc7heZ/38KHZzPKmPfvhZ+LMmTMY2RfpuOCeKxCUjBJoGS5R8XtdTp0nHEXX2FWVlJ4ZZ2"
    "4/g+c+93NvUJprf0rz+c97dqAya95ERduWSpP16HOtWOodzqAO+r4UWO/n/edj/xaepjEIKeuuHcVQ07IvmR+wacxvPS9decW4olyNLUdXi5Ge"
    "eTy1k0XfTri1ubstKKe0vGfcfvvtePhzn5Hc78PwiOfx1M/+TNx37xMxrkeRAcgAXbTejsrbWkW1oGqGipGrFhwKBYxFQlIgLd17zz34zM/4A4"
    "dyzR5+1jNw9vbbQ/2Ba5B9nGZJUi0iZLD9JRZFRkawFePXsrCfLkCbxv9kKQALvLNi/jwdxpr8I3sF2CfEDeXAtnJocLnJsPsTGsvK6ssBInrk"
    "l7Ru2RIwgFOnTuGuO+/AYXzs7u7gnifcPbUMC2w/pztbqB78xTTP3Ogy3MfYAaeax1KWBycLCfWdUWne84S7sWuU9h6Gx9133oFTp05NjH4jnH"
    "EkJxuHNvGVJc1Gh4jUgNQ4pFiWAVvOv93Ewy6Oa+X9LSEuswiWEdXG3PQA5tD9/WABrfTiMg+BUVatyTp2GP+SSN3UbkRK+zgRQ4eQgL3HuXO3"
    "48TurulW3cpHVJJ33HFOk2zIBYdGbEyF/hfrl5Qhh3FgBQCoYmKZQyhqBqLS9Iw77jjXVfy3VGme2MW5s7eDPWfliKJ/hGDvsPIQofCQZIzEXi"
    "UR73PDHbdla/ncwM1jf54B6hsKoG5aYHHzqegiXCOSVg+BWvNZ8QoVNdFieVUmkJXtL3u2lgMt5eAJ3TIwW7KYzrrrrjuxWq0OVTwr782dd57D"
    "6H2g/0L02aeCDBWbaxapv7BaTrlxJWtPzjskPUsRojbAOYzsceedh08BxGtZrVa46647J1pybBYTacHQyixNMkYBnqrhKiTNmlAIkjdoDQrhAh"
    "PQsXzZ3muTvH+bqEdo4XwND4BMAGpTXkBdO2BpLE0F7iL/SgeRAl+oSNGk2kxp8ZXtkwwvqH+99zh7+22H0prF8zl7++2p8YhLab86qM+gH6Pc"
    "nulelI1BFfbCKo0oi4qIJF15OqfDvWa35YwOlbTnev8rZm+xrrVpqqWHF1j7VniwJHswdyy7pyeWKIC6QKdVEdjCAlrAR61QbC1WdglWlCBVHM"
    "im7opz3FKMpjr0UDX6Vk33BVJ338P6cIHJBsozEM3xWpBW2whsqSx1ywpWAqVadVD1f4ep2edhfgxu0JkRoSQdkRb8Iita9lNM+JIZfrL2OJvl"
    "u9YAER3jz9XZtPP+duxvpbPdPHLIW3sB8xfQQzXZDhWCdix5R2aPBdkrlAqrCKiimeQdO3eo4v6me+uK4ZqAzllTTe4prf3U6bYCSExgRcbMqo"
    "EL0VFYLjW4VQ6ElV4k5JSiIhtApQfAnNx8ae1ZOf+yp8B89WzfY2hR73lxpmA2BFjqvukpwmwgjFYKUT7PZqxTXRyjEHY2XbHEIuA22kEV5iCn"
    "BgHaLhz2zSzzHmWHJqrUpsrrE8xkVnIGWKTHuDg61SlEOmxASVdpUsUONZl+8XmuO+tIA8KFV1RZePSHhdQGkjoovl0ZqM+NzaraGntoKAAi6m"
    "oPeaB5z6HnIcAAQywlwBW2WtcIZMCfyyhXbGBZLqC1fD016GjsZ6eoqlVsK70aFKmAuJ4uh0eqF6wUjGpvSuYg6Tr5w+4CyFJbQCH/6NB8TetK"
    "GSWRgWpBldMFAwustC0fdoiw/0nDBRNQCpcttDYvoDYCtXZqDQPVMT/N30SxuFSAMURsW/E0HYeQu2nJ95Yz/A79Vjbn6VE1iFU3UjVtjYEwi0"
    "lXhQYxQiydaDzki1ZfT0mPSl4SCyikELpS1LkRwlITz7MNoz1UdFkYnuWz5vznHpy10nG19ZfgQbs7kHUxdv2/RSnGBrFPA+tjCQSWDTNL1KAo"
    "EAKE5SOFmxEYOCKhQIpbuQ4BlCniGquOffBItbMlrdZZh0/1ENYjEjJJwVZ6K3sxsSMSi/1BBS4iYT+V8ed2NM/YDDfrbf55PG1zj6BRC8BFN9"
    "7a4s83L6yVw3zoUAAdDRCDTVjQcNGIlG1TgJmQekI5L+oouADyXjHkOHRQoeiotTn618pk9L8mgSeAqzLsI+IGaPAXhafO0WwoamuApGwVWKX9"
    "uG3cWlm1uWq/bEw1nVjLbgsTsLG+pgcgP1iesCYA1fquxxBkbqcAN+pySiXUIvAEhXhzI/TgChwkanlDh9OiWRtZKkXt0RQbl0U0rPandIYjvd"
    "rwDpRIHZE0QBGxUBtfRS3rVZzV0aNLJwEvf31/9Apa7gFYaH4Z38t5f1js4uhYpgc2tlsaUzNqIBkbdEaFV4DP0fFiu/dVD3a3XIU6hucy20UW"
    "NkKd7z7Ki1fuFbK1QDROlLEx2YlaWVZpBpV8zLlIZXVsuwpQ5v51///2rEHbyy8UQOPamx+0AQtqeAiEft6zVSugPaqWauCCAJRumL4bU9wmG2"
    "Nq+w+j69vR2b8se/xxQaNqsyuZauPPCtzS/e9JtsiiWrUeZmWpWqQwVAUpW+aCyd6MxR61iGrgJXF83tm163+Qm4Sbnq3ruxqtmL+F2tdVgcZO"
    "Ndx9mx8AkQokdRKcugNTyNeqCy3Px3IDq81x5HAtY/dZF1ElplAspZFymrFcR3WxyO6Nz5CpTDJBPCr2vywSUmF/mslSx+/zaXKq+gHOAX9tT7"
    "wf+zcVgBV7292CW+5+rxPQfAEDK4vPSa3yTEzDxRYnblwVC6+BdFCcSzrpSG3q/ljoLQ2KoaCr55mPlAooe9Vw12bO7ASe88pIAVvLUf/+F7aV"
    "9bzX3sUA+gezNOfyC2hNEZZgoyXY7bxnHnvFCgAglAQJmi2sYJjlw0fCnBlwCMV1KamrC25bw31l82ZSsWR02FcrxcWVZ0MtpWebGy5DBrINJ1"
    "eWeon20EJMBa5FRZxhdRuu29gtDgGoE/OjwQTk5vM9JF83DzGAwk7AX7YrZ0vjEFQ0TNapyQmapaU7KiatoEtT4eNTuUqk368OVh5ETdSdURh8"
    "hNZNGYd6qxK4uGYuJ41qQeRiDbg2RZv0wJj1jhewcfu9Bk0FwOY0U7UsnVmAdikvoTdWrOY6c1uorSeIjQ3IZQv3Wghgsw3IrCo6nIJPxjrLZn"
    "WkbiK3e6aSxsFZ2TkLNaxvBh2BsEkPBOWuFSZMvSOnXKnsoWCx7JTZqnQzVZqy1cXXKvRZhvrPM/4I1syBQgGUjQ/taqTJ2tuC3kc6bd6A3SbJ"
    "ivu5Aqh604UkemNVCnIZE6qhKIdcC5DhfrLh1lLG8LOrmCvWWCEnBE4TcOPkYDIov42IjQ6/5qzKJaIPQLVnpGpUmBfuCNGpsoJM5shAs7HY/h"
    "Qgz2AAUqhzuylux8sm2khVH7LcfGOTwSLcwLK44RKw+RszVXXcOoTWhd+5sMMd9q1cu5ZksMG4ltsSD+DCqFdNnbkBopmb/CjozJrtKVtkcik1"
    "0Stlsg2SnOgj70yHB1Dm+3sW2/K0Kw/MnBVoYQm1rHdqAdpxSL8qsFcrYPEDsnvT7TmwUCdS0a+NLUSC48RhbsEvR2ZDU0/A930t3H6mZNTxEQ"
    "gBKpe9YZ01GlVV+beczZYpsliyvXC6/zw34v1+NsBuFrJgLoAVCtSFP6hiGYs3YDOTKMU6PaypVHxcKRxO7m3FUzFDgKKPAR8Nwc8uKasQXxp7"
    "xV8pNZ/pZXEV38swWWM4XB3iSCVPjO64vWQmKzo0256nBGJNWnU7zO0JuZXys+v8bWyhnrpVKwO3bL9xD4I2Yq1lXYNrd6bd2ZRnwCiuzCAMdy"
    "53c1E17zyvgQ8rBkCBsRcLVVmCgWXHGm7oOl7iMIjaCVmJyWa54WHVm8XfhErbFW/UrHXdFbhqZKMkw+YBbJoNuJG4QEMBlKk6ewJwrx2xRCN7"
    "Fzw3PbhXS63O0fAE6ptnw8JctRM6EkasUIt6Wk2tKTSC3R5vweb7tT0sVfGRKQWslRlxBZmUA7CUChVeaqeRjzZaJCtRO3vYqGNpWXitwKz239"
    "SYs7ExFTi7EXaRDqmx4hZWYIcDMGJ+GyWtX6aZSJUKJ8GQDELDjTs6GEBLwDVHnWvvHzJtzXYMyw39ax2sW6VxyHUAi2spro0lsMo1GlrxbAwe"
    "gL2VbMu/6TzA7XgCs1TgPr/RahoCsx9aPTugjmX6GMJ8DMfNzSkbhVRdb9mIILjjYx/i/Utzm2UB4YznQp9Om2o+YurSsBGl+oRJr0S7N4Udoh"
    "ZHYm6WwBMtt/BzYcR8t+3ZEKDNBGz37M90xZYSqMuAl8U6jKUA3QKmGrJW51k5PxoBbWnEbNvPlhu1MMac6c7UwlsOc9yEDmQh9yrruRVzyEgJ"
    "K1aORdPyL7fwG2v3huFsKAA2pgLNAYH5tTQ2qVNNuFlbcWoisui4V9qFJYWYLwshjoYHgAK2oIYbnzdiD5MxwgcRHqjP1N1ADGbi4ZZ/S9JylT"
    "OlStMybjJ9IAZMHkBnT9n5fJ55vbTwZMqhhfpPWILdyUsxAcsWxK0+ANvF/P2agXbRj+Zh8+ydZVM/sxXVcjc4PPR+LFfeajuLQk3MowYBZCkr"
    "GZhPUrVHyQOYYXjqDkq6/RyrpjhmAzpLjE0wlTfGBJYFXttmr5IC8J4r7j/RJu4Gd3v/MdPsSbbdIa5cWa42MyvTKGNbbrpyjH4rs0Nu0krBba"
    "VG1RJR3yxS2XuZ1V8klfXs/jh8HgBzqS7JWNIFQzWqDipsTK6qLX8Zz7cxAcxaeFtZ1IzCEovzfvF0YDLcCplmsMcdtQhE5SzA8kSV5lWbjGaa"
    "LsoFsei/je7GyIMzj14t25xKZtHIslYcsi6GLaXCciQWHynfaJE7INLHxSKopSJrz5SGqQWoCkYW8zIL3ibvcKUcopwRUTNkn8MakgKwRru1hF"
    "mmBonmlEfvuB3lQIVVY33zml5Dea7UAENYm4Wj2gioNYS1rxqqcSvqIMtGXEf+zNFTCcwcvES2ScDNKLGgv9Lc3uN+45FmCpCVQWvPC2iHC9JI"
    "l1cjZV2EAHOxxPKGINnloE5Lo5ZmnCkuZW6GHy0QTC12A1o8SiktneaELosu5VlceJRXC39SwVCxWP0kDB0hwQ+uegQuW4B1iRsYFF0uQ1KD+k"
    "tW9ZU5JNeuprXp9ii8ZVq0W2IY3vQA8kmxcTK9RiEtUJDSsdjIszO3gBGjbrlBuVygiirOT3NqoOphdkTc2NIvJzbDVDaGtJRoftkzgZtmsPCa"
    "6GgEBiwk3hYqgs2KoqrISs5XnCsqyrMErHx+3+z0i3z6iqFN38/G3lAAtibL9F7C8h5kPNP1R3cQri+aZhH/ljW3rRYLcJBVfMsNxPZwA4BGJ9"
    "nieshyS9muBWhTfYq1EW4EG4U1h991YpSUZgvuRFlXwUXYZQCxKrA6EMvfiuvny4it0DxiCGYIoCAznhtswFW80fYQWlpLE4VqttKCBiBstQst"
    "b4rQhoroUQd7fJTagZdCKgE/ZhvNlgJAolClCYYJS8YMeK648UcmbkKjlSzr9l+aEVj3sJyDQgk2rnVQln9J+G17CPn7Gx4Az3YSbcUcmgjUYw"
    "u224tHjgA3RyqxCWBRIdh1dob1fmVSLDqVKeejg3KXEQt3FC5DT1tWF++NicwWebBUOWW9wBFwmjyKMucS9xCLyZ6VIp13xzk1lmpRi1uWv37d"
    "TvfZnbr6YGCFbxTX0SECtV39lnvS9wT6Qw7bmED5GWoiUymv68u+b5yAm7KejfnINQJP8T430JCioK0SVDN0MgqAuHGseEM4/ctHLD1IVZsvro"
    "IDoR44Yx6MEmjlBh5ghKU8lwIEepTsbYW/JvVRywPYxNWgGSVghw6lJ1BqvMQmBBqTbdlWHMb3Eep5AW2I6IiVtjQATZS16lWqjs2rttYOrJW+"
    "Qr6p6Vcf+tiJYWQ51MU0eJWtNFyDECX7sS63/Fhs+dvcAVThc6sOxy1bNDbAhLYS0LPNqOsJlP0DeQbxb1fycFGvzfDNCI2rjjcNbXP4kW2O1x"
    "1+TDuulaQOA9jQn1yXfyfF7LUXyHxEqABcgIDl8hRcCK6BvXzJDKYGVloqSULTuMy39Jq3/HPA9dzIsdmGIK3n2ym+0tJvgwlYOQCurL7ltsIi"
    "xqS/vcYEyo3Bjc8fQjvGBhZXSbLqicD2CHXDK5CgInOjOQDP1VQcUh3AqEFgNgSNWtaftXm3StPL2Ra8WcyfX+9bflnkYyuO8jMdHkBP2GVLac"
    "t692P2bTAB3ca616ZKpmq49OJkY4e6DzjKnuo5Bjw6aUCmDkjIRe4qXa/Xc1HKEFBRiFnFrs0GIYd8zXRFJCdAkMs0GguvylBurAQDnSCKCzxh"
    "ueVfMgDEBiZ5BhNY3BDE5gG0lUDPE6AOAMLd6UANoibq9B1VcWtmcbFq6cwhOGArs3CUaK1R6XnWCkGAcr4UWq5dVja62VQAEkTOvyoZPiLrZt"
    "LOWYOY5OsafuZGyp2qyj/dBMQKf3sxP2+ACdiWP4bk/R4D3FMAZL4pCzl1wgSeHUe0BBOoFqQFAjAbSGd83ad6diXgkBtex/5cszwOfzgrmV/I"
    "xSllB19WW5TNV2qrJSoAWdJfWSmZZdbqsOjMrCSpJJtZ2a2CTyIBVnvfcpGt4o6Fb3vFPDO5aLu1tuXM9cA+29KTiWb2PQEkFuFmngB0MUURru"
    "tUTu2msmT5hRtcRQOFwPORSGpDCGK+VjL6eFMkuhSNRLlUjFW8nwkyklnIxQadz7AcNsBUrBZ7RIJACYzq8IAFIZibsS7NuNvbxvz5de7OB2jP"
    "64gt/fL7DAVAXSGw3f2WFpyL+bnhCfA8ZtDtwMIdxExgBgQV56W42ATLDu12Dtfgp/P3lmXKngEXICfFjV8i15xxlRpcLdpcy+8/7KsWK1gRMy"
    "Ze6H/beMQYn0vDownlhQeR1x1mt3Fuxutt7o2UO9rQM2Dl/eRQwfAAajLOnBIgU8v1XMI+JiCqCBuuvtJpJDwB2aLew+TApxvsGZIgweDpM6ou"
    "4LDHs1Z5LyvvQO9Bqdx8MkJZ7/riiKRc/qwwZcrxaHEnksVP3rwA8rhsNlsXS3CJJfCMqy082G3y/Pu1/FYZcYcJmD0BLcTcQfdbr9NCTKD0BK"
    "iSdzYaLrIkVxRdvyXJgwsnl1m4zgol56zpjwAGwAnJZk1ZZdRcAFnMIiy4F5fpyxiWs5KQXlEpAOxzrQUflSwAC2XpOfc+FPGhFJyaWVFnB9iA"
    "ramMWbfI8x+E5Z/rAOX6MX87JtaYABvo/xJMoNXOaBrRrAY3sR5/XTb1YDEajGLVn0dBVCkwAeVK5xjx8KPaXLjjrADABHZ5DQxWvHaBiCblKA"
    "FV1qAXSw9ACv+RAE6n8/RCEVrTjdL+8KXlF7E+c4EhFVYxjWqjroO0reW3X6+NbN3MZxEPIG+IZZ7AEkygdZJztQNsZw8Uc49MphaIi+thvaFz"
    "NUzaFNMGOfzMtulSJgvtQwwulUAFEHpWXpB8X+YHSBc4f57V+8T3sGYhHoUMAFhnAiDrQ4oeaRr1L8hRMHHsOmRoekabWP7NX7e89YUeQOHALP"
    "YE2nzkzXkC9jlzoy+dorpzoKpCV2Uxa6smZ7uxF4BQBBDoaGxoH2PaydUpQMDkAmhDVda4ADYvQMaQVXYhKwkfALXDHgJM1tArA6eMArLyZ27M"
    "VC3mLlokoFRaRr17ty3DbxPL31YcpgIg0pG01a6bjXimZvwt8RTQzQiYiLcBeyECWtWJZIQapaaHxAG88Bo8fCiUvnrl6qHezJevXBbWjJMimx"
    "D5cF0FYKfDHgHkyfCh1ALpWBDCPuEOk1fh0025fPnKoV6zS5cuTxiT98Fr8pOx8FwpAs4plVBRwhbLupi5UHAAudc4Z6YwrcsQ5IUMwXnrX4QA"
    "3vgwddD95QVCSz2BdvNDY/pf4XpOa+NFnr/gsktEW7q8cTOEjUCO8Mnzj8J7P53TobJi0yI/9tjj07l5P2F1wcX3KlaHUnw6t80F7iGVQrCGXr"
    "jGLNiT0rX1DO9HEBEee/RxdY6HBfgjInjvcf7Rx+BoCpnSPghIqOcSFwEkuYyrYYmZOEDdLPTy4Tr7sfzay+l7BlnWqxDAmUi+XViwlBHYe73V"
    "7kiQgqyMi8UUEuGBZ2PWPTTyr2N+ESZ4D0eE848+huvX161A6pY9XOjl9Oijj8M5gk9hgE8egKzT93EdPOvZCj7atWTvAqUYShmoDInPx+HgXf"
    "ngaRAIjz3+uDrHQwOWALh+fT0pTeeU1+SZ4ZEVgveCN1G1/PYiNMjjkFh5Bw0W4SJgeRvLr5mDc5Y/v+4sBeALHgA3tYymBW+LCfT7C+butSw0"
    "rUzPSHfLXvyEVHtJ6uDEn+coMN6nlBoBuHzpMq5e3Tu0sf/5Rx8NHoCuAfDSrfcaDJTX7qEBL8mP4MpL0j/JfY5C5BmOgMcev3CIQ6YruHjx0i"
    "S2YxB05fGywXkoAM+qfgCNsYuWEuiHudP30AwmYEpbyrgtwwS4NxqsdvutYQbaktMMJtD3BNq+k+ARkK6o5CIVRh4qjZUWNDq7vtjM4OT2gxne"
    "+2T9PXuQc7h48SJ+87d+Z1KLh8QDiDfzE598FB955KMYnIMfRyWUKWb3vuDt+wKV5goE5IblT8eET7Fx8p6Z4ccRwzDgwx9+BJ/45PlFru7Nes"
    "R799u//QFcunQJ5Ch5LcniB09GhUEyjucCXC3CqxKgLrGy+f5/c2Qqnp0HsNzyF7gZOv0A7JifFsb0FmOQm/FKuzKKjTEArZmrmvaa6K4pDZZR"
    "bI+8iSFAM88jiICLly7hzb/ytkId3uLNHBTVW9/2DnzyE+cxDA4+uuFeCL8UaJXxKLAQSCA08v4K2qgkTXnJMQhKJiieYRjwex//BH7lbe8Igu"
    "UPB2YS/n3zW9+Gi5cugQiFsswKz3uf6wA8MjNU1p1wPZKOLAEm0U6N5pX6djE/z8wNION16oUAba0zX+9P2JYnoGJ+toHFQjWZCqHq6lPcMPY+"
    "xfwQqLmPqHa48X702NlZ4S1vfRu894cmpnXOgYjwlre+A6MXlj9c15hcfx/i2una4EVWgHUMn5M9xeuIlnEKK8A+4AReWNAJd4h/ez/iLb/ydh"
    "DRoVqz9XrEm9/yNuzurODXY77XUhH4KRzwQRlyKK5g2Tei3GvsAVDiCwGCIFR1m7IM29yI9nZMP2f5a3e/VFJND4BnPIE5dH+OMdjGaqa5Aw0l"
    "w2xqYRb1/nUZbESqfZ36C0IiBWhKbXmM4xo7qx28/zd/B+/+1V9P1veWu/8BnHzr296BE7u7GMcxCGBGtL1nRWhK3o6K+WPsjtQZwSvmn2j/Lc"
    "lR3it8ISog7xnjuMaJ3V289W3vxPlHH5tluN0sjwkA3v2eX8P7f+u3sdrZweg9mMfp/odUpvde5P8DmBrrIoRi1HyoOCNQQqm6+1LbJ+lZdYIu"
    "bZ+L6dveuzV7c0E/gNJVmOMB8MLaABlC9GIdUlVLpnJi/XvdqUq7+4yiXj4V/8SNHq3BGLgA0xH39vbwb//dj1W4yK1SAATgx3/ip/HIRz+GYR"
    "imkEDgF8rKh2tLgut9VhbIbj+XKUCI9wSFAl+8x7NImwZlGnCARz76Mfz4f/zpQ4IDTPfsR37sJ3Bt71rAe8YU9yd2ZAQ8vS+4FawwEzZ6Rsqm"
    "n1hUGrVtDn8uptefnRtE2lUAdb3yJphA31OYK3tsKZYi6aEIi1bFmirzlS6rQrazBxAt5/TviHFc49TJE3jDG38Zb/6Vt08pt1vkBUQ+wkc/9n"
    "H85E//LE6e2MU4Xof3QWGNBbEl/O6L9FByaxUeAmHxOVs/n91gD+kB+BTjex6TEvA8eQEnT5zAT776Z/HRj3085d9v1Zo5R3jzW96OX3zDL+PU"
    "yRMY1+usLD2H8w9hTgBNfUlvVrwoyYBEQatEo/ty7dK3MYF54d/W8rdCaqUA6g4nPOMJYCtPoNdGzG5d3EsVFiPF0zVLiyYLPCSAxfnms8c4+k"
    "mohBu9Xq/xr37oRypq7E23/kT4N//ux/Dxj38CwzAEVzafe7TWcUOnuN5r7j8XjT5VgFB1FZIMwwiUcfCUhPsc3OpxHOEGh49//BP4dz/6E7cs"
    "DJB9I/7lv/mRJPg+MD3Z638TphExoYItilIRSI+Ai0YqJk6tXXo7l39jLX/5eqMjUKvU92A9AeGdi84kddyTPQY1J7xQtEW/tuSiCrCE/ST4Xv"
    "K9S3c2W1DvPcZxxHq9xsmTJ/CWt70dP/zvfwLOuZtu0cZxQtjf+Ka34NWveR3OnDqF9fr6ZPXHMVv+cP5epDNZxa++KIJhTSOWKcP0Hp+9BvYq"
    "fRZp0wkoHKdzWK+v48ypU/iPr34N3vimt0zKavS3wPo7/PC//wn8ytvejpMnT2C9XicF4BN4yooBygI0TanhpBC46ChUd47TzZRiMRotcvnnhH"
    "9zTKC2/It4AESWxul5Av3aAdsVKhUBqzbj+rupmhKs4i2uY69cwQZluSfQT/LbDesZvYAgYOsAbn3///ODaUOvx/EmCf+IYXD4wAc+iFd9z/dh"
    "DAI/BmHz7AOppdzUAfzzuTeiVHwwhJ29Jv/45A1EFzl7T95n3oH3flornkICL87xVd/zffjdD3wIw+Aw3qQ1Wwcs4vW/+Ev4/n/yzwNYuk73dL"
    "L62fVXOIbgAgiIucoo6Tbrxd6u2sttN9/Pst7LPIO+5bc+2/QAaktueQJlE0Q5nZSbPf9byqAGCYspQdRow2yANZEAo1JfwROQqPYkGGNWAp4x"
    "BovnxzGliV71f/xD/Pbv/C5Ww3DDN7T3k+X//YsX8bf+7vfi/Pnz2Bkc1mEzez8GZTUJILMIXYQFy1kBYfkjDVgUS6XNLdmDwjXOZKPCagaB8i"
    "On8xnXa+ysBpw/fx5/+1X/AL9/8WICLW+0wlwNA973/t/Cq77n+9KmGtdj8OpyiOcDBpBSmJLwU3oGKIulwlZUFajheaKUH+CFwm1jAsuEf7nl"
    "RxPMHgDgxIkTp7znP0eEUy24QFcL1gczPiFeI+Mk67Sf/pua2G48HhGlD8X/16+H5yn8xC8iJ94bz8UhHZLyue7s7ODS5ct4wy+9Gc98xkO479"
    "4nYhx9eO/BZQhiXD8MAx555GP4G3/z7+E9v/penDx5AtfX14MVG0MMO2a31gvrFkMBkeNmUSPAZY277LlEeQ1jSSvF0tbwO8nNFdcrPBHXmxk4"
    "sbuLRz76e3jXu38Nz3vuwzh79naM45juw8GuGWMYBrzzXb+Kv/G3XoVHH30Uq5XDer3GyGMQ/FGvkfcFHjStacqSFLUR8MK9Z91ADbOou86A2R"
    "aZ0B/KQ4szbFGx2BwEIoCvOkf/aG9v70qhAOhU+DDlWX19JTD3eqmNamWw7PVSmUThTwIdtmfsE0i5BWrYpHlDT5uQsxKwlEW8tgBm7ezs4MLv"
    "X8R//vlfxD33PAFPe+pngYgORBHETeycg3MOb3/nu/E//q9/F+9//2/i1KmTuH79+gT8+TFYssL99jomZy8zH75gBepmIdLPqm8faeEulMLU6D"
    "mvk/wMM+PEiV186MOP4Bd/6Zfx0FM/G/fff59YM8J+9EC03NOaEV7zs/8v/ubf+fu4cOECdlYrXL9+PXtIo8foOYUoMQyQSlSmU2NWRLYM89Dh"
    "k1IOJQjQyO+3rfry123BJ5VlsIVfqfm2AlAGVVjrpULe5hToEyPqWfpIY6TUJLR8LQosiVMlffJThEMsPAVS35stHWXvIf4tvjY2k1itVhjHNX"
    "7h9W/AxYuX8Nmf/Zm47czplPLKoAwt2sDR4sdNfPXqHn7sP7wa3/O9/ycefeyxyfJfv5ZAtjFasXHEGC3WmOP0lPNHAfKVws+au9503iivBynh"
    "D0oyurDkkiIg0ceR2ePEiRN4/PEL+P9e/wbs7u7isz/rM7C7uwMiqFBqkzXjKPhE+MQnz+Of/eC/xv/9z/4FwD6w/ybh9+OYFKcfg8UfM/rvJQ"
    "As1k3xJVIqGToUKEKA9jTL5bG8/RrNZALm3P5qkE9LAfjCA8BCS0+FBbcEuy3kbZINiSyBpQAy7kAOaUYWZf+9v3lJ/g7lLYhYI6mFuIDOOaxW"
    "A9769nfhF17/BuztXcNTnvIknD59Kh03p+gySCkZdUCm9jrncHVvDz/72v+M//17/y+85rX/CUSEYXDJik0g1piUQHRXUxrLj7mvQaD5pdjW++"
    "y6el0nQWoLUY5to7HnKa7N3hDE2kurL3Vm3AjTC9577ATF+YtvfBPe+Etvwc7ODh588CnY2dlJa5a8mGRZoQp2SNw3IsL5Rx/FD//oT+AffN8/"
    "xht+6c04eWJ3St2O6yDkOVQaff5bpgO5oElHdmCihXtZO1K0nSuUAO0TyLMxgYMQ/spAKwVAAHD27Nm7rl/373eO7gxrT/aJWJ4Ad/AA/boFSm"
    "QLb5VMNvAC6ZpK950DD50AohjPT9YV5ILQuWRxyQ1w5DAMLvxOGIYBoAHD4DAMw/T84DA4l353NGBnZwfX12vs7V3Dgw8+BV/ywhfg+c97Dp79"
    "8LNw221nZq3Z3t41/Np7fwNve8e78Pr/8ib82nt/HathwO6JXYzRggUrlgQ/PRc2dLJoYrMLsouqdAtMQNn8koLUhlaqSWgduUmpUvidCOTE+g"
    "0OjhycG9Lzzjm4YYBz01pNrw35vYPDarWDvb1rGL3H0x96Gr7kD74An/ech/GMpz8NJ07szq7Z71+8iHe86z1469veiV/8L2/C737ggzhxYhc7"
    "qxXWUVkGToIfOfETMmg6pvWb1iqAv2PIYnjW9Q6J/FT3YCSwZp2iruybSwHO5fdbAH3Lc5ix/GCe9Ln3/OjOjvucCxcunBcKYHw/kbtT6iFLCU"
    "wWbh600zE9d15v+Z+W65/NExG0q+IIxJMpci6/x5ELzwWLSw5wUaDDpg6KIG3W1YABDjSETU3Tv8MwCQC5IWxyh2G1wnq9xpWrezh58iTufeI9"
    "eO6zPxef89mfibvvvhN33Xknzp07i0uXLuOT58/j/PlH8bsf/DDe+rZ34iMfeQSXLl/G7u4OTuzuYBwnDsKUlQgpN+HCeqkEklXjFMvGcECmti"
    "Zke1QEGS5mP8R7RHAaB3GU1oyC8BNRWJOgQB3BuUEogUlBxnWjQShcGjAMA5wbcO3aNVy7fh1nTp/GAw/cj+d/3rPxB57yZNx11x24+667cObM"
    "aTx+4QLOP/ooPvGJR/G+9/8m3vHO9+D3Pv4JXL16FSdPnpg8i/U6WfjI8MtrNYrwyScw0HvO4ZTPa+XH3CbMhwpLD58rA72suCyacYAm2jQtFf"
    "5eXcBBKAcqCu2yKmD2j+7sDLUCcM7dyYl9Qw1r3ov72xbf8hjy65TShlJhlB5DxgWki5JDifhv9AKm3wkUlMBADnB5Q7v4e9jQLliuyrJFJSEs"
    "XXTfXfQoVgPAUy5679o1sGfs7u5id3cHO6sdrMcR169dw961awAmlHxYTd/rg4WH9xgDZ52jYKfCFS38KQXHEgysmY5I9Q0+dFD2JpCUvXkXNr"
    "HwnJIycOq6KVn3QXhW4jmhHCgogHg/hmHA4AZ49lgHTwpEOLG7i53dXawGh2vX17h+/TquXbsG5yitGZjgx3VgRGoBlmszjpmv4CUHQCrO2AxG"
    "vjcSoXzsqiRqKyi3DJcp6DRWgPrTrPuCvbnl771eZwNqBbAyaZRJIElRd1uegE3fpYpZWLr75SQiqUwsmrDkJHAIWKPtouTITq4bBSWQB0FO1F"
    "dil5qCeO8AyvElgzBiBCeCRK70csxT1lSAUMwenhwcO5AfU7hx5tTJtD7sPfauXQWBsFoN2Nk5HXL9YwapBB8hNdzkEaOw7lIR8Cjy2IoWzCqt"
    "hWJeAFJbKzYYaTGs8gHQm+Jgch4eBBfWCs5N3+EI8B4+3DPnkGPlIXRXYpdSjs47kGMwu3BsjzWtQW7CO86cOZ3usR/X2Bunu7m7s8KJ3Z1Ucr"
    "y+vi7YiCxiegHwBX7EpFwZ8GPie3jvdSWgzKBE+rUap5aBQV2MxlCNcQ5E+HvpvCXpRHQwgfo9qzbiqoWNyCIxcFHGW4ISugxY039rN19+Z4n+"
    "VxODkvCL4eCcsMCU1pIb3oNAzHDwgCfATfXcg58EmWmE8w4c67wnezj1EHCT4mA3gODBPIA8gZyfNjUIcA5upJSRIBBYZipgcPNZsvd0d6IUx0"
    "veuiz+EaQWhk7/1XE/K3abbtkWmkvkVnepC5PzAeSHn9RiUHrMI5wf4FzwWAA4JtAAYAQcA46AkSdFwORA7EAh6+EpeBQe4fcSxC0mPMl8vCrm"
    "YqUEcoFXCfhNChUsKgJlLwjWRWX6PtUmV8+RDBOUqU33bQtjTX6bq7tZjgm0K3AvXBAK4MIF4NQp+8RqT0BbjWQ9SDf30C3Dsjvfr4gqF80CCI"
    "OlZyO7KXlYYb9OQuhBcKGllcvL4UfADal6jEdMO5fHSfARNroLVoxdsmbsPBxNSoCdTwqA3aSISMPlKMuZvbAyvqxNiF11olsvXN0J5JNFS2NC"
    "qyGOp4ZbqEKg2MWmsFgB8Y/rSKkFG6VyZALDxWlLDiA3wntM7r0fwW7AMHp4F87FMVxQuuwYxB6OXFrvTMKqOR2S3C2bx6R6D2Rq8pTC88mys+"
    "JGMHgcUyGT97qWgVVHqNAoAaKNGuoBH1wWAMb0CS9l7NkGc0nMvxkmQGZIMIX9k9yv5oCKzBijLnUxKwELG9Cva++hlyWw2FUkNG8xVIREGivW"
    "KlC2eBM26OGdm1x8QqgAc4AfJ7feM0bnwOPk9ieAbMo1Bms2/euJp1iYozXz2ZoVHIU8zyzX94+pRBcV/Tbx7Yua/qwgODW3QAD6POUGqN57RV"
    "zxYQeQ4LRTHq4Uri00ByOC89ErGAE/TO47Rng4ODDID/AAiEY4HiZO6TidAzElgY8uv/NTy3WmHD7mtKwLCkDAT6q5i6j7EKXLqisSZKmvCAlk"
    "1WTZB1LQxSPyD84KNLcEK0eHQaQ6rSKbg4j1l9cLLMkEdD2As2eB69etXKT0BOZcGKvrTzumqasBS4BQKw2JZialETZvDgUoG1oKGxAuyZ8PBh"
    "7heXgKce0UHsAziCYX37vJiyDnwOMI5+LcAB+EPmxoeJB3IOcz+8ARpOOfFcAkdarxpuhGAzFpx/ui/bZovwURs6quxqPXtf9qLkCIZcVOUUWV"
    "FHkA07305CaLP6kqeD+BgZwU6Aj44PEAU+jjHEYK8T7zhMNEZe8m/IXIB4+BUqp2WmhChROzUe/BxmATX7YoEw1Q/CiUqCwE0+5/6nsoCny86A"
    "REZW0KyuY/XDHyDlr45447J/w1qU6FAPICqFICsS7dCgVaSqIN/FnFR2WMQ2ZFkz6eyEiI3uzEJF5lHUDQ5JJOKiC4wZ4AxxgxbexpAzv4YQR5"
    "npB6BshlD8BR3NAEmgLZTCry1Kh/EIBlMWtPWh/ZtFKm9aTVg9z4hiKp+ttzWThV7x4K1p8SYEiTjiSalCIC1uEZ3gHEU2jlyafPOabJC3BTfB"
    "/pgsQEF353nhKDsBn71z5malUWr8mL4iVdrFRU+ykvAAosldmSshNwcy6g2fhjOZe/L8h9q96fJ9i3+pYHv8ovUufNrEAFeQE5Q0DmLIDS0lsx"
    "vR1e9Hqp6xHjJNwDjq4kT0I93bApNiCOYBaBeEKwHSaki/20QZkA76ZcL43Tc6MLbmxwZ4kI7AjkGZP36oQ7G/gJLCx/sa9ZzDfnYly56szDus"
    "8fF3X+qtPRyBWLrpwgLBzqQqkKdEVNthXvJgqNMF3AWALG4cNrzk2ewhhSflH5Bl4GwyWshMkFL0lkYFgXHpWmNv/qi7USY9C8nvGgq/okwKpL"
    "n+G9aomeCb+hMahiAZa/W4N0SwGfY+xt79Ivcfl7DX5Xtnugrb6NDZR5/tqC26OOxAhwom6z0PbFUOofEK09iVNnF4VLjAoPsQLFOI4mC+a9C7"
    "RYArvpvF1E72PVII/BvfWBWOQmxDtIy6QUkAuSnFRoOUVZAoFSYCdXX6DLkcLrvQC9pKfg69l+RXZBUlZZxqySypqYu6Qm3STFkOJeJwZsyns2"
    "/c2eg0vvQX4KJSjE99NaTADsRCzi1L4pVWgiszknXRr2Tp4QU0w2hmjukjn7nuuS5sSH4Lyucb0RFIYaBhIVCEXPaNJ3KOjAUHgTL7LIS6r8lq"
    "L8S16fm8OxaqXo+nPKlnY7kTF8K+UHlSUoGYR1QZBIg5BI9yGCSAz2IbYMoBYoZwUi441TviumBHP/vdHTZNBAGEMcTOPk1o7wk1eguOmsKg2T"
    "Vaz5jxm+TKO7KFl7LubucZpeFKrR/AQY+kjm8azc1skt1gomFbPEyj3RVVnNY4xAtvDEmQnOxWq4KeSZsBCoyrOp4MpN6VUXQMQYFsRiLFBSlJ"
    "xi/4mr4SAyENxYM5F2K1N18XWJicgefxEbkB5W6nqU8v5ILD+OhJ+YsYl6DmJSTQgfl9B92y4/zRB35oVb9trsCz+prEqVBbBacltIvTypyMzr"
    "ufE5htfswVYLcH1R1OUNaAXKCRCMPd1TYUq0wR4hTeeVEqDYCCKUBzsw/IhEhfXkpvBgnDbzGJlxHOJYSORfCj819bTmkkMN8MzxKKocdXRloc"
    "ZbswD8MuEnDrLktIG9zqkI15pUBxwK6VAOZKnoznNiu06eFQV1OoGhE6Y6ufcj6x4MRJQFn8LdoSBwFGhX1J7MzgKFZ3ktMiQQrdC9HP/mY+q1"
    "fK8Ie6TwMxcon8RwRCkwbVPh12bslVyYZS79UsuvQxCVBdAnwar6TVrhUhnUJ9sKG6zjWvTg0rNgkyGoDh+rlyJoSLkijaN7GT7kQx6bHYHZh4"
    "0r1YUPee+QHQhxLiOwWjCRhxwIGANghjFZLweasgkxfODsRierKtzqlMyQQh45i14oCdYc9AT2If/rxfxEGSNrn7UMrVt5XQb7qM18WFtKdGJP"
    "ITvA6dnkPRB5uBGp6QonJZBTkJMyyK7/mryo2NTbhcUaJWXOrHGpGD7BVzP99LCT2NiD84RcX4+N14NlUXgfcZ9gdhrwUoR/rrPPQWECloeR0o"
    "CBot4A3lh5BLXwstE6zKA9NLMEWMwg1B6BKNUN+WcR7qcNTineDSLuxe/gKSUoYmIfS199QP4xhQVEBBqDBxDAPhe3cbB6MRRg6s9AkNWkvpjF"
    "l7N2vsgWZDQcxRw7qNkH2RugaoR62cmmmGsrlGYS1qIVezmtOQp0dI8jPZh4THl+1VgknIMjylmRhf0AoEaUQ69Z2fikBEOLMehlm29GS/ghSF"
    "ResU2XxvA9lH45kDc/W2PZ60Ya8ORJA1UvYzFmWP0BdY1AK39PRcqQjFbhZUnlHINQDQjI1QDMyW1FqmnPSoCDNYpV8URenF8g/PhQMe8RuLDi"
    "BMiFTTABhxQ8gkgYIhVXFZkPGZKI/0OBdrpVdzn0tGzvBYnw+0kZ5tmIQXGEhSSUQCCpTkAcPCcXqNaRDYhI8BGVF9Jtl54WB/Zf3gQRi8l4T8"
    "RaUsMWX3AmLLeJoEg6YD0AVq5L7AINKezJa4pYkT4OKmXptfBXzhRtZfWXxvr1+2iGH0DdeYJSrg0mYJ0FqGP+HjNQumeoUoV1lmAJgxAd3kAr"
    "vIgChhy7egZccPjj6+FaiHN7qwn48eLa4jV5scAE8Jjz1iwQbNDEnIvYBZMNXQjXOZDbTde2mnAkN2UxrVal+Ti3Uk+eiBB+BfyJ2J9EOy+OFj"
    "ucLHOgVEclELki4fnodk3CT+kzac8kfkEMqzxki7GYyWkxasuhMKXSLHsdSvpwWRCVx3wZnX0jrBzAV5mIYOZ9uftWunD5+3hBdoxnSEJZqVYY"
    "gNoYZqGPXVzQYg5KXkCLHqxZgC2E1C5DzsekOicjqoJyOJDZZsk1JspWIWzclDaUNEMq6x0yvWj6TBQAyp6FUt22QlWMMpLAnRb+5KwWFLSM8r"
    "Nujh52rBfuEyF7ASwdJ+Xasxb6gJeQVEyl2iUxFBPa4lNS8FmKWLZeUwJNqGfMGi3piVW7d6kY6hHewsVvhEnlRSUly5rrb3ZR3JDxNzfN164d"
    "WAYoto7dnrxtKIDS3bctc0n6abX75iZ3YCk2kEFHO4apswUl44qSV5/y/xBQM4skIuceuQ6cQgVmBhXXma1c5hi4kCOn8kbK8Ehcg1chAYpxU2"
    "Q3nlQWX1pEYyNz9hZyFovb+zNlJFm49TEfTqAq4hK1AzHFl5SqyNMSC08gZmsolWhDcCWystM8AxIhpB4Yq6+bhcueab0FMFqkSElO/xXgrJd2"
    "pSNAm+Tr+7H+kvqBNqawXc/BpgLQQt6OvVlbxYqzXyoEMvue2QxC7vRHq/sJ6O/UXsNkybISiNaQJBhHMj9PCdySmEL2ChiAbIPNAfiaKg6Joh"
    "tZZv8lp5wNgF7mnnM5M0r3V5WiGrFryVizf2nslVxjkakWGaQjeR4pNA8Vo8F7IKq2dBEDiRAt1GNIoWelNuO/Pp1fUrSkBXrKUULXWsCaScnV"
    "kJnU0JUh8v6a8VN32NmUjLONkpgD9fr8gL6HMlsNaKUBLeGtw4YeqNuvAZDHbr9P8xAs/kBhsny2PCnkiDlpbuA6se9ANOUF78BHTyBd2JjYbI"
    "xis5CyZ6ruvr72AoUmCnRVofTiWoMF+CbQe5W2KsKKouBKu2NlUVUp9Pl4WZC5Xh+Xd97kWEgjITVI6FREoq9DsR5qpAh7BQYmwZVKACj6HmRw"
    "kFgYFy5CK+UpKRdgxtJuQsRZZtHnPY45TIAXeROrhQTcit3XPrkyVVhmCUpMgJupxzLm73UMKuOdCpuQJC5w5Lnk7r8iRIjCm0LOTnaThaRIhF"
    "xNjzGRY6pj0GoeYtzzPgu9MkzhuRjbJ2yjQK7D+yTvoESNo+fEzMLJIVW3oHI/AlzkQliYpzoKSe0FCD5092WvQwmVlVA5BqNdRj6d/J25S5fG"
    "BIqe/ZQ6IpdEKAEc52YRGoFYWIdvewjbCv927ytZngegADAz5gvd9ITWoNJl70+J0QNCW1kAVmmOkj+get4JxMsLS8eCNMSWO03Z2pGwtiQLP2"
    "JsHzY5Oq5XVBFUeuaKD2C07vL1WDSJbKvnkl7yZXRhosZcvCiBUBbK0wn2Ymp3UE6WpkKBxVjbAh0NDKkVccc+ClzwEDLgqCdFytl+MtXpIfv6"
    "lfGKN7IP21jyJe7+/PGWCn6NCSybzLxYAZQkHZsejAoYnJuJnhVBizdQu/ttj8DiGXCbi0MiJuds2QgajaciRJapKAFnAYKH0GZ3ZQppjX1wY8"
    "PVO8u6wWzF+vuZ0K2HMk7iQaixgCLHrLwC0oci0dEJJSjbOl+Z3IkUXNUwRIz0lOnnYnCsBAHzZATWBf7dvhe0QVpviYewVPh5kxu20WNjBVDX"
    "59uWXoFwzV4CVg2AjPn7I5PkObT4CJX3kNxZERkTshiLbEAqUItxq0SiqW5UqjLJgpxh1jAkBcISG4MCx5NFoioPXn+nhVgf1IMVgCdddyrbW1"
    "OR8eA6AlL3JqFunfQYF7Ag1yQB1W1B4AAaFC3WTGZaaInC5I3y+fvP6y+P9bd9rLbfEGU/wFaKL/YUbDMMrX4C7SyAzSRshQWtvRxhIRKItHxD"
    "7CkQq+jUzVfchcK3TuU4CsFowhuKZhuzD2UBsWT2iWk9+bN1hqS/ccrXaYHiKMuZBQAI0h4Bc2obQNHjYdHCNRGNynRDG3vSFF2pwEu6c83hN3"
    "wBzaBsXj53QtPloUFvXNetFP59KIASGNSWvs4ScOXyWh6D2fobPY+g3Tm4rwxIofwy/aXG30K27qJUAafiy6KTLkmXmLl9DpZOYFHNp7gA2gBP"
    "lW3lRbf4EizwEb3WMntTK9Lai4JE/Ot8RTDokUSUD5Y4CZTLkan0WLoCVYQb0P33M+2AAatArfREmJVKwCLhXD7Zt4+dbe/uay/5YDy9FQ7sUV"
    "YDcsfq1JwAew6AldLroZ5oYgQdE6w8jowSayYhGlYmvVfxCcS5pBY7HSVQhqLQ+IM08ryAnGLHnxqXsCjWsu6iefwGxsAWUFtaKdnZxyZ4Sm1o"
    "hjTMjQyKOj5VgGa2H9xL3C1E9Vvh7maW3C4DxgwofrBh3gEqABhuaEtTUpGK6jMNJZNMNxjBFh5BSwJ1u+epoagABEmnAyk1jixUG1fRZ3NZqO"
    "kNGNdgDvTYDr/Z9vXZe19IN1Pp3rOgYtu6hYprtogsLGs6REMYeYCsf3tuPm+xZnPkm2VeQV+x7BcMvGUKQLuaPQahTkW1w4IaUFw2V2BzjwBQ"
    "1Ycl4GOxaKXlLrIiFQWhCkE3ZXg1h3nfwkerMrREeOu7yZUCJMhJBsTmIWAhpswSJ0GDGblciG3XnRYK/zymMjfFtz4u37A7eOAKoLTc5nRf06"
    "Uh9PoJlCSfHpZQAyQWj6A9lcVKOQpUo2wJb9WJZrKMrE5UDy/tIVDSX0kT0mS5NO1bB2wDAs4h47IUldX5WxEcycxGbiuirfwcj1UQvJZlPee4"
    "KtvF+JsU7yxl/B0k0HdTFUDLgteVhXrzlbRUe2owG5mDnovf8whKIKyc1trSyrVAk+6uWSwDb7BORUqa7Iozq/NsLxMzCz5sKPx2FZz2+tQMCB"
    "s6no+lmZeJdBcO6ffXX1bN14/xl8b6m1T4VYr0JiiAG6tqCm1rzRrUJAtqzh9ohQY9RVA2Ia1nFLBRw9BjpaBi1cnnrUIo2+rSrLWoJyS3gbzN"
    "Ngvv61723dq50tdlVrai43ZTdss9mU1i9jmlt9wz3vx9N0j401GdCKiGGyn8UiBEmTvmqZIoIkdDEAseuj5+6/qXNnTYzCqASzR9yXF4sSU+yA"
    "1BBwgnLF87alyzpiVz0d7AzqguC2NaTWWWxuybCn99HcvCthvt7ovHEBPKbrr6379ARL96Iz0BLqaqSv5AL0bNTTFpYT1CSxnMvb/+TP4sbSS8"
    "5SbL3X1rxWDHnEt/DtaKb29MNj9fU9jRGqzRWnfMKs/W9yxVvLb7vtyFn6siVJ2fbw5qi0nWf/8CAIohwHVmfsyGa274+Sh3vx4h3ropPANsaa"
    "Hv9xfoKxU7vKAZIIcWC9/y2B2N2J077ytDn7nQZsl7sWDt50PAnrAvnabbOv5mdfX9z88J5zZAoKaJ31yBm2Qd16UCwM0+k1KYdYuvnrLQKD01"
    "O7TW7cTs/gJzsTE1NiXPAo9d/GBLazxPiqKOYuANzpc3EDqesdz966w9tM2Uie1R8cxazJ3f5sDoZp+5JeJmYgBDuIB3EtEtODMqYrFNCCs8E9"
    "dzU+D7bnh9DEvY5915dEOUbWJ1O0TRoY4VgrT+nr8e7n6fbvy6qTfDDWyAFikP263fzCuZP84STGE+jNheURys4Ids2DsjFiAHg3zsFisj9IaQ"
    "lALBbFf99bIAtaWyyou5Gau1LHorht2fBSC1Ji3FUApiKxuwzMVephznvs9G1gltglOPj6HXs+1pLLf0m3T16WEKm4UUNwXdX3oNSdZXAhh4bz"
    "jJAbf40esstHQySq+9uO3mbiK88zG/lSbbPMZHJy6nDb2PG3GPLOzEEvg5a2y3ku8J+ybxsx2j7/fz8++/Edz9fT6GUKvz3niqq3x2468Dw0UA"
    "t2EuQX0TPQK92WgBnVduUDJ4B0Dd9bj8LDWEdyl9t87xt4c1bIIfzBUAbQrs0cxrm2zeHrmoPRSjRXKaj683s/R1950bl/NfAhzeIsEiABcnWZ"
    "+ec/HK9vb2PsaM84ftrFvDRpdec516Y/V8NYuWbGWiy5rngL3N3NHl3IVt7nnZzaZnra33bq/ArRSchRn0QbXl59GPtZe33tq+fv/QWXzrXM/v"
    "7e19rFQADsBlgN8YgEB/iE7Y1K6bt0qKQk+NDkZ13CY3YKQSL6V/2sDffB7fAvlawJ+1+dqhTs97mANT299rAYPWOtWYQXkPW+uzTOgsMHRz4J"
    "ULZd/P45ceBjMfZuH3ge7+xknWp5YtgQk4MQKJ6F37MDc32SOwyEFLLeK2QtS23vsLdzbPCrQQ+dZr2/z0jr1pHQLPNfzY0BjYvQu2y7JkZbSc"
    "z6A9hcNr8cvNJmTcRRAwWXzv8VbnDgcQuCy2KqsDrbZj3IyfyxkEVl+CVq1CGWvPxfhLy5iXgINmn0Esa52+rffVsuQ1aHswDSzn8/zYAhMp3X"
    "TaWgkfwhh/EQDoPd4qZd7Jqz91aueNzPgQ9lcfess8gnY8PsfQYwNfYGwaYrRmwW2SgtvMY6jdZst9XR4OzL9WH/9gaMllWNGvp+AtBL7EkAjb"
    "kH2OkMWvrCAzPnTq1M4b5c2SCsA9/vjjjzl3+HCA5RiB5lbHmH+55eGq9mBzF98SxnnXfH7G26wqLJQbNZSEJURLXqMDE+4+ZlBmZw4KG+AtgM"
    "WSq89HUfhT/O8cv/Hxxx9/DKlla1YA6Xfv6XX4lHlsIlR9RbG/nHsJEPFsTL/dtW7nEh+Ey94T9jJ275N4aGMwrfaw+ECyCLeAq39jtUCWbWft"
    "+nC1p5504gTeQ0TncEv5AAcfKszzCZbe8F7jkn2dpT2vb/F19d9jkaNazy095kLv88ABs1bKTrI9tzsmb7gXjor7z4/v7eFZwJUPy4tzxRsdcO"
    "XDRPTzNPFwPT4lH1yMKNvUyumS5s1rAvouZz+2rkuPJdlJCnRpbS0vo3TDS3S//CmFrgZOYYQOB5Mia3sS3MBxlgF5RyCFt1/3n4no54PwO9QN"
    "QXQYwIxXG0Hl0Rb5RtvxND12Y+tEDWVgNyY5GOCPu1hDGavKOnMiDrUVXJRGy05I8bXYok1iKfp76u9oYQb7F/o6lud9Ca2+T5uN3j6Kzm8AAF"
    "9tyTzZPvDp+0+c4F8hovs/lcIArQCs6am69qCfupufvmMVs8wf96DvPd/Czy8XyE1m7G1+/OXTcj/lXN3J/X9kb4+eD1x+pLypzvjAAFx+xDn3"
    "Q0cpG7DNprDWS1q+MlRob0qaAf5Kq1V3CNofoWj/wN2NsoKbMAaj97Fpm7T9WfpP6UdA/90PBeEfygV1La2xXuNfMvOlxns+vdSocIXbeMD2br"
    "3sVTCnEG6MojjYMKvEFHLMzkXZ9TLK7bb361M0pt/k4Zj50nqNf9ly54bG7nTeX//YarXzhQA9HcD46a4I2lkDuknuvHTJafH5Lu3UY32+VYu/"
    "wOucbeu2bVQpFcinWprugB8jQA7Az1y7dvkfBfmtvHnXBw7Gf/ypigFsJ3y29T+4LMBmnkP5o+sk2n0HS0TfKpmuC116lrvd4fcgwgs7z79EyX"
    "zab1gOMtwE9HuC7QDwyZOnXwfQVwA84hDXCByS9W4u72Y1AQf1/Ufve+Ys/I0elPEpZP0HgP/T1auXX4I8eglLPQCpQV6FqYMocOxvbWGxS2Dx"
    "RnkKfBOv6cZgBqWF3352w6f9pgOA60F2ux78MHOgYRzH31qtVp8FuOcFLeKO13h/WEJ7E9ezFG9eyvDGWPKMI5RVjMeW/QY9/GT9/b/a27v6D4"
    "OMj9siMQ4A7+7uPs251RsA3IFPMYLQYVQO9qRZ2scswJsr7FqJWcNDjx831OUEHvN+/cXXrl37jZ77P+cBSC/g46vVzkBEX4HjjMBNVwqbxefS"
    "C5wnK9m4xZKegUs9nWNbcTNjfyIaAPztvb2rPxHk2y/ZMXPvIQC7J0+efj1Anw/wcShwuNUG9EwE2UikdsdlAVJsxV6PVz823UfA9XcAv+Xq1c"
    "tfAuAaFpBUlghxPMDV9Zq/A+BrG5mC48ct8gSli66LjMo2WuVrNWvu+FYfjRvO1yYZxdWlN27Y4AsG79cfDqHAlx2HAseP48fhc/2vXbvyb5e4"
    "/puEAPK9DgBOnjz1aiL3VczH3IDjx/HjMAg/s//Zq1evvDyHA8vctk0seIwnRiJ8KzN/BA164fHj+HH8uFlxPxwzf4QI3xq88o2KINwWXzhcuX"
    "LlI8zjtwqM+jhIPH4cP25J3E/EPH7rlStXPrKJ678pBlDhAeM4vm8YVr/nnHt50DzH/IDjx/Hj5gl/dP2/c2/v6g9jhvBzkApAKIH1Lw/D6jYi"
    "ehGOQcHjx/HjpsX9AFbM/Pf39q783W2Ffz8KID5W47h+7Wq1cy+AFwBYHyuB48fx44Y+1pgG+nz/3t6VvxB+3xqH268CYABuvb7+6mMlcPw4ft"
    "w84b969fJ3IoPwfKsUQHwcK4Hjx/Hj5gv/vtseHWQOv1QCx8Dg8eP4sf9HbM9/4MJ/0AogKQEBDMYLOFYCx4/jx+YPH2THBcDvLxyk8N8IBQBM"
    "2YHXDsPq4865rw4XcJwhOH4cPzZ7jAAGIiJm/jMC7T/Qbqc3isYbUoQ7bwLwpUS44zgkOH4cPzZy+QdmfIgZr9zbU/z+AyXdDTfwIoZxvP6+3d"
    "3VjwJ4JkBPO/YGjh/Hj1mr76Yf/lnn8LVXr155K/aR579VCiApgfV6/fh6vf6h1WqHAbwogBnrY2/g+HH8ULIyBtm4DuBvXb165U+v1+sLN1L4"
    "b7QCiBfmAGC9vv4Lq9Xwc8z0DCI8GIT/OF14/Ph0f6yDHDpmvIHIf8PVq1f+NXL17Q0ttrsZpbwxZhnW6/UHxvH6v16tdvaY+WEid3u4wOMOQ8"
    "ePT0d3HwANzPxxInrV3t7lP71er3/nRsX7t0oBqJAAwHq9vv76YTj5U4C/nYg+Dzm14Y9Dg+PHp7ir74V1J2b+F8zDt+7tXfoPQSncUJe/fNwK"
    "QYsXPwLAiROnX0LEfwmgl4rec9EtOlYEx49PsRg/7nF+LTN9797e5dcJY3xTrP6tVgDx4ZCzAjhx4vRLAXw7Eb+MyJ0KfenG4r3Hj+PHUbP2wJ"
    "TPB7O/wkyvAfBP9/Yuv1YIPuMWNdY5DEKlNN/p06efM474ZgBfR4QHhFdwrAyOH0dK6OPeZcZHAPzoMOAHL1++/A7LE75Vj8MkSEoTnjlz5onr"
    "NX8NgJcR8YsBOieUQXSpUp/CY6Vw/LgFwg5hvELImlz8x5np5wC8ZrWin7p06dLvWZ7vrX4cRqEJRAis4xMnT558CrN7CYCXAHgBER6cXCp5H5"
    "LykLUHx4Di8eMgBF2OZSbthcaJTQxm/C6ANwF4HZF/3dWrVz8ojhPr9g9VD83DLBwkwoO0aHfdddfZS5eufjERPp8ZDxPhCwDcB+AUhRaFfDx/"
    "6vhxIzak3l9XAHyUGW8mwruY8ZYzZ06+4fz58xcMYzbikPbNPCrW0VQG4XHqxIkTDwDDU53jp3qPB4jwMICBme4g4oeOt+7xY2vzz/TrRPwYgJ"
    "EZ73IOH/Ge3geM79vb2/tIUAQ4SkJ/FBVAec7RBZtzqRxw9o7jbXz82P5x4bH5PaZ4LHzUhOnIe2bFDwTAchwLHD8OUk6GAhfgo77H/n+/IgKo"
    "jIR7CAAAAABJRU5ErkJggg=="
)
LOGO_ICO = (
    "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"
    "wKqQ=="
)
SAYFA = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Boby</title>
<link rel="icon" type="image/png" sizes="256x256" href="/logo.png">
<style>
:root{
  --zemin:#faf9f5; --yan:#f5f4ed; --kart:#fff; --balon:#f0eee6; --ustunde:#eae7dc;
  --yazi:#1f1e1d; --soluk:#6b6a63; --cizgi:#dedbd0; --vurgu:#c6613f; --iyi:#3f7a4d; --kotu:#b3392f;
  --golge:0 4px 20px rgba(31,30,29,.06); color-scheme:light;
  --serif:Georgia,"Iowan Old Style",serif; --duz:"Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;
}
:root[data-tema=koyu]{
  --zemin:#262624; --yan:#1f1e1d; --kart:#30302e; --balon:#141413; --ustunde:#141413;
  --yazi:#faf9f5; --soluk:#b0aea5; --cizgi:#454540; --vurgu:#c6613f; --iyi:#8fc79b; --kotu:#f0958a;
  --golge:0 4px 20px rgba(0,0,0,.18); color-scheme:dark;
}
*{box-sizing:border-box}
html,body{height:100%;margin:0}
body{display:flex;background:var(--zemin);color:var(--yazi);font:14px/1.45 var(--duz);overflow:hidden}
button,input,textarea{font:inherit;color:inherit;background:none;border:0;padding:0;margin:0}
button{cursor:pointer}
button:disabled{cursor:default;opacity:.45}
:focus{outline:none}
:focus-visible{outline:2px solid var(--vurgu);outline-offset:2px}
svg{display:block;flex:none}
[hidden]{display:none!important}

#yan{width:272px;flex:none;background:var(--yan);border-right:1px solid var(--cizgi);display:flex;flex-direction:column;padding:10px 8px}
body.dar #yan{display:none}
.tepe{display:flex;align-items:center;justify-content:space-between;padding:4px 4px 12px 8px}
.ad{font:600 19px var(--serif)}
.simge{width:32px;height:32px;border-radius:8px;display:grid;place-items:center;color:var(--soluk)}
.simge:hover:not(:disabled){background:var(--ustunde);color:var(--yazi)}
.satir{display:flex;align-items:center;gap:10px;width:100%;min-height:34px;padding:6px 8px;border-radius:8px;text-align:left}
.satir:hover{background:var(--ustunde)}
.arti{width:22px;height:22px;border-radius:50%;background:var(--vurgu);color:#fff;display:grid;place-items:center}
.baslik{color:var(--soluk);font-size:12px;padding:16px 8px 6px}
#liste{flex:1;overflow:auto;min-height:60px}
.gecmis{display:flex;align-items:center;border-radius:8px}
.gecmis:hover,.gecmis.secili{background:var(--ustunde)}
.gecmis .ac{flex:1;min-width:0;padding:7px 8px;text-align:left;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gecmis .sil{width:28px;height:28px;border-radius:6px;display:grid;place-items:center;color:var(--soluk);opacity:0}
.gecmis:hover .sil,.gecmis .sil:focus-visible{opacity:1}
.gecmis .sil:hover{color:var(--kotu)}
#govde{border-top:1px solid var(--cizgi);margin:8px 0 0;padding-top:8px;min-height:0;overflow:auto;flex:0 1 auto}
#hey_durum{display:block;margin-top:1px}
#hey_durum.dinliyor{color:var(--iyi)}
#hey_durum.dinliyor::before,#durum.hey::before{content:"";display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--iyi);margin-right:6px;vertical-align:1px}
#hey_durum.soru,#durum.soru{color:var(--vurgu);font-weight:600}
#hey_durum.soru::before,#durum.soru::before{background:var(--vurgu);animation:nabiz 1s infinite alternate}
@keyframes nabiz{to{opacity:.3}}
#kutu.dinliyor{border-color:var(--vurgu)}
#robot_durum{font-weight:600}
.alt{color:var(--soluk);font-size:12.5px}
#adres_formu{display:flex;gap:6px;padding:4px 8px 8px}
#adres{flex:1;min-width:0;height:34px;border:1px solid var(--cizgi);border-radius:8px;padding:0 10px;background:var(--kart)}
.dugme{height:34px;padding:0 12px;border-radius:8px;border:1px solid var(--cizgi);background:var(--kart)}
.dugme:hover:not(:disabled){background:var(--ustunde)}
.dugme.ana{background:var(--yazi);color:var(--zemin);border-color:var(--yazi)}
.anahtar{width:32px;height:18px;border-radius:9px;background:var(--cizgi);margin-left:auto;position:relative;flex:none}
.anahtar::after{content:"";position:absolute;left:2px;top:2px;width:14px;height:14px;border-radius:50%;background:#fff;transition:transform .15s}
[aria-checked=true] .anahtar{background:var(--vurgu)}
[aria-checked=true] .anahtar::after{transform:translateX(14px)}

#ana{flex:1;min-width:0;display:flex;flex-direction:column;position:relative}
#ust{height:48px;flex:none;display:flex;align-items:center;gap:8px;padding:0 12px}
#ust b{font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
body:not(.dar) #ac{display:none}
#akis{flex:1;overflow:auto;min-height:0}
#mesajlar{max-width:736px;margin:0 auto;padding:16px 24px 32px;display:flex;flex-direction:column;gap:22px}
.sen{align-self:flex-end;max-width:85%;background:var(--balon);border-radius:14px;padding:10px 16px;font-size:15px;white-space:pre-wrap;overflow-wrap:anywhere}
.robot{font:16.5px/1.65 var(--serif);white-space:pre-wrap;overflow-wrap:anywhere}
.dusunen_kim{color:var(--soluk);font-size:11.5px;margin-top:-16px}
#beyin_uyari{display:flex;align-items:center;gap:12px;background:var(--kart);border:1px solid var(--kotu);border-radius:14px;padding:10px 12px 10px 16px;margin-bottom:10px}
#beyin_uyari span{flex:1}
#kulak_satir{cursor:default}#kulak_satir:hover{background:none}
#kulak_satir .alt{margin-left:auto;text-align:right}
.bilgi{color:var(--soluk);font-size:13px;white-space:pre-wrap;overflow-wrap:anywhere}
#dusunen{display:flex;align-items:center;gap:12px;color:var(--soluk)}
.goz{transform-box:fill-box;transform-origin:center;animation:kirp 2.4s infinite}
@keyframes kirp{0%,86%,100%{transform:scaleY(1)}93%{transform:scaleY(.1)}}
@media (prefers-reduced-motion:reduce){.goz,#hey_durum::before,#durum::before{animation:none!important}}
#selam{display:none;align-items:center;justify-content:center;gap:16px;font:400 38px/1.2 var(--serif);padding:0 24px 28px;text-align:center}
body.bos #akis{display:none}
body.bos #selam{display:flex}
body.bos #ana{justify-content:center}
body.bos #ust{position:absolute;top:0;left:0;right:0}
#kutu_dis{width:100%;max-width:736px;margin:0 auto;padding:0 24px 10px;flex:none}
#kutu{background:var(--kart);border:1px solid var(--cizgi);border-radius:20px;box-shadow:var(--golge);padding:14px 12px 10px 16px}
#kutu:focus-within{border-color:var(--soluk)}
#soru{display:block;width:100%;resize:none;min-height:46px;max-height:220px;font-size:15.5px;line-height:1.5;padding-right:4px}
#soru:focus-visible{outline:none}
#soru::placeholder{color:var(--soluk)}
.araclar{display:flex;align-items:center;gap:6px;margin-top:6px}
#durum{flex:1;min-width:0;color:var(--soluk);font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#beyin{display:flex;align-items:center;gap:6px;height:32px;padding:0 8px;border-radius:8px;white-space:nowrap}
#beyin:hover:not(:disabled){background:var(--ustunde)}
#kayit.acik{background:var(--kotu);color:var(--kart)}
#gonder{width:34px;height:34px;border-radius:10px;background:var(--vurgu);color:#fff;display:grid;place-items:center;flex:none}
.not{text-align:center;color:var(--soluk);font-size:12px;padding-top:8px}
#menu{position:fixed;z-index:5;width:270px;background:var(--kart);border:1px solid var(--cizgi);border-radius:12px;box-shadow:0 8px 30px rgba(0,0,0,.18);padding:6px}
#menu button{display:block;width:100%;text-align:left;padding:8px 10px;border-radius:8px}
#menu button:hover{background:var(--ustunde)}
#menu [aria-checked=true] span::after{content:" ✓";color:var(--vurgu)}
dialog{max-width:400px;border:1px solid var(--cizgi);border-radius:16px;background:var(--kart);color:var(--yazi);padding:22px}
dialog::backdrop{background:rgba(0,0,0,.45)}
dialog h2{font:500 21px var(--serif);margin:0 0 8px}
dialog p{margin:0 0 18px;color:var(--soluk)}
dialog label{display:block;margin-bottom:12px;font-size:13px}
dialog input{display:block;width:100%;height:38px;margin-top:4px;padding:0 10px;border:1px solid var(--cizgi);border-radius:8px;font-size:15px}
dialog textarea{display:block;width:100%;height:150px;margin-top:4px;padding:8px 10px;border:1px solid var(--cizgi);border-radius:8px;resize:vertical;line-height:1.5}
dialog input::placeholder,dialog textarea::placeholder{color:var(--soluk);opacity:.8}
#gunluk_kutusu{width:min(480px,calc(100vw - 32px));max-width:none;max-height:calc(100vh - 32px);overflow:auto}
#gunluk_mesaj{white-space:pre-line;color:var(--yazi);font-size:13px;margin-bottom:14px}
#gunluk_mesaj:empty{display:none}
dialog div{display:flex;justify-content:flex-end;gap:8px}
.guc_isler{display:grid!important;grid-template-columns:1fr 1.35fr 1fr;gap:8px;margin-bottom:14px}
.guc_isler .buyuk{grid-column:1/-1;height:52px;font-size:16px}
.guc_isler .dugme{height:44px}
#acilis{width:100%;margin-bottom:16px}
#sayac_kutusu{text-align:center;width:320px}
#sayac_kutusu b{display:block;font:500 64px/1.1 var(--serif);margin:6px 0 10px;font-variant-numeric:tabular-nums}
#sayac_kutusu .dugme{width:100%;height:46px}
#tel_guvenli{background:var(--balon);border-radius:12px;padding:12px 14px;margin-bottom:14px}
#telefon_kutusu #tel_guvenli{display:flex;gap:12px}
#tel_guvenli>span{flex:1;font-size:14px}
#tel_guvenli b{display:block;font-weight:600}
#telefon_kutusu{width:min(600px,calc(100vw - 32px));max-width:none;max-height:calc(100vh - 32px);overflow:auto}
#telefon_kutusu p{margin-bottom:12px}
#telefon_kutusu p b,#telefon_kutusu li b{color:var(--yazi);font-weight:600}
#telefon_kutusu .tel_ust{justify-content:flex-start;gap:20px;align-items:center;margin-bottom:14px}
#telefon_kutusu .tel_ust>div{display:block;min-width:0;flex:1}
#tel_durum{display:block;font-size:16px;margin-bottom:4px}
#tel_qr{width:196px;height:196px;border-radius:12px;border:1px solid var(--cizgi)}
#tel_uyari{color:var(--kotu)}
#tel_uyari:empty{display:none}
#telefon_kutusu .tel_adres{justify-content:flex-start;align-items:center;margin:6px 0 2px}
.tel_adres code{flex:1;min-width:0;padding:7px 10px;border-radius:8px;background:var(--balon);font:12.5px/18px Consolas,monospace;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#telefon_kutusu details{border-top:1px solid var(--cizgi)}
#telefon_kutusu details:last-of-type{border-bottom:1px solid var(--cizgi);margin-bottom:18px}
#telefon_kutusu summary{padding:11px 2px;font-weight:600;cursor:pointer}
#telefon_kutusu ol{margin:0 0 14px;padding-left:22px}
#telefon_kutusu li{margin-bottom:6px}
#tel_digerleri{display:block}
#telefon_kutusu>div{align-items:center}
#telefon_kutusu>div span{flex:1}
@media (max-width:560px){#telefon_kutusu .tel_ust{flex-direction:column;align-items:stretch}#tel_qr{align-self:center}#telefon_kutusu>div{flex-wrap:wrap}}
@media (max-width:700px){#yan{position:absolute;z-index:4;height:100%}#selam{font-size:29px}}
</style>
</head>
<body class="bos">
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
  <symbol id="yuz" viewBox="0 0 64 64">
    <rect x="2" y="6" width="60" height="52" rx="17" fill="#0c0c0e"/>
  </symbol>
</svg>
<nav id="yan" aria-label="Sohbetler ve robot">
  <div class="tepe"><span class="ad">Boby</span>
    <button class="simge" data-yan aria-label="Yan paneli kapat" title="Yan paneli kapat"><svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2.5" y="3.5" width="15" height="13" rx="2.5"/><path d="M7.5 3.500v13"/></svg></button></div>
  <button class="satir" id="yeni"><span class="arti"><svg width="12" height="12" viewBox="0 0 12 12" stroke="currentColor" stroke-width="1.7"><path d="M6 1v10M1 6h10"/></svg></span>Yeni sohbet</button>
  <div class="baslik">Son sohbetler</div>
  <div id="liste"></div>
  <div id="govde">
    <button class="satir" id="robot_satir" title="Robotun adresini değiştir"><span><span id="robot_durum"></span><br><span class="alt" id="oda"></span></span></button>
    <form id="adres_formu" hidden><input id="adres" aria-label="Robotun adresi" placeholder="192.168.0.25" spellcheck="false"><button class="dugme">Bağlan</button></form>
    <button class="satir" id="hey" role="switch" title="Sesin yalnız bu bilgisayarda yazıya çevrilir ve saklanmaz. Beyin olarak Claude seçiliyse, sadece sorunun yazısı Claude'a gider."><span>Hey Boby<span class="alt" id="hey_durum"></span><span class="alt">Sadece bu bilgisayarda dinler.</span></span><span class="anahtar"></span></button>
    <div class="satir" id="kulak_satir" title="Sorunu yazıya çeviren model. Ses bu bilgisayarda kalır.">Kulak<span class="alt" id="kulak_yazi"></span></div>
    <button class="satir" id="dans"><span></span><span class="alt" style="margin-left:auto"></span></button>
    <button class="satir" id="gunluk">Günaydın ayarları<span class="alt" style="margin-left:auto"></span></button>
    <button class="satir" id="lamba" role="switch"><span></span><span class="anahtar"></span></button>
    <button class="satir" id="sesli" role="switch">Sesli cevap<span class="anahtar"></span></button>
    <button class="satir" id="tema" role="switch">Koyu tema<span class="anahtar"></span></button>
    <button class="satir" id="guc">Bilgisayar<span class="alt" style="margin-left:auto">Uyut, kapat</span></button>
    <button class="satir" id="telefon">Telefonu bağla<span class="alt" style="margin-left:auto"></span></button>
    <button class="satir" id="kisayol">Masaüstü kısayolu<span class="alt" style="margin-left:auto">Ctrl+Alt+R</span></button>
  </div>
</nav>
<main id="ana">
  <div id="ust"><button class="simge" id="ac" data-yan aria-label="Yan paneli aç" title="Yan paneli aç"><svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5"><rect x="2.5" y="3.5" width="15" height="13" rx="2.5"/><path d="M7.5 3.500v13"/></svg></button><b id="sohbet_adi"></b></div>
  <div id="akis"><div id="mesajlar" aria-live="polite"></div></div>
  <div id="selam"><svg width="50" height="50" viewBox="0 0 64 64" aria-hidden="true"><use href="#yuz"/><rect class="goz" x="18.5" y="23" width="8.5" height="17" rx="4.25" fill="#faf9f5"/><rect class="goz" x="37" y="23" width="8.5" height="17" rx="4.25" fill="#faf9f5"/></svg><span id="selam_yazi"></span></div>
  <div id="kutu_dis">
    <div id="beyin_uyari" role="alert" hidden><span></span><button type="button" class="dugme ana"></button></div>
    <form id="kutu">
      <textarea id="soru" rows="1" aria-label="Mesajın" placeholder="Bugün sana nasıl yardım edeyim?" autofocus></textarea>
      <div class="araclar">
        <span id="durum" role="status"></span>
        <button type="button" id="beyin" aria-haspopup="menu"><span></span><svg width="10" height="10" viewBox="0 0 10 10" fill="none" stroke="currentColor" stroke-width="1.5"><path d="m2 3.5 3 3 3-3"/></svg></button>
        <button type="button" id="kayit" class="simge"><svg width="18" height="18" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><rect x="7" y="2" width="6" height="10" rx="3"/><path d="M4 9.500a6 6 0 0 0 12 0M10 15.500V18"/></svg></button>
        <button id="gonder"></button>
      </div>
    </form>
    <div class="not">Boby bir yapay zekâ ve hata yapabilir. Önemli bilgileri kontrol et.</div>
  </div>
</main>
<div id="menu" role="menu" hidden></div>
<dialog id="lamba_kutusu"><form id="lamba_formu"><h2>Lambayı bağla</h2><p>Tapo uygulamasına girdiğin e-posta ve şifreyi yaz. Şifren saklanmaz, sadece lambanın istediği anahtar bu bilgisayarın şifre kasasında durur.</p>
<label>E-posta<input id="tapo_eposta" type="email" required autocomplete="off" spellcheck="false"></label><label>Şifre<input id="tapo_sifre" type="password" required autocomplete="off"></label>
<div><button type="button" class="dugme" id="lamba_vazgec">Vazgeç</button><button class="dugme ana">Bağla</button></div></form></dialog>
<dialog id="gunluk_kutusu"><form id="gunluk_formu"><h2>Günaydın ayarları</h2><p>"Günaydın" deyince havayı ve o günün derslerini söylerim. Şehrin adı hava durumu için Open-Meteo'ya gider, ders programın bu bilgisayarda kalır.</p>
<label>Şehir<input id="sehir" autocomplete="off" spellcheck="false" maxlength="80" placeholder="Örneğin İzmir"></label><label>Ders programı, her satıra bir ders<textarea id="dersler" spellcheck="false" maxlength="8000" placeholder="Pazartesi 09:00 Kontrol B204&#10;Salı 13:30-15:20 Devre Analizi"></textarea></label>
<p id="gunluk_mesaj" role="status"></p>
<div><button type="button" class="dugme" id="gunluk_vazgec">Kapat</button><button class="dugme ana" id="gunluk_yaz">Kaydet</button></div></form></dialog>
<dialog id="guc_kutusu"><section id="guc_secim"><h2>Bilgisayar</h2><p>Her gün için en iyisi uyutmak: hemen açılır, telefondan da uyandırabilirsin.</p><p id="guc_hata" hidden></p>
<div class="guc_isler"><button class="dugme ana buyuk" data-guc="uyut">Uyut</button><button class="dugme" data-guc="kilitle">Kilitle</button><button class="dugme" data-guc="yeniden">Yeniden başlat</button><button class="dugme" data-guc="kapat">Kapat</button></div>
<button class="satir" id="acilis" role="switch"><span>Windows açılınca Boby de açılsın<span class="alt" style="display:block">Bilgisayar uyandıktan sonra telefon hemen bağlansın istersen</span></span><span class="anahtar"></span></button>
<div><button class="dugme" id="guc_kapat">Bitti</button></div></section>
<section id="guc_soru" hidden><h2 id="guc_baslik"></h2><p id="guc_yazi"></p><div><button class="dugme" id="guc_geri">Vazgeç</button><button class="dugme ana" id="guc_yap"></button></div></section></dialog>
<dialog id="sayac_kutusu" aria-labelledby="sayac_yazi"><h2 id="sayac_yazi"></h2><b id="sayac_sayi" role="timer"></b><button class="dugme ana" id="sayac_dur" autofocus>Vazgeç</button></dialog>
<dialog id="telefon_kutusu"><h2>Telefonu bağla</h2>
<section id="tel_kapali"><p>Boby'ye iPhone'undan sesli ya da yazılı komut verebilir, lambayı, sesi, müziği ve bilgisayarı oradan yönetebilirsin. Uygulama kurmak gerekmez.</p>
<p>Açınca Windows bir güvenlik penceresi gösterebilir. <b>Özel ağlar</b> seçili kalsın, <b>Ortak ağlar</b> seçili olmasın, sonra <b>İzin ver</b>'e bas. Bunu istemezsen Vazgeç de, telefon bağlanmaz ama başka bir şey bozulmaz.</p>
<p>Yalnız evdeki Wi-Fi'de çalışır, internete açılmaz. İlk bağlantı şifreli değildir, o yüzden misafir ya da okul ağında açma. Bağlanan telefon bilgisayarı da kapatabilir, kodu kimseyle paylaşma.</p></section>
<section id="tel_acik"><div class="tel_ust"><svg id="tel_qr" role="img" aria-label="Telefonla okutulacak kare kod"><rect width="100%" height="100%" fill="#fff"/><path fill="#000"/></svg>
<div><b id="tel_durum"></b><p>iPhone'un Kamera'sını koda tut, çıkan bağlantıya dokun. Telefon ve bilgisayar aynı Wi-Fi'de olsun. Kodu kimseye gösterme.</p><div class="tel_adres"><code id="tel_adres"></code><button type="button" class="dugme" data-tel="">Kopyala</button></div></div></div>
<div id="tel_guvenli"><span><b id="tel_g_baslik"></b><span id="tel_g_yazi"></span></span><button type="button" class="dugme ana" id="tel_g_kur"></button></div>
<p id="tel_uyari" role="status"></p>
<details><summary>Telefonun mikrofonunu aç</summary><ol><li>iPhone, mikrofonu yalnız güvenli bağlantıda verir. Bu yüzden bilgisayarın kendi sertifikasını yapar, telefona bir kez kurarsın.</li><li>Kare kodu okut, telefonda açılan sayfada <b>Mikrofonu aç</b> kartına dokun ve oradaki adımları yap.</li><li>Sertifika yalnız bu bilgisayarın adı ve ev ağın için geçerlidir. Onu imzalayan anahtar hemen silinir, yani başka hiçbir site için kullanılamaz.</li></ol></details>
<details><summary>Ana Ekrana ekle</summary><ol><li>Telefonda önce mikrofon adımlarını bitir, sonra açılan güvenli sayfada Paylaş düğmesine dokun (içinden ok çıkan kare, görünmüyorsa önce üç nokta).</li><li>Ana Ekrana Ekle'ye, sonra Ekle'ye dokun. Boby artık uygulama gibi açılır.</li></ol></details>
<details><summary>Kestirmeler, Eylem Düğmesi ve araç takımı</summary><p>Hepsinin anlatımı ve Kopyala düğmeleri telefondaki sayfanın en altında, "Telefona yerleştir" bölümünde.</p></details>
<details id="tel_yardim"><summary>Telefon açamıyor</summary><ol><li>Telefonda VPN ve hücresel veri değil, bilgisayarla aynı Wi-Fi açık olsun. Misafir ağı olmaz.</li><li>Windows'ta Ayarlar, Ağ ve internet, Wi-Fi, bağlı olduğun ağ: <b>Özel ağ</b> seçili olsun. Bunu yalnız kendi ev ağında yap.</li><li>Güvenlik penceresinde Vazgeç dediysen: Başlat'a "Windows Güvenlik Duvarı üzerinden bir uygulamaya izin ver" yaz, Python satırında <b>Özel</b> kutusunu işaretle.</li><li id="tel_diger">Hâlâ açılmıyorsa telefonun Safari'sine şu adresi yaz:<div id="tel_digerleri"></div></li><li>Bilgisayar uyurken ya da bu pencere kapalıyken telefon bağlanamaz. Pencereyi küçültebilirsin.</li></ol></details></section>
<div><button type="button" class="dugme" id="tel_cikar">Telefonları çıkar</button><button type="button" class="dugme" id="tel_kapat">Telefon erişimini kapat</button><span></span><button type="button" class="dugme" id="tel_vazgec">Kapat</button><button type="button" class="dugme ana" id="tel_ac">Telefon erişimini aç</button></div></dialog>
<dialog id="onay"><h2>Claude kurulsun mu?</h2><p>Bilgisayarına Anthropic'in resmî Claude Code programı kurulacak. Sonra tarayıcıda Pro hesabınla giriş yapacaksın.</p><div><button class="dugme" id="vazgec">Vazgeç</button><button class="dugme ana" id="kur">Evet, kur</button></div></dialog>
<script>
const JETON = "__JETON__", $ = id => document.getElementById(id);
const OK = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M8 13.500V3M3.5 7.3 8 2.800l4.5 4.5"/></svg>';
const DUR = '<svg width="12" height="12" viewBox="0 0 12 12"><rect width="12" height="12" rx="2" fill="currentColor"/></svg>';
const COP = '<svg width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"><path d="M2.5 4h11M6 4V2.500h4V4M4 4l.7 9.500h6.600L12 4"/></svg>';
let s = null, cizilen = "";

const is = (ad, deger = null) => fetch("/is", {method: "POST", headers: {"Content-Type": "application/json", "X-Jeton": JETON},
  body: JSON.stringify({ad, deger})}).catch(() => {});

function eleman(etiket, sinif, yazi) {
  const e = document.createElement(etiket);
  if (sinif) e.className = sinif;
  if (yazi !== undefined) e.textContent = yazi;
  return e;
}

function selamla() {
  const h = new Date().getHours();
  $("selam_yazi").textContent = (h < 5 ? "İyi geceler" : h < 12 ? "Günaydın" : h < 18 ? "İyi günler" : "İyi akşamlar");
}

function ciz() {
  const burada = s.mesgul && s.calisan === s.aktif;
  document.body.classList.toggle("bos", !s.mesajlar.length && !burada);

  const imza = JSON.stringify([s.aktif, s.mesajlar, burada && s.dusunuyor]);
  if (imza !== cizilen) {
    cizilen = imza;
    $("mesajlar").replaceChildren(...s.mesajlar.flatMap(m => [eleman("div", m.kim, m.metin), ...(m.beyin ? [eleman("small", "dusunen_kim", m.beyin)] : [])]));
    if (burada && s.dusunuyor) {
      const d = eleman("div"); d.id = "dusunen";
      const yuz = $("selam").firstElementChild.cloneNode(true);
      yuz.setAttribute("width", 30); yuz.setAttribute("height", 30);
      d.append(yuz, eleman("span", "", "Düşünüyor"));
      $("mesajlar").append(d);
    }
    $("akis").scrollTop = $("akis").scrollHeight;
  }

  $("liste").replaceChildren(...s.sohbetler.map(x => {
    const g = eleman("div", "gecmis" + (x.id === s.aktif ? " secili" : ""));
    const ac = eleman("button", "ac", x.baslik), sil = eleman("button", "sil");
    ac.onclick = () => is("sohbet_ac", x.id);
    sil.innerHTML = COP; sil.title = "Sohbeti sil"; sil.setAttribute("aria-label", "Sil: " + x.baslik);
    sil.onclick = () => is("sohbet_sil", x.id);
    g.append(ac, sil);
    return g;
  }));
  $("sohbet_adi").textContent = (s.sohbetler.find(x => x.id === s.aktif) || {baslik: ""}).baslik;

  $("robot_durum").textContent = s.robot.yazi;
  $("robot_durum").style.color = `var(--${{bagli: "iyi", yok: "kotu"}[s.robot.durum] || "soluk"})`;
  $("oda").textContent = s.oda || (s.robot.durum === "bagli" ? "Sıcaklık okunamadı" : "Adresi yazmak için tıkla");
  if (s.robot.durum === "adres" || s.robot.durum === "yok") $("adres_formu").hidden = false;
  if (document.activeElement !== $("adres")) $("adres").value = s.robot.adres;
  $("sesli").setAttribute("aria-checked", s.sesli);
  $("lamba").firstElementChild.textContent = s.lamba_hazirlaniyor ? "Lamba aranıyor" : s.lamba.var ? "Lamba" + (s.lamba.acik === null ? " (ulaşılamıyor)" : "") : "Lambayı bağla";
  $("lamba").lastElementChild.hidden = !s.lamba.var; $("lamba").setAttribute("aria-checked", s.lamba.acik === true);
  $("lamba").disabled = s.lamba_hazirlaniyor;
  $("lamba").title = s.lamba.var ? "Yeniden bağlamak için sağ tıkla" : "";

  const hey = s.hey, soruda = hey.hal === "soru" || hey.hal === "anliyor", dinler = hey.hal === "bekliyor" || soruda;
  $("hey").setAttribute("aria-checked", hey.acik && s.ses !== "yok" && hey.hal !== "hata");
  $("hey_durum").textContent = s.ses === "yok" ? "Açarsan önce ses parçaları kurulur" : s.ses === "hazirlaniyor" ? "Ses hazırlanıyor" :
    {kapali: "Kapalı, mikrofon da kapalı", hazirlaniyor: "Hazırlanıyor", bekliyor: "Mikrofon açık, seni bekliyor", soru: "Seni dinliyor",
     anliyor: "Dediğini anlıyor", duraklatildi: "Kısa ara verdi", mikrofon_yok: "Mikrofon bulunamadı", hata: "Hazırlanamadı, tekrar aç"}[hey.hal];
  $("hey_durum").className = "alt" + (dinler ? " dinliyor" : "") + (soruda ? " soru" : "");
  $("kutu").classList.toggle("dinliyor", soruda);
  $("dans").firstElementChild.textContent = s.dans === "yok" ? "Dans et" : "Dansı durdur";
  $("dans").lastElementChild.textContent = {yok: "Müziğe göre", hazirlaniyor: "Hazırlanıyor", ediyor: "Dans ediyor"}[s.dans];
  $("dans").disabled = s.dans === "yok" && (s.mesgul || s.kayitta);
  $("gunluk").lastElementChild.textContent = s.gunluk.sehir;
  gunluk_ciz();
  telefon_ciz();
  guc_ciz();

  $("soru").placeholder = s.mesajlar.length ? "Boby'ye cevap yaz" : "Bugün sana nasıl yardım edeyim?";
  $("kulak_yazi").textContent = s.kulak.yazi || (s.ses === "yok" ? "Ses kurulunca hazırlanır" : "Hazırlanıyor");
  const yok = s.beyin === "claude" && !s.beyin_hazirlaniyor && {kurulu_degil: ["Claude kurulu değil, o yüzden cevap veremiyorum.", "Claude'u kur"],
    giris_yok: ["Claude hesabına giriş yapılmamış, o yüzden cevap veremiyorum.", "Giriş yap"]}[s.claude_hal];
  $("beyin_uyari").hidden = !yok;
  if (yok) { $("beyin_uyari").firstElementChild.textContent = yok[0]; $("beyin_uyari").lastElementChild.textContent = yok[1]; }
  const durum = soruda ? hey.yazi : s.durum || (s.mesgul || s.kayitta ? "" : s.kulak.iniyor ? s.kulak.yazi : hey.yazi);
  $("durum").textContent = durum; $("durum").title = durum;
  $("durum").className = dinler && durum && durum === hey.yazi ? "hey" + (soruda ? " soru" : "") : "";
  $("beyin").firstElementChild.textContent = s.beyin === "claude" ? "Claude Opus, düşük seviye" : "Bilgisayarım";
  $("beyin").disabled = s.beyin_hazirlaniyor;
  const k = $("kayit"), etiket = s.kayitta ? "Kaydı bitir" : s.ses === "hazir" ? "Konuş (Ctrl+Boşluk)" : s.ses === "yok" ? "Sesi kur" : "Ses hazırlanıyor";
  k.classList.toggle("acik", s.kayitta); k.title = etiket; k.setAttribute("aria-label", etiket);
  k.disabled = s.mesgul || s.ses === "hazirlaniyor";
  dugme();
}

function dugme() {
  const g = $("gonder"), sus = s && s.konusuyor;
  g.innerHTML = sus ? DUR : OK;
  g.title = sus ? "Sustur" : "Gönder"; g.setAttribute("aria-label", g.title);
  g.disabled = !sus && (!s || s.mesgul || s.kayitta || !$("soru").value.trim());
}

function boyla() {
  const t = $("soru");
  t.style.height = "auto"; t.style.height = t.scrollHeight + "px";
  dugme();
}

function gonder() {
  if (s && s.konusuyor) return is("sus");
  if ($("gonder").disabled) return;
  is("sor", $("soru").value.trim());
  $("soru").value = ""; boyla();
}

$("kutu").onsubmit = e => { e.preventDefault(); gonder(); };
$("soru").oninput = boyla;
$("soru").onkeydown = e => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); if (!s || !s.konusuyor) gonder(); }
};
$("kayit").onclick = () => is("konus");
$("yeni").onclick = () => { is("yeni"); $("soru").focus(); };
$("sesli").onclick = () => is("sesli", !s.sesli);
const lamba_ac = () => { $("lamba_kutusu").showModal(); $("tapo_eposta").focus(); };
$("lamba").onclick = () => s.lamba.var ? is("lamba", s.lamba.acik !== true) : lamba_ac();
$("lamba").oncontextmenu = e => { e.preventDefault(); lamba_ac(); };
$("lamba_vazgec").onclick = () => $("lamba_kutusu").close();
$("lamba_kutusu").onclose = () => { $("tapo_sifre").value = ""; };
$("lamba_formu").onsubmit = e => {
  e.preventDefault();
  is("lamba_bagla", {eposta: $("tapo_eposta").value, sifre: $("tapo_sifre").value});
  $("lamba_kutusu").close();
};
$("hey").onclick = () => is("hey", $("hey").getAttribute("aria-checked") !== "true");
$("dans").onclick = () => is("dans", s.dans === "yok");
let kayit_no = 0;
function gunluk_ciz() {
  const g = s.gunluk, onayla = g.aday && $("sehir").value.trim().replace(/\s+/g, " ") === g.aday;
  if (!$("gunluk_kutusu").open) return;
  $("gunluk_mesaj").textContent = g.mesaj || (g.bolge && $("sehir").value === g.sehir ? "Kayıtlı yer: " + g.sehir + " (" + g.bolge + ")" : "");
  $("gunluk_yaz").textContent = onayla ? "Evet, doğru" : "Kaydet";
  $("gunluk_yaz").disabled = g.bekliyor;
  if (g.kayit !== kayit_no) $("gunluk_kutusu").close();
}
$("gunluk").onclick = () => {
  kayit_no = s.gunluk.kayit;
  $("sehir").value = s.gunluk.sehir; $("dersler").value = s.gunluk.dersler;
  $("gunluk_kutusu").showModal(); gunluk_ciz(); is("gunluk");
};
$("sehir").oninput = gunluk_ciz;
$("gunluk_vazgec").onclick = () => $("gunluk_kutusu").close();
$("gunluk_formu").onsubmit = e => { e.preventDefault(); is("gunluk", {sehir: $("sehir").value, dersler: $("dersler").value}); };
const GUC = {uyut: ["Bilgisayar uyusun mu?", "Açık her şey yerinde kalır. Telefondan ya da robottan yeniden uyandırabilirsin.", "Uyut", "Uyutuyorum"],
  yeniden: ["Yeniden başlatılsın mı?", "Kaydetmediğin dosyaların varsa önce kaydet. Başlamadan önce 30 saniye sayarım.", "Yeniden başlat", "Yeniden başlatıyorum"],
  kapat: ["Bilgisayar kapansın mı?", "Kaydetmediğin dosyaların varsa önce kaydet. Kapanmadan önce 30 saniye sayarım. Tam kapalıyken robot uyandıramayabilir, her gün için Uyut daha iyi.", "Kapat", "Kapatıyorum"]};
let guc_istenen = "", guc_bitis = 0;
function guc_ciz() {
  const g = s.guc, k = $("sayac_kutusu");
  $("acilis").setAttribute("aria-checked", g.acilis === true);
  $("guc_soru").hidden = !guc_istenen; $("guc_secim").hidden = !!guc_istenen;
  if (guc_istenen) { const [baslik, yazi, dugme] = GUC[guc_istenen]; $("guc_baslik").textContent = baslik; $("guc_yazi").textContent = yazi; $("guc_yap").textContent = dugme; }
  guc_bitis = Date.now() + g.kalan * 1000;
  if (g.bekleyen) {
    $("guc_kutusu").close(); $("sayac_yazi").textContent = GUC[g.bekleyen][3];
    if (!k.open) k.showModal();
    say();
  } else if (k.open) k.close();
  if (g.hata) $("guc_hata").textContent = g.hata;
  $("guc_hata").hidden = !g.hata;
}
function say() { $("sayac_sayi").textContent = Math.max(0, Math.ceil((guc_bitis - Date.now()) / 1000)); }
setInterval(() => { if ($("sayac_kutusu").open) say(); }, 250);
$("guc").onclick = () => { guc_istenen = ""; guc_ciz(); $("guc_kutusu").showModal(); };
document.querySelectorAll("[data-guc]").forEach(b => b.onclick = () => {
  if (b.dataset.guc === "kilitle") { $("guc_kutusu").close(); return is("guc", "kilitle"); }
  guc_istenen = b.dataset.guc; guc_ciz(); $("guc_geri").focus();
});
$("guc_yap").onclick = () => { is("guc", guc_istenen); $("guc_kutusu").close(); };
$("guc_geri").onclick = () => { guc_istenen = ""; guc_ciz(); };
$("guc_kapat").onclick = () => $("guc_kutusu").close();
$("acilis").onclick = () => is("acilis", $("acilis").getAttribute("aria-checked") !== "true");
$("sayac_dur").onclick = () => is("guc", "vazgec");
$("sayac_kutusu").oncancel = e => { e.preventDefault(); is("guc", "vazgec"); };
let tel_adresler = "", tel_soran = 0;
function telefon_ciz() {
  const t = s.telefon;
  $("telefon").lastElementChild.textContent = !t.acik ? "Kapalı" : t.hata ? "Sorun var" : t.baglandi ? "Bağlandı" : "Açık";
  if (!$("telefon_kutusu").open) return;
  $("tel_kapali").hidden = t.acik; $("tel_acik").hidden = !t.acik;
  $("tel_ac").hidden = t.acik; $("tel_kapat").hidden = $("tel_cikar").hidden = !t.acik;
  if (!t.acik) return;
  const g = t.guvenli, [g_baslik, g_yazi, g_dugme] = {
    yok: ["Telefonun mikrofonu için hazırlık", "Küçük bir parça kurulur, bir dakika sürer. Bir kez yeter.", "Hazırla"],
    hazirlaniyor: ["Hazırlanıyor", "Güvenli bağlantı kuruluyor.", ""],
    hata: ["Hazırlanamadı", g.hata, "Tekrar dene"],
    eski: ["Yenilemek gerekiyor", "Bilgisayarın adı, ağın ya da tarih değişmiş. Yenileyince telefonda profili yeniden kurarsın.", "Yenile"],
    hazir: g.gun < 30 ? ["Sertifikanın " + g.gun + " günü kaldı", "Süre bitince burada Yenile düğmesi çıkar.", ""] : g.calisti ? ["Telefonun mikrofonu çalışıyor", "Bağlantı şifreli.", ""] :
      ["Bilgisayar hazır", "Şimdi telefonda \"Mikrofonu aç\" kartındaki adımları yap.", ""]}[g.hal];
  $("tel_g_baslik").textContent = g_baslik; $("tel_g_yazi").textContent = g_yazi;
  $("tel_g_kur").textContent = g_dugme; $("tel_g_kur").hidden = !g_dugme;
  $("tel_durum").textContent = t.baglandi ? "Telefonun bağlandı" : t.adres ? "Telefonun bekleniyor" : "Hazırlanıyor";
  $("tel_uyari").textContent = t.hata || (t.baglandi ? "" : t.degisti ? "Bilgisayarın adresi değişmiş. Kodu yeniden okut, Ana Ekrandaki simgeyi ve kestirmelerdeki adresi de yenile. Bir daha olmasın istersen modemin ayarından bu bilgisayara sabit adres verebilirsin." :
    t.ortak ? "Windows bu ağı \"Ortak ağ\" sayıyor, bu yüzden telefonu içeri almayabilir. Kendi ev ağınsa aşağıdaki \"Telefon açamıyor\" bölümünün ikinci adımını yap." : "");
  document.querySelector(".tel_ust").hidden = !t.adres;
  const imza = JSON.stringify(t.adresler);
  if (imza === tel_adresler) return;
  tel_adresler = imza;
  if (t.qr) { $("tel_qr").setAttribute("viewBox", `0 0 ${t.qr.en} ${t.qr.en}`); $("tel_qr").lastElementChild.setAttribute("d", t.qr.yol); }
  $("tel_adres").textContent = t.adres;
  document.querySelectorAll("[data-tel-yol]").forEach(c => c.textContent = t.adres + c.dataset.telYol);
  $("tel_diger").hidden = t.adresler.length < 2;
  $("tel_digerleri").replaceChildren(...t.adresler.slice(1).map(a => { const d = eleman("div", "tel_adres"); d.append(eleman("code", "", a)); return d; }));
}
$("telefon").onclick = () => { $("telefon_kutusu").showModal(); telefon_ciz(); };
$("tel_vazgec").onclick = () => $("telefon_kutusu").close();
$("telefon_kutusu").onclose = () => { tel_soran = 0; $("tel_cikar").textContent = "Telefonları çıkar"; };
$("tel_ac").onclick = () => is("telefon", "ac");
$("tel_g_kur").onclick = () => is("telefon", "guvenli");
$("tel_kapat").onclick = () => is("telefon", "kapat");
$("tel_cikar").onclick = () => {
  if (Date.now() - tel_soran > 6000) { tel_soran = Date.now(); $("tel_cikar").textContent = "Emin misin? Kod değişecek"; return; }
  tel_soran = 0; $("tel_cikar").textContent = "Telefonları çıkar"; is("telefon", "cikar");
};
document.querySelectorAll("[data-tel]").forEach(b => b.onclick = async () => {
  try { await navigator.clipboard.writeText(s.telefon.adres + b.dataset.tel); b.textContent = "Kopyalandı"; } catch { b.textContent = "Olmadı"; }
  setTimeout(() => b.textContent = "Kopyala", 1500);
});
$("kisayol").onclick = () => is("kisayol");
$("robot_satir").onclick = () => { const f = $("adres_formu"); f.hidden = !f.hidden; if (!f.hidden) $("adres").focus(); };
$("adres_formu").onsubmit = e => { e.preventDefault(); $("adres_formu").hidden = true; is("baglan", $("adres").value); };
document.querySelectorAll("[data-yan]").forEach(b => b.onclick = () => document.body.classList.toggle("dar"));
if (innerWidth < 700) document.body.classList.add("dar");

function tema(koyu) {
  document.documentElement.dataset.tema = koyu ? "koyu" : "acik";
  $("tema").setAttribute("aria-checked", koyu);
}
tema(localStorage.tema ? localStorage.tema === "koyu" : matchMedia("(prefers-color-scheme: dark)").matches);
$("tema").onclick = () => { const k = document.documentElement.dataset.tema !== "koyu"; localStorage.tema = k ? "koyu" : "acik"; tema(k); };

function menu_kapat() { $("menu").hidden = true; }
$("beyin").onclick = e => {
  e.stopPropagation();
  const m = $("menu"), r = $("beyin").getBoundingClientRect();
  if (!m.hidden) return menu_kapat();
  m.replaceChildren(...[["claude", "Claude Opus", "Düşük seviye. Pro hesabın, en akıllısı, internette arar"], ["yerel", "Bilgisayarım", "Ücretsiz, internetsiz de çalışır"]].map(([id, ad, not]) => {
    const b = eleman("button");
    b.setAttribute("role", "menuitemradio"); b.setAttribute("aria-checked", s.beyin === id);
    b.append(eleman("span", "", ad), eleman("div", "alt", not));
    b.onclick = () => { menu_kapat(); id === "claude" && !s.claude_kurulu ? $("onay").showModal() : is("beyin", id); };
    return b;
  }));
  m.hidden = false;
  m.style.left = Math.max(8, r.right - 270) + "px";
  m.style.top = Math.max(8, r.top - m.offsetHeight - 6) + "px";
  m.firstChild.focus();
};
document.addEventListener("click", menu_kapat);
document.addEventListener("keydown", e => {
  if (e.key === "Escape") menu_kapat();
  if (e.ctrlKey && e.code === "Space" && !$("kayit").disabled) { e.preventDefault(); is("konus"); }
});
$("beyin_uyari").lastElementChild.onclick = () => s.claude_hal === "kurulu_degil" ? $("onay").showModal() : is("beyin", "claude");
$("vazgec").onclick = () => $("onay").close();
$("kur").onclick = () => { $("onay").close(); is("beyin", "claude"); };

const konusma = window.speechSynthesis;
let ses = null, okunan = null;
function ses_bul() {
  const yeni = konusma.getVoices().find(v => v.lang.replace("_", "-") === "tr-TR" && v.name.includes("__SES__"));
  if (yeni && !ses) is("dogal_ses", true);
  ses = yeni || ses;
}
if (konusma) { konusma.addEventListener("voiceschanged", ses_bul); ses_bul(); }

function oku(o) {
  if ((o && o.id) === (okunan && okunan.id)) return;
  okunan = o;
  if (!konusma) return;
  konusma.cancel();
  if (!o) return;
  const bitti = tamam => { if (okunan === o) is("okundu", {id: o.id, tamam}); };
  if (!ses) return bitti(false);
  const cumleler = o.metin.match(/[^.!?\n]+(?:[.!?]+|\n|$)/g) || [o.metin];
  o.sozler = cumleler.map((c, i) => {
    const u = new SpeechSynthesisUtterance(c.trim());
    u.voice = ses; u.lang = "tr-TR";
    if (i === cumleler.length - 1) u.onend = () => bitti(true);
    u.onerror = () => bitti(false);
    return u;
  });
  o.sozler.forEach(u => konusma.speak(u));
}

(async function dinle() {
  let v = -1;
  for (;;) {
    try {
      const c = await fetch("/bekle?v=" + v, {headers: {"X-Jeton": JETON}});
      if (c.status === 403) return location.reload();
      s = await c.json(); v = s.v; ciz(); oku(s.okunan);
    } catch { await new Promise(r => setTimeout(r, 1000)); }
  }
})();
addEventListener("pagehide", () => fetch("/is", {method: "POST", keepalive: true, headers: {"Content-Type": "application/json", "X-Jeton": JETON},
  body: JSON.stringify({ad: "kapandi"})}));
selamla(); setInterval(selamla, 60000); boyla();
</script>
</body>
</html>
"""


class Sunucu(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"
    daemon_threads = True


def istekci(uygulama):
    jeton = secrets.token_urlsafe(24)
    sayfa = SAYFA.replace("__JETON__", jeton).replace("__SES__", KADIN_SESI).encode()
    logo = base64.b64decode(LOGO_PNG)

    class Istek(BaseHTTPRequestHandler):
        def cevapla(self, kod, veri=b"", tur="text/plain"):
            self.send_response(kod)
            self.send_header("Content-Type", f"{tur}; charset=utf-8" if tur != "image/png" else tur)
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(veri)

        def bizden(self, jetonlu=True):
            if self.headers.get("Host") != f"127.0.0.1:{KAPI}" or (
                    jetonlu and not secrets.compare_digest(self.headers.get("X-Jeton", ""), jeton)):
                self.cevapla(403)
                return False
            return True

        def do_GET(self):
            yol, _, sorgu = self.path.partition("?")
            if yol == "/" and self.bizden(False):
                self.cevapla(200, sayfa, "text/html")
            elif yol == "/logo.png" and self.bizden(False):
                self.cevapla(200, logo, "image/png")
            elif yol == "/bekle" and self.bizden():
                uygulama.son_ilgi = uygulama.son_istek = time.monotonic()
                if uygulama.pencere_yok:
                    uygulama.pencere_yok = False
                    uygulama.arkada(uygulama.heyi_ayarla)
                hal = uygulama.bekle(int(sorgu.removeprefix("v=") or -1))
                uygulama.son_ilgi = time.monotonic()
                self.cevapla(200, json.dumps(hal, ensure_ascii=False).encode(), "application/json")
            elif yol not in ("/", "/logo.png", "/bekle"):
                self.cevapla(404)

        def do_POST(self):
            if not self.bizden():
                return
            istek = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            islem = uygulama.islemler.get(istek.get("ad"))
            if islem:
                islem(istek.get("deger"))
            self.cevapla(200 if islem else 404)

        def log_message(self, *_):
            pass

        def handle_one_request(self):
            try:
                super().handle_one_request()
            except ConnectionError:
                self.close_connection = True
    return Istek


SERTIFIKA_KLASORU = KLASOR / "robot_sertifika"
SERTIFIKA_PAKETLERI = {"cryptography": "cryptography"}
SERTIFIKA_GUN = 820


def yalniz_benim(yol):
    try:
        if os.name != "nt":
            yol.chmod(0o700 if yol.is_dir() else 0o600)
            return
        kim = f"{os.environ.get('USERDOMAIN', '.')}\\{os.environ['USERNAME']}"
        hak = f"{kim}:(OI)(CI)F" if yol.is_dir() else f"{kim}:F"
        for ek in (["/grant:r", hak], ["/inheritance:r"]):
            if subprocess.run(["icacls", str(yol), *ek], capture_output=True, timeout=20,
                              creationflags=PENCERESIZ).returncode:
                return
    except (OSError, KeyError, subprocess.TimeoutExpired):
        pass


def ev_aglari(adresler):
    return list(dict.fromkeys(str(ipaddress.ip_network(f"{a}/24", strict=False)) for a in adresler))[:3]


def sertifika_yap(ad, aglar, klasor=None):
    from datetime import timedelta, timezone
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    klasor = klasor or SERTIFIKA_KLASORU
    aglar = [ipaddress.ip_network(a) for a in aglar]
    basla = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(days=1)
    bitis = basla + timedelta(days=SERTIFIKA_GUN)
    kok_anahtar, anahtar = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
    kok_ad = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, f"Boby ({ad.removesuffix('.local') or 'ev'})")])

    def kullanim(**acik):
        return x509.KeyUsage(**{**dict.fromkeys((
            "digital_signature", "content_commitment", "key_encipherment", "data_encipherment", "key_agreement",
            "key_cert_sign", "crl_sign", "encipher_only", "decipher_only"), False), **acik})

    def hazirla(kim, acik_anahtar):
        return (x509.CertificateBuilder().subject_name(kim).issuer_name(kok_ad).public_key(acik_anahtar)
                .serial_number(x509.random_serial_number()).not_valid_before(basla).not_valid_after(bitis)
                .add_extension(x509.SubjectKeyIdentifier.from_public_key(acik_anahtar), False))
    adlar = [x509.DNSName(ad)] if ad else []
    kok = (hazirla(kok_ad, kok_anahtar.public_key())
           .add_extension(x509.BasicConstraints(ca=True, path_length=0), True)
           .add_extension(kullanim(key_cert_sign=True), True)
           .add_extension(x509.NameConstraints([*adlar, *map(x509.IPAddress, aglar)], None), True)
           .sign(kok_anahtar, hashes.SHA256()))
    sunucu = (hazirla(x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Boby")]), anahtar.public_key())
              .add_extension(x509.BasicConstraints(ca=False, path_length=None), True)
              .add_extension(kullanim(digital_signature=True), True)
              .add_extension(x509.ExtendedKeyUsage([x509.ExtendedKeyUsageOID.SERVER_AUTH]), False)
              .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(kok_anahtar.public_key()), False)
              .add_extension(x509.SubjectAlternativeName([*adlar, *(x509.IPAddress(ip) for ag in aglar for ip in ag.hosts())]),
                             False)
              .sign(kok_anahtar, hashes.SHA256()))
    del kok_anahtar
    klasor.mkdir(exist_ok=True)
    yalniz_benim(klasor)
    (klasor / "bilgi.json").unlink(missing_ok=True)
    pem = serialization.Encoding.PEM
    gizli = klasor / "sunucu.tmp"
    gizli.unlink(missing_ok=True)
    os.close(os.open(gizli, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    yalniz_benim(gizli)
    gizli.write_bytes(anahtar.private_bytes(pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
                      + sunucu.public_bytes(pem))
    gizli.replace(klasor / "sunucu.pem")
    (klasor / "kok.der").write_bytes(kok.public_bytes(serialization.Encoding.DER))
    bilgi = {"ad": ad, "aglar": [str(a) for a in aglar], "bitis": int(bitis.timestamp()), "kimlik": str(uuid.uuid4())}
    (klasor / "bilgi.json").write_text(json.dumps(bilgi), encoding="utf-8")
    return bilgi


def sertifika_oku(klasor=None):
    klasor = klasor or SERTIFIKA_KLASORU
    try:
        bilgi = json.loads((klasor / "bilgi.json").read_text(encoding="utf-8"))
        if (klasor / "sunucu.pem").exists() and (klasor / "kok.der").exists():
            return {"ad": str(bilgi["ad"]), "aglar": [str(ipaddress.ip_network(a)) for a in bilgi["aglar"]],
                    "bitis": int(bilgi["bitis"]), "kimlik": str(uuid.UUID(bilgi["kimlik"]))}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return None


def sertifika_uyuyor_mu(bilgi, ad, adresler):
    aglar = [ipaddress.ip_network(a) for a in bilgi["aglar"]]
    return (bilgi["ad"] == ad and bilgi["bitis"] > time.time() + 86400 and
            any(ipaddress.ip_address(a) in ag for a in adresler for ag in aglar))


def sertifika_profili(bilgi, klasor=None):
    kok = ((klasor or SERTIFIKA_KLASORU) / "kok.der").read_bytes()
    ortak = {"PayloadVersion": 1, "PayloadOrganization": "Boby"}
    return plistlib.dumps({
        **ortak, "PayloadType": "Configuration", "PayloadIdentifier": "boby.ev", "PayloadUUID": bilgi["kimlik"],
        "PayloadDisplayName": "Boby güvenli bağlantı", "PayloadRemovalDisallowed": False,
        "PayloadDescription": "Telefonunun, evindeki bilgisayarda çalışan Boby'yi tanımasını sağlar. Yalnız senin "
                              "bilgisayarının adı ve ev ağın için geçerlidir.",
        "PayloadContent": [{**ortak, "PayloadType": "com.apple.security.root", "PayloadIdentifier": "boby.ev.kok",
                            "PayloadUUID": str(uuid.uuid5(uuid.UUID(bilgi["kimlik"]), "kok")), "PayloadContent": kok,
                            "PayloadDisplayName": "Boby kök sertifikası", "PayloadCertificateFileName": "boby.cer"}]})


TELEFON_DOSYASI = KLASOR / "robot_telefon.json"
TELEFON_KAPISI = 48741
TELEFON_GUVENLI_KAPI = 48751
TELEFON_BEKLE = 8
TELEFON_CEVAP_SURESI = 50
TELEFON_BOYUT = 32768
TELEFON_SES_SURESI = 30
TELEFON_SES_BOYU = MIKROFON_HZ * 2 * TELEFON_SES_SURESI + 4096
TELEFON_SORU = 1000
EV_AGLARI = [ipaddress.ip_network(a) for a in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
SANAL_KART = re.compile(r"hyper-v|vethernet|wsl|virtual|vmware|vbox|docker|vpn|wireguard|wintun|tap-|tunnel|tailscale|"
                        r"zerotier|hamachi|nordlynx|openvpn|loopback|bluetooth|wi-fi direct", re.I)


def ev_adresi_mi(adres):
    try:
        ip = ipaddress.ip_address(str(adres).removeprefix("::ffff:"))
    except ValueError:
        return False
    return ip.version == 4 and any(ip in ag for ag in EV_AGLARI)


def ag_kartlari():
    kac = ctypes.c_ulong(65536)
    for _ in range(4):
        alan = ctypes.create_string_buffer(kac.value)
        sonuc = ctypes.windll.iphlpapi.GetAdaptersAddresses(2, 0x8E, None, alan, ctypes.byref(kac))
        if sonuc != 111:
            break
    if sonuc:
        raise OSError(f"ag kartlari okunamadi: {sonuc}")

    def oku(yer, tur):
        return tur.from_address(yer).value

    def adresler(yer):
        while yer:
            soket = oku(yer + 16, ctypes.c_void_p)
            if soket and oku(soket, ctypes.c_ushort) == 2:
                yield ".".join(str(b) for b in ctypes.string_at(soket + 4, 4))
            yer = oku(yer + 8, ctypes.c_void_p)
    kartlar, yer = [], ctypes.addressof(alan)
    while yer:
        if oku(yer + 104, ctypes.c_ulong) == 1:
            aciklama = ctypes.wstring_at(oku(yer + 64, ctypes.c_void_p))
            ad = ctypes.wstring_at(oku(yer + 72, ctypes.c_void_p))
            tur = oku(yer + 100, ctypes.c_ulong)
            for ip in adresler(oku(yer + 24, ctypes.c_void_p)):
                kartlar.append({"ip": ip, "ad": ad, "tur": tur, "oncelik": oku(yer + 216, ctypes.c_ulong),
                                "sanal": tur not in (6, 71) or bool(SANAL_KART.search(f"{ad} {aciklama}")),
                                "cikis": any(a != "0.0.0.0" for a in adresler(oku(yer + 208, ctypes.c_void_p)))})
        yer = oku(yer + 8, ctypes.c_void_p)
    return kartlar


def ev_adresleri():
    try:
        if os.name != "nt" or ctypes.sizeof(ctypes.c_void_p) != 8:
            raise OSError
        kartlar = [k for k in ag_kartlari() if ev_adresi_mi(k["ip"])]
    except Exception:
        adresler = []
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("192.0.2.1", 9))
                adresler.append(s.getsockname()[0])
        except OSError:
            pass
        try:
            adresler += socket.gethostbyname_ex(socket.gethostname())[2]
        except OSError:
            pass
        return [a for a in dict.fromkeys(adresler) if ev_adresi_mi(a)]
    gercek = [k for k in kartlar if not k["sanal"]] or kartlar
    gercek.sort(key=lambda k: (not k["cikis"], k["tur"] != 71, k["oncelik"]))
    return list(dict.fromkeys(k["ip"] for k in gercek))


def yerel_ad():
    ad = socket.gethostname().split(".")[0].lower()
    return f"{ad}.local" if re.fullmatch(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?", ad) else ""


def ortak_ag_mi():
    if os.name != "nt":
        return False
    try:
        c = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Get-NetConnectionProfile | ForEach-Object { [int]$_.NetworkCategory }"],
                           capture_output=True, text=True, errors="replace", timeout=30, creationflags=PENCERESIZ)
    except (OSError, subprocess.TimeoutExpired):
        return False
    turler = c.stdout.split()
    return bool(turler) and all(t == "0" for t in turler)


QR_TABLOSU = {1: (10, 1, 16), 2: (16, 1, 28), 3: (26, 1, 44), 4: (18, 2, 32), 5: (24, 2, 43), 6: (16, 4, 27)}


def qr_yap(metin):
    veri = metin.encode()
    surum = next((s for s, (_, n, k) in QR_TABLOSU.items() if len(veri) + 2 <= n * k), None)
    if surum is None:
        raise ValueError("kare kod icin cok uzun")
    ek, bolum, boy = QR_TABLOSU[surum]

    bitler = f"0100{len(veri):08b}" + "".join(f"{b:08b}" for b in veri) + "0000"
    kod = [int(bitler[i:i + 8], 2) for i in range(0, len(bitler), 8)]
    kod += [(0xEC, 0x11)[i % 2] for i in range(bolum * boy - len(kod))]

    us, x = [], 1
    for _ in range(255):
        us.append(x)
        x = x << 1 ^ (0x11D if x & 0x80 else 0)
    log = {d: i for i, d in enumerate(us)}

    def carp(a, b):
        return us[(log[a] + log[b]) % 255] if a and b else 0
    bolen = [1]
    for i in range(ek):
        bolen = [a ^ carp(b, us[i]) for a, b in zip([*bolen, 0], [0, *bolen])]
    parcalar, ekler = [kod[i * boy:(i + 1) * boy] for i in range(bolum)], []
    for parca in parcalar:
        kalan = [0] * ek
        for b in parca:
            carpan = b ^ kalan[0]
            kalan = [k ^ carp(c, carpan) for k, c in zip([*kalan[1:], 0], bolen[1:])]
        ekler.append(kalan)
    akis = "".join(f"{b:08b}" for grup in (parcalar, ekler) for sutun in zip(*grup) for b in sutun)

    n = 17 + 4 * surum
    kare = [[None] * n for _ in range(n)]

    def koy(satir, sutun, deger):
        if 0 <= satir < n and 0 <= sutun < n:
            kare[satir][sutun] = bool(deger)
    for i in range(n):
        koy(6, i, i % 2 == 0)
        koy(i, 6, i % 2 == 0)
    for ms, mt in ((3, 3), (3, n - 4), (n - 4, 3)):
        for a in range(-4, 5):
            for b in range(-4, 5):
                koy(ms + a, mt + b, max(abs(a), abs(b)) not in (2, 4))
    if surum > 1:
        for a in range(-2, 3):
            for b in range(-2, 3):
                koy(n - 7 + a, n - 7 + b, max(abs(a), abs(b)) != 1)

    def bicim_yaz(maske):
        kalan = maske
        for _ in range(10):
            kalan = kalan << 1 ^ (0x537 if kalan >> 9 else 0)
        bicim = (maske << 10 | kalan) ^ 0x5412
        for i in range(15):
            bit = bicim >> i & 1
            koy(*((i if i < 6 else i + 1, 8) if i < 8 else (8, 7 if i == 8 else 14 - i)), bit)
            koy(*((8, n - 1 - i) if i < 8 else (n - 15 + i, 8)), bit)
        koy(n - 8, 8, True)
    bicim_yaz(0)
    sabit = [[h is not None for h in satir] for satir in kare]

    sira, yukari, sutun = iter(akis), True, n - 1
    while sutun > 0:
        if sutun == 6:
            sutun -= 1
        for satir in (range(n - 1, -1, -1) if yukari else range(n)):
            for s in (sutun, sutun - 1):
                if not sabit[satir][s]:
                    kare[satir][s] = next(sira, "0") == "1"
        yukari, sutun = not yukari, sutun - 2
    maskeler = [lambda i, j: (i + j) % 2, lambda i, j: i % 2, lambda i, j: j % 3, lambda i, j: (i + j) % 3,
                lambda i, j: (i // 2 + j // 3) % 2, lambda i, j: i * j % 2 + i * j % 3,
                lambda i, j: (i * j % 2 + i * j % 3) % 2, lambda i, j: ((i + j) % 2 + i * j % 3) % 2]

    def ceza(k):
        toplam = abs(sum(map(sum, k)) * 20 // (n * n) - 10) * 10
        for satirlar in (k, list(zip(*k))):
            for satir in satirlar:
                yazi = "".join("1" if h else "0" for h in satir)
                toplam += sum(len(m[0]) - 2 for m in re.finditer(r"0{5,}|1{5,}", yazi))
                toplam += 40 * len(re.findall(r"(?=10111010000|00001011101)", yazi))
        return toplam + 3 * sum(k[i][j] == k[i][j + 1] == k[i + 1][j] == k[i + 1][j + 1]
                                for i in range(n - 1) for j in range(n - 1))
    adaylar, ham = [], kare
    for no, maske in enumerate(maskeler):
        kare = [[h != (not sabit[i][j] and maske(i, j) == 0) for j, h in enumerate(satir)] for i, satir in enumerate(ham)]
        bicim_yaz(no)
        adaylar.append(kare)
    return min(adaylar, key=ceza)


def qr_cizimi(metin):
    kare = qr_yap(metin)
    yol = "".join(f"M{m.start() + 4} {i + 4}h{len(m[0])}v1h-{len(m[0])}z" for i, satir in enumerate(kare)
                  for m in re.finditer("1+", "".join("1" if h else "0" for h in satir)))
    return {"yol": yol, "en": len(kare) + 8}


class Sayac:

    def __init__(self, en_cok, sure):
        self.en_cok, self.sure = en_cok, sure
        self.kilit, self.gelenler = threading.Lock(), {}

    def olur(self, kim):
        an = time.monotonic()
        with self.kilit:
            if len(self.gelenler) > 500:
                self.gelenler.clear()
            gelen = self.gelenler.setdefault(kim, deque())
            while gelen and an - gelen[0] > self.sure:
                gelen.popleft()
            if len(gelen) >= self.en_cok:
                return False
            gelen.append(an)
            return True


class TelefonSunucusu(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"
    daemon_threads = True
    EN_COK, KISI_BASI = 32, 10

    def __init__(self, kapi, erisim, sertifika=None):
        self.erisim, self.acik, self.sayi_kilidi = erisim, collections.Counter(), threading.Lock()
        self.sifre = None
        if sertifika:
            self.sifre = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            self.sifre.minimum_version = ssl.TLSVersion.TLSv1_2
            self.sifre.load_cert_chain(sertifika)
        super().__init__(("0.0.0.0", kapi), telefon_istekcisi(erisim, bool(sertifika)))

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.socket.bind(self.server_address)
        self.server_name, self.server_port = "robot", self.server_address[1]

    def verify_request(self, istek, kimden):
        return ev_adresi_mi(kimden[0]) and istek.getsockname()[0] in self.erisim.adresler

    def process_request(self, istek, kimden):
        with self.sayi_kilidi:
            dolu = self.acik.total() >= self.EN_COK or self.acik[kimden[0]] >= self.KISI_BASI
            if not dolu:
                self.acik[kimden[0]] += 1
        if dolu:
            self.shutdown_request(istek)
            return
        super().process_request(istek, kimden)

    def process_request_thread(self, istek, kimden):
        try:
            if self.sifre:
                istek.settimeout(10)
                try:
                    istek = self.sifre.wrap_socket(istek, server_side=True)
                except (OSError, ValueError):
                    self.shutdown_request(istek)
                    return
            super().process_request_thread(istek, kimden)
        finally:
            with self.sayi_kilidi:
                self.acik[kimden[0]] -= 1
                if self.acik[kimden[0]] <= 0:
                    del self.acik[kimden[0]]

    def handle_error(self, *_):
        pass


class Telefon:

    def __init__(self, uygulama):
        self.uygulama = uygulama
        self.kilit = threading.RLock()
        self.sunucu, self.adresler, self.kapi = None, [], TELEFON_KAPISI
        self.guvenli, self.guvenli_kapi, self.guvenli_hal, self.guvenli_hata = None, TELEFON_GUVENLI_KAPI, "yok", ""
        self.istek_siniri, self.soru_siniri, self.yanlis_siniri = Sayac(120, 10), Sayac(15, 60), Sayac(20, 60)
        self.baglandi, self.ortak, self.hata = 0.0, False, ""
        try:
            kayit = json.loads(TELEFON_DOSYASI.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            kayit = {}
        kayit = kayit if isinstance(kayit, dict) else {}
        anahtar = kayit.get("anahtar")
        self.anahtar = anahtar if isinstance(anahtar, str) and re.fullmatch(r"[\w-]{40,64}", anahtar, re.A) else ""
        self.istendi = kayit.get("acik") is True and bool(self.anahtar)
        self.ad_calisti = str(kayit.get("ad_calisti") or "")
        self.son_ip = str(kayit.get("ip") or "")
        self.guvenli_calisti = str(kayit.get("guvenli") or "")
        self.goster()

    def yaz(self):
        gecici = TELEFON_DOSYASI.with_suffix(".tmp")
        gecici.write_text(json.dumps({"acik": self.istendi, "anahtar": self.anahtar, "ad_calisti": self.ad_calisti,
                                      "ip": self.son_ip, "guvenli": self.guvenli_calisti}), encoding="utf-8")
        gecici.replace(TELEFON_DOSYASI)

    def basla(self):
        if self.istendi:
            self.uygulama.arkada(self.ac)

    def iste(self, ne):
        islev = {"ac": self.ac, "kapat": self.kapat, "cikar": self.cikar, "guvenli": self.guvenli_kur}.get(ne)
        if islev:
            self.uygulama.arkada(islev)

    def ac(self):
        with self.kilit:
            self.istendi, self.hata = True, ""
            self.anahtar = self.anahtar or secrets.token_urlsafe(32)
            self.yaz()
            self.adresler = ev_adresleri()
            if self.sunucu is None:
                self.sunucu = self.kapi_ac(TELEFON_KAPISI)
                if self.sunucu is None:
                    self.hata = "Telefon için boş bir kapı bulamadım. Bilgisayarı yeniden başlatıp tekrar dene."
                else:
                    self.kapi = self.sunucu.server_port
                    threading.Thread(target=self.izle, args=(self.sunucu,), daemon=True).start()
        self.goster()
        self.guvenli_ac()
        self.ortak = ortak_ag_mi()
        self.goster()

    def kapi_ac(self, ilk, sertifika=None):
        for kapi in [*[ilk] * 10, *range(ilk + 1, ilk + 5)]:
            try:
                sunucu = TelefonSunucusu(kapi, self, sertifika)
            except OSError:
                time.sleep(1 if kapi == ilk else 0)
            else:
                threading.Thread(target=sunucu.serve_forever, daemon=True).start()
                return sunucu
        return None

    def guvenli_ac(self, kur=False):
        with self.kilit:
            if self.guvenli or not self.istendi or self.guvenli_hal == "hazirlaniyor":
                return
            ad, bilgi = yerel_ad(), sertifika_oku()
            yeni = bilgi is None or kur and not sertifika_uyuyor_mu(bilgi, ad, self.adresler)
            eksik = eksik_paketler(SERTIFIKA_PAKETLERI) if yeni else []
            if yeni and (not self.adresler or eksik and not kur):
                self.guvenli_hal = "yok"
                return
            self.guvenli_hal, self.guvenli_hata = "hazirlaniyor", ""
        self.goster()
        sunucu, hata = None, ""
        try:
            if eksik:
                paketleri_kur(eksik)
                importlib.invalidate_caches()
            if yeni:
                sertifika_yap(ad, ev_aglari(self.adresler))
            sunucu = self.kapi_ac(TELEFON_GUVENLI_KAPI, str(SERTIFIKA_KLASORU / "sunucu.pem"))
            hata = "" if sunucu else "Güvenli bağlantı için boş kapı bulamadım."
        except Exception as sorun:
            hata = f"Güvenli bağlantıyı hazırlayamadım: {str(sorun)[:160]}"
        with self.kilit:
            if yeni and not hata:
                self.guvenli_calisti = ""
                self.yaz()
            self.guvenli_hal, self.guvenli_hata = "hata" if hata else "hazir", hata
            fazla = sunucu if not self.istendi else None
            if sunucu and not fazla:
                self.guvenli, self.guvenli_kapi = sunucu, sunucu.server_port
        if fazla:
            self.guvenli_hal = "yok"
            fazla.shutdown()
            fazla.server_close()
        self.goster()

    def guvenli_kur(self):
        bilgi = sertifika_oku()
        if self.guvenli and bilgi and not sertifika_uyuyor_mu(bilgi, yerel_ad(), self.adresler):
            with self.kilit:
                sunucu, self.guvenli = self.guvenli, None
            sunucu.shutdown()
            sunucu.server_close()
        self.guvenli_ac(kur=True)

    def guvenli_durumu(self):
        hal, bilgi = self.guvenli_hal, sertifika_oku() if self.guvenli else None
        gun = int((bilgi["bitis"] - time.time()) // 86400) if bilgi else 0
        if hal == "hazir" and bilgi and self.adresler and not sertifika_uyuyor_mu(bilgi, yerel_ad(), self.adresler):
            hal = "eski"
        return {"hal": hal, "hata": self.guvenli_hata, "gun": gun, "calisti": bool(self.guvenli_calisti)}

    def profil(self):
        bilgi = sertifika_oku() if self.guvenli else None
        return sertifika_profili(bilgi) if bilgi else None

    def kapat(self):
        with self.kilit:
            self.istendi, sunucular, self.sunucu, self.baglandi = False, [self.sunucu, self.guvenli], None, 0.0
            self.guvenli = None
            self.yaz()
        self.goster()
        for sunucu in filter(None, sunucular):
            sunucu.shutdown()
            sunucu.server_close()

    def cikar(self):
        with self.kilit:
            self.anahtar, self.baglandi = secrets.token_urlsafe(32), 0.0
            self.yaz()
        self.goster()

    def izle(self, sunucu):
        tur = 0
        while self.sunucu is sunucu:
            time.sleep(5)
            tur += 1
            yeni = ev_adresleri()
            ortak = ortak_ag_mi() if not self.baglandi and tur % 6 == 0 and tur < 120 else self.ortak
            if (yeni, ortak) != (self.adresler, self.ortak) and self.sunucu is sunucu:
                self.adresler, self.ortak = yeni, ortak
                self.goster()
                self.guvenli_ac()

    def uygun(self, anahtar):
        return self.sunucu is not None and bool(self.anahtar) and secrets.compare_digest(
            anahtar.encode("utf-8", "replace"), self.anahtar.encode())

    def evler(self, guvenli=False):
        ad = yerel_ad()
        kapi = self.guvenli_kapi if guvenli else self.kapi
        return {f"{a}:{kapi}" for a in [*self.adresler, *([ad] if ad else [])]}

    def geldi(self, ev, guvenli=False):
        yer = ev.rsplit(":", 1)[0]
        ilk, self.baglandi = not self.baglandi, time.monotonic()
        alan = "guvenli_calisti" if guvenli else "ad_calisti" if yer.endswith(".local") else "son_ip"
        if getattr(self, alan) != yer:
            with self.kilit:
                setattr(self, alan, yer)
                self.yaz()
            ilk = True
        if ilk:
            self.goster()

    def goster(self):
        hal = {"acik": self.istendi, "hata": self.hata, "adres": "", "adresler": [], "qr": None, "ortak": self.ortak,
               "baglandi": bool(self.baglandi), "degisti": False, "guvenli": self.guvenli_durumu()}
        if self.sunucu:
            ad = self.ad_calisti if self.ad_calisti == yerel_ad() else ""
            hal["adresler"] = [f"http://{a}:{self.kapi}/t/{self.anahtar}/" for a in [*([ad] if ad else []), *self.adresler]]
            g = self.guvenli_calisti
            if self.guvenli and g in (yerel_ad(), *self.adresler) and g:
                hal["adresler"].insert(0, f"https://{g}:{self.guvenli_kapi}/t/{self.anahtar}/")
            if hal["adresler"]:
                hal["adres"] = hal["adresler"][0]
                hal["qr"] = qr_cizimi(hal["adres"])
                hal["degisti"] = bool(not ad and self.son_ip and self.son_ip not in self.adresler)
            else:
                hal["hata"] = "Bilgisayar bir ev ağına bağlı görünmüyor. Wi-Fi'yi aç, adres kendiliğinden gelir."
        self.uygulama.degis(telefon=hal)


def telefon_govdesi(istek, boy):
    tur, ham = istek.headers.get("Content-Type", "").lower(), istek.rfile.read(boy)
    if tur.startswith("multipart/form-data"):
        ileti = email.message_from_bytes(b"Content-Type: " + istek.headers["Content-Type"].encode("latin-1") + b"\r\n\r\n" + ham)
        return {p.get_param("name", header="content-disposition"): p.get_payload(decode=True).decode("utf-8")
                for p in (ileti.get_payload() if ileti.is_multipart() else [])}
    if tur.startswith("application/x-www-form-urlencoded"):
        return dict(urllib.parse.parse_qsl(ham.decode("utf-8")))
    veri = json.loads(ham)
    if not isinstance(veri, dict):
        raise ValueError
    return veri


def telefon_sesi_oku(ham):
    import numpy as np
    try:
        with wave.open(io.BytesIO(ham)) as w:
            if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 2, MIKROFON_HZ):
                raise ValueError
            veri = w.readframes(MIKROFON_HZ * TELEFON_SES_SURESI)
    except (wave.Error, EOFError):
        raise ValueError from None
    return np.frombuffer(veri[:len(veri) // 2 * 2], "<i2").astype("float32") / 32768


def telefon_istekcisi(erisim, guvenli=False):
    uygulama, sema = erisim.uygulama, "https" if guvenli else "http"
    istek_siniri, soru_siniri, yanlis_siniri = erisim.istek_siniri, erisim.soru_siniri, erisim.yanlis_siniri
    simgeler = {"simge.png": base64.b64decode(TELEFON_SIMGESI), "simge512.png": base64.b64decode(TELEFON_SIMGESI_512)}
    nokta = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
    kunye = json.dumps({"name": "Boby", "short_name": "Boby", "lang": "tr", "start_url": "./", "scope": "./",
                        "display": "standalone", "background_color": "#f2f2f7", "theme_color": "#f2f2f7",
                        "icons": [{"src": "simge.png", "sizes": "180x180", "type": "image/png"},
                                  {"src": "simge512.png", "sizes": "512x512", "type": "image/png"}]}).encode()

    def ozet(etiket):
        govde = re.search(rf"<{etiket}>(.*?)</{etiket}>", TELEFON_SAYFASI, re.S)[1]
        return f"'sha256-{base64.b64encode(hashlib.sha256(govde.encode()).digest()).decode()}'"
    script_izni, stil_izni = ozet("script"), ozet("style")
    surum = hashlib.sha256((TELEFON_SAYFASI + TELEFON_KAYIT_JS).encode()).hexdigest()[:12]

    class Istek(BaseHTTPRequestHandler):
        timeout = 10
        server_version, sys_version = "Boby", ""

        def cevapla(self, kod, veri=b"", tur="text/plain", csp="default-src 'none'"):
            veri = veri.encode() if isinstance(veri, str) else veri
            self.send_response(kod)
            self.send_header("Content-Type", tur if re.match("image/|application/x-", tur) else f"{tur}; charset=utf-8")
            self.send_header("Content-Length", str(len(veri)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
            self.send_header("Content-Security-Policy", f"{csp}; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(veri)

        def json_cevap(self, veri, kod=200):
            self.cevapla(kod, json.dumps(veri, ensure_ascii=False), "application/json")

        def send_error(self, kod, *_):
            self.close_connection = True
            self.cevapla(kod)

        def reddet(self):
            if erisim.sunucu is None:
                self.close_connection = True
                return
            self.cevapla(403, *((TELEFON_RED, "text/html", "default-src 'none'; style-src 'unsafe-inline'")
                                if self.elle_acildi() else ()))

        def elle_acildi(self):
            return self.command == "GET" and "text/html" in self.headers.get("Accept", "")

        def ele_al(self):
            ev, kaynak = self.headers.get("Host", "").lower(), self.headers.get("Origin")
            yol = self.path.partition("?")[0]
            site = self.headers.get("Sec-Fetch-Site", "none")
            if len(self.headers.get_all("Host") or []) != 1 or ev not in erisim.evler(guvenli):
                return self.cevapla(403)
            if yol == "/ping.png" and self.command == "GET":
                return self.cevapla(200, nokta, "image/png")
            if kaynak not in (None, f"{sema}://{ev}") and not (kaynak == "null" and "X-Boby" in self.headers):
                return self.cevapla(403)
            parca = re.fullmatch(r"/t/([\w-]{1,100})/([\w./]{0,40})", yol, re.A)
            kim = self.client_address[0]
            if not parca or not erisim.uygun(parca[1]):
                return self.reddet() if yanlis_siniri.olur(kim) or self.elle_acildi() else self.cevapla(429)
            if not istek_siniri.olur(kim):
                return self.cevapla(429, "Çok hızlı gidiyorsun, biraz bekle.")
            sayfa_mi = self.command == "GET" and parca[2] == ""
            if site in ("cross-site", "same-site") and not sayfa_mi:
                return self.cevapla(403)
            erisim.geldi(ev, guvenli)
            govde = {}
            if self.command == "POST":
                boy = self.headers.get("Content-Length", "")
                if self.headers.get("Transfer-Encoding") or not re.fullmatch(r"\d{1,9}", boy, re.A):
                    return self.cevapla(411)
                if int(boy) > (TELEFON_SES_BOYU if parca[2] == "ses" else TELEFON_BOYUT):
                    self.close_connection = True
                    return self.cevapla(413)
                if parca[2] == "ses":
                    return self.ses_geldi(parca[1], int(boy), kim)
                if int(boy):
                    try:
                        govde = telefon_govdesi(self, int(boy))
                    except (ValueError, LookupError, AttributeError, TypeError, RecursionError):
                        return self.cevapla(400, "Bu isteği anlayamadım.")
            self.yap(parca[1], parca[2], govde, kim)

        def ses_geldi(self, anahtar, boy, kim):
            if not soru_siniri.olur(kim):
                self.rfile.read(boy)
                return self.json_cevap({"tamam": False, "mesaj": "Çok hızlı soruyorsun, biraz bekle."}, 429)
            ham = self.rfile.read(boy)
            try:
                ses = telefon_sesi_oku(ham) if len(ham) == boy else None
            except ValueError:
                ses = None
            if ses is None or not erisim.uygun(anahtar):
                return self.cevapla(400) if ses is None else self.reddet()
            yer = "pc" if re.search(r"(?:^|&)yer=pc(?:&|$)", self.path.partition("?")[2]) else "telefon"
            self.sonuc(uygulama.telefon_konusmasi(ses, yer))

        def sonuc(self, cevap):
            tamam, ek = cevap
            self.json_cevap({"tamam": tamam, "mesaj": "", **ek} if isinstance(ek, dict) else {"tamam": tamam, "mesaj": ek})

        def yap(self, anahtar, yol, govde, kim):
            sorgu = self.path.partition("?")[2]
            if self.command == "GET":
                if yol == "":
                    ad = yerel_ad()
                    bilgi = {"ad": ad, "http": erisim.kapi, "https": erisim.guvenli_kapi if erisim.guvenli else 0,
                             "surum": surum}
                    yerler = [f"http://{ad}:{erisim.kapi}"] * bool(ad) + [
                        f"https://{a}:{erisim.guvenli_kapi}" for a in [ad, *erisim.adresler] if a and erisim.guvenli]
                    sayfa = TELEFON_SAYFASI.replace("__BILGI__", html.escape(json.dumps(bilgi), quote=True))
                    return self.cevapla(200, sayfa, "text/html",
                                        f"default-src 'none'; script-src 'self' {script_izni}; style-src {stil_izni}; "
                                        f"img-src {' '.join([chr(39) + 'self' + chr(39), *([] if guvenli else yerler)])}; "
                                        "connect-src 'self'; worker-src 'self'; manifest-src 'self'")
                if yol == "kayit.js":
                    return self.cevapla(200, TELEFON_KAYIT_JS, "text/javascript")
                if yol == "sw.js" and guvenli:
                    return self.cevapla(200, TELEFON_SW_JS.replace("__SURUM__", surum), "text/javascript",
                                        "default-src 'none'; connect-src 'self'")
                if yol == "boby.mobileconfig":
                    profil = erisim.profil()
                    return self.cevapla(200, profil, "application/x-apple-aspen-config") if profil else self.cevapla(
                        404, "Önce bilgisayardaki pencerede Telefonu bağla'yı aç, Güvenli bağlantı için Hazırla'ya bas.")
                if yol == "sohbetler":
                    return self.json_cevap(uygulama.telefon_sohbetleri())
                if yol == "sohbet":
                    m = re.search(r"(?:^|&)id=(\w{1,32})(?:&|$)", sorgu, re.A)
                    sohbet = uygulama.telefon_sohbeti(m[1] if m else "")
                    return self.json_cevap(sohbet) if sohbet else self.cevapla(404)
                if yol == "gunluk":
                    return self.json_cevap(uygulama.hal["gunluk"])
                if yol in simgeler:
                    return self.cevapla(200, simgeler[yol], "image/png")
                if yol == "kunye.json":
                    return self.cevapla(200, kunye, "application/manifest+json")
                if yol == "hal":
                    m = re.search(r"(?:^|&)v=(\d{1,12})(?:&|$)", sorgu, re.A)
                    hal = {**uygulama.telefon_hali(int(m[1]) if m else -1), "surum": surum}
                    return self.json_cevap(hal) if erisim.uygun(anahtar) else self.reddet()
            if (yol == "k/dinle" or yol == "is" and govde.get("ad") == "dinle") and not soru_siniri.olur(kim):
                return self.cevapla(429, "Çok hızlı gidiyorsun, biraz bekle.")
            if yol in ("k/dinle", "k/lamba"):
                if self.elle_acildi():
                    return self.cevapla(200, "Bu adres Kestirmeler uygulaması için. Orada URL İçeriğini Al işlemine yapıştır.")
                return self.cevapla(200, uygulama.dinle()[1] if yol == "k/dinle" else uygulama.telefon_lambasi())
            if self.command == "POST" and yol == "k/sor":
                if not soru_siniri.olur(kim):
                    return self.cevapla(429, "Çok hızlı soruyorsun, biraz bekleyip tekrar dene.")
                cevap = uygulama.telefon_sor(govde.get("soru"))
                return self.cevapla(200, cevap) if erisim.uygun(anahtar) else self.reddet()
            if self.command == "POST" and yol == "is":
                ad = govde.get("ad")
                islem = uygulama.telefon_isleri.get(ad) if isinstance(ad, str) else None
                if islem is None:
                    return self.cevapla(404)
                if ad in ("sor", "gunaydin", "iyigeceler", "dans") and not soru_siniri.olur(kim):
                    return self.json_cevap({"tamam": False, "mesaj": "Çok hızlı gidiyorsun, biraz bekle."}, 429)
                return self.sonuc(islem(govde.get("deger"), "pc" if govde.get("yer") == "pc" else "telefon"))
            self.cevapla(404)

        def do_GET(self):
            try:
                self.ele_al()
            except OSError:
                self.close_connection = True
            except Exception:
                self.close_connection = True
                self.cevapla(500, "Bir şeyler ters gitti.")

        do_POST = do_GET

        def log_message(self, *_):
            pass
    return Istek


TELEFON_SIMGESI = (
    "iVBORw0KGgoAAAANSUhEUgAAALQAAAC0CAMAAAAKE/YAAAABgFBMVEX///+tsLVOVF9ITlhDSFJBRk4+Qks7P0c5PEU3OkI0Nz4yNDwwMzovMT"
    "gtLzYsLTQqLDIpKjApKS8oKC4nKC4nJy0mJy0mJiwmJislJiwlJSokJSskJSkkJCokJCkjJCojIykjIygjIyciIygiIigiIiciIiYhIichISYh"
    "ISUgISYgICUfICUfHyQeHyQeHiMeHiIdHiIdHSIdHSEcHSEcHCEcHCAbHCAbHB8bGyAbGx8bGx4aGx8aGh8aGh4aGh0ZGh4ZGR4ZGR0ZGRwYGR"
    "0YGB0YGBwYGBsXGBwXFxwXFxsXFxoWFxsWFhsWFhoVFhoWFhkVFRoVFRkVFRgUFRgUFBgUFBcTFBcTFBYTExcTExYSExYSExUSEhYSEhUSEhQR"
    "EhURERURERQRERMQERQQEBQQEBMQEBIPEBMPDxMPDxIPDxEODxIODhIODhEODhANDhENDRENDRANDQ8MDRAMDBAMDA8MDA4LCw4LCw0KCg0KCg"
    "wJCQwJCQsICAsICApnRzNSAAAiFklEQVR42u2b+18aybbFSTIxD5OoER9IfF3MwSCiKOrVix5jHHWQIOHlgCNHCVGjRo3e0fjMv37X3lXVXQ0N"
    "Ys6cc+4Pqf4QZwwVFl9Wr72runHkc7lMLpNJZpLJeDIWX45FYpHIQmRhYW5hbm5mbmZmamZqanJqfHJsfHRsZHR4ZGh4cGhwcICOgTcD/QP9/a"
    "/pwOh93duHo7fLcvT09vT10t+97uNnYmDWG/4X8C8NDw0PjY6MjoyPjo9Njk9N4vWm6XXp9RehYzkSW47HEvFkIp3MpLOZXHY958jlstlMJp1O"
    "phOJeCKGEcFYwJjDmMGYwhjHGMUYxhiCZhoDGP08XvPolaOrp6enq6tLPHqgWfwaqmnwBLxbDP5XhoaGhodHRkZHx8bGx6F6anqKXnRu7t3cwg"
    "JUR6A6BtWJZDKdzmQy2Vwu51jP5jLZdAaak9BMpJcXIwuL7wTpt9N45xbOJmnSbHBmlopuj3bI3/VK2ibrAZP1yPDoyBhIj49PQTVeEaTn8PoL"
    "IB3BJx9TpJOlpJMgHY/FlpetnKen4Y7J8fGxsdHRkRHiLEhbOfcx555e5sujUz4U717WbcAeGFCsQXqISI+OsWoMQRqqMehjjy1DNVDDDUBdTt"
    "rW0Xj/cJzuaEFacibFr6WXoa+zq6OLHuro7OrsEd7WWL9hhwjSQ4Mjw2A9CtaGP97a+SORSWfSOAOzIA31Omk7R0+OYYxg6JzfvLH6WVHuxOjo"
    "6BCPzk7Fm1T36b4eMFTrrp60ol6EHICOxePK1bks7EHZIUjHKpHWHT2kHG3xc18Pc5aEOy0H0xbu1lgPaKpNV4P0OEhPvZWuBunF8vwwSMM0Fb"
    "LD6mjlDeFo08+CMzMuHcxbsu7tVajfvNFcLUhLf5S6enlZJ53NkqeFo6HalvS0bUabCW1yVow72i0Hq8bfCdY99Hya90YliPCHkdVl+bEoz8Qy"
    "0pbsWFy0z2iN9IBOmjmbXubR3t4uHgbtTquvjQRRWT1CrDk/4OqZ6ZL8AGomnRSk7VK6cnaUOtrMZ8G5Q3BuMw5JWzjb8LVy9RtbV3N+lCV1TC"
    "NdntKLZdVQONqaHRbOPexmpbm9jY42/rOdeOusydV9Ru6Vulrmx3QJacoPyrykqIk1kK6WHTacheKW9hZ64BC8RY6Qr3tM1VpWK9KjKj9k//EO"
    "pBdBehlnXBzVhWpiRiNdpe8YK3W0kRyoKT09pp8JLBi3tbS0iAfzVucjsbYkiMXUwyNl9cV6JoqaCNWO2+uhTXbonHtEPsvUaGtnxvpB5A1fl7"
    "payw/jTNTz491CWVJbSMfLSJf3HVUczZzZGdZB4A3WEnWfymqt2ROupqiaKiuK1qQm0rKXZtLkaCJNnKnDo+wg0qPDFUmzo2U+twnKGM3qKGFN"
    "CcL9Nc2nf6es12N/mEld1lPDH5K0fT00SVfNDgzTzwJvc3OzeCjY7arK0LnIWV0hP0Da2n4YPZNZE4WnbeshkdbqoW129OmOVpybSw5mLfxR2d"
    "VmUk+J9UtJTdS7Dwd1HrXUQ93Rqr/jHlp3tMnZHJqvSbXK6rL8MJOaa6K1p14uJS08Xb0ewtOWvqM0o1VyKM7NL/kQDpG+lq5mf1QjXV4T4Y6I"
    "hTT6pbSdp9++VZ6266UFaTOlCaLMZ+bMml8q1cy63chqPT9sayI+4Glrn2dZJwrS5etDK+nyDs+GtOZoyVnS1l2t8sMuqTXSk2Xdh6XPq9HTVV"
    "LayA4LZzVMV2ukVSUvrYla91GxzzM9bZK2Xx+OVE9pk7Ti/LKJD4N0i5kfnbL/MDJvkFULT49qpN9a+rwyTxNp8jSRJk+/M0nb1sM3Jumy7GDS"
    "PJqsqFFh9KKo1URREo01uejz8PJvLaT/ak93ViLdJElTfnBvLT3d1Sf2m6p5errC3se/zNPEuUn4Q+YHBTWfiZ2yJt7i6enbPV1DTv+Yp017cP"
    "/Bnu6Snn6t1XG1pzdWzdOxspwm0pTTRPrdu/J1S2lFNEnbeLrZ8HRzFU+/1taJqjcd+095WrF++bJiTvfdntPT/86c1vLjpd59lOR0tYpYW07/"
    "Jb0HrVksnQcfLaWkLb1pbb2HTU5nbHuPube399PW3kN3tfBIs5EdJmmrpe/Se5T008LTVVYuFdfi5f20ZN1sKFaamXQt/fRkaT+9UNZP08olyS"
    "XRWhGpyyNPE2m5v1RyBcCWdFtJP63WiWr346/tp5Pxyukh1ojDg5ak9ng9nm5Pd7e72+3u6HRRb9rRZrNyaTEc7cJK0kXPp3lej7fPlnTJGnHB"
    "5rpL1TWidc/U9LTPV54dLleby9jzEOsXcz1OlcXlchnrRMMhXp/sl25ZIy7brBEr7k7b7Jn6yM9eD+eGu8vtdrldUNRKjoZufT0udmuYs6sV2d"
    "KOP9vxfHenW+j2eqgm+jXS+FTLr7tU3feIl5Eu2/fw+5F43tev/6u3B66gAYCuVmBsbYGuttZWnbXcY8Jv8Wdri6vVhf+kCTSxu7uHnO2Fqf0B"
    "bj3QmY6V7Hu8A2nbfY9qe3lW0gH/4IDvb5Qanu6eTviYsxmKWlqdEN3a4mwD7TbLHlM7vZGW1mb86cQz8L5aaIevHedBJ7xNvZ5vcCDA1130vb"
    "y38lqivpeXVHt5uWqk9fU4NMMb6Do8nt6eV686OkAXw0mjtdnZ0oIf0NbSwrCJt/iB3zjxhvCcFmezk59P81rp1AVsjxcW8Q8OBvRrAdO2u+r2"
    "e3lV1i7QHBwcRC30eftA2U1+oDxu4rrX5HyJoxlyQJzQtsujrdXV0tZMSlvwt/RM1HbMcWJue6vb1dXp6fV6B6B6CKr1zkPv8Zbl/jRf36qwP1"
    "3SfQhXB4eHApQbfXBzB7xJEpp4NIofL6GbZJNHWtvaxH4TOaOFntssWmx6eqN4djO9P1fHKzgbGTLgHxoKjug9XknnEdOvudh5unyPaSwIdwwM"
    "+vo9fd2dyAInSWjk0YCjUSghgvjsne18zuEgzfh/UG6i5zdpz2+kdQ2e3NHZ2+PtR/L5h4dCIzb7S0aPl1BXAjLy6tYtpMdCI8OBQb+v/7Wniz"
    "Gz5IaGhhc88B+khNcqDBuMXaS7vY0xM2SWixk0B3+K579E8HR0ef7W7/MPBoZHQvbXbJctPZ66jljS5xmuVqRDo6jh/je+Ps8rt6uFJAu9z8UQ"
    "woVuuJWShPap29opUprlp2I3g57f4u7o9fR74Y/B0eGJ8qtbC7bXEW+riVNTiOngoH/A99rT6W5tfUkK8PLPMOox6CfLYBVwdgvHQ3s7hwS5WX"
    "0qz/U5NAUz4BGXu8sDg/iHgqOj7Gi9Hi7aX0dUrk5UumI7NgHNgYE3ntdd7rZWUBOS65/WPxWDZTxXqtFDO1H7kBsu0tz0khwsFNerGTRH6G5s"
    "dDrb3T29SGv/cHAsNDk5XXrts6QeaqQrXd+anp6cGAshOvz9r3s6W53sjOfP+NWfqEEinknZOB/JIeRpFBOIbmJn8Ls0Zzxh4ZhC79Pp6uhBjQ"
    "kMQfXEpLE+fKdfG6fbEKC56v0eijS5emx8eASa+3u6hObnTOzJk8ePH9F4/Pgxi6gncuxTqGZrQPNL6f9n5pzHljl4o2Dt6ux9PQDVo6Pjkzb3"
    "exjXtpDSmRzd75GzTWpekfPqZWI8NBIYHOjv7XI5yRqEGa+Ol64Tg0QIBYIcrQ1bqKrTwkt+MmIOJtU9skwSsKG6q69/AAESGp+YnKmU0uJ6bW"
    "7doe5hsr+zBqwnkB2BoQEkB+KZNYMYvXrdQ4xf6A/SAHRP6+uVaifqeZuTzaHcRO+zTkyiWaybZGMK+drd/do3OBgcnhgP6/cglO1N57KSdKU9"
    "ar7uEkbjEfT7vJ4OAv3ieb18+Ye/mAMadHCU1tRtUNFsVJrF+9QnkWyaw6pb3R6vL4D8mJqYNtyxaHcPgiBdNT/C4xOjoaHBfm+32+lsZM5S8g"
    "NzWBTQyQjWTqfUDD9jDiY9tJskVTe1uro9AwNDwfHQVFjTvGh/t9i6bX7Iqvj2bXgKNXzQ39/rbm1uxDn4lDGLV78vh1TwiB0iTkZeiotE53OA"
    "NPOk+5ZJdTzp2fOGxpcut/e1fzA4Oj4VLrsubrmvJpcHafv8kKynZ6fGgyODPk+3y4m0xeurl79//949B8a9e6zAUM0ebeLu7yUVFXkOqEnaLJ"
    "L9kFgjQxqQe26vb3AoNDYVflved8jr4tnMei6fc+TzlUgz69kphAdA97nbnMLQ9PJ4dX5pNe4pAY+FQQg17UAyaMX5gd0sVk3JR67u6/cPIT6m"
    "ZiVoM6S5l6brnnA0k+b8SKvrASWuDs+MT4wgO+DopoYX9Pr88pYX1wRA9FNZMUSPROZ4YvtGeZZSDYOQq72DgyOhKYhW9x/YOTq/zqQr38f0di"
    "Y8GQoGfN7utmYCTczsNLNqWFShZtXcokhDwxv37WZBNU2ic/FlWzflR2ic6iE7etE2O9bzjs31UlcTaXP9gvQYDni9bhdAP5PmsHl1k9oTUeUa"
    "GyXop+IssNVMs6RB4OrWbo/PD9ITM2/1NYu4J0/1HXmTtNXVJuu3M1Nwh5/cgegg0PTyDtvBBjFdzQ2/dDSbo9IsnlSPAHEiqv1DY6GpmV8t9x"
    "HGxT01KjvydqR1V8/PTIVCAb+3G8VQgn7wwOGo/PritJKqZdwJc1ScRa568pT8AVP7gsGJqbnZChmN8xCkcSLmTVcnk+oOG5kgv/59bmoiFBzw"
    "dsMdzynuKpnDMIjm6gYddJVZNAlzGpogeiAQmpiamftVZnS5o5l0IS/zQ6xfjKxm1r8iPSZGBv0eyg64g5hVRMaof5EJRkswZLSRkVVnUeqQP1"
    "qR1EMjiLyZX8XOgdrv0LMjvwl7bObz67ZVEap/nZuZGB8J+DxoOxrIHdVAqyyQ/mhoMN3xoPosnvTsRZOzo9sXGBn/byJdktHq1ul1gN4E6XJX"
    "a6T/JzwWEuchLP247hbR92WAPePVF3X+0h33q4smf1B9ceFMDE5OzMz9VubojOHoAuxRKCWtuXoBkTeBFg+WbkRlqUW0qnA8THdU/3zYH+ia3N"
    "0+fzCE3uNXdd+01dGcHfkCSEtX23Ug8wsz4dGQEE2BV1fVnJx6Rn68kJXlNkvzqYBJMLWztdsbCI5PzM0tyT7azGjp6NymIi3zw3S1qotLVFyC"
    "lHjC0jWINkxNoA1L1yD66TOOD39oPDyzMC+TQ933qDJ6ndwhSJe42uyr3y2w6H43ia5/8uhWZsLUumiu+/dvE/2Qkppq4utAYDyMdum3WIWMhl"
    "6ILmisKau1BPkN5WVyLIjEg+jnT5/U1SL6oeiQn/MCXJ2Ht4quY9LIPH9wbOrvlNKxmG1GQ3PBsVUwXC2z2qyL73EiTo8FfV6IpvB49PBBraKf"
    "8W6S6grv334miMzr9iA9JufmFn8TnNUaXPak66zZJF2a1bxbvYhVwCRVcSeJflJXk+g6Ji3scUfRgvQ07BExObNmI6MLgvSnTelqcS4mzQR5v7"
    "AwC9J+kG5soJi+9eUVaTa1WGfVIJproiDtDQQm0U9HeEfaugZXjt6CaPiDqmJZgoD0+8jc7PQkOlOyR32touuEaIzaRf8C0QhqJj05Pftu8T1z"
    "Bmi9jxaOLmyBtHS1niDq3tPFhdlZKi5UEO8sunZPC9FUEkF6eCI8/y4SMTmbfTTp3FKkZX4Yrlas30fezaMiDvq6ZRWvXTRrfn530r7B4ER4di"
    "HynnoO/ftaIjk2yR2StHS1SBCzLn6ILDJp8nTNpH+pK/X0g5pEP1HpEQbp5ffq21pmLVSO3oLoLY11Tv/OHGrM8sJ8OCwq4h1J3/FElPZAGfcH"
    "J2bnFyIfTM4Z5rxOPSk7GqJ3twxX55SrFWtBmnqPO5BWOW16+kGtojk9iPRC7H3S7DkyJmfWLEl/Kq2LgvWH2ML87I+R5opYa04rTzcR6VB4dj"
    "6y/EFwlj2H6P2V5m2QtmMt0jqxHIFoJn3HyOPicuf0aOIuLzy7tBCL6T0H1cJNdRZCr2N313C1XMOY35v7EIssQXTA++qupO9WEU3Rr3wBJh1L"
    "SM6WnkOS3jVIW3sQ+X2u2PL8PJF+5Wq6S0V8+sOiQTo0O7sUiX8Q3/PUeg6RHB93NdJbeg9i7DjFI0vzs6GA746e1kQ/raXLM0S7sEZEbVlaji"
    "UEZ04OoxQKztu7jr1t3dWbVtax2BKqS8Df/e8g/RykPb4gk04kpGZrQhe2oXUX9tg1XW2tjGCdWAbpiSBW49RP/4jou5CmlYs/gJheWo6nTc5m"
    "zyE47+45DnatrtZZp+OxpaXZHyPdYKwR70DaBdIQHV1OJtjPZm/HPccWc96DPQ501vm8wZq+xZpcjhJpvyL9sCbRvBrnfY+7iW5ocnu4IEbJ0p"
    "qfBWdo3mbNByBdxlr21mCdiIN0mNZbd7FHiei6mhYBJNrpoio+T6StPXReJfTuNjTDHgd7e7twip7WqgtJJ+PRpXki7XZK0rUsbH+A9EOTNMIj"
    "Gk+W+Vk4GmPv4MBxuKezpn7P7PiyyUSUSAdAuvE5rxFrJP38zqRpNe7EGiAE0is4DyXndZOzOAsPJGl29bbF18Ih2QyRRnXxMuknj2olbe7l1S"
    "aa3mk9i0ZBBOlEMmty3rRwBugDx/EBsd4rYS1UZ5PJaHQepCGadphq2/cQVbxBXgd4Uvu+RyOTDi8trcQzIp+p4zA5bwnOh7DHoXC1SBBrhmQz"
    "OBNBOuC7i+hHPya6HqK7qfWYj64ksVgx/Vywcj44JtIH5GqNdd7IkAyRnh0L0nqrRtG8l/iM7uOga4jP7yCa1gC+wCRIxxOZbJmfDc7HsMcxib"
    "dnvZ6l+EAdF6uAmvbyxAa5cfmi/kkNmSM2IIXoiVkKj4zMZ8PPDBqawfnw2HFyKFwN1tulGbKeycRjv3Edp46pxl3Tx+r6p7hO9Li2XVNa11IV"
    "D4cjsVQSq+98Jc7HsMdxBdbUXefSqViEq4uL2rwaSMvrJy/kdcSaRYsmj2J6NhKLp7PrFj9vbyvOh4fHxyeOU2iuyDqXSSaUaNV81JADdIGe7n"
    "drpGu8jx/VKJprS2B29n0sk86V+nmb9B3i/Ds+PIE9ThRrdo2F9Tr6jw8xig9Vxx/WttP8oqGpyUm3Dr2oZVfbqOIi8SIJLAzXtTpo+hmaj0+Y"
    "tM5612D9iVQjPxIROhNldal2FVHf03/R2ET3ezTRbQu3nwnsKU4871Bodj72ISOSQ+O8R44mP4Pz6Ynj5JRYU1qX+3ozn8ukUMjHAl7aYxKZdy"
    "szvromRTfIix4PbhNN4eEUiRdNZdZztDv6ycbPIH1y6jg7sbI2fb1V2MzlM6ux6EyYOmqVebcy4+vcztZWl5MuPsprYtVnycSjbnouGkvR3sxW"
    "BT+fgrLj7OzkhFnrvt6WrDfWc6kPUeo+RHw8rqvh5Z+yO+iGdL7n6WkNb1WtEP1UD2OrufyG8sa2xc/M+fTM8e2UWFNa27DeBOl4bH5anYnkD0"
    "e1i2vKHc5WuvO+1bjOW030vV9kj4duOjQNd6Ry+U/WfDb9DNJnsMfZ6alkrftasIapV9MrS7wgd0p/3Kv68tIdrS73q1dQzTe2kD+qzqpTnQed"
    "hytpkN7cMmPD6ufTs7Mzxzn8wax1X6s+ZLOQW8ugZ5oIGbsID6td5VbucLrc3fQdGLqR7xm/1WqzHsp93m4qLdGVzGqeSNPaSvTPFj+fnX6DPb"
    "5prLXayP31p/xGbjUeXZjl8tIo/Fn55X8RL09Xqbo9Xq+n222irjKL32kj1cNQeCEaX82tFT6J9SAvVCx+JtDfQBquPrVnvf0JndPq6gqtyI2d"
    "08qo78lrmHB0t8fX3+/lW8zkqVj51omHvDdNKR0MzS+tpNZyhfwnTg2t3zD8/O3sHKTPK7GmxC4W8mup2JLMj4bqqAVouoZJdzP66a5JvgDJnd"
    "4v1UE3yOxYiq3+ni8UJWfRP1v8fPbt27nj4htYS18bea2tG/Nr2fgKV/JueeGl7n5Fb0pHu7t9vkAg4Pd7PS5yNV8gv1/F0QRa1PBoKr2W3/q0"
    "y5otnKWfz0HZcQ7SzFrmter5BO1PhY38WjoVnTc2P4javSrmoLOQ7voKBIMBusvMJS7XVDIIm4NB05bH/BJp3ih81tcph9xvmJzPzx2X58za8D"
    "X31weS9fbnQjG/sZpYEisB4z6m+/bJYZgDmkMhuvnJ55H38z22TxD16fA1AOQdTsO1wgZI7+7ZcwbpC9jj4vzc8PWpZG0m9s7Hwlo2FY8g9fz0"
    "Wb+ot1d9/2Gdec+Xzx8ITWCQar6/5bm4CfK+vWY2h2il46nsH/mtHfbGgfJzCefzS5AWrM/PBOuS6ljc2oDqBFaKIV6/NIjd/ZIP+564ZbNemi"
    "MQGJsIT01PhEfVDS5SdemsOuPuR9p5hKMT6Y18sbBDnHFmkQ4otvj5Anodl9CsWON8lKxFdUQv8hnnIrJ6JULnIl0jFzf20r3I5q2ufE+xWLBQ"
    "2vmHQuGZWYzpcCgob4/jW83KZj0yNPMyHKDXN1BWPh8Izoe6n78pzheXjqsLk/U3k/WhWqXvb338x0Y6HY3Oiu0xqVrcqa7u+Fa3awrNAdI8jz"
    "Ebpu0HuszUqO6TVZOMWc9QVugusSBWtPFEdq1Q2N7R3UyczyycL2EPDPL1uWRNiX0sOhGmvbNdRLO3mpLbp3xe8fXBx+orAXyTOu/uKs0T4dn5"
    "JQxSHQzQtdMmvl38iXiz2iy+CblVbpauJFcBuri1b03nUs6XV47ryxLWdD6CtXD2wd6Xnd3C1sZaIoUVDPpqqHby9y/UNyn4exRP6RqcqXl2dm"
    "mJ7syJztO1U7pfxEXrxWfm9y/ELL7XmjXTVnpsJb1G5tj/zHX70OAMyoIz6by6vL50XF9L1hcaa67ph8LZ+9s7HzfWs2naayLV3aJNVt904W/a"
    "PHsmemi64BqaBOZobCXxYSUWJdjsa23Sk6fat1xoEmlGH01r8I2Pxd190syYhZsFZ8J8wZwvr0G6nLUlRb7sb28Viuu/p4TqANdm3j0S32iSXx"
    "ShO83prjq8PGlOJFOpZEKqHkGG4HRsMr5XVF9vfJuI72rDZxONp1Y3N7YKuzuid6Yz8FTjzG6GZuiF6OsS1pzYhrNJNQp6obj2e2olStdvAz7q"
    "3pxNjeo7cqSYJPPdz6Q5Cs0pHqZqfEJu0OYvNvAc2hlxUjfoIz/NR1dSq39soE/a/VLiZpXOFxck8+oKeh3fryVrpi1YU4rIXgSqv+7v7WxtFt"
    "fWUljkkkf9QrZTfoPSiUUsS6Y7cllzIrGa5isJKbo+tjQ7y8XRS7LNWU6STPU+xDthq6sbG58+7uwefdF7OivnK+ZMpG9M1iJFTNYysw9IdbEA"
    "1klpUtCGbjd/yZa+nOyhri4oUoMumKzylQQ8VtMSNldH6rBdbvENWzcge/h+R5oTT/2+8Y8iSuG+2WvYcBaab0BasIZuwdpIbDOzv+4i+VAZwT"
    "oW5RyjZshH39Gnb+l7qKeDZHzKkaWVeDoDzWu0f7gG1ZkUbEV3YIQmgtT38RwML95mgNNxaekDcWbNB19UZijO5yWcb6DX8f27ZH1lSWyLs78e"
    "7RHr4sZaZnWFwBG5IPWeNAKsOAxi5AycT2tSM6leX13FO10Rmc2TAnJSkD8ZwpxKZdc2itC8d7D/tdTN4HyhOJOfr79//w7RJmsjRUSPrVLk+O"
    "TgCKx3PxU319PQEBW6wS4UCk6AcBgDmbG0spJIZFfX+YpUcaO4UcgXcvnsWjodM+ZMGLPCYS5BKyurqez6ZvHz1v4uNB+eCjeffBOUzygf4IGL"
    "a4OzEE26TdaXgrXKbEH76xHVRiqO6PlW4x+iQAcRs2HxWJpfikRX4onUKjHeKBSKxU8YxWIB/Th4r6YS8ZVohHiLORj8LmMwBjB/LG5vow4efV"
    "WUVQ1kzpccGwZnJfqaPXLJuom1NbOp1sAhYL21A9l/ZEB7JRFdAT2IxyMaWcFnnE6tZTfWwBiaaV26jYVxsfARvDfW4JJEaiUejfEMmrMSXYml"
    "4qvkjM1icRe1+/DoWFI2a6CWzuD8nTkbpAXrK04R0fcZ9VH22V+Pj6g67haLmxvra9lV8mo8ubISj8cpkdMAtr62kUcHX9j5JDTTyniriIzPF/"
    "7YyGFOmp6JCZiVTK6mCDI1G8VtqijALNbbmpuNdBapcS21KtGC9RWnyLmgXZbZR6jq27vbO8WdzY3cH2u5dJaPTGYNr57fAOV/FApbH3dohWcc"
    "n6F66x+gvYE52d9X1azs72u/w0jFHVDe3TvcO/p6WpIZotdgxTgHbyRlC2nBGrqvzPqockR6+5hgE23oLtJ9k9AJLXQHCX58ZFds7Xz+vGsZnz"
    "/vbNGy/iM9ie4W/WODxubmJhjDy0SZnSG9bKHMvQabWdOsiWbHCNYiRYxuxPT21z9B+3Bnn3b7PkE5DaQE77wVd8B1//MX3jWhx578efAZneLW"
    "bnGHd2Lp+WLiZ/okduBlOOPPE+llRflcy2bNzWWkVWIrZ8vMtnr7z+OjI+79dnZBfFvs+W3t8Kpuf4cV7ynFUjXWTV/wd/SMnR3eCaUDs/f3qW"
    "8+kpSll1UFtLj5+lqXaRF9LWlzisgc+aZyxKB98ufX/z062uMVO68jeS25s7//ZZfXlfaPvYMv+zv7Yo0tDvzu8Ojo6E+RF1qfQZmhZ3Mp5xLS"
    "6ny8lqwvObNlP2J6m3xyjDTB2KcHgH05OJCryooDvvqC5+2LOXiI4leWy7w+Edksa+D1jVVkqWjd2aobuZD9iJYlnCZil0StcfTjkA/zp3bQeo"
    "QO2S2f6ozNZNbcfFPGuVw0xo3MEVUhNW8b7ha8uTPhTlCMQ3WIAdX0pzqMQT0cEzbyghLD6mXZOZe6uaJoPbOvLmQ/IpNEZInBW/YmzFysK/lB"
    "Xbh8HB7L3/HfC76KsM7Y4uUrmc3fbShXEm1ktuZtI7dFlpj+5r77lNhJ6hp5yVU9Tk4kYR4GY93LkvK1yoxrW3X2oq/NboRdYua2lTcnislcHQ"
    "Z7+d+nBl/TxUYmm4x1L19dV6BchbToV2Vqm96+EECYtyR+Kj1+qjSx1/lxIn/K3yq+tozLvXxzXUlaZdF0PnKOXOm5rWe3zJOzM+Fxydz+If9e"
    "8C33sejlDC/f2GZGLaJtva3WkZL3+ZnuceHz8odkq/EtY1ybl2sTrdVIfc0u0sTicHEIjqfKs5KrQVfytWEseznTy9c/LlrzttmTWP0tElwMQ7"
    "1iema+nzPxFMW3lPGVqn7VvFyr6BuVJDcG78sL1QXKJBQeN3xu+N36/98UX1sfk2aVy9f/rOgSb19Zeav81qgz+ZLjvIyv9IRgfHWlKN+u9w6i"
    "lbeNrkSmt0FcqL8wvG55GH9nPtvCmJ1xUxPjO5EudbfJ28JcHecljwvlX4Ov1cc1OfmHRNvzNjyuUbc9LnS+ho8vb+7E+O6iWfeNxvtaqraOC5"
    "vHpc73ysjjO/j4nxBtnN+WPDG5i4N4Xsqf5mF5Lrv45rrWvPjnRGsV3hxX8jBVaw9D8ZXpYIPxzY+8/I+J1ol/57NI+LPqccWeuLq5vtb5Xv87"
    "RVtWZ3cacNbNj2n9i0Rflx/s9ZLHTfnz/oOiK56hdopv/qqX+stEX9tz//5P+/dfSvrfOX6K/in6p+ifon+K/in6p+ifon+K/in6p+ifov//j/"
    "8DR4jmESAHxIIAAAAASUVORK5CYII="
)
TELEFON_SIMGESI_512 = (
    "iVBORw0KGgoAAAANSUhEUgAAAgAAAAIACAMAAADDpiTIAAABgFBMVEX///99gopNU11JTllGS1VCR1A+Q0s7P0c5PEU3OkI0Nz4yNDwwMjkuMT"
    "gtMDYsLTQqLDIpKjEpKS8oKC4nKC4nJy0mJy0mJiwmJiskJiwlJSslJSokJSokJSkkJCokJCkkJCgjJCojIykjIygjIyciIygiIichIichIiYh"
    "ISYgISYgICUgICQfHyQeHyQeHiMeHiIdHiIdHSIdHSEcHSEcHCEcHCAbHCAbHB8bGyAbGx8bGx4aGx8aGh8aGh4aGh0ZGh4ZGR4ZGR0ZGRwYGR"
    "0YGB0YGBwXGBwYGBsXFxwXFxsXFxoWFxsWFhsWFhoVFhoWFhkVFRoVFRkVFRgUFRgUFBgUFBcTFBcTFBYTExcTExYSExYSExUSEhYSEhUSEhQR"
    "EhURERURERQRERMQERQQEBQQEBMQEBIPEBMPDxMPDxIPDxEODxIODhIODhEODhANDhENDRENDRANDQ8MDRAMDBAMDA8MDA4LCw4LCw0KCg0KCg"
    "wJCQwJCQsICAsICApQGb/MAAClmElEQVR42u19iyOW2fa/bnOpFCVFqlFHCikioy8OEgbDm+tgGCQalSb9TnfmX//ttda+rH17nufFq+Yc+zlv"
    "p9uwe/Zan/VZ1120OLc4tzA3Nyue6bnp2anZ6ekp8UxMT0yNT41PiGc8J57R8dGceEaHRofFZ2hYPEP99Az2i9VLD64uero6xfOQnoftne0PH9"
    "DT3tre+uA+PK33W5tbm+/fu3+vGT53m+/eg+fOXf3caRBPPT0N4qm/bR5cN2/fEh/94LrhPzeuw0c816yPeew/gb99gz7OI9Zt/Mjntvj+YvF9"
    "wT7Vnu/Ipf498O+Df2cz/Iub7zfDv1+8hfsP4I20Pmhtf9BOb0msTvHg2xNLvVN4vepdw2tXZwDnAeciTmcYzgnOC84Nzg/OEc4TznV2enYazh"
    "nOe0Gc++Jc0cLinFyzYk1Py/OfmpqaEGscl/hKYo2KNSw+dPqwBofEHvD8H4EM6NXT2yUXyoBc7Q/b2x88eACfB61iwfnfF6tZrHvwiHVXLnxn"
    "cqEM4OnTMqevZECdvFlwUvIMrXX9hisH+OP16zfouaE/bElJsJaUAmuJfekl9gv7vuNIAMj3PfiIf684/2b498N7EGf/AJeQAPGe1Ct7CO8PVw"
    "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"
    "AADtdu1/8HPHSYGn3YlWUAAAAASUVORK5CYII="
)
TELEFON_RED = r"""<!DOCTYPE html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Boby</title>
<meta name="boby-surum" content="2">
<style>body{margin:0;min-height:100vh;display:grid;place-content:center;gap:8px;padding:0 32px;text-align:center;font:17px/1.4 -apple-system,system-ui,sans-serif;background:#f2f2f7;color:#000}h1{font-size:28px;line-height:1.2;margin:0}p{margin:0;color:#6c6c70}@media(prefers-color-scheme:dark){body{background:#000;color:#fff}p{color:#98989f}}</style>
<h1>Bu adres artık geçmiyor</h1><p>Bilgisayardaki Boby penceresinde "Telefonu bağla"yı aç, yeni kare kodu okut. Ana Ekrandaki eski simgeyi silip yeniden ekle.</p></html>
"""
TELEFON_KAYIT_JS = r"""class Kayit extends AudioWorkletProcessor {
  constructor() { super(); this.parca = new Float32Array(2048); this.n = 0; }
  process(girdi) {
    const k = girdi[0] && girdi[0][0];
    if (k) for (const x of k) {
      this.parca[this.n++] = x;
      if (this.n === this.parca.length) { this.port.postMessage(this.parca); this.parca = new Float32Array(2048); this.n = 0; }
    }
    return true;
  }
}
registerProcessor("kayit", Kayit);
"""
TELEFON_SW_JS = r"""const DEPO = "boby", KOK = new URL("./", self.location).pathname;
const SABIT = {"": "sayfa", "kayit.js": "kayit.js", "simge.png": "simge.png"};
const yeri = ad => new Request(self.location.origin + "/sakli/" + ad);

async function yenile(yol) {
  const kes = new AbortController(), son = setTimeout(() => kes.abort(), 6000);
  try {
    const c = await fetch(KOK + yol, {cache: "no-store", signal: kes.signal});
    if (c.status === 403) { await caches.delete(DEPO); await self.registration.unregister(); return c; }
    if (!c.ok) return c;
    const govde = await c.arrayBuffer(), baslik = {};
    for (const b of ["Content-Type", "Content-Security-Policy", "Referrer-Policy", "Permissions-Policy", "X-Content-Type-Options"])
      if (c.headers.get(b)) baslik[b] = c.headers.get(b);
    const depo = await caches.open(DEPO);
    await depo.put(yeri(SABIT[yol]), new Response(govde.slice(0), {headers: baslik}));
    return new Response(govde, {headers: baslik});
  } finally { clearTimeout(son); }
}

addEventListener("install", e => e.waitUntil(Promise.all(Object.keys(SABIT).map(yenile)).then(() => skipWaiting())));
addEventListener("activate", e => e.waitUntil(clients.claim()));
addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || !u.pathname.startsWith(KOK)) return;
  const yol = u.pathname.slice(KOK.length);
  if (!(yol in SABIT)) return;
  e.respondWith((async () => {
    const sakli = await (await caches.open(DEPO)).match(yeri(SABIT[yol]));
    const yeni = yenile(yol);
    if (!sakli) return yeni;
    e.waitUntil(yeni.catch(() => {}));
    return sakli;
  })());
});
"""
TELEFON_SAYFASI = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Boby</title>
<meta name="boby" content="__BILGI__">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Boby">
<meta name="format-detection" content="telephone=no">
<meta name="theme-color" content="#f2f2f7" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">
<link rel="apple-touch-icon" href="simge.png">
<link rel="icon" type="image/png" href="simge.png">
<link rel="manifest" href="kunye.json">
<style>:root{
  color-scheme:light dark;--secili:#fff;--yesil_yazi:#1e7e34;
  --zemin:#f2f2f7;--kart:#fff;--dolgu:#7878801f;--dolgu2:#78788029;--yazi:#000;--soluk:#3c3c4399;--soluk2:#6c6c70;--cizgi:#3c3c432e;
  --vurgu:#1c1c1e;--vurgu_yazi:#0068d6;--ana:#1c1c1e;--ana_yazi:#fff;--kirmizi_dugme:#e0202e;--yesil:#34c759;--kirmizi:#d70015;--sari:#ffb800;--mavi:#0a84ff;
  --yay:cubic-bezier(.32,.72,0,1);
}
@media (prefers-color-scheme:dark){:root{
  --secili:#636366;--yesil_yazi:#30d158;
  --zemin:#000;--kart:#1c1c1e;--dolgu:#7878803d;--dolgu2:#78788052;--yazi:#fff;--soluk:#ebebf599;--soluk2:#98989f;--cizgi:#54545899;
  --vurgu:#f2f2f7;--vurgu_yazi:#4aa3ff;--ana:#f2f2f7;--ana_yazi:#000;--kirmizi_dugme:#e5322d;--yesil:#30d158;--kirmizi:#ff6961;
}}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
[hidden]{display:none!important}
html{background:var(--zemin);-webkit-text-size-adjust:100%}
body{margin:0;color:var(--yazi);font:17px/1.35 -apple-system,BlinkMacSystemFont,"SF Pro Text",Inter,system-ui,sans-serif;-webkit-font-smoothing:antialiased;
  padding:calc(env(safe-area-inset-top) + 14px) calc(env(safe-area-inset-right) + 16px) calc(env(safe-area-inset-bottom) + 32px) calc(env(safe-area-inset-left) + 16px)}
main{max-width:520px;margin:0 auto}
button,input,textarea{font:inherit;color:inherit;margin:0;padding:0;border:0;background:none;-webkit-appearance:none;appearance:none}
button{cursor:pointer;touch-action:manipulation;-webkit-user-select:none;user-select:none;transition:transform .25s var(--yay),opacity .2s,background .2s}
button:active{transform:scale(.97);opacity:.75}
button:disabled{opacity:.38;transform:none;cursor:default}
:focus{outline:none}
:focus-visible{outline:3px solid var(--mavi);outline-offset:2px}
svg{display:block;flex:none;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}
h1{font-size:34px;line-height:41px;font-weight:700;letter-spacing:-.02em;margin:0 4px 12px}
h2{font-size:20px;line-height:25px;font-weight:600;letter-spacing:-.01em;margin:28px 4px 10px}
.kart{background:var(--kart);border-radius:22px;overflow:hidden}
.alt{color:var(--soluk2);font-size:15px;line-height:20px}
.not{color:var(--soluk2);font-size:13px;line-height:18px;margin:8px 16px 0}

#ekran{height:208px;border-radius:38px;background:radial-gradient(120% 110% at 50% 0,#1d1d21,#050506 70%);position:relative;display:grid;place-items:center;overflow:hidden;color:#fff;
  box-shadow:inset 0 0 0 1px #ffffff14}
#ekran::after{content:"";position:absolute;inset:0;border-radius:inherit;box-shadow:inset 0 0 0 2px #bcd9ff99,inset 0 0 50px #8fc0ff55;opacity:0;transition:opacity .4s}
#gozler{display:flex;gap:46px;margin-top:-26px;transition:transform .5s var(--yay)}
.goz{width:48px;height:80px;border-radius:24px;background:#fff;box-shadow:0 0 18px #dcebff8c,0 0 54px #a9cdff66;transition:height .45s var(--yay),width .45s var(--yay),border-radius .45s,background .3s,box-shadow .3s;animation:kirp 5.2s infinite}
@keyframes kirp{0%,95%,100%{transform:scaleY(1)}97.5%{transform:scaleY(.08)}}
#durum{position:absolute;left:16px;right:16px;bottom:18px;text-align:center;font-weight:600;font-size:17px;line-height:22px;color:#fffffff0}
.dinliyor #ekran::after,.kaydediyor #ekran::after{opacity:1;animation:nefes 1.6s ease-in-out infinite alternate}
.dinliyor .goz,.kaydediyor .goz{height:94px;width:54px;border-radius:27px;animation:none}
.kaydediyor .goz{transform:scaleY(var(--goz,1));transition:transform .1s linear}
@keyframes nefes{from{opacity:.45}to{opacity:1}}
.dusunuyor #gozler{animation:bakin 2.6s ease-in-out infinite}
.dusunuyor .goz{height:66px}
@keyframes bakin{0%,100%{transform:translate(-20px,-7px)}50%{transform:translate(20px,-7px)}}
.konusuyor .goz{animation:konus .62s ease-in-out infinite alternate}
@keyframes konus{from{transform:scaleY(1)}to{transform:scaleY(.86) translateY(3px)}}
.dans #gozler{animation:salla .55s ease-in-out infinite alternate}
@keyframes salla{from{transform:rotate(-7deg) translateX(-10px)}to{transform:rotate(7deg) translateX(10px)}}
.uykuda .goz,.kopuk .goz,.uyandiriyor .goz{height:9px;width:56px;border-radius:5px;box-shadow:none;animation:none}
.kopuk .goz{background:#7c7c82}
.kopuk #durum{color:#a5a5ad}
.uyandiriyor .goz{background:#fff;animation:uyan 1.8s ease-in-out infinite alternate}
@keyframes uyan{from{opacity:.35}to{opacity:1;transform:scaleY(1.9)}}

#konus_alani{display:flex;align-items:flex-start;justify-content:space-between;margin:20px 6px 4px}
#konus{position:relative;width:96px;height:96px;border-radius:50%;background:var(--ana);color:var(--ana_yazi);display:grid;place-items:center;flex:none;z-index:0;touch-action:none;-webkit-touch-callout:none}
#konus svg{width:38px;height:38px}
#konus::before{content:"";position:absolute;inset:0;border-radius:50%;background:var(--ana);opacity:.16;transform:scale(var(--ses,1));transition:transform .12s linear;z-index:-1}
#konus:active{transform:scale(.95);opacity:1}
#konus.kapali{background:var(--dolgu2);color:var(--soluk2)}
#konus.kapali::before{opacity:0}
.kaydediyor #konus{background:var(--kirmizi_dugme);color:#fff}
.kaydediyor #konus::before{background:var(--kirmizi_dugme);opacity:.24}
.yan{width:86px;min-height:96px;padding-top:10px;border-radius:22px;display:flex;flex-direction:column;align-items:center;justify-content:flex-start;gap:7px;font-size:13px;line-height:16px;font-weight:500;color:var(--soluk2)}
.yan i{font-style:normal}
.yan span{display:grid;place-items:center;width:46px;height:46px;border-radius:50%;background:var(--kart);color:var(--yazi)}
.yan.acik span{background:var(--ana);color:var(--ana_yazi)}
#konus_yazi{text-align:center;color:var(--soluk2);font-size:15px;line-height:20px;margin:8px 20px 0;min-height:20px}
#kurulum{display:flex;align-items:center;gap:13px;width:100%;text-align:left;padding:15px 16px;margin-top:14px}
#kurulum .simge{background:var(--ana);color:var(--ana_yazi)}
#kurulum .orta{flex:1}#kurulum b{font-weight:600}#kurulum .alt{display:block}#beyin_yok{margin-top:14px;padding:8px 0 4px}#beyin_yok p{margin:4px 0 0}
#kopma{padding:16px;margin-top:14px}#kopma_ust{display:flex;gap:12px}#kopma .bag{margin-top:14px}#kopma .not{margin:10px 4px 0}
.kopuk .canli{display:none}
#kopma svg{color:var(--kirmizi);margin-top:1px}
#kopma b{display:block;font-weight:600}
.canli{transition:opacity .3s}

#sor{display:flex;align-items:flex-end;gap:8px;padding:7px 7px 7px 18px;margin-top:14px;border-radius:29px}
#soru{flex:1;min-width:0;min-height:44px;max-height:140px;resize:none;padding:11px 0;line-height:22px;display:block}
#soru::placeholder{color:var(--soluk2)}
.yuvarlak{width:44px;height:44px;border-radius:50%;display:grid;place-items:center;flex:none}
#gonder{background:var(--ana);color:var(--ana_yazi)}
#gonder:disabled{background:var(--dolgu2);color:var(--soluk2);opacity:1}
#cevap_karti{margin-top:10px;padding:14px 18px 16px}
#cevap_sorusu{color:var(--soluk2);font-size:15px;line-height:20px;margin-bottom:5px;overflow-wrap:anywhere}
#cevap{white-space:pre-wrap;overflow-wrap:anywhere;line-height:23px}

.ikili{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.uclu{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.kare{min-height:92px;padding:14px 8px 12px;border-radius:22px;background:var(--kart);display:flex;flex-direction:column;align-items:center;justify-content:space-between;gap:8px;font-size:15px;line-height:20px;font-weight:500}

.kare.acik{background:var(--ana);color:var(--ana_yazi)}
.kare.acik svg{color:inherit}
.olcu{padding:14px 18px 15px;border-radius:22px;background:var(--kart)}
.olcu .alt{display:flex;align-items:center;gap:6px}
.olcu .deger{font-size:32px;line-height:38px;font-weight:600;letter-spacing:-.02em;margin-top:5px;font-variant-numeric:tabular-nums}

.satir{display:flex;align-items:center;gap:13px;width:100%;min-height:60px;padding:9px 16px;text-align:left;position:relative}
button.satir:active{transform:none;background:var(--dolgu);opacity:1}
.satir+.satir::before,.satir+.ic::before,.ic+.ic::before{content:"";position:absolute;top:0;left:16px;right:0;height:.5px;background:var(--cizgi)}
.satir .orta{flex:1;min-width:0}
.satir .orta .alt{display:block}
.simge{width:34px;height:34px;border-radius:9px;display:grid;place-items:center;flex:none;background:var(--dolgu2);color:var(--soluk2);transition:background .3s,color .3s}
[aria-checked=true] .simge{background:var(--sari);color:#3a2900}
#hey[aria-checked=true] .simge,#sesli[aria-checked=true] .simge{background:var(--ana);color:var(--ana_yazi)}
.anahtar{width:51px;height:31px;border-radius:16px;background:var(--dolgu2);position:relative;flex:none;transition:background .3s}
.anahtar::after{content:"";position:absolute;left:2px;top:2px;width:27px;height:27px;border-radius:50%;background:#fff;box-shadow:0 2px 6px #0003;transition:transform .35s var(--yay)}
[aria-checked=true]>.anahtar{background:var(--yesil)}
[aria-checked=true]>.anahtar::after{transform:translateX(20px)}
.ok{color:var(--soluk2);opacity:.7}
.ic{padding:6px 16px 10px;position:relative}
.surgu{display:flex;align-items:center;gap:13px;min-height:44px}
.surgu svg{color:var(--soluk2)}
.surgu output{width:44px;text-align:right;color:var(--soluk2);font-size:15px;font-variant-numeric:tabular-nums}
input[type=range]{flex:1;min-width:0;height:44px;--oran:0%;touch-action:pan-y;cursor:pointer}
input[type=range]::-webkit-slider-runnable-track{height:8px;border-radius:4px;background:linear-gradient(to right,var(--surgu,var(--ana)) var(--oran),var(--dolgu2) var(--oran))}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:28px;height:28px;margin-top:-10px;border-radius:50%;background:#fff;box-shadow:0 .5px 4px #0000001f,0 3px 10px #00000029}
#parlaklik{--surgu:var(--sari)}
#renkler{display:grid;grid-template-columns:repeat(7,1fr);justify-items:center;margin:0 -7px}

.renk{width:44px;height:44px;display:grid;place-items:center}
.renk i{width:30px;height:30px;border-radius:50%;box-shadow:inset 0 0 0 .5px #00000026}
.renk[aria-pressed=true] i{box-shadow:0 0 0 2.5px var(--kart),0 0 0 4.5px var(--yazi)}
.r_sicak{background:#ffca7a}.r_beyaz{background:#fff3df}.r_kirmizi{background:#ff3b30}.r_turuncu{background:#ff9500}
.r_yesil{background:#34c759}.r_mavi{background:#2f6bff}.r_mor{background:#af52de}
#sessiz{margin-left:-10px}
#sessiz[aria-pressed=true]{color:var(--kirmizi)}
#sessiz[aria-pressed=true] svg{color:inherit}

.gizli{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);margin:0;white-space:nowrap}
.adres code.sec{white-space:normal;overflow-wrap:anywhere;-webkit-user-select:text;user-select:text}
#ses_karti,#kalici:not([hidden])+#yerlestir{margin-top:10px}
#kalici b{display:block;padding-top:8px}#kalici p{margin:4px 0 0}#kalici .bag{margin-bottom:6px}

dialog{border:0;padding:0;margin:auto auto 0;width:100%;max-width:560px;max-height:calc(100dvh - env(safe-area-inset-top) - 28px);border-radius:28px 28px 0 0;background:var(--zemin);color:var(--yazi);overflow:auto;overscroll-behavior:contain}
dialog::backdrop{background:#0006}
@media (prefers-color-scheme:dark){dialog{background:#141416}}
dialog[open]{animation:cik .42s var(--yay)}
@keyframes cik{from{transform:translateY(60%);opacity:.4}}
.sayfa{padding:0 16px calc(env(safe-area-inset-bottom) + 28px)}
.bas{position:sticky;top:0;z-index:1;background:inherit;display:flex;align-items:center;justify-content:space-between;padding:14px 0 8px 4px}
dialog .sayfa{background:inherit}
.bas h3{font-size:22px;line-height:28px;font-weight:700;letter-spacing:-.01em;margin:0}
.bas button{background:var(--dolgu2);color:var(--soluk2)}
.sayfa ol{list-style:none;counter-reset:a;margin:14px 0 0;padding:0}
.sayfa li{counter-increment:a;padding:13px 16px 13px 54px;position:relative;min-height:50px}
.sayfa li::before{content:counter(a);position:absolute;left:15px;top:12px;width:25px;height:25px;border-radius:50%;background:var(--ana);color:var(--ana_yazi);font-size:14px;font-weight:600;display:grid;place-items:center}
.sayfa li+li::after{content:"";position:absolute;top:0;left:54px;right:0;height:.5px;background:var(--cizgi)}
.sayfa h4{font-size:17px;font-weight:600;margin:24px 4px 0}
.sayfa p{margin:4px 4px 0;color:var(--soluk2);font-size:15px;line-height:20px}
.adres{margin-top:10px;display:flex;align-items:center;gap:10px;background:var(--dolgu);border-radius:13px;padding:0 0 0 12px}
.adres code{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;font:13px/18px ui-monospace,Menlo,monospace;color:var(--soluk2)}
.adres button{min-height:44px;padding:0 15px;font-weight:600;color:var(--vurgu_yazi)}
.bag{display:block;width:100%;min-height:50px;text-decoration:none;text-align:center;line-height:50px;border-radius:25px;margin-top:12px;background:var(--ana);color:var(--ana_yazi);font-weight:600}
#bildirim{position:fixed;left:16px;right:16px;bottom:calc(env(safe-area-inset-bottom) + 18px);margin:0 auto;max-width:420px;padding:13px 18px;border-radius:22px;background:#2c2c2ef2;color:#fff;text-align:center;font-size:15px;line-height:20px;
  transform:translateY(24px);opacity:0;pointer-events:none;transition:transform .4s var(--yay),opacity .25s;z-index:9}
#bildirim.gorun{transform:none;opacity:1}
@media (max-width:350px){#gozler{gap:36px}.renk{width:38px}.uclu{gap:8px}}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}

.uclu .kare{min-height:88px}
.dortlu{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.dortlu .kare{min-height:84px;font-size:13px;line-height:16px;padding:14px 4px 11px;border-radius:20px}
#medya{display:grid;grid-template-columns:1fr 1fr 1fr;position:relative;justify-items:center;padding:2px 20px 8px}
#medya button{width:64px;height:52px;display:grid;place-items:center;border-radius:20px}
#medya .dolu{fill:currentColor;stroke-width:1.2}
.secenek{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:2px;background:var(--dolgu);border-radius:12px;padding:2px;margin:2px 0 8px}
.secenek button{min-height:44px;border-radius:10px;font-size:15px;font-weight:500}
.secenek [aria-pressed=true]{background:var(--secili);box-shadow:0 1px 4px #0002;font-weight:600}
.satir .deger{color:var(--soluk2);font-size:15px;max-width:45%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#cevap_alt{display:flex;gap:8px;margin:12px -6px -4px}
#cevap_alt button{min-height:44px;padding:0 14px;border-radius:22px;color:var(--vurgu_yazi);font-weight:500;font-size:15px}
.konusma{display:flex;flex-direction:column;gap:8px;margin-top:6px}
.konusma div{max-width:84%;padding:10px 14px;border-radius:20px;background:var(--kart);white-space:pre-wrap;overflow-wrap:anywhere;align-self:flex-start;line-height:22px}
.konusma .sen{align-self:flex-end;background:var(--ana);color:var(--ana_yazi)}
.konusma .kim{color:var(--soluk2);font-size:12px;margin:-4px 14px 2px}
#cevap_beyin{margin-top:8px;font-size:12px}
.konusma .bilgi{background:none;color:var(--soluk2);font-size:13px;line-height:18px;align-self:center;text-align:center;padding:2px 10px}
.alan{display:block;padding:12px 16px 4px;font-size:13px;color:var(--soluk2)}
.alan input,.alan textarea{display:block;width:100%;min-height:44px;font-size:17px;line-height:24px;color:var(--yazi);padding:8px 0;resize:none;outline:none}
.alan+.alan{border-top:.5px solid var(--cizgi)}
::placeholder{color:var(--soluk2);opacity:.8}
#g_mesaj{white-space:pre-line}
.tehlike{color:var(--kirmizi)}
.orta_kutu{margin:auto;max-width:330px;width:calc(100% - 48px);border-radius:28px;padding:24px 20px 20px;text-align:center}
.orta_kutu h3{font-size:20px;line-height:26px;margin:0}
.orta_kutu p{margin:8px 0 18px;color:var(--soluk2);font-size:15px;line-height:20px}
.orta_kutu button{display:block;width:100%;min-height:50px;border-radius:25px;font-weight:600;margin-top:8px;background:var(--dolgu2)}
.orta_kutu .birinci{background:var(--ana);color:var(--ana_yazi)}
.orta_kutu .kirmizi{background:var(--kirmizi_dugme);color:#fff}
#sayac_sayi{font-size:76px;line-height:88px;font-weight:600;letter-spacing:-.03em;font-variant-numeric:tabular-nums;margin:4px 0 2px}
.sayfa .tamam{color:var(--yesil_yazi);font-weight:600}
.ic+.satir::before{content:"";position:absolute;top:0;left:16px;right:0;height:.5px;background:var(--cizgi)}
.adim_not{margin:8px 0 0!important}
.sayfa .bag{text-align:center;color:var(--ana_yazi)}
@media (max-width:360px){.dortlu{grid-template-columns:1fr 1fr}#konus_alani{margin-left:0;margin-right:0}}
</style>
</head>
<body>
<main id="govde" class="bekliyor">
  <h1>Boby</h1>
  <div id="ekran" aria-hidden="true"><div id="gozler"><div class="goz"></div><div class="goz"></div></div><div id="durum">Bağlanıyor</div></div>
  <p class="gizli" id="durum_sesli" role="status"></p>

  <section id="kopma" class="kart" role="alert" hidden>
    <div id="kopma_ust"><svg width="26" height="26" viewBox="0 0 24 24"><path d="M12 8.500v4.500M12 16.600v.1M10.300 4 2.600 17.500A2 2 0 0 0 4.300 20.500h15.400a2 2 0 0 0 1.700-3L13.700 4a2 2 0 0 0-3.400 0Z"/></svg>
    <div><b id="kopma_baslik">Bilgisayara ulaşamıyorum</b><span class="alt" id="kopma_yazi"></span></div></div>
    <div id="uyandir" hidden><a class="bag" id="pc_ac" rel="noreferrer">Bilgisayarı aç</a><p class="not">Robot uyandırma sinyali gönderir ve "Sinyal gonderildi" yazan bir sayfa açılır. Sayfayı kapatıp buraya dön, gerisini ben beklerim.</p></div>
  </section>

  <div class="canli" id="canli">
    <div id="konus_alani">
      <button class="yan" id="dinle"><span><svg width="22" height="22" viewBox="0 0 24 24"><rect x="3.500" y="4.500" width="17" height="11.500" rx="2"/><path d="M8.500 20h7M12 16v4"/></svg></span><i id="dinle_yazi">Bilgisayar dinlesin</i></button>
      <button id="konus" aria-label="Telefona konuş"><svg id="konus_mik" viewBox="0 0 24 24"><rect x="8.700" y="3" width="6.600" height="11.500" rx="3.300"/><path d="M5.200 11.500a6.800 6.800 0 0 0 13.600 0M12 18.300V21"/></svg><svg id="konus_bitir" viewBox="0 0 24 24" hidden><rect x="7" y="7" width="10" height="10" rx="2.500" fill="currentColor"/></svg></button>
      <button class="yan" id="sus" disabled><span><svg width="22" height="22" viewBox="0 0 24 24"><path d="M4 9.500v5h3.200L12 18.500v-13L7.200 9.500ZM16 9.500l5 5M21 9.500l-5 5"/></svg></span><i>Sustur</i></button>
    </div>
    <p id="konus_yazi"></p>
    <button id="kurulum" class="kart" data-sayfa="s_mik" hidden><span class="simge"><svg width="21" height="21" viewBox="0 0 24 24"><rect x="8.700" y="3" width="6.600" height="11.500" rx="3.300"/><path d="M5.200 11.500a6.800 6.800 0 0 0 13.600 0M12 18.300V21"/></svg></span><span class="orta"><b>Mikrofonu aç</b><span class="alt">Bir kez ayarla, telefona konuş</span></span><svg class="ok" width="16" height="16" viewBox="0 0 24 24" stroke-width="3"><path d="m9 5 7 7-7 7"/></svg></button>
    <section class="kart" id="beyin_yok" role="alert" hidden><div class="ic"><b id="beyin_yok_baslik"></b><p class="alt" id="beyin_yok_yazi"></p></div></section>
    <section class="kart" id="kalici" hidden><div class="ic"><b>Daha kalıcı bir adres buldum</b><p class="alt">Modem adresi değiştirse bile bu çalışır. Önce buna geç.</p><a class="bag" id="kalici_bag" rel="noreferrer">Kalıcı adrese geç</a></div></section>

    <form id="sor" class="kart"><textarea id="soru" rows="1" maxlength="1000" enterkeyhint="send" aria-label="Boby'ye yaz" placeholder="Boby'ye yaz ya da dikte et"></textarea>
      <button class="yuvarlak" id="gonder" aria-label="Gönder" disabled><svg width="21" height="21" viewBox="0 0 24 24" stroke-width="2.400"><path d="M12 20V4.500M5.500 11 12 4.500l6.500 6.500"/></svg></button></form>
    <section id="cevap_karti" class="kart" aria-live="polite" hidden><div id="cevap_sorusu"></div><div id="cevap"></div><div id="cevap_beyin" class="alt"></div><div id="cevap_alt"><button id="tekrar" type="button">Telefonda oku</button><button id="sohbeti_gor" type="button">Sohbeti gör</button></div></section>

    <h2>Kısayollar</h2>
    <div class="uclu">
      <button class="kare" id="gunaydin"><svg width="30" height="30" viewBox="0 0 24 24"><path d="M3 18.500h18M6.500 18.500a5.500 5.500 0 0 1 11 0M12 5.200v3M4.900 9.600l1.800 1.500M19.100 9.600l-1.800 1.500"/></svg>Günaydın</button>
      <button class="kare" id="iyigeceler"><svg width="30" height="30" viewBox="0 0 24 24"><path d="M19.500 14.300A8 8 0 1 1 10 4.300a6.400 6.400 0 0 0 9.500 10Z"/></svg>İyi geceler</button>
      <button class="kare" id="dans"><svg width="30" height="30" viewBox="0 0 24 24"><circle cx="7" cy="17.500" r="2.700"/><circle cx="17" cy="15.500" r="2.700"/><path d="M9.700 17.500V6.500l10-2v11"/></svg><span id="dans_yazi">Dans et</span></button>
    </div>

    <h2>Sohbetler</h2>
    <section class="kart">
      <button class="satir" id="yeni"><span class="simge"><svg width="20" height="20" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg></span><span class="orta">Yeni sohbet</span></button>
      <button class="satir" id="sohbetler"><span class="simge"><svg width="20" height="20" viewBox="0 0 24 24"><path d="M5 5.500h14a1.500 1.500 0 0 1 1.500 1.500v8.500a1.500 1.500 0 0 1-1.500 1.500h-7L7.500 20.500V17H5a1.500 1.500 0 0 1-1.500-1.500V7A1.500 1.500 0 0 1 5 5.500Z"/></svg></span><span class="orta">Son sohbetler<span class="alt" id="sohbet_adi"></span></span><svg class="ok" width="16" height="16" viewBox="0 0 24 24" stroke-width="3"><path d="m9 5 7 7-7 7"/></svg></button>
    </section>

    <h2>Işık</h2>
    <section class="kart">
      <button class="satir" id="lamba" role="switch" aria-checked="false"><span class="simge"><svg width="21" height="21" viewBox="0 0 24 24"><path d="M9.200 17.500h5.600M10 20.500h4M8.700 14.500a6 6 0 1 1 6.600 0c-.500.400-.700.900-.700 1.500v1.500H9.400V16c0-.600-.200-1.100-.700-1.500Z"/></svg></span><span class="orta">Lamba<span class="alt" id="lamba_durum"></span></span><span class="anahtar"></span></button>
      <div class="ic" id="lamba_ic">
        <div class="surgu"><svg width="21" height="21" viewBox="0 0 24 24"><circle cx="12" cy="12" r="4"/><path d="M12 3.500v1.600M12 18.900v1.600M3.500 12h1.600M18.900 12h1.600M6 6l1.100 1.100M16.900 16.900 18 18M18 6l-1.100 1.100M7.100 16.900 6 18"/></svg><input type="range" id="parlaklik" min="1" max="100" aria-label="Lambanın parlaklığı"><output id="parlaklik_yazi"></output></div>
        <div id="renkler" role="group" aria-label="Lambanın rengi"></div>
      </div>
    </section>

    <h2>Ses ve müzik</h2>
    <section class="kart">
      <div class="ic" id="ses_karti"><div class="surgu"><button class="yuvarlak" id="sessiz" aria-pressed="false" aria-label="Bilgisayarı sessize al"><svg width="23" height="23" viewBox="0 0 24 24"><path d="M4 9.500v5h3.200L12 18.500v-13L7.200 9.500Z"/><path id="ses_dalga" d="M15.500 9.200a4 4 0 0 1 0 5.600M18.200 6.700a7.500 7.500 0 0 1 0 10.600"/><path id="ses_carpi" d="m16 9.500 5 5M21 9.500l-5 5"/></svg></button><input type="range" id="ses" min="0" max="100" aria-label="Bilgisayarın sesi"><output id="ses_yazi"></output></div></div>
      <div id="medya"><button data-medya="onceki" aria-label="Önceki şarkı"><svg width="26" height="26" viewBox="0 0 24 24" class="dolu"><path d="M19 6v12l-8.500-6ZM10.500 6v12L2 12Z"/></svg></button><button data-medya="oynat" aria-label="Çal ya da duraklat"><svg width="30" height="30" viewBox="0 0 24 24" class="dolu"><path d="M4 5.500v13l9-6.500ZM15.500 6h2v12h-2ZM19.800 6h2v12h-2Z"/></svg></button><button data-medya="sonraki" aria-label="Sonraki şarkı"><svg width="26" height="26" viewBox="0 0 24 24" class="dolu"><path d="M5 6v12l8.500-6ZM13.500 6v12L22 12Z"/></svg></button></div>
    </section>
    <p class="not" id="ses_notu">Bilgisayarın sesi ve o an çalan müzik</p>

    <h2>Oda</h2>
    <div class="ikili">
      <div class="olcu"><div class="alt"><svg width="17" height="17" viewBox="0 0 24 24"><path d="M14.500 13.800V5.500a2.500 2.500 0 0 0-5 0v8.300a4.300 4.300 0 1 0 5 0Z"/></svg>Sıcaklık</div><div class="deger" id="sicaklik">–</div></div>
      <div class="olcu"><div class="alt"><svg width="17" height="17" viewBox="0 0 24 24"><path d="M12 3.500s6.300 6.300 6.300 10.700a6.300 6.300 0 0 1-12.600 0C5.700 9.800 12 3.500 12 3.500Z"/></svg>Nem</div><div class="deger" id="nem">–</div></div>
    </div>
    <p class="not" id="oda_notu" hidden></p>

    <h2>Bilgisayar</h2>
    <div class="dortlu">
      <button class="kare" data-guc="uyut"><svg width="28" height="28" viewBox="0 0 24 24"><path d="M12.500 5.500h6l-6 7h6M5 12h4.500L5 18h4.500"/></svg>Uyut</button>
      <button class="kare" data-guc="kilitle"><svg width="28" height="28" viewBox="0 0 24 24"><rect x="5.500" y="10.500" width="13" height="9.500" rx="2.500"/><path d="M8.500 10.500V8a3.500 3.500 0 0 1 7 0v2.500"/></svg>Kilitle</button>
      <button class="kare" data-guc="yeniden"><svg width="28" height="28" viewBox="0 0 24 24"><path d="M19 12a7 7 0 1 1-2.200-5.100L19 9M19 4.500V9h-4.500"/></svg>Yeniden</button>
      <button class="kare" data-guc="kapat"><svg width="28" height="28" viewBox="0 0 24 24"><path d="M12 4v7M7.500 6.700a7 7 0 1 0 9 0"/></svg>Kapat</button>
    </div>
    <p class="not">Her gün için en iyisi Uyut: açık her şey yerinde kalır, buradan yeniden uyandırabilirsin.</p>

    <h2>Boby'nin ayarları</h2>
    <section class="kart">
      <button class="satir" id="sesli" role="switch" aria-checked="false"><span class="simge"><svg width="21" height="21" viewBox="0 0 24 24"><path d="M5 5.500h14a1.500 1.500 0 0 1 1.500 1.500v8.500a1.500 1.500 0 0 1-1.500 1.500h-7L7.500 20.500V17H5a1.500 1.500 0 0 1-1.500-1.500V7A1.500 1.500 0 0 1 5 5.500Z"/></svg></span><span class="orta">Sesli cevap<span class="alt" id="sesli_alt"></span></span><span class="anahtar"></span></button>
      <div class="ic" id="yer_ic"><div class="secenek" role="group" aria-label="Cevabın sesi nereden gelsin"><button data-yer="telefon">Telefondan</button><button data-yer="pc">Bilgisayardan</button></div></div>
      <button class="satir" id="hey" role="switch" aria-checked="false"><span class="simge"><svg width="21" height="21" viewBox="0 0 24 24"><path d="M4 10.500v3M8 7.500v9M12 4.500v15M16 7.500v9M20 10.500v3"/></svg></span><span class="orta">Hey Boby<span class="alt" id="hey_durum"></span></span><span class="anahtar"></span></button>
      <div class="ic" id="beyin_ic"><b class="alt">Beyin</b><div class="secenek" role="group" aria-label="Beyin"><button data-beyin="claude">Opus</button><button data-beyin="yerel">Bilgisayarım</button></div></div>
      <button class="satir" id="gunluk"><span class="orta">Günaydın ayarları<span class="alt">Şehir ve ders programı</span></span><span class="deger" id="sehir_adi"></span><svg class="ok" width="16" height="16" viewBox="0 0 24 24" stroke-width="3"><path d="m9 5 7 7-7 7"/></svg></button>
    </section>
    <p class="not" id="kulak_notu" hidden></p>
    <p class="not">Hey Boby, bilgisayarın mikrofonunu kullanır. Telefonun mikrofonu yalnız düğmeye bastığında açılır.</p>
  </div>

  <div class="canli">
  <h2>Telefona yerleştir</h2>
  <section class="kart" id="yerlestir">
    <button class="satir" data-sayfa="s_mik" id="mik_satir"><span class="orta">Telefonun mikrofonu<span class="alt" id="mik_alt">Güvenli bağlantıyı kur</span></span><svg class="ok" width="16" height="16" viewBox="0 0 24 24" stroke-width="3"><path d="m9 5 7 7-7 7"/></svg></button>
    <button class="satir" data-sayfa="s_ana" id="ana_satir"><span class="orta">Ana Ekrana ekle<span class="alt">Uygulama gibi açılsın</span></span><svg class="ok" width="16" height="16" viewBox="0 0 24 24" stroke-width="3"><path d="m9 5 7 7-7 7"/></svg></button>
    <button class="satir" data-sayfa="s_sor"><span class="orta">Eylem Düğmesiyle sor<span class="alt">Telefon dinler, cevabı telefon okur</span></span><svg class="ok" width="16" height="16" viewBox="0 0 24 24" stroke-width="3"><path d="m9 5 7 7-7 7"/></svg></button>
    <button class="satir" data-sayfa="s_dinle"><span class="orta">Bilgisayarın mikrofonuyla dinlet<span class="alt">Denetim Merkezi, araç takımı</span></span><svg class="ok" width="16" height="16" viewBox="0 0 24 24" stroke-width="3"><path d="m9 5 7 7-7 7"/></svg></button>
    <button class="satir" data-sayfa="s_pc" id="pc_satir"><span class="orta">Bilgisayarı aç düğmesi<span class="alt">Uyuyan bilgisayarı tek dokunuşla uyandır</span></span><svg class="ok" width="16" height="16" viewBox="0 0 24 24" stroke-width="3"><path d="m9 5 7 7-7 7"/></svg></button>
    <button class="satir" data-sayfa="s_lamba"><span class="orta">Lamba düğmesi<span class="alt">Bir dokunuşla aç, bir dokunuşla kapat</span></span><svg class="ok" width="16" height="16" viewBox="0 0 24 24" stroke-width="3"><path d="m9 5 7 7-7 7"/></svg></button>
  </section>
  <p class="not" id="guvenlik_notu"></p>
  </div>
</main>

<dialog id="s_mik" aria-labelledby="b_mik"><div class="sayfa"><div class="bas"><h3 id="b_mik">Telefonun mikrofonu</h3><button class="yuvarlak" data-kapat aria-label="Kapat"><svg width="17" height="17" viewBox="0 0 24 24" stroke-width="3"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
  <div id="mik_kur"><p>iPhone, mikrofonu yalnız güvenli bağlantıda verir. Bilgisayarının sertifikasını bir kez kurman yeterli.</p>
  <p id="mik_engel" class="tehlike" hidden></p>
  <ol class="kart" id="mik_adimlar"><li>Bu sayfa Safari'de açık olsun. Düğmeye dokun, sorunca İzin Ver de.<a class="bag" id="profil_indir" href="boby.mobileconfig">Profili indir</a></li>
  <li>Ayarlar uygulamasını aç. En üstte Profil İndirildi'ye dokun, sağ üstteki Yükle'ye dokun ve parolanı gir. Yükle'yi birkaç kez sorar.<p class="adim_not">8 dakika içinde yüklemezsen silinir, yeniden indirirsin. Evde değilsen Çalınan Aygıt Koruması engelleyebilir.</p></li>
  <li>Ayarlar, Genel, Hakkında, en altta Sertifika Güven Ayarları. Boby'nin anahtarını aç, Devam'a dokun.</li>
  <li>Buraya dön.<p class="adim_not" id="mik_sonuc" role="status">Güvenli bağlantıyı deniyorum...</p><a class="bag" id="guvenli_bag" rel="noreferrer" hidden>Güvenli sayfaya geç</a></li>
  <li>Açılan sayfada mikrofona dokun, sorunca İzin Ver de. Sonra o sayfayı Ana Ekrana ekle.</li></ol>
  <p class="adim_not">Sertifika yalnız bu bilgisayarın adı ve ev ağın içindir, başka bir site için kullanılamaz. Kaldırmak için: Ayarlar, Genel, VPN ve Aygıt Yönetimi.</p>
  <h4>Kurmadan konuşmak istersen</h4><p>Yazı kutusuna dokun, klavyedeki mikrofona bas ve söyle. Ya da "Eylem Düğmesiyle sor" kestirmesini kur.</p></div>
  <div id="mik_hazir"><p class="tamam" id="mik_hazir_baslik">Güvenli bağlantı açık</p><p id="mik_hazir_yazi">Ortadaki mikrofona bir kez dokun ve konuş. Susunca kendim gönderirim. İstersen basılı tutup konuş, bırakınca giderim. iPhone her açılışta mikrofon iznini yeniden sorabilir, İzin Ver de.</p>
  <h4>Mikrofona izin vermediysen</h4><p>Boby'yi kapatıp yeniden aç, mikrofona dokun ve İzin Ver'i seç. Hâlâ sormuyorsa: Ayarlar, Uygulamalar, Safari, Mikrofon bölümünde "Sor" seçili olsun.</p></div>
</div></dialog>

<dialog id="s_ana" aria-labelledby="b_ana"><div class="sayfa"><div class="bas"><h3 id="b_ana">Ana Ekrana ekle</h3><button class="yuvarlak" data-kapat aria-label="Kapat"><svg width="17" height="17" viewBox="0 0 24 24" stroke-width="3"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
  <p id="ana_uyari" class="tehlike" hidden>Önce "Telefonun mikrofonu" adımlarını bitirip güvenli sayfaya geç. Simge hangi sayfadan eklenirse onu açar.</p>
  <ol class="kart"><li>Bu sayfayı Safari'de aç.</li><li>Paylaş düğmesine dokun: içinden ok çıkan kare. Görünmüyorsa önce üç nokta düğmesine dokun.</li><li>Aşağı kaydır, Ana Ekrana Ekle'ye dokun.</li><li>"Web Uygulaması Olarak Aç" yazısı varsa açık kalsın. Ekle'ye dokun.</li><li>Ana Ekrandaki Boby'yi bilgisayar açıkken bir kez aç. Sonra bilgisayar uyurken de açılır. Eski "Robot" simgesini silebilirsin.</li></ol></div></dialog>

<dialog id="s_sor" aria-labelledby="b_sor"><div class="sayfa"><div class="bas"><h3 id="b_sor">Boby'ye sor kestirmesi</h3><button class="yuvarlak" data-kapat aria-label="Kapat"><svg width="17" height="17" viewBox="0 0 24 24" stroke-width="3"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
  <p>Telefon seni dinler, Boby düşünür, cevabı telefon okur. Sertifika gerekmez, sayfa kapalıyken de çalışır.</p>
  <ol class="kart"><li>Bu adresi kopyala.<div class="adres"><code data-yol="k/sor"></code><button data-kopya="k/sor">Kopyala</button></div></li><li>Kestirmeler'de artıya dokun. Birinci işlem: Metni Dikte Et (Dictate Text). Dili Türkçe olsun.</li><li>İkinci işlem: URL İçeriğini Al. Adresi yapıştır, Daha Fazla Göster'e dokun.</li><li>Yöntemi POST yap. İstek Gövdesi JSON kalsın. Yeni bir metin alanı ekle.</li><li>Anahtar yerine küçük harfle soru yaz. Karşısına Dikte Edilen Metin değişkenini koy.<div class="adres"><code>soru</code><button data-kopya="=soru">Kopyala</button></div></li><li>Üçüncü işlem: Metni Seslendir (Speak Text). İçinde URL İçeriği yazmalı.</li><li>Adını "Boby'ye sor" yap.</li></ol>
  <h4>Eylem Düğmesi</h4><p>iPhone 15 Pro ve sonrasında, yan taraftaki düğme.</p>
  <ol class="kart"><li>Ayarlar, sonra Eylem Düğmesi.</li><li>Kestirme'ye kadar kaydır, Kestirme Seç'e dokun ve "Boby'ye sor"u seç.</li></ol></div></dialog>

<dialog id="s_dinle" aria-labelledby="b_dinle"><div class="sayfa"><div class="bas"><h3 id="b_dinle">Beni dinle kestirmesi</h3><button class="yuvarlak" data-kapat aria-label="Kapat"><svg width="17" height="17" viewBox="0 0 24 24" stroke-width="3"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
  <p>Düğmeye basınca bilgisayarın mikrofonu açılır ve Boby seni oradan dinler.</p>
  <ol class="kart"><li>Bu adresi kopyala.<div class="adres"><code data-yol="k/dinle"></code><button data-kopya="k/dinle">Kopyala</button></div></li><li>Kestirmeler uygulamasını aç, sağ üstteki artıya dokun.</li><li>"URL İçeriğini Al" işlemini arayıp ekle, URL yerine adresi yapıştır.</li><li>Üstteki ada dokunup "Beni dinle" yap ve bir kez çalıştır. "Yerel ağ" izni sorarsa İzin Ver de.</li></ol>
  <h4>Denetim Merkezi</h4>
  <ol class="kart"><li>Denetim Merkezi'ni aç, sol üstteki artıya dokun.</li><li>En alttaki Denetim Ekle'ye, sonra Kestirme'ye dokun.</li><li>Seç'e dokun, "Beni dinle"yi seç.</li></ol>
  <h4>Ana Ekran araç takımı</h4>
  <ol class="kart"><li>Ana Ekranda boş bir yere basılı tut, üstteki düğmeden araç takımı galerisini aç.</li><li>Kestirmeler'i seç, bir boyut beğen, Araç Takımı Ekle'ye dokun.</li></ol></div></dialog>

<dialog id="s_pc" aria-labelledby="b_pc"><div class="sayfa"><div class="bas"><h3 id="b_pc">Bilgisayarı aç kestirmesi</h3><button class="yuvarlak" data-kapat aria-label="Kapat"><svg width="17" height="17" viewBox="0 0 24 24" stroke-width="3"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
  <p>Bilgisayar uyurken onu masadaki robot uyandırır. Bu yüzden bu kestirme bilgisayara değil, doğrudan robota gider.</p>
  <p id="pc_yok" class="tehlike" hidden>Robotun adresini henüz bilmiyorum. Bilgisayardaki pencerede robotu bağla, sonra buraya dön.</p>
  <ol class="kart" id="pc_adimlar"><li>Bu adresi kopyala.<div class="adres"><code id="pc_adres"></code><button data-kopya="@pc">Kopyala</button></div></li><li>Kestirmeler'de artıya dokun, URL İçeriğini Al işlemini ekle, adresi yapıştır.</li><li>Adını "Bilgisayarı aç" yap ve bir kez çalıştır. "Yerel ağ" izni sorarsa İzin Ver de.</li><li>Eylem Düğmesi, Denetim Merkezi ya da araç takımına koyabilirsin.</li></ol>
  <p class="adim_not">Uyuyan bilgisayarda çalıştığını denedik. Tamamen kapatılmış bilgisayarda çalışmayabilir.</p></div></dialog>

<dialog id="s_lamba" aria-labelledby="b_lamba"><div class="sayfa"><div class="bas"><h3 id="b_lamba">Lamba kestirmesi</h3><button class="yuvarlak" data-kapat aria-label="Kapat"><svg width="17" height="17" viewBox="0 0 24 24" stroke-width="3"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
  <ol class="kart"><li>Bu adresi kopyala.<div class="adres"><code data-yol="k/lamba"></code><button data-kopya="k/lamba">Kopyala</button></div></li><li>Kestirmeler'de artıya dokun, URL İçeriğini Al işlemini ekle, adresi yapıştır.</li><li>Adını "Lamba" yap. Denetim Merkezi'ne ya da araç takımına koyabilirsin.</li></ol></div></dialog>

<dialog id="s_liste" aria-labelledby="b_liste"><div class="sayfa"><div class="bas"><h3 id="b_liste">Sohbetler</h3><button class="yuvarlak" data-kapat aria-label="Kapat"><svg width="17" height="17" viewBox="0 0 24 24" stroke-width="3"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
  <section class="kart" id="liste"></section><p class="adim_not" id="liste_bos" hidden>Henüz sohbet yok.</p></div></dialog>
<dialog id="s_sohbet" aria-labelledby="b_sohbet"><div class="sayfa"><div class="bas"><h3 id="b_sohbet">Sohbet</h3><button class="yuvarlak" data-kapat aria-label="Kapat"><svg width="17" height="17" viewBox="0 0 24 24" stroke-width="3"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
  <div class="konusma" id="konusma"></div><button class="bag" id="devam" type="button">Bu sohbetten devam et</button></div></dialog>

<dialog id="s_gunluk" aria-labelledby="b_gunluk"><div class="sayfa"><div class="bas"><h3 id="b_gunluk">Günaydın ayarları</h3><button class="yuvarlak" data-kapat aria-label="Kapat"><svg width="17" height="17" viewBox="0 0 24 24" stroke-width="3"><path d="m5 5 14 14M19 5 5 19"/></svg></button></div>
  <p>"Günaydın" deyince havayı ve o günün derslerini söylerim.</p>
  <form id="g_form"><section class="kart adim_not"><label class="alan">Şehir<input id="g_sehir" autocomplete="off" spellcheck="false" maxlength="80" enterkeyhint="done" placeholder="Örneğin İzmir"></label>
  <label class="alan">Ders programı, her satıra bir ders<textarea id="g_dersler" rows="7" spellcheck="false" maxlength="8000" placeholder="Pazartesi 09:00 Kontrol B204"></textarea></label></section>
  <p id="g_mesaj" class="adim_not" role="status"></p><button class="bag" id="g_yaz">Kaydet</button></form></div></dialog>

<dialog id="s_onay" class="orta_kutu" aria-labelledby="onay_baslik"><h3 id="onay_baslik"></h3><p id="onay_yazi"></p><button id="onay_yap"></button><button id="onay_geri">Vazgeç</button></dialog>
<dialog id="s_sayac" class="orta_kutu" aria-labelledby="sayac_baslik"><h3 id="sayac_baslik"></h3><div id="sayac_sayi" role="timer"></div><p id="sayac_yazi">Açık dosyaların varsa şimdi kaydet.</p><button id="sayac_dur" class="birinci">Vazgeç</button></dialog>
<div id="bildirim" role="status"></div>

<script>"use strict";
const $ = id => document.getElementById(id), KOK = location.origin + location.pathname;
const BILGI = JSON.parse(document.querySelector("meta[name=boby]").content), AD = BILGI.ad;
const GUVENLI = isSecureContext && location.protocol === "https:", MIKROFON = isSecureContext && !!navigator.mediaDevices;
const YAZI = {hazir: "Hazırım", dinliyor: "Bilgisayardan dinliyorum", anliyor: "Dediğini anlıyorum", dusunuyor: "Düşünüyorum", konusuyor: "Konuşuyorum", uykuda: "Uyuyorum", dans: "Dans ediyorum", mesgul: "Bir işim var"};
const RENKLER = {sicak: "Sıcak beyaz", beyaz: "Beyaz", kirmizi: "Kırmızı", turuncu: "Turuncu", yesil: "Yeşil", mavi: "Mavi", mor: "Mor"};
const GUC = {uyut: ["Bilgisayar uyusun mu?", "Açık her şey yerinde kalır. Buradan yeniden uyandırabilirsin.", "Uyut", "Uyutuyorum"],
  yeniden: ["Yeniden başlatılsın mı?", "Açık dosyaların varsa önce kaydet, kaydedilmemiş bir şey varsa Windows ekranda bekler. Önce 30 saniye sayarım.", "Yeniden başlat", "Yeniden başlatıyorum"],
  kapat: ["Bilgisayar kapansın mı?", "Açık dosyaların varsa önce kaydet. 30 saniye sayarım, sonra kapanır. Tam kapanınca buradan açamayabilirsin, her gün için Uyut daha iyi.", "Kapat", "Kapatıyorum"]};
const hatirla = (ad, deger) => { try { if (deger === undefined) return localStorage.getItem(ad); localStorage.setItem(ad, deger); } catch { return null; } };
let s = null, kopuk = false, cikti = false, gonderiliyor = 0, uyandirma = +hatirla("boby_uyandirma") || 0, beklenen = 0;
let yer = hatirla("boby_yer") === "pc" ? "pc" : "telefon";
const tutulan = {};

for (const [ad, yazi] of Object.entries(RENKLER)) {
  const b = document.createElement("button"), i = document.createElement("i");
  b.className = "renk"; i.className = "r_" + ad; b.dataset.renk = ad; b.append(i);
  b.setAttribute("aria-label", yazi); b.setAttribute("aria-pressed", "false");
  b.onclick = () => { tut("lamba", {renk: ad, acik: true}); is("lamba", ad); };
  $("renkler").append(b);
}

let bildirim_sonu;
function bildir(yazi) {
  ([...document.querySelectorAll("dialog[open]")].at(-1) || document.body).append($("bildirim"));
  $("bildirim").textContent = yazi; $("bildirim").classList.add("gorun");
  clearTimeout(bildirim_sonu); bildirim_sonu = setTimeout(() => $("bildirim").classList.remove("gorun"), 3800);
}

async function istek(yol, secenek, sure) {
  const kes = new AbortController(), son = setTimeout(() => kes.abort(), sure);
  try { return await fetch(KOK + yol, {...secenek, signal: kes.signal, cache: "no-store"}); } finally { clearTimeout(son); }
}
const gonder_is = (ad, deger) => istek("is", {method: "POST", headers: {"Content-Type": "application/json", "X-Boby": "1"}, body: JSON.stringify({ad, deger, yer})}, 30000);
let sessizlik_sirasi = Promise.resolve();
const sessizlik = sn => sessizlik_sirasi = sessizlik_sirasi.then(() => gonder_is("sessizlik", sn)).catch(() => {});
const getir = async yol => { const r = await istek(yol, {}, 13000).catch(() => null); return r && r.ok ? r.json() : null; };

function tut(ad, yeni) { tutulan[ad] = {...(tutulan[ad] || {}), ...yeni}; ciz(); }

let siradaki = {}, suren = {};
async function is(ad, deger = null) {
  if (suren[ad]) { siradaki[ad] = deger; return; }
  suren[ad] = true; gonderiliyor++;
  let c = null;
  try {
    const r = await gonder_is(ad, deger);
    if (r.status === 403) cikarildi();
    c = await r.json();
    if (c.mesaj) bildir(c.mesaj);
    if (c.no) bekle_cevabi(c.no);
  } catch { if (!cikti && !c) bildir("Gönderemedim. Bağlantıyı kontrol et."); }
  suren[ad] = false; gonderiliyor--;
  if (ad in siradaki) { const d = siradaki[ad]; delete siradaki[ad]; return is(ad, d); }
  await yenile(); delete tutulan[ad]; ciz();
  return c;
}

const konusma = window.speechSynthesis;
let okuyor = null, ses_izni = false;
function ses_ac() {
  if (!konusma || ses_izni) return;
  ses_izni = true;
  const u = new SpeechSynthesisUtterance(" "); u.volume = 0; u.lang = "tr-TR"; konusma.speak(u);
}
function turkce() {
  const t = konusma.getVoices().filter(v => v.lang.replace("_", "-") === "tr-TR");
  return t.find(v => /premium|enhanced|geliştirilmiş/i.test(v.name + v.voiceURI)) || t.find(v => v.localService) || t[0];
}
function oku(metin) {
  if (!konusma || !metin) return;
  sus(false);
  const o = okuyor = {basladi: false}, ses = turkce(), cumleler = metin.match(/[^.!?\n]+(?:[.!?]+|\n|$)/g) || [metin];
  const bitti = () => { if (okuyor === o) { okuyor = null; clearTimeout(o.son); sessizlik(0); ciz(); } };
  o.sozler = cumleler.filter(c => c.trim()).map((c, i, hepsi) => {
    const u = new SpeechSynthesisUtterance(c.trim());
    u.lang = "tr-TR"; if (ses) u.voice = ses;
    u.onstart = () => { o.basladi = true; };
    u.onerror = e => { if (e.error !== "interrupted" && e.error !== "canceled" && okuyor === o) bildir("Sesim çıkmadı. \"Telefonda oku\"ya dokun."); bitti(); };
    if (i === hepsi.length - 1) u.onend = bitti;
    return u;
  });
  if (!o.sozler.length) return bitti();
  sessizlik(8 + metin.length / 9);
  o.sozler.forEach(u => konusma.speak(u));
  setTimeout(() => { if (okuyor === o && !o.basladi && !konusma.speaking) { bildir("Sesim çıkmadı. \"Telefonda oku\"ya dokun."); bitti(); } }, 4000);
  o.son = setTimeout(bitti, 15000 + metin.length * 160);
  ciz();
}
function sus(haber = true) {
  if (!okuyor) return false;
  clearTimeout(okuyor.son); okuyor = null; konusma.cancel();
  if (haber) sessizlik(0);
  return true;
}
function bekle_cevabi(no) { beklenen = no; cevap_geldi_mi(); }
function cevap_geldi_mi() {
  if (!beklenen || !s || s.no < beklenen) return;
  if (s.no === beklenen && !s.cevap) return;
  const okunacak = s.no === beklenen ? s.okunacak : "";
  beklenen = 0;
  if (okunacak && !kayit) oku(okunacak);
}

const HZ = 16000, EN_UZUN = 30, SESSIZ_SON = 1.5, BEKLE = 8;
let kayit = null, kayit_uyari = "";
const oturum = tur => { try { if (navigator.audioSession) navigator.audioSession.type = tur; } catch {} };

async function kayda_basla(basili) {
  if (kayit || !s || kopuk) return;
  sus(); beklenen = 0; kayit_uyari = "";
  const k = kayit = {hal: "aciliyor", parcalar: [], basili, sure: 0, sesli: 0, sessiz: 0, taban: 1};
  ciz(); oturum("play-and-record"); sessizlik(EN_UZUN + 10);
  try {
    k.akis = await navigator.mediaDevices.getUserMedia({audio: {echoCancellation: true, noiseSuppression: true, autoGainControl: true}});
    if (kayit !== k) return kaynagi_birak(k);
    k.baglam = new (window.AudioContext || window.webkitAudioContext)();
    await k.baglam.resume();
    await k.baglam.audioWorklet.addModule(KOK + "kayit.js");
    if (kayit !== k) return kaynagi_birak(k);
    const kaynak = k.baglam.createMediaStreamSource(k.akis), kisik = k.baglam.createGain();
    k.dugum = new AudioWorkletNode(k.baglam, "kayit"); kisik.gain.value = 0;
    k.dugum.port.onmessage = e => { if (kayit === k && k.hal === "kaydediyor") isle(k, e.data); };
    kaynak.connect(k.dugum).connect(kisik).connect(k.baglam.destination);
    k.akis.getTracks()[0].onended = () => { if (kayit === k && k.hal === "kaydediyor") kaydi_bitir(k); };
    k.hal = "kaydediyor"; ciz();
  } catch (hata) {
    kaynagi_birak(k);
    if (kayit !== k) return;
    kayit = null; sessizlik(0);
    const yok = hata.name === "NotAllowedError" || hata.name === "SecurityError";
    kayit_uyari = yok ? "Mikrofona izin yok. Boby'yi kapatıp aç, sonra İzin Ver de." : hata.name === "NotFoundError" ? "Bu telefonda mikrofon bulamadım." : "Mikrofonu açamadım. Boby'yi kapatıp yeniden aç.";
    bildir(yok ? "Mikrofon izni verilmedi." : "Mikrofonu açamadım."); ciz();
  }
}
function kaynagi_birak(k) {
  if (k.akis) k.akis.getTracks().forEach(t => { t.onended = null; t.stop(); });
  if (k.baglam) k.baglam.close().catch(() => {});
  oturum("playback");
}
function isle(k, p) {
  k.parcalar.push(p);
  const sn = p.length / k.baglam.sampleRate, duzey = Math.sqrt(p.reduce((t, x) => t + x * x, 0) / p.length);
  k.sure += sn;
  k.taban = Math.min(k.taban * 1.02, Math.max(duzey, .0008));
  const var_ = duzey > Math.max(k.taban * 3, .008);
  k.sesli += var_ ? sn : 0; k.sessiz = var_ ? 0 : k.sessiz + sn;
  const g = Math.min(1, Math.sqrt(duzey) * 2.4);
  $("konus").style.setProperty("--ses", (1 + g * .55).toFixed(3)); $("ekran").style.setProperty("--goz", (.86 + g * .3).toFixed(3));
  if (k.sure >= EN_UZUN) return kaydi_bitir(k);
  if (k.basili) return;
  if (k.sesli > .25 ? k.sessiz >= SESSIZ_SON : k.sure >= BEKLE) kaydi_bitir(k);
}
function kaydi_birak(yazi = "") {
  const k = kayit; if (!k) return;
  kayit = null; kaynagi_birak(k); sessizlik(0); kayit_uyari = yazi; ciz();
}
async function kaydi_bitir(k) {
  if (kayit !== k) return;
  if (k.hal === "aciliyor") return kaydi_birak(k.basili ? "Basılı tutarken konuş, bırakınca gönderirim." : "");
  if (k.hal !== "kaydediyor") return;
  if (k.sesli < .15) return kaydi_birak("Bir şey duyamadım. Mikrofona dokun ve tekrar dene.");
  k.hal = "gonderiliyor"; kaynagi_birak(k); ciz();
  let c = null;
  try {
    const r = await istek("ses?yer=" + yer, {method: "POST", headers: {"Content-Type": "audio/wav", "X-Boby": "1"}, body: wav(incelt(k.parcalar, k.baglam.sampleRate))}, 90000);
    if (r.status === 403) cikarildi();
    c = await r.json();
  } catch {}
  if (kayit !== k) return;
  kayit = null;
  if (c && c.tamam) { if (s && s.no < c.no) s = {...s, no: c.no, soru: c.soru, cevap: "", okunacak: "", cevaplayan: ""}; bekle_cevabi(c.no); if (yer === "pc") sessizlik(0); }
  else { kayit_uyari = c && c.mesaj || "Sesini gönderemedim, tekrar dene."; sessizlik(0); if (c && c.oku) oku(c.mesaj); }
  yenile(); ciz();
}
function incelt(parcalar, hz) {
  const x = new Float32Array(parcalar.reduce((t, p) => t + p.length, 0));
  parcalar.reduce((yer_, p) => { x.set(p, yer_); return yer_ + p.length; }, 0);
  const oran = hz / HZ, genis = 8, sik = 256, tablo = new Float32Array(genis * sik + 2), y = new Float32Array(Math.floor(x.length / oran));
  if (oran <= 1) return hz === HZ ? x : y.map((_, i) => x[Math.min(x.length - 1, Math.round(i * oran))]);
  for (let i = 0; i < genis * sik; i++) { const a = i / sik * Math.PI * .92; tablo[i] = (a ? Math.sin(a) / a : 1) * (.5 + .5 * Math.cos(Math.PI * i / (genis * sik))); }
  for (let i = 0; i < y.length; i++) {
    const orta = i * oran, bas = Math.max(0, Math.ceil(orta - genis * oran)), son = Math.min(x.length - 1, Math.floor(orta + genis * oran));
    let t = 0, a = 0;
    for (let j = bas; j <= son; j++) { const w = tablo[Math.abs(j - orta) / oran * sik | 0]; t += w * x[j]; a += w; }
    y[i] = a ? t / a : 0;
  }
  return y;
}
function wav(x) {
  const b = new DataView(new ArrayBuffer(44 + x.length * 2)), y = (i, m) => [...m].forEach((h, n) => b.setUint8(i + n, h.charCodeAt(0)));
  y(0, "RIFF"); b.setUint32(4, 36 + x.length * 2, true); y(8, "WAVEfmt "); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true);
  b.setUint32(24, HZ, true); b.setUint32(28, HZ * 2, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); y(36, "data"); b.setUint32(40, x.length * 2, true);
  x.forEach((v, i) => b.setInt16(44 + i * 2, Math.max(-1, Math.min(1, v)) * 32767, true));
  return b.buffer;
}
let basma = null, son_basma = 0;
function dokun() {
  ses_ac();
  if (!MIKROFON) return sayfa_ac("s_mik");
  if (kayit) return kayit.hal === "gonderiliyor" ? 0 : kaydi_bitir(kayit);
  kayda_basla(false);
}
$("konus").onpointerdown = e => {
  if (e.button || $("konus").disabled) return;
  basma = {uzun: false};
  if (MIKROFON && !kayit) basma.sayac = setTimeout(() => { basma.uzun = true; kayda_basla(true); }, 380);
};
$("konus").onpointerup = () => {
  if (!basma) return;
  const b = basma; basma = null; son_basma = Date.now(); clearTimeout(b.sayac);
  if (!b.uzun) return dokun();
  ses_ac(); if (kayit) kaydi_bitir(kayit);
};
$("konus").onpointercancel = () => { if (basma) { clearTimeout(basma.sayac); if (basma.uzun) kaydi_birak(); basma = null; } };
$("konus").onclick = () => { if (Date.now() - son_basma > 600) dokun(); };
$("konus").oncontextmenu = e => e.preventDefault();

function sayi(n, hane) { return n.toFixed(hane).replace(".", ","); }
function yaz(id, yazi) { if ($(id).textContent !== yazi) $(id).textContent = yazi; }
function surgu(id, deger) {
  const e = $(id);
  if (!e.surukleniyor) e.value = deger;
  oran(e);
}
function oran(e) {
  const o = (e.value - e.min) / (e.max - e.min);
  e.style.setProperty("--oran", `calc(${o * 100}% + ${14 - o * 28}px)`);
  yaz(e.id + "_yazi", "%" + e.value);
}
const secili = (ozellik, deger) => document.querySelectorAll(`[data-${ozellik}]`).forEach(b => b.setAttribute("aria-pressed", b.dataset[ozellik] === deger));

function ciz() {
  const k = kayit && kayit.hal, uyaniyor = kopuk && !cikti && Date.now() - uyandirma < 120000;
  const durum = kopuk ? "kopuk" : k === "kaydediyor" || k === "aciliyor" ? "kaydediyor" : k ? "anliyor" : okuyor ? "konusuyor" : s ? s.durum : "";
  $("govde").className = uyaniyor ? "kopuk uyandiriyor" : {anliyor: "dusunuyor", mesgul: "hazir"}[durum] || durum;
  $("kopma").hidden = !kopuk;
  document.querySelectorAll(".canli").forEach(b => b.inert = kopuk || !s);
  const yazi = kopuk ? (cikti ? "Bu telefon çıkarıldı" : uyaniyor ? "Uyandırıyorum" : "Uyuyor olabilirim") :
    k === "aciliyor" ? "Mikrofon açılıyor" : k === "kaydediyor" ? "Seni dinliyorum" : s ? YAZI[durum] : "Bağlanıyor";
  yaz("durum", yazi); yaz("durum_sesli", yazi);
  if (kopuk) {
    const ac = ac_adresi();
    $("uyandir").hidden = cikti || !ac; if (ac) $("pc_ac").href = ac;
    if (!cikti) {
      yaz("kopma_baslik", uyaniyor ? "Bilgisayarı bekliyorum" : "Bilgisayara ulaşamıyorum");
      yaz("kopma_yazi", uyaniyor ? "Uyanması yarım dakika sürebilir. Hazır olunca kendim bağlanırım." :
        "Bilgisayar uyuyor ya da Boby penceresi kapalı olabilir. Telefonun ev Wi-Fi'sinde olsun, düzelince kendim bağlanırım.");
    }
  }
  if (!s) return;

  $("konus").disabled = k === "gonderiliyor" || !k && MIKROFON && (!s.ses_hazir || ["dusunuyor", "anliyor", "mesgul", "dinliyor"].includes(s.durum));
  $("konus").classList.toggle("kapali", $("konus").disabled);
  $("konus_mik").toggleAttribute("hidden", k === "kaydediyor"); $("konus_bitir").toggleAttribute("hidden", k !== "kaydediyor");
  $("konus").setAttribute("aria-label", k === "kaydediyor" ? "Bitir ve gönder" : "Telefona konuş");
  if (k !== "kaydediyor") { $("konus").style.removeProperty("--ses"); $("ekran").style.removeProperty("--goz"); }
  yaz("konus_yazi", k === "kaydediyor" ? kayit.basili ? "Bırakınca gönderirim" : "Bitince susman yeter" : k === "gonderiliyor" ? "Yazıya çeviriyorum" : k ? "" :
    !MIKROFON ? "Telefona konuşmak için bir kez ayarla" : !s.ses_hazir ? "Önce bilgisayarda mikrofona basıp sesi kur" : kayit_uyari || "Dokun ve konuş");
  const dinler = s.durum === "dinliyor";
  yaz("dinle_yazi", dinler ? "Vazgeç" : "Bilgisayar dinlesin"); $("dinle").classList.toggle("acik", dinler);
  $("dinle").disabled = !!k || !s.ses_hazir || ["dusunuyor", "anliyor", "mesgul"].includes(s.durum);
  $("sus").disabled = !okuyor && s.durum !== "konusuyor";
  $("kurulum").hidden = MIKROFON;
  gonder_ayarla();
  $("cevap_karti").hidden = !s.soru;
  yaz("cevap_sorusu", s.soru); yaz("cevap", s.cevap || "Düşünüyorum...");
  $("cevap_beyin").hidden = !s.cevap || !s.cevaplayan; yaz("cevap_beyin", s.cevaplayan || "");
  const kur = s.claude_hal === "kurulu_degil";
  $("beyin_yok").hidden = s.beyin !== "claude" || !kur && s.claude_hal !== "giris_yok";
  yaz("beyin_yok_baslik", kur ? "Claude kurulu değil" : "Claude'a giriş yapılmamış");
  yaz("beyin_yok_yazi", "Bu yüzden cevap veremiyorum. Bilgisayardaki Boby penceresinde " + (kur ? "Claude'u kur" : "Giriş yap") + " düğmesine bas.");
  $("kulak_notu").hidden = !s.kulak; yaz("kulak_notu", "Kulak: " + s.kulak);
  $("cevap_alt").hidden = !s.cevap; $("tekrar").hidden = !konusma;

  const bos = !!k || ["dusunuyor", "anliyor", "dinliyor", "mesgul"].includes(s.durum);
  $("gunaydin").disabled = $("iyigeceler").disabled = bos;
  const dansta = s.dans !== "yok";
  $("dans").classList.toggle("acik", dansta); $("dans").disabled = !dansta && (bos || !s.dans_hazir);
  yaz("dans_yazi", dansta ? "Durdur" : "Dans et");
  yaz("sohbet_adi", s.sohbet || "Yeni bir sohbet açık");

  yaz("sicaklik", s.oda ? sayi(s.oda[0], 1) + "°" : "–"); yaz("nem", s.oda ? "%" + sayi(s.oda[1], 0) : "–");
  $("oda_notu").hidden = !!s.oda; yaz("oda_notu", s.robot ? "Robot sıcaklığı okuyamıyor." : "Masadaki robot bilgisayara bağlı değil.");

  const l = {...s.lamba, ...(tutulan.lamba || {})}, l_acik = l.acik === true;
  $("lamba").setAttribute("aria-checked", l_acik); $("lamba").disabled = !l.var;
  yaz("lamba_durum", !l.var ? "Önce bilgisayardan bağla" : l.acik === null ? "Ulaşılamıyor" : l_acik ? "Açık" : "Kapalı");
  $("lamba_ic").hidden = !l.var || !l_acik;
  if (l.parlaklik) surgu("parlaklik", l.parlaklik);
  secili("renk", l.renk);

  const v = s.ses && {...s.ses, ...(tutulan.ses || {})};
  $("ses_karti").hidden = !v;
  yaz("ses_notu", !v ? "Bilgisayarın sesi şu an okunamıyor." : v.kapali ? "Bilgisayar sessizde" : "Bilgisayarın sesi ve o an çalan müzik");
  if (v) {
    surgu("ses", v.yuzde); $("sessiz").setAttribute("aria-pressed", v.kapali);
    $("sessiz").setAttribute("aria-label", v.kapali ? "Bilgisayarın sesini aç" : "Bilgisayarı sessize al");
    $("ses_dalga").style.display = v.kapali ? "none" : ""; $("ses_carpi").style.display = v.kapali ? "" : "none";
  }
  const h = {...s.hey, ...(tutulan.hey || {})};
  $("hey").setAttribute("aria-checked", h.acik && s.ses_hazir); $("hey").disabled = !s.ses_hazir;
  yaz("hey_durum", !s.ses_hazir ? "Önce bilgisayarda ses hazır olmalı" : !h.acik ? "Kapalı" : h.hal === "mikrofon_yok" ? "Bilgisayarda mikrofon yok" : h.hal === "hazirlaniyor" ? "Hazırlanıyor" : h.hal === "hata" ? "Hazırlanamadı, bilgisayara bak" : "Bilgisayarın yanında söylemen yeter");
  const sesli = tutulan.sesli ? tutulan.sesli.acik : s.sesli;
  $("sesli").setAttribute("aria-checked", sesli); $("yer_ic").hidden = !sesli;
  yaz("sesli_alt", !sesli ? "Yalnız yazıyla cevap verir" : yer === "pc" ? "Telefondan sorduğunu bilgisayar okur" : "Telefondan sorduğunu telefon okur");
  secili("yer", yer);
  secili("beyin", tutulan.beyin ? tutulan.beyin.ad : s.beyin);
  yaz("sehir_adi", s.sehir);
  guc_ciz();
}

let sayac_sonu = 0, guc_hata = "", onay = "";
function guc_ciz() {
  const g = s.guc, d = $("s_sayac");
  if (g.bekleyen && !kopuk) {
    if (!d.open) { $("s_onay").close(); yaz("sayac_baslik", GUC[g.bekleyen][3]); $("sayac_yazi").hidden = g.bekleyen === "uyut"; d.showModal(); }
    say();
  } else if (d.open) d.close();
  if (g.hata && g.hata !== guc_hata) bildir(g.hata);
  guc_hata = g.hata;
}
function say() { yaz("sayac_sayi", String(Math.max(0, Math.ceil((sayac_sonu - Date.now()) / 1000)))); }
setInterval(() => { if ($("s_sayac").open) say(); }, 200);
document.querySelectorAll("[data-guc]").forEach(b => b.onclick = () => {
  if (b.dataset.guc === "kilitle") return is("guc", "kilitle");
  onay = b.dataset.guc;
  const [baslik, yazi, dugme] = GUC[onay];
  yaz("onay_baslik", baslik); yaz("onay_yazi", yazi); yaz("onay_yap", dugme);
  $("onay_yap").className = onay === "uyut" ? "birinci" : "kirmizi";
  $("s_onay").showModal(); $("onay_geri").focus({focusVisible: false});
});
$("onay_yap").onclick = () => { $("s_onay").close(); is("guc", onay); };
$("onay_geri").onclick = () => $("s_onay").close();
$("sayac_dur").onclick = () => is("guc", "vazgec");
$("s_sayac").oncancel = e => { e.preventDefault(); is("guc", "vazgec"); };

function ac_adresi() {
  const a = s && s.ac || hatirla("boby_ac") || "";
  return /^http:\/\/[a-z0-9.-]+(:\d+)?\/pcac$/i.test(a) ? a : "";
}
$("pc_ac").onclick = () => { uyandirma = Date.now(); hatirla("boby_uyandirma", uyandirma); setTimeout(ciz, 400); };

function cikarildi() {
  cikti = kopuk = true; beklenen = 0;
  kaydi_birak(); sus(false);
  yaz("kopma_baslik", "Bu telefon çıkarıldı");
  yaz("kopma_yazi", "Bilgisayarda \"Telefonu bağla\"yı aç, yeni kare kodu okut. Ana Ekrandaki eski simgeyi silip yeniden ekle.");
  if (GUVENLI && navigator.serviceWorker) {
    caches.keys().then(a => a.forEach(ad => caches.delete(ad)));
    navigator.serviceWorker.getRegistrations().then(a => a.forEach(r => r.unregister()));
  }
  ciz();
}

let no = 0;
async function yenile(v = -1) {
  const sira = ++no;
  const r = await istek("hal?v=" + v, {}, 13000).catch(() => null);
  if (r && r.status === 403) { cikarildi(); return false; }
  if (!r || !r.ok) return false;
  const yeni = await r.json().catch(() => null);
  if (!yeni) return false;
  if (sira >= (yenile.son || 0)) {
    yenile.son = sira; s = yeni; sayac_sonu = Date.now() + s.guc.kalan * 1000;
    if (uyandirma) { uyandirma = 0; hatirla("boby_uyandirma", 0); }
    kopuk = cikti = false;
    if (s.ac && s.ac !== hatirla("boby_ac")) hatirla("boby_ac", s.ac);
    if (s.surum !== BILGI.surum) yeni_surum();
  }
  cevap_geldi_mi(); ciz();
  return true;
}
function yeni_surum() {
  if (yeni_surum.soruldu || hatirla("boby_surum") === s.surum) return;
  yeni_surum.soruldu = true; hatirla("boby_surum", s.surum);
  setTimeout(() => { if (!kayit && !okuyor && !$("soru").value) location.reload(); }, 3500);
}
(async function izle() {
  let hata = 0;
  for (;;) {
    if (document.hidden) await new Promise(r => document.addEventListener("visibilitychange", r, {once: true}));
    if (await yenile(s && !kopuk ? s.v : -1)) { hata = 0; await new Promise(r => setTimeout(r, 200)); }
    else {
      if (++hata > 1 && !cikti) {
        kopuk = true; kaydi_birak();
        document.querySelectorAll("dialog[open]").forEach(d => { if (d.id !== "s_mik") d.close(); });
        ciz();
      }
      await new Promise(r => setTimeout(r, cikti ? 30000 : hata > 1 ? 2000 : 400));
    }
  }
})();
document.addEventListener("visibilitychange", () => {
  if (document.hidden) { if (kayit && kayit.hal !== "gonderiliyor") kaydi_birak(); return; }
  yenile(); guvenli_dene();
});

$("dinle").onclick = () => { sus(); is(s.durum === "dinliyor" ? "vazgec" : "dinle"); };
$("sus").onclick = () => { if (!sus()) is("sus"); ciz(); };
$("tekrar").onclick = () => { ses_ac(); oku(s.temiz); };
for (const ad of ["gunaydin", "iyigeceler"]) $(ad).onclick = () => { ses_ac(); is(ad); };
$("dans").onclick = () => { ses_ac(); is("dans", s.dans === "yok"); };
$("lamba").onclick = () => { const a = $("lamba").getAttribute("aria-checked") !== "true"; tut("lamba", {acik: a}); is("lamba", a ? "ac" : "kapat"); };
$("hey").onclick = () => { const a = $("hey").getAttribute("aria-checked") !== "true"; tut("hey", {acik: a}); is("hey", a); };
$("sesli").onclick = () => { const a = $("sesli").getAttribute("aria-checked") !== "true"; if (!a) sus(); tut("sesli", {acik: a}); is("sesli", a); };
document.querySelectorAll("[data-yer]").forEach(b => b.onclick = () => { yer = b.dataset.yer; hatirla("boby_yer", yer); if (yer === "pc") sus(); ciz(); });
document.querySelectorAll("[data-beyin]").forEach(b => b.onclick = () => { if (b.dataset.beyin !== s.beyin) { tut("beyin", {ad: b.dataset.beyin}); is("beyin", b.dataset.beyin); } });
document.querySelectorAll("[data-medya]").forEach(b => b.onclick = async () => {
  const c = await gonder_is("medya", b.dataset.medya).then(r => r.json()).catch(() => null);
  if (!c || !c.tamam) bildir(c && c.mesaj || "Gönderemedim. Bağlantıyı kontrol et.");
});
$("sessiz").onclick = () => { const k = $("sessiz").getAttribute("aria-pressed") !== "true"; tut("ses", {kapali: k}); is("ses", k ? "kapat" : "ac"); };
for (const [id, ad] of [["parlaklik", "lamba"], ["ses", "ses"]]) {
  $(id).oninput = e => { e.target.surukleniyor = true; oran(e.target); };
  $(id).onchange = e => {
    e.target.surukleniyor = false;
    tut(ad, ad === "ses" ? {yuzde: +e.target.value, kapali: false} : {parlaklik: +e.target.value});
    is(ad, String(e.target.value));
  };
}

function gonder_ayarla() { $("gonder").disabled = !s || kopuk || !!kayit || gonderiliyor > 0 && suren.sor || !$("soru").value.trim(); }
function boyla() { const t = $("soru"); t.style.height = "auto"; t.style.height = t.scrollHeight + "px"; gonder_ayarla(); }
$("soru").oninput = boyla;
$("soru").onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("sor").requestSubmit(); } };
$("sor").onsubmit = async e => {
  e.preventDefault();
  const soru = $("soru").value.trim();
  if (!soru || $("gonder").disabled) return;
  ses_ac(); sus(); kayit_uyari = "";
  $("soru").value = ""; boyla(); $("soru").blur();
  const c = await is("sor", soru);
  if ((!c || !c.tamam) && !$("soru").value) { $("soru").value = soru; boyla(); }
};

$("yeni").onclick = async () => { const c = await is("yeni"); if (c && c.tamam) bildir("Yeni sohbet açıldı."); };
$("sohbetler").onclick = async () => {
  const d = await getir("sohbetler");
  if (!d) return bildir("Sohbetleri alamadım.");
  $("liste").replaceChildren(...d.liste.map(x => {
    const b = document.createElement("button"), o = document.createElement("span");
    b.className = "satir"; o.className = "orta"; o.textContent = x.baslik; b.append(o);
    if (x.id === d.aktif) { const a = document.createElement("span"); a.className = "deger"; a.textContent = "Açık"; b.append(a); }
    b.onclick = () => sohbet_goster(x.id, d.aktif);
    return b;
  }));
  $("liste").hidden = !d.liste.length; $("liste_bos").hidden = !!d.liste.length;
  sayfa_ac("s_liste");
};
async function sohbet_goster(id, aktif) {
  const d = await getir("sohbet?id=" + id);
  if (!d) return bildir("Bu sohbet artık yok.");
  yaz("b_sohbet", d.baslik);
  $("konusma").replaceChildren(...d.mesajlar.flatMap(m => [["div", m.kim, m.metin], ...(m.beyin ? [["small", "kim", m.beyin]] : [])].map(([tur, sinif, yazi]) => { const e = document.createElement(tur); e.className = sinif; e.textContent = yazi; return e; })));
  $("devam").hidden = id === aktif;
  $("devam").onclick = async () => { const c = await is("sohbet_ac", id); if (c && c.tamam) { $("s_sohbet").close(); $("s_liste").close(); scrollTo(0, 0); } };
  sayfa_ac("s_sohbet");
  $("s_sohbet").scrollTop = $("s_sohbet").scrollHeight;
}
$("sohbeti_gor").onclick = async () => {
  const d = await getir("sohbetler");
  if (d && d.aktif) sohbet_goster(d.aktif, d.aktif); else bildir("Yeni bir sohbet açık, henüz mesaj yok.");
};

let g_kayit = 0, g_aday = "";
const duz = m => m.trim().replace(/\s+/g, " ");
function g_dugme() { $("g_yaz").textContent = g_aday && duz($("g_sehir").value) === g_aday ? "Evet, doğru" : "Kaydet"; }
$("gunluk").onclick = async () => {
  await is("gunluk", null);
  const g = await getir("gunluk");
  if (!g) return bildir("Ayarları alamadım.");
  g_kayit = g.kayit || 0; g_aday = "";
  $("g_sehir").value = g.sehir; $("g_dersler").value = g.dersler;
  yaz("g_mesaj", g.mesaj || (g.bolge ? "Kayıtlı yer: " + g.sehir + " (" + g.bolge + ")" : "")); g_dugme();
  sayfa_ac("s_gunluk");
};
$("g_sehir").oninput = g_dugme;
$("g_form").onsubmit = async e => {
  e.preventDefault();
  $("g_yaz").disabled = true; yaz("g_mesaj", "Kaydediyorum...");
  let g = await is("gunluk", {sehir: $("g_sehir").value, dersler: $("g_dersler").value});
  for (let i = 0; g && i < 60; i++) { g = await getir("gunluk"); if (g && !g.bekliyor) break; await new Promise(r => setTimeout(r, 400)); }
  $("g_yaz").disabled = false;
  if (!g || g.bekliyor) return yaz("g_mesaj", "Kaydedemedim, tekrar dener misin?");
  g_aday = g.aday || ""; yaz("g_mesaj", g.mesaj || ""); g_dugme();
  if ((g.kayit || 0) !== g_kayit) { g_kayit = g.kayit; $("s_gunluk").close(); bildir("Kaydettim."); }
};

function sayfa_ac(id) {
  if (id === "s_mik") { guvenli_dene(); }
  if (id === "s_pc") { const a = ac_adresi(); yaz("pc_adres", a); $("pc_yok").hidden = !!a; $("pc_adimlar").hidden = !a; }
  if (!$(id).open) $(id).showModal();
  $(id).scrollTop = 0;
}
document.querySelectorAll("[data-sayfa]").forEach(b => b.onclick = () => sayfa_ac(b.dataset.sayfa));
document.querySelectorAll("dialog").forEach(d => d.addEventListener("click", e => { if (e.target === d && d.id !== "s_sayac" || e.target.closest("[data-kapat]")) d.close(); }));
document.querySelectorAll("dialog").forEach(d => d.addEventListener("close", () => { if (d.contains($("bildirim"))) document.body.append($("bildirim")); }));
document.querySelectorAll("[data-yol]").forEach(c => c.textContent = KOK + c.dataset.yol);
document.querySelectorAll("[data-kopya]").forEach(b => b.onclick = async () => {
  const k = b.dataset.kopya, yazi = k === "@pc" ? ac_adresi() : k[0] === "=" ? k.slice(1) : KOK + k;
  let oldu = false;
  try { await navigator.clipboard.writeText(yazi); oldu = true; } catch {}
  if (!oldu) {
    const t = document.createElement("textarea");
    t.value = yazi; t.readOnly = true; t.className = "gizli"; b.closest("dialog").append(t);
    t.select(); t.setSelectionRange(0, yazi.length);
    try { oldu = document.execCommand("copy"); } catch {}
    t.remove();
  }
  b.textContent = oldu ? "Kopyalandı" : "Basılı tut";
  if (!oldu) { const c = b.previousElementSibling; c.classList.add("sec"); getSelection().selectAllChildren(c); }
  setTimeout(() => b.textContent = "Kopyala", 2000);
});

const uygulama = navigator.standalone || matchMedia("(display-mode: standalone)").matches;
$("ana_satir").hidden = !!uygulama;
$("ana_uyari").hidden = GUVENLI || !BILGI.https;
$("mik_kur").hidden = MIKROFON; $("mik_hazir").hidden = !MIKROFON;
yaz("mik_alt", MIKROFON ? "Hazır" : "Güvenli bağlantıyı kur");
yaz("guvenlik_notu", GUVENLI ? "Yalnız ev Wi-Fi'nde çalışır, bağlantı şifrelidir. Adresi ve kestirmeleri kimseyle paylaşma, onlarla bilgisayar da kapatılabilir." :
  "Yalnız ev Wi-Fi'nde çalışır. Bu bağlantı şifreli değildir, o yüzden adresi ve kestirmeleri kimseyle paylaşma.");
if (!MIKROFON && !BILGI.https) {
  $("mik_engel").hidden = false; $("mik_adimlar").hidden = true;
  yaz("mik_engel", "Önce bilgisayarda: Boby penceresinde Telefonu bağla'yı aç, \"Hazırla\"ya bas. Sonra bu sayfayı yenile.");
}
else if (!MIKROFON && uygulama) {
  $("mik_engel").hidden = false;
  yaz("mik_engel", "Profil yalnız Safari'den kurulur. Bu simgeyi kapat, bilgisayardaki kare kodu Kamera ile okut, açılan Safari sayfasında devam et.");
}
function ulasir_mi(kok) {
  return new Promise(r => { const i = new Image(); i.onload = () => r(true); i.onerror = () => r(false); setTimeout(() => r(false), 4000); i.src = kok + "/ping.png?" + Date.now(); });
}
let deneniyor = false;
async function guvenli_dene() {
  if (GUVENLI || !BILGI.https || deneniyor || cikti) return;
  deneniyor = true;
  let bulunan = "";
  for (const ev of [AD, location.hostname]) if (ev && !bulunan && await ulasir_mi(`https://${ev}:${BILGI.https}`)) bulunan = ev;
  deneniyor = false;
  $("guvenli_bag").hidden = !bulunan; $("mik_sonuc").classList.toggle("tamam", !!bulunan);
  yaz("mik_sonuc", bulunan ? "Oldu, telefonun Boby'yi tanıyor." : "Henüz tanımıyor. İkinci ve üçüncü adımı bitirince burada düğme çıkar.");
  if (bulunan) $("guvenli_bag").href = `https://${bulunan}:${BILGI.https}${location.pathname}`;
}
setInterval(() => { if ($("s_mik").open && !document.hidden && $("guvenli_bag").hidden) guvenli_dene(); }, 3000);
if (GUVENLI && navigator.serviceWorker) navigator.serviceWorker.register("sw.js").catch(() => {});
if (!GUVENLI && AD && location.hostname !== AD && !uygulama && !BILGI.https) ulasir_mi(`http://${AD}:${BILGI.http}`).then(var_ => {
  $("kalici").hidden = !var_; $("kalici_bag").href = `http://${AD}:${BILGI.http}${location.pathname}`;
});
ciz();
</script>
</body>
</html>
"""


def tarayici_bul():
    kokler = [os.environ.get(a) for a in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    for ek in ("Microsoft/Edge/Application/msedge.exe", "Google/Chrome/Application/chrome.exe"):
        for kok in filter(None, kokler):
            if (Path(kok) / ek).exists():
                return str(Path(kok) / ek)
    return shutil.which("google-chrome")


def pencere_ac():
    adres, tarayici = f"http://127.0.0.1:{KAPI}/", tarayici_bul()
    if not tarayici:
        webbrowser.open(adres)
        return None
    return subprocess.Popen([tarayici, f"--app={adres}", f"--user-data-dir={KLASOR / 'robot_pencere'}",
                             "--no-first-run", "--no-default-browser-check", "--disable-background-mode",
                             "--window-size=1120,780"])


def pencereyi_one_getir():
    if os.name != "nt":
        return False
    w = ctypes.windll.user32
    w.FindWindowW.restype = ctypes.c_void_p
    pencere = ctypes.c_void_p(w.FindWindowW("Chrome_WidgetWin_1", PENCERE_ADI))
    if not pencere:
        return False
    if w.IsIconic(pencere):
        w.ShowWindow(pencere, 9)
    w.SetForegroundWindow(pencere)
    return True


def robot_acik_mi():
    try:
        c = requests.get(f"http://127.0.0.1:{KAPI}/", timeout=3, proxies={"http": None})
        baslik = re.search(r"<title>(.*?)</title>", c.content.decode("utf-8", "replace"))
        if baslik and baslik[1] == PENCERE_ADI and PENCERE_SURUMU not in c.text:
            hata_kutusu("Boby'nin eski sürümü hâlâ açık. Onun penceresini kapat, birkaç saniye bekle, sonra tekrar aç.")
            os._exit(0)
        return bool(baslik) and baslik[1] == PENCERE_ADI
    except requests.RequestException:
        return False


def sunucu_ac(uygulama):
    global KAPI
    for _ in range(5):
        try:
            return Sunucu(("127.0.0.1", KAPI), istekci(uygulama))
        except OSError:
            if robot_acik_mi():
                return None
            KAPI += 1
    raise RuntimeError("Pencere icin bos kapi bulunamadi.")


def calistir():
    uygulama = Uygulama()
    uygulama.son_ilgi = time.monotonic()
    sunucu = sunucu_ac(uygulama)
    if sunucu is None:
        if not pencereyi_one_getir():
            pencere_ac()
        return
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    uygulama.basla()
    try:
        acilis = time.monotonic()
        pencere = pencere_ac()
        if pencere:
            pencere.wait()
        if not pencere or time.monotonic() - acilis < 10:
            uygulama.son_ilgi = time.monotonic()
            while time.monotonic() - uygulama.son_ilgi < 40 and not uygulama.pencere_yok:
                time.sleep(1)
    finally:
        uygulama.kapan()


if __name__ == "__main__":
    if KULAK_DENEME_SECENEGI in sys.argv[1:]:
        kulak_deneme_sureci()
    if os.name == "nt" and Path(sys.executable).name.lower() == "python.exe" and penceresiz_python() != sys.executable:
        subprocess.Popen([penceresiz_python(), os.path.abspath(__file__)])
        sys.exit(0)
    try:
        calistir()
    except Exception:
        (KLASOR / "robot_hata.txt").write_text(traceback.format_exc(), encoding="utf-8")
        hata_kutusu("Boby açılamadı. Ayrıntı robot_hata.txt dosyasında.")
    os._exit(0)
