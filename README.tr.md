<div align="center">

<img src="docs/logo-allinoneflow.svg" alt="AllinOneFlow" width="120" />

# AllinOneFlow

### Tamamen ücretsiz, yerel öncelikli yapay zekâ ses stüdyosu

Ses klonla, ses tasarla, dublaj yap, dikte et, yazıya dök ve seslendir — hepsi kendi bilgisayarında.
Hesap yok, abonelik yok, kullanım sınırı yok, ücretli Pro sürüm yok. **AGPL-3.0.**

</div>

---

AllinOneFlow, [VoiceStudio](https://github.com/VoiceStudio-Labs/VoiceStudio)
projesinin topluluk çatalıdır (fork). Orijinal proje Palash Debnath ve
katkıcılar tarafından AGPL-3.0 lisansıyla yayınlanmıştır. Bu çatal, eksiksiz
yerel ses stüdyosunu korur ve tüm ücretli yönlendirmeleri ve hesap duvarlarını
kaldırır:

- **%100 ücretsiz ve sınırsız.** Uygulamadaki tüm özellikler ücretsizdir. Pro
  sayfası, lisans anahtarı, plan rozeti, hesap zorunluluğu ve kullanım sayacı yoktur.
- **Yerel öncelikli ve gizli.** Modeller, sesler, projeler ve metinler cihazında
  kalır. Upstream bulut hesap/eşitleme servisi varsayılan olarak kapalıdır.
- **Varsayılan olarak daha hızlı.** Varsayılan performans profili **Fast**
  (düşük gecikme) olarak ayarlanmıştır. Ayarlar'dan istediğin zaman Balanced,
  Quality veya Max seçebilirsin.
- **Yeni kimlik.** İsim, uygulama kimliği (app id), pencere başlığı, paketleme
  adları, arayüz metinleri ve çeviriler AllinOneFlow olarak yeniden adlandırıldı.

## İndirme

En son kurulum dosyaları
[GitHub Releases](https://github.com/Josef1510/AllinOneFlow/releases/latest)
sayfasında:

- Windows: `AllinOneFlow-0.6.1-win-x64.exe` (ve `win-arm64.exe`)
- macOS: `AllinOneFlow-0.6.1-mac-arm64.dmg` / `AllinOneFlow-0.6.1-mac-x64.dmg`
- Linux: `AllinOneFlow-0.6.1-linux-x64.AppImage` / `AllinOneFlow-0.6.1-linux-x64.deb`

Kurulu uygulama güncellemeleri kendisi denetler ve uygulamayı kapatınca yeni
sürümü kurar. Ayrıntı: [GUNCELLEME.md](GUNCELLEME.md).

## Özellikler

Tüm özellikler ve motorlar: [docs/feature-catalog.md](docs/feature-catalog.md).

| Alan | Ne yapar |
| --- | --- |
| Ses klonlama | Temiz bir referans kaydını o sese dönüştürür (eğitim gerekmez) |
| Ses tasarımı | Sesi kelimelerle tarif et ve üret |
| Video dublaj | Ses veya videoyu çevir, orijinal zamanlamaya uygun dublaj yap |
| Avatar | Tek fotoğraf + yazı veya ses → dudakları uyumlu konuşan video (donanıma göre kendini kurar) |
| Dikte ve yazıya dökme | Yüzen dikte aracı ve yerel konuşma tanıma |
| Anlatım ve toplu iş | Hikâyeler, sesli kitaplar ve kuyruklu işler |
| Müzik ve efekt | Yerel müzik ve ses efekti üretimi |
| Yerel API ve MCP | `127.0.0.1:3900` üzerinde OpenAI uyumlu yerel API, MCP, tarifler ve izleme klasörleri |

Ses motorları (TTS, ASR, çeviri) isteğe bağlı kurulan açık modellerdir. Her
modelin kendi lisansı vardır; ticari kullanımdan önce kontrol et. Varsayılan
OmniVoice ağırlıkları **CC-BY-NC (ticari kullanım yasak)** lisansındadır.

## Kaynaktan hızlı başlangıç

Gerekenler: Node.js 22+, [Bun](https://bun.sh) 1.4+, Python 3.11+,
[uv](https://docs.astral.sh/uv/) ve git.

```sh
git clone https://github.com/Josef1510/AllinOneFlow.git
cd AllinOneFlow
bun install
bun run dev
```

`bun run dev` ilk çalıştırmada Python bağımlılıklarını kurar ve masaüstü
uygulamasını açar.

```sh
bun run --cwd electron typecheck   # TypeScript kontrolü
bun run --cwd electron build       # Electron ana/pencere/renderer derlemesi
bun run --cwd electron build:web   # web arayüzü derlemesi
bun run --cwd electron test        # birim testleri + dil kontrolleri
```

## VoiceStudio'dan geçiş

- Mevcut veri klasörün (`omnivoice_data/`) ve `OMNIVOICE_*` / `VOICESTUDIO_*`
  ortam değişkenleri uyumluluk için korunmuştur; yerel projeler ve betikler çalışmaya devam eder.
- Uygulama kimliği `com.allinoneflow.desktop` oldu; yeni sürüm **AllinOneFlow**
  adıyla kurulur ve VoiceStudio'nun üzerine yazmaz.
- Ses klonlama: yalnızca izinli olduğun sesleri klonla.

## Lisans ve atıf

AllinOneFlow **GNU Affero Genel Kamu Lisansı v3 (AGPL-3.0-only)** altında
özgür yazılımdır. Bkz. [LICENSE](LICENSE), [LICENSE-NOTICE.md](LICENSE-NOTICE.md)
ve [MODIFICATIONS.md](MODIFICATIONS.md).

- Orijinal proje: VoiceStudio, Telif 2024-günümüz Palash Debnath ve VoiceStudio katkıcıları (AGPL-3.0-only).
- Bu çatal aynı lisansı korur ve tüm kaynak kodunu yayınlar.
- Model ağırlıkları, sesler, veri kümeleri ve üçüncü taraf bağımlılıkları AGPL
  kapsamında değildir; her biri kendi lisansına tabidir.
- Paketlenmiş `omnivoice/` Python paketi upstream yazarlarınca Apache-2.0 lisanslıdır.
- T3 Code'dan uyarlanan Electron bileşenleri MIT bildirimini korur (`electron/T3CODE-LICENSE.txt`).

Bu çataldaki bağlantılar `github.com/Josef1510/AllinOneFlow` adresine gider.
Başka bir hesap veya isimle yayınlarsan
`electron/src/shared/utils/contactLinks.js`, `package.json`,
`electron/package.json`, `electron/electron-builder.config.mjs` ve
[MODIFICATIONS.md](MODIFICATIONS.md) içindeki adresleri güncelle.
