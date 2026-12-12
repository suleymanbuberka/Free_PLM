# -*- coding: utf-8 -*-
import os
import sys
import json
import socket
import getpass
import ctypes
import sqlite3
import hashlib
import shutil
import stat
from datetime import datetime

class PLMCoreDB:
    FOLDERS = [
        "01_Proje_Plani_ve_Onaylar",
        "02_Tasarim_Girdileri_Sartnameler",
        "03_DFMEA_ve_Risk_Yonetimi",
        "04_Gozden_Gecirme_ve_Analizler",
        "05_Prototip_ve_Test_Raporlari",
        "06_Tasarim_Ciktilari_CAD_STEP_PDF_BOM",
        "07_ECO_Degisiklik_ve_Arsiv",
        "08_Rapor_ve_Denetim_Ciktilari"
    ]

    def __init__(self, project_root_path):
        self.root_path = project_root_path
        self.db_path = os.path.join(self.root_path, ".plm_vault_v1.db")
        self.lock_path = os.path.join(self.root_path, ".plm_lock.json")
        self.session_user = getpass.getuser()
        self.session_host = socket.gethostname()
        self.session_pid = os.getpid()

        old_db_path = os.path.join(self.root_path, "plm_vault_v1.db")
        if os.path.exists(old_db_path):
            if not os.path.exists(self.db_path):
                try:
                    os.rename(old_db_path, self.db_path)
                except Exception:
                    shutil.copy2(old_db_path, self.db_path)
            else:
                self._set_hidden_attribute(old_db_path)

    @staticmethod
    def _set_hidden_attribute(filepath):
        if os.name == 'nt' and os.path.exists(filepath):
            FILE_ATTRIBUTE_HIDDEN = 0x02
            try:
                ctypes.windll.kernel32.SetFileAttributesW(str(filepath), FILE_ATTRIBUTE_HIDDEN)
            except Exception:
                pass

    # --- YEREL AG / NAS OTURUM KILIDI (SESSION LOCK) ---
    def get_lock_info(self):
        """Mevcut kilit dosyasini okur, yoksa None dondurur."""
        if not os.path.exists(self.lock_path):
            return None
        try:
            with open(self.lock_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return None

    def _is_own_lock(self, lock_info):
        if not lock_info:
            return False
        return (
            lock_info.get("user") == self.session_user and
            lock_info.get("host") == self.session_host and
            lock_info.get("pid") == self.session_pid
        )

    def acquire_lock(self, force=False):
        """Proje duzenleme kilidini almaya calisir. Donus: (basarili_mi, kilit_bilgisi)."""
        if not os.path.exists(self.root_path):
            os.makedirs(self.root_path)

        existing = self.get_lock_info()
        if existing and not self._is_own_lock(existing) and not force:
            return False, existing

        new_lock = {
            "user": self.session_user,
            "host": self.session_host,
            "pid": self.session_pid,
            "timestamp": datetime.now().strftime("%d.%m.%Y %H:%M")
        }
        try:
            if os.path.exists(self.lock_path):
                try:
                    os.chmod(self.lock_path, stat.S_IWRITE)
                except Exception:
                    pass
            with open(self.lock_path, "w", encoding="utf-8") as f:
                json.dump(new_lock, f, ensure_ascii=False, indent=2)
            self._set_hidden_attribute(self.lock_path)
            return True, new_lock
        except Exception:
            return False, existing or new_lock

    def release_lock(self):
        """Sadece bu oturuma ait kilidi serbest birakir."""
        existing = self.get_lock_info()
        if existing and self._is_own_lock(existing):
            try:
                os.chmod(self.lock_path, stat.S_IWRITE)
                os.remove(self.lock_path)
            except Exception:
                pass

    def initialize_project_structure(self, read_only=False):
        if read_only and os.path.exists(self.db_path):
            return True

        if not os.path.exists(self.root_path):
            os.makedirs(self.root_path)

        for folder in self.FOLDERS:
            f_path = os.path.join(self.root_path, folder)
            if not os.path.exists(f_path):
                os.makedirs(f_path)

        self._create_tables()
        self._migrate_tables()
        self._insert_default_data_if_empty()
        self._set_hidden_attribute(self.db_path)
        return True

    def get_connection(self):
        conn = sqlite3.connect(self.db_path, timeout=15.0)
        try:
            conn.execute("PRAGMA busy_timeout = 15000;")
            conn.execute("PRAGMA journal_mode = DELETE;")
        except Exception:
            pass
        return conn

    def _create_tables(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS project_meta (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kategori TEXT UNIQUE,
                deger TEXT,
                sorumlu_birim TEXT,
                son_guncelleme TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS design_plan (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asama_no TEXT,
                tur TEXT DEFAULT 'Görev',
                gorev_adi TEXT,
                sorumlu TEXT,
                baslangic_tarihi TEXT DEFAULT '',
                hedef_tarih TEXT,
                ilerleme INTEGER DEFAULT 0,
                kontrol_kapisi TEXT,
                durum TEXT,
                kanit_dosya TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS requirements (
                req_id TEXT PRIMARY KEY,
                kategori TEXT,
                tanim TEXT,
                dogrulama_yontemi TEXT,
                kabul_kriteri TEXT,
                kritiklik_etkisi TEXT,
                durum TEXT,
                kanit_dosya TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dfmea (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                parca_islev TEXT,
                hata_turu TEXT,
                hata_etkisi TEXT,
                siddet INTEGER,
                olasi_neden TEXT,
                olasilik INTEGER,
                mevcut_kontrol TEXT,
                kesfedilebilirlik INTEGER,
                rpn INTEGER,
                onerilen_aksiyon TEXT,
                sorumlu TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS reviews_verifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                inceleme_tipi TEXT,
                kriter_kapsam TEXT,
                sorumlu_muhendis TEXT,
                kanit_dokuman_no TEXT,
                dosya_yolu TEXT,
                sha256_hash TEXT,
                tamamlanma_tarihi TEXT,
                onay_durumu TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS design_outputs (
                dokuman_no TEXT PRIMARY KEY,
                tur TEXT,
                parca_adi TEXT,
                kritik_kalem_ci TEXT,
                temel_karakteristik_kc TEXT,
                revizyon TEXT,
                onay_durumu TEXT,
                kaynak_cad_yazilimi TEXT,
                dosya_yolu TEXT,
                sha256_hash TEXT,
                eklenme_tarihi TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS eco_tracking (
                eco_no TEXT PRIMARY KEY,
                etkilenen_dokuman TEXT,
                eski_yeni_rev TEXT,
                degisiklik_nedeni TEXT,
                etki_analizi TEXT,
                onaylayan TEXT,
                tarih TEXT,
                durum TEXT
            )
        """)

        conn.commit()
        conn.close()

    def _migrate_tables(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("PRAGMA table_info(design_plan)")
        cols = [row[1] for row in cursor.fetchall()]

        if "tur" not in cols:
            cursor.execute("ALTER TABLE design_plan ADD COLUMN tur TEXT DEFAULT 'Görev'")
            cursor.execute("""
                UPDATE design_plan SET tur='◆ Kilometre Taşı'
                WHERE gorev_adi LIKE '%PDR%' OR gorev_adi LIKE '%CDR%' OR gorev_adi LIKE '%FAI%'
            """)
        if "baslangic_tarihi" not in cols:
            cursor.execute("ALTER TABLE design_plan ADD COLUMN baslangic_tarihi TEXT DEFAULT ''")
        if "ilerleme" not in cols:
            cursor.execute("ALTER TABLE design_plan ADD COLUMN ilerleme INTEGER DEFAULT 0")
            cursor.execute("UPDATE design_plan SET ilerleme=100 WHERE durum='Tamamlandı'")
            cursor.execute("UPDATE design_plan SET ilerleme=50 WHERE durum='Devam Ediyor'")

        conn.commit()
        conn.close()

    def _insert_default_data_if_empty(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM project_meta")
        if cursor.fetchone()[0] == 0:
            now = datetime.now().strftime("%d.%m.%Y %H:%M")
            default_meta = [
                ("Proje Kodu & Adı", "PRJ-2026-001 / Yeni Mühendislik Projesi", "Sistem Tasarım Mühendisliği", now),
                ("Müşteri / Program", "İç Proje / Müşteri Programı", "Proje Yönetimi", now),
                ("Proje Yöneticisi", "İlgili Kişi", "Proje Yönetim Ofisi", now),
                ("Mekanik Lideri", "İlgili Kişi", "Mekanik Tasarım Bşk.", now),
                ("Kalite Güvence Lideri", "İlgili Kişi", "Kalite Güvence Bşk.", now),
                ("Ana CAD Yazılımı", "Harici CAD + FreeCAD STEP Kontrol", "Tasarım Ekibi", now),
                ("Mevcut Revizyon", "Rev 00 (İlk Yayın)", "Konfigürasyon Yönetimi", now),
                ("Başlangıç & Bitiş", "15.01.2026 - 30.11.2026", "Proje Yönetimi", now),
                ("ONAY: Tasarım Mühendisi", "BEKLİYOR", "Mekanik Tasarım", now),
                ("ONAY: Kalite Güvence", "BEKLİYOR", "Kalite Güvence", now),
                ("ONAY: Proje Sponsoru", "BEKLİYOR", "Üst Yönetim", now)
            ]
            cursor.executemany(
                "INSERT INTO project_meta (kategori, deger, sorumlu_birim, son_guncelleme) VALUES (?, ?, ?, ?)",
                default_meta
            )

        cursor.execute("SELECT COUNT(*) FROM design_plan")
        if cursor.fetchone()[0] == 0:
            default_plan = [
                ("1.0", "Görev", "Gereksinim Yönetimi & Girdilerin Belirlenmesi", "İlgili Kişi", "15.01.2026", "01.02.2026", 100, "Girdi Onay Toplantısı", "Tamamlandı", ""),
                ("2.0", "Görev", "Kavramsal Tasarım & Mimari Seçimi", "İlgili Kişi", "02.02.2026", "28.02.2026", 100, "İç Gözden Geçirme", "Tamamlandı", ""),
                ("3.0", "◆ Kilometre Taşı", "Ön Tasarım Gözden Geçirme (PDR)", "İlgili Kişi", "15.03.2026", "15.03.2026", 50, "PDR Onayı (Gate 1)", "Devam Ediyor", ""),
                ("4.0", "Görev", "Detay Tasarım, DFMEA & Analizler (FEM/Termal)", "İlgili Kişi", "16.03.2026", "30.05.2026", 0, "Analiz Rapor Onayları", "Başlamadı", ""),
                ("5.0", "◆ Kilometre Taşı", "Kritik Tasarım Gözden Geçirme (CDR)", "İlgili Kişi", "15.06.2026", "15.06.2026", 0, "CDR Onayı (Tasarım Dondurma)", "Başlamadı", ""),
                ("6.0", "Görev", "Prototip İmalatı & Test Hazırlıkları", "İlgili Kişi", "16.06.2026", "01.09.2026", 0, "Test Hazırlık Onayı (TRR)", "Başlamadı", ""),
                ("7.0", "Görev", "Çevresel Testler & Geçerli Kılma (Validation)", "İlgili Kişi", "02.09.2026", "15.10.2026", 0, "Test Raporu Onayı", "Başlamadı", ""),
                ("8.0", "◆ Kilometre Taşı", "Seri Üretim Çıktılarının Yayınlanması (FAI)", "İlgili Kişi", "30.11.2026", "30.11.2026", 0, "İlk Numune Onayı (AS9102)", "Başlamadı", "")
            ]
            cursor.executemany(
                """INSERT INTO design_plan
                (asama_no, tur, gorev_adi, sorumlu, baslangic_tarihi, hedef_tarih, ilerleme, kontrol_kapisi, durum, kanit_dosya)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                default_plan
            )

        cursor.execute("SELECT COUNT(*) FROM requirements")
        if cursor.fetchone()[0] == 0:
            default_reqs = [
                ("REQ-001", "Mekanik / Yapısal", "Gövde titreşim ve şok yüklerine karşı deformasyon göstermemelidir.", "Analiz (FEM) & Test", "Maksimum gerilme akma sınırının %70'inin altında olmalı", "Evet (Emniyet Kritik)", "Doğrulandı", ""),
                ("REQ-002", "Çevresel / Sızdırmazlık", "Sistem IP65 toz ve su sızdırmazlık standardını sağlamalıdır.", "Test", "IP65 testinde iç hacme su girişi olmamalı", "Hayır", "Devam Ediyor", ""),
                ("REQ-003", "Termal", "Çalışma sıcaklığı (-20°C ile +60°C) aralığında bileşenler aşırı ısınmamalıdır.", "Analiz (Termal)", "Kritik bileşen yüzey sıcaklığı < 85°C", "Evet (Emniyet Kritik)", "Açık", "")
            ]
            cursor.executemany(
                "INSERT INTO requirements (req_id, kategori, tanim, dogrulama_yontemi, kabul_kriteri, kritiklik_etkisi, durum, kanit_dosya) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                default_reqs
            )

        cursor.execute("SELECT COUNT(*) FROM dfmea")
        if cursor.fetchone()[0] == 0:
            default_dfmea = [
                ("Ana Gövde / Kapak Birleşimi", "Conta ezilmesi / Sızdırmazlık kaybı", "İç elektronik birimlerin sıvı temasıyla arızalanması", 8, "Yetersiz sıkma torku veya kanal tolerans hatası", 4, "Tork anahtarı ile montaj + O-Ring kanal kontrolü", 3, 96, "Montaj talimatına tork sıralaması ve kontrol adımı eklenecek", "İlgili Kişi"),
                ("Montaj Bağlantı Kulakları", "Titreşim altında cıvata gevşemesi", "Gövdenin şasiden ayrılması / mekanik hasar", 9, "Dinamik yük altında ön gerilme kaybı", 3, "Titreşim analizi ve diş kilitleyici kullanımı", 4, 108, "Nord-Lock pul veya orta mukavemetli threadlocker zorunlu tutulacak", "İlgili Kişi")
            ]
            cursor.executemany(
                "INSERT INTO dfmea (parca_islev, hata_turu, hata_etkisi, siddet, olasi_neden, olasilik, mevcut_kontrol, kesfedilebilirlik, rpn, onerilen_aksiyon, sorumlu) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                default_dfmea
            )

        cursor.execute("SELECT COUNT(*) FROM reviews_verifications")
        if cursor.fetchone()[0] == 0:
            now_str = datetime.now().strftime("%d.%m.%Y")
            default_revs = [
                ("Ön Tasarım Gözden Geçirme (PDR)", "Kavramsal mimari ve gereksinim uyumluluk incelemesi", "İlgili Kişi", "RPT-PDR-001", "", "", now_str, "Onaylandı"),
                ("Yapısal Analiz (FEM)", "Statik ve rastgele titreşim yükleri altında mukavemet doğrulaması", "İlgili Kişi", "RPT-FEM-001", "", "", now_str, "İncelemede")
            ]
            cursor.executemany(
                "INSERT INTO reviews_verifications (inceleme_tipi, kriter_kapsam, sorumlu_muhendis, kanit_dokuman_no, dosya_yolu, sha256_hash, tamamlanma_tarihi, onay_durumu) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                default_revs
            )

        conn.commit()
        conn.close()

    @staticmethod
    def calculate_sha256(filepath):
        sha256_hash = hashlib.sha256()
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def vault_checkin_file(self, source_file_path, target_folder_index, new_filename=None, lock_readonly=True):
        if not os.path.exists(source_file_path):
            raise FileNotFoundError(f"Kaynak dosya bulunamadı: {source_file_path}")

        target_dir = os.path.join(self.root_path, self.FOLDERS[target_folder_index])
        if not new_filename:
            new_filename = os.path.basename(source_file_path)

        dest_path = os.path.join(target_dir, new_filename)

        if os.path.exists(dest_path):
            os.chmod(dest_path, stat.S_IWRITE)

        shutil.copy2(source_file_path, dest_path)
        file_hash = self.calculate_sha256(dest_path)

        if lock_readonly:
            os.chmod(dest_path, stat.S_IREAD)

        rel_path = os.path.relpath(dest_path, self.root_path)
        return rel_path, file_hash