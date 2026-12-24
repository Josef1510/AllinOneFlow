# AllinOneFlow güncellemeleri

AllinOneFlow ücretsizdir. Tüm özellikler ve tüm güncellemeler sınırsız olarak
ücretsizdir. Uygulamanın güncelleme adresi:

`https://github.com/Josef1510/AllinOneFlow`

## 1. Otomatik güncelleme (açık)

Kurulu uygulama kendi kendini günceller:

1. Açılışta ve belirli aralıklarla `Josef1510/AllinOneFlow` deposunun
   en son sürümüne (Release) bakar.
2. Yeni sürüm varsa arka planda indirir ve doğrular.
3. Kullanıcı uygulamayı kapatınca yeni sürüm kurulur.

Kullanıcının bir şey yapması gerekmez. Bu akış sadece GitHub'a yüklenen
**yeni sürüm paketleri** (kurulum dosyaları) ile çalışır. Kaynak zip'i
güncellemez.

Ayarlar > Güncellemeler sayfasından güncelleme kanalı seçilebilir:

- **Stable:** `vX.Y.Z` etiketli sürümler.
- **Beta:** `vX.Y.Z-beta.N` etiketli ön sürümler.

## 2. Yeni sürüm nasıl yayınlanır?

Depo: `https://github.com/Josef1510/AllinOneFlow` (herkese açık olmalı,
GitHub Actions açık olmalı).

1. Sürüm numarasını `package.json` içinde artır (örn. `1.0.0` → `1.0.1`) ve
   değişikliği `main` dalına gönder.
2. Sürüm etiketini at ve gönder:
   ```
   git tag v1.0.1
   git push origin v1.0.1
   ```
3. `Electron desktop release` iş akışı paketleri derler ve bir **taslak**
   (draft) Release oluşturur. Bu aşamada Release yayınlanmaz.
4. GitHub → Actions → **Electron desktop release** → **Run workflow**:
   - `release_tag`: `v1.0.1`
   - `publish`: işaretli (true)
   - `allow_unsigned`: kod imzalama sertifikan yoksa işaretli (true)
5. Yayınlanan Release'i kurulu tüm uygulamalar bulur ve otomatik günceller.

Notlar:

- İlk dağıtılan kurulum dosyası hangi depo adresiyle derlendiyse, güncelleme
  için o adrese bakar. Adres bu depoya ayarlıdır; sonradan değiştirilirse eski
  kurulumlar yeni adresi görmez.
- Windows'ta imzasız kurulum dosyası için SmartScreen uyarısı çıkabilir.
  Güncelleme dosyası indirildikten sonra checksum ile doğrulanır.
- Beta etiketi: `v1.0.1-beta.1` gibi bir etiket ön sürüm (prerelease) oluşturur
  ve `latest` olmaz.
- macOS arm64 paketi GitHub'ın arm64 mac runner'ında derlenir. Bu runner'da
  yoğunluk olursa iş "not acquired by Runner" hatasıyla düşebilir. Bu durumda
  başarısız işi yeniden çalıştır (Re-run failed jobs); diğer paketler önbellekte
  kalır.

## 3. Elle güncelleme (kaynak zip kullanıyorsan)

Yeni bir `AllinOneFlow-source.zip` aldığında:

1. Eski klasördeki `node_modules` ve `.venv` klasörlerini sakla (yeniden indirme
   olmasın).
2. Yeni zip'i ayrı bir klasöre aç.
3. Yeni klasörde `BASLAT.cmd` dosyasını çalıştır; eksik paketleri kendisi kurar.

## 4. Upstream (VoiceStudio) güncellemelerini alma

VoiceStudio zamanla yeni motor ve özellikler ekliyor. Bu değişiklikleri almak
için iki yol var:

- **Önerilen:** Yeni upstream sürümünü indir, AllinOneFlow'daki değişiklikleri
  (`MODIFICATIONS.md` listesi) tekrar uygula.
- **Git ile:** Kaynak kodu git deposu olarak tutuyorsan upstream'i uzak depo
  olarak ekle ve `git merge` ile birleştir. Çakışmalarda `MODIFICATIONS.md`
  listesine bak.

`.github/workflows/upstream-sync.yml` iş akışı her pazartesi upstream
(VoiceStudio) deposuna bakar. Yeni bir sürüm çıkınca bir takip konusu (issue)
açar: sürüm notları, karşılaştırma bağlantısı ve birleştirme kontrol listesi.
Bu iş akışı kodu kendi başına değiştirmez.

Bu çatalda yapılan tüm değişiklikler `MODIFICATIONS.md` dosyasında listelidir.

## 5. Destek ve iletişim

- Instagram: https://www.instagram.com/josef_1510
- Telegram: https://t.me/josef_1510

Uygulama içindeki yıldız (GitHub) düğmesi ve kaynak bağlantıları
`Josef1510/AllinOneFlow` deposuna gider. Bağış bölümü kaldırılmıştır.

## 6. Yayınlanan sürüm

- Sürüm: `v0.6.1` (en son sürüm, taslak değil)
- Adres: https://github.com/Josef1510/AllinOneFlow/releases/latest
- Yayın tarihi: 24 Aralık 2026
- Paketler: Windows x64 ve ARM64 kurulum dosyaları, macOS Intel ve ARM64 DMG
  ve ZIP dosyaları, Linux AppImage ve DEB dosyaları, güncelleme akış dosyaları
  (`electron-stable-*.yml`) ve `SHA256SUMS.txt`.
- Güncelleme akışı: `https://github.com/Josef1510/AllinOneFlow/releases/latest/download/electron-stable-win32-x64.yml`
  adresi `v0.6.1` sürümüne yönlenir.
