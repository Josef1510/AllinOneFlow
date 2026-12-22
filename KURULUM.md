# AllinOneFlow — Kurulum ve Başlatma (Türkçe)

Bu paket AllinOneFlow kaynak kodudur. Tamamen ücretsizdir, hesap istemez ve
AGPL-3.0 lisansıyla dağıtılır.

## 1. Gerekenler

- Windows 10/11, macOS 13+ veya Linux (x64) — ekran kartı şart değil, CPU yeterli
- Windows'ta `BASLAT.cmd`; eksikse Node.js, Bun ve uv'yi kendisi kurar
- macOS / Linux'ta Bun, uv ve Node.js kurulu olmalı
- Python'u uv kendisi indirir
- Ses modelleri için yeterli boş disk alanı (en az 10 GB önerilir)
- İlk açılışta internet gerekir; paketler ve modeller o zaman indirilir

## 2. Zip'i açma

`AllinOneFlow-source.zip` dosyasına sağ tıkla → **Tümünü ayıkla**.
Klasör yolunda boşluk veya Türkçe karakter olmaması en sorunsuz sonucu verir
(örnek: `C:\AllinOneFlow`).

## 3. Başlatma

**Windows:** `AllinOneFlow` klasöründeki `BASLAT.cmd` dosyasına çift tıkla.

**macOS / Linux:** terminalde:

```sh
cd AllinOneFlow
sh start.sh
```

`BASLAT.cmd` eksik olan Bun ve uv araçlarını kendisi kurar; JavaScript
paketlerini, Electron'u ve Python backend paketlerini indirir; sonra uygulamayı
açar. İnternet bağlantısı gerekir. Sonraki açılışlar daha hızlıdır.

Hangi bileşenlerin hazır olduğunu görmek için: `BASLAT.cmd --kontrol`

Elle başlatmak istersen:

```sh
cd AllinOneFlow
bun install --frozen-lockfile
bun run dev
```

## 4. İlk açılış

- Uygulama açılınca **Kurulum** ekranı gelir. İstenen bileşenleri indirmesini bekle.
- Varsayılan performans profili **Fast** (hızlı) olarak ayarlıdır.
  Ayarlar → Performans bölümünden **Balanced / Quality / Max** seçebilirsin.
- Ses klonlama için temiz bir referans kayıt kullan. Yalnızca izinli olduğun
  sesleri klonla.
- Varsayılan model OmniVoice'ın ağırlıkları CC-BY-NC (ticari kullanım yok)
  lisansındadır. Ticari kullanımdan önce her modelin lisansını kontrol et.

## 5. Sorun giderme

- `bun` bulunamadı: Bun'u kur, terminali kapatıp yeniden aç.
- İndirme yavaşsa: sabırla bekle veya Ayarlar'daki ayna/bağlantı seçeneklerini kullan.
- Windows'ta "sembolik bağlantı" hatası: Geliştirici Modu'nu aç
  (Ayarlar → Gizlilik ve güvenlik → Geliştiriciler için).
- Ücretli Pro, lisans anahtarı veya hesap yoktur. Bu sürümde her özellik ücretsizdir.
- AMD ekran kartı varsa (RX 9000/7000 serisi, Windows 11 x64):
  `set OMNIVOICE_TORCH_VARIANT=rocm` ayarla ve `bun run setup:api` komutunu
  yeniden çalıştır. Böylece ses motorları ekran kartıyla hızlanır. Bu yol
  deneyseldir; kurulum doğrulaması çökebilir veya uygulama açılışta
  `NATIVE_ACCESS_VIOLATION` ile kapanabilir. Böyle olursa CPU'ya dönmek için
  `set OMNIVOICE_TORCH_VARIANT=` (boş) yapıp `bun run setup:api` komutunu
  yeniden çalıştır. Uygulama CPU ile kararlı çalışır.
- Çift tıkla kurulan `.exe` kurulum dosyası bu pakette yoktur. Onu üretmek için
  CMake ve Visual Studio C++ Build Tools kurulu bir makine gerekir:
  `bun run --cwd electron dist`

## 6. Geliştirici kontrolleri

```sh
bun run --cwd electron typecheck   # TypeScript kontrolü
bun run --cwd electron build       # masaüstü derlemesi
bun run --cwd electron build:web   # web arayüzü derlemesi
bun run --cwd electron test        # birim testleri
```

Ayrıntılı test raporu: `VERIFICATION.md`
Değişiklik listesi: `MODIFICATIONS.md`
Güncellemeler: `GUNCELLEME.md`
Lisans: `LICENSE` ve `LICENSE-NOTICE.md`
