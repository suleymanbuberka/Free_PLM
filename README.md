# Free_PLM V1.0

![FreeCAD](https://img.shields.io/badge/FreeCAD-1.0%20%7C%201.1%20%7C%2026.3-blue)
![Python](https://img.shields.io/badge/Python-3.x-3776AB)
![Database](https://img.shields.io/badge/Database-SQLite3-003B57)
![License](https://img.shields.io/badge/License-MIT-green)

**Free_PLM V1.0**, FreeCAD ortamı için geliştirilmiş modüler, sunucu kurulumu gerektirmeyen ve şirket içi ortak ağ (NAS) uyumlu bir **Ürün Yaşam Döngüsü Yönetimi (PLM)** ve **Mühendislik Dosya Kasası (Vault)** uygulamasıdır.

AS9100 ve kurumsal PLM metodolojisi temel alınarak tasarlanan sistem; proje planlama, gereksinim yönetimi, DFMEA risk analizi, doğrulama kayıtları, CAD çıktı yönetimi, ECO değişiklik/revizyon kontrolü ve denetim raporlamasını tek bir arayüzde birleştirir.

---

## Öne Çıkan Özellikler

* **8 Standart Klasörlü Taşınabilir Kasa (Vault):** Her proje kendi klasöründe gömülü SQLite veritabanı (`.plm_vault_v1.db`) ve standart 8 alt klasörle izole olarak saklanır.
* **Çok Kullanıcılı NAS Oturum Kilidi:** Şirket içi yerel ağ paylaşımlarında `.plm_lock.json` mekanizması ile ilk kullanıcıya **Düzenleme Modu**, eşzamanlı bağlanan diğer kullanıcılara **Salt-Okunur Mod** sunarak veri çakışmasını (overwrite) önler.
* **Kriptografik Dosya Mühürleme:** Kasaya alınan tüm mühendislik dosyaları (STEP, PDF, DXF, BOM, test raporları) SHA-256 özeti ile mühürlenir ve işletim sistemi düzeyinde salt-okunur kilitlenir.
* **Hibrit Dosya Adlandırma ve Anlık Arama:** Tasarım çıktıları `DokümanNo_Revizyon_ParçaAdı.uzantı` formatında (ör. `STP-AVX-001_RevA_Ana_Govde.step`) otomatik adlandırılır ve tablo içi anlık arama ile filtrelenir.
* **Otomatik ECO ve Revizyon Arşivi:** Mühendislik Değişiklik Emri (ECO) uygulandığında mevcut revizyon salt-okunur olarak arşiv klasörüne alınır ve revizyon bir üst seviyeye (`Rev A → Rev B → Rev C`) yükseltilir.
* **Kurumsal Raporlama:**
  * Vektör SVG grafikli, kilometre taşlı (◆) **Proje Zaman Çizelgesi (PDF/HTML)**
  * Otomatik sütun genişlikli 2 sekmeli **Proje Zaman Çizelgesi (Excel)**
  * Sayfa korumalı 7 sekmeli **Tasarım Dosyası (Excel)** ve **Proje Özet Raporu (PDF/HTML)**
* **Sıfır Harici Bağımlılık:** Yalnızca Python standart kütüphaneleri ve FreeCAD/PySide arayüzü kullanılır; ek `pip` kurulumu gerektirmez.

---

## Modüler Yapı

| Modül | Dosya | İşlev |
| :--- | :--- | :--- |
| **Çekirdek** | `core_db.py` | SQLite şeması, 8 klasörlü kasa, SHA-256 mühürleme, NAS oturum kilidi |
| **Ana Arayüz** | `main_ui.py` | 7 sekmeli ana pencere, Salt-Okunur/Düzenleme mod yönetimi |
| **01 & 02** | `mod_01_proje.py` | Proje künyesi, dijital onay, zaman çizelgesi, SVG Gantt ve Excel çıktısı |
| **03** | `mod_02_girdiler.py` | Tasarım girdileri, gereksinim ve emniyet kritik girdi takibi |
| **04** | `mod_03_dfmea.py` | DFMEA risk matrisi ve otomatik RÖS (RPN) hesaplama |
| **05** | `mod_04_dogrulama.py` | PDR/CDR gözden geçirme, FEM/Termal analiz ve test kanıtları |
| **06** | `mod_05_ciktilar_kc.py` | CAD/STEP/PDF/BOM çıktıları, 3D parça aktarımı, Kritik Kalem (CI/KC) |
| **07** | `mod_06_eco.py` | Değişiklik yönetimi (ECO), revizyon yükseltme ve arşivleme |
| **08** | `mod_07_rapor.py` | Canlı proje özeti, 7 sekmeli kilitli Excel ve HTML/PDF özet raporu |

---

## Kurulum (3 Adım)

1. Bu depoyu indirin veya klonlayın:
   ```bash
   git clone https://github.com/KULLANICI_ADINIZ/Free_PLM.git
   ```
2. `PLM_Core` klasörünü ve `PLM_Baslat.FCMacro` dosyasını FreeCAD **Makro** dizinine kopyalayın.
   * *Windows varsayılan yolu:* `C:\Users\<KullanıcıAdı>\AppData\Roaming\FreeCAD\Macro\`
3. FreeCAD'i açın, **Makro → Makrolar...** menüsünden `PLM_Baslat.FCMacro` dosyasını seçip **Çalıştır** butonuna tıklayın.

---

## Hızlı Başlangıç

1. Üst çubuktaki **Proje Seç / Oluştur** butonuna tıklayın.
2. Boş bir klasör seçtiğinizde sistem 8 standart klasörü ve varsayılan proje şablonunu otomatik oluşturur.
3. Mevcut bir proje klasörünü (yerel disk veya şirket içi NAS) seçtiğinizde proje **Düzenleme Modu**nda açılır; başka bir kullanıcı aktifse otomatik olarak **Salt-Okunur Mod** devreye girer.

---

## Teknik Dokümantasyon

Sistemin mimari detayları, veritabanı şeması, NAS kilitleme protokolü ve ECO iş akışı için teknik dokümanı inceleyebilirsiniz:

* [Free_PLM V1.0 Teknik Mimari ve Sistem Dokümantasyonu](docs/Free_PLM_V1_Teknik_Dokuman.pdf)

---

## Lisans

Bu proje **MIT Lisansı** ile lisanslanmıştır. Ayrıntılar için `LICENSE` dosyasına bakabilirsiniz.
