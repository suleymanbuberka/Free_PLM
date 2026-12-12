# -*- coding: utf-8 -*-
import os
import FreeCADGui
from PySide import QtGui, QtCore
from PLM_Core.core_db import PLMCoreDB
from PLM_Core.mod_01_proje import Mod01ProjeWidget
from PLM_Core.mod_02_girdiler import Mod02GirdilerWidget
from PLM_Core.mod_03_dfmea import Mod03DFMEAWidget
from PLM_Core.mod_04_dogrulama import Mod04DogrulamaWidget
from PLM_Core.mod_05_ciktilar_kc import Mod05CiktilarKCWidget
from PLM_Core.mod_06_eco import Mod06ECOWidget
from PLM_Core.mod_07_rapor import Mod07RaporWidget

APP_NAME = "Free_PLM"
APP_VERSION = "V1.0"

# Salt-Okunur modda devre disi birakilacak yazma/degistirme buton anahtar kelimeleri
WRITE_BUTTON_KEYWORDS = (
    "kaydet", "ekle", "sil", "onayla", "imzala", "yükle",
    "aktar", "uygula", "bağla", "kilitle", "hesapla"
)


class PLMMainWindow(QtGui.QMainWindow):
    def __init__(self, parent=None):
        super(PLMMainWindow, self).__init__(parent)
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION} - Ürün Yaşam Döngüsü Yönetimi")
        self.resize(1280, 800)
        self.db = None
        self.is_read_only = False
        self.current_lock_info = None
        self._build_ui()

    def _get_project_display_name(self, db, folder_path):
        fallback = os.path.basename(os.path.normpath(folder_path)) or folder_path
        try:
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT deger FROM project_meta WHERE kategori='Proje Kodu & Adı'")
            row = cursor.fetchone()
            conn.close()
            if row and row[0] and str(row[0]).strip():
                return str(row[0]).strip()
        except Exception:
            pass
        return fallback

    def _build_ui(self):
        central = QtGui.QWidget()
        self.setCentralWidget(central)
        main_layout = QtGui.QVBoxLayout(central)

        # 1. Ust Proje Dizin Secim Cubugu
        top_bar = QtGui.QHBoxLayout()

        lbl_vault = QtGui.QLabel("<b>Proje Dizini:</b>")
        self.txt_vault_path = QtGui.QLineEdit()
        self.txt_vault_path.setReadOnly(True)
        self.txt_vault_path.setPlaceholderText("Proje klasörü seçmek veya yeni proje oluşturmak için 'Proje Seç / Oluştur' butonuna tıklayın...")

        self.btn_select_vault = QtGui.QPushButton("Proje Seç / Oluştur")
        self.btn_select_vault.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold; padding: 5px 12px;")
        self.btn_select_vault.clicked.connect(self.select_or_create_vault)

        self.btn_open_folder = QtGui.QPushButton("Klasörü Aç")
        self.btn_open_folder.clicked.connect(self.open_vault_in_explorer)

        top_bar.addWidget(lbl_vault)
        top_bar.addWidget(self.txt_vault_path, 1)
        top_bar.addWidget(self.btn_select_vault)
        top_bar.addWidget(self.btn_open_folder)
        main_layout.addLayout(top_bar)

        # 2. NAS Oturum Kilidi / Erisim Durum Cubugu
        self.lock_bar_widget = QtGui.QFrame()
        self.lock_bar_widget.setFrameShape(QtGui.QFrame.StyledPanel)
        lock_bar = QtGui.QHBoxLayout(self.lock_bar_widget)
        lock_bar.setContentsMargins(10, 4, 10, 4)

        self.lbl_lock_status = QtGui.QLabel("Proje seçilmedi.")
        self.btn_refresh_lock = QtGui.QPushButton("Yenile / Yetki Al")
        self.btn_refresh_lock.clicked.connect(self.refresh_or_acquire_lock)

        self.btn_force_lock = QtGui.QPushButton("Kilidi Devral")
        self.btn_force_lock.setStyleSheet("background-color: #c62828; color: white; font-weight: bold;")
        self.btn_force_lock.clicked.connect(self.force_takeover_lock)
        self.btn_force_lock.setVisible(False)

        lock_bar.addWidget(self.lbl_lock_status, 1)
        lock_bar.addWidget(self.btn_refresh_lock)
        lock_bar.addWidget(self.btn_force_lock)
        self.lock_bar_widget.setVisible(False)
        main_layout.addWidget(self.lock_bar_widget)

        # 3. Moduler Sekmeler
        self.tabs = QtGui.QTabWidget()
        main_layout.addWidget(self.tabs)

        self.mod_01 = Mod01ProjeWidget(None)
        self.mod_02 = Mod02GirdilerWidget(None)
        self.mod_03 = Mod03DFMEAWidget(None)
        self.mod_04 = Mod04DogrulamaWidget(None)
        self.mod_05 = Mod05CiktilarKCWidget(None)
        self.mod_06 = Mod06ECOWidget(None, on_eco_applied_callback=self._on_eco_executed)
        self.mod_07 = Mod07RaporWidget(None)

        self.modules = [
            self.mod_01, self.mod_02, self.mod_03,
            self.mod_04, self.mod_05, self.mod_06, self.mod_07
        ]

        self.tabs.addTab(self.mod_01, "01 & 02 - Proje Künyesi ve Plan")
        self.tabs.addTab(self.mod_02, "03 - Tasarım Girdileri")
        self.tabs.addTab(self.mod_03, "04 - DFMEA Risk Matrisi")
        self.tabs.addTab(self.mod_04, "05 - Gözden Geçirme ve Doğrulama")
        self.tabs.addTab(self.mod_05, "06 - Tasarım Çıktıları")
        self.tabs.addTab(self.mod_06, "07 - Değişiklik Yönetimi (ECO)")
        self.tabs.addTab(self.mod_07, "08 - Proje Özeti ve Raporlama")

        self.tabs.currentChanged.connect(self._on_tab_changed)
        self.statusBar().showMessage(f"{APP_NAME} {APP_VERSION} Hazır. Başlamak için bir proje klasörü seçin.")

    def _apply_read_only_state(self, read_only):
        """Salt-Okunur modda tum sekmelerdeki yazma/degistirme butonlarini kilitler, goruntuleme/rapor butonlarini acik birakir."""
        self.is_read_only = read_only
        for mod in self.modules:
            for btn in mod.findChildren(QtGui.QPushButton):
                txt = btn.text().lower()
                is_write_btn = any(k in txt for k in WRITE_BUTTON_KEYWORDS)
                if is_write_btn:
                    btn.setEnabled(not read_only)

        self.lock_bar_widget.setVisible(self.db is not None)
        if not self.db:
            return

        if read_only:
            info = self.current_lock_info or {}
            u = info.get("user", "Bilinmiyor")
            h = info.get("host", "-")
            t = info.get("timestamp", "-")
            self.lock_bar_widget.setStyleSheet("background-color: #fff3e0; border: 1px solid #ef6c00; border-radius: 3px;")
            self.lbl_lock_status.setText(
                f"<b>SALT-OKUNUR MOD</b> — Düzenleyen: <b>{u}</b> ({h}) | Başlangıç: {t}"
            )
            self.lbl_lock_status.setStyleSheet("color: #bf360c; border: none;")
            self.btn_refresh_lock.setText("Yenile / Yetki Al")
            self.btn_force_lock.setVisible(True)
        else:
            info = self.current_lock_info or {}
            u = info.get("user", self.db.session_user)
            h = info.get("host", self.db.session_host)
            self.lock_bar_widget.setStyleSheet("background-color: #e8f5e9; border: 1px solid #2e7d32; border-radius: 3px;")
            self.lbl_lock_status.setText(
                f"<b>DÜZENLEME MODU (Kilit Sizde)</b> — Aktif Kullanıcı: <b>{u}</b> ({h})"
            )
            self.lbl_lock_status.setStyleSheet("color: #1b5e20; border: none;")
            self.btn_refresh_lock.setText("Verileri Yenile")
            self.btn_force_lock.setVisible(False)

    def _on_eco_executed(self):
        if self.db:
            self.mod_05.load_data()
            self.mod_07.refresh_dashboard()

    def _on_tab_changed(self, idx):
        if not self.db:
            return
        proj_name = self._get_project_display_name(self.db, self.db.root_path)
        mode_str = "SALT-OKUNUR" if self.is_read_only else "DÜZENLEME"
        self.statusBar().showMessage(f"Aktif Proje: {proj_name} ({mode_str})  |  {self.db.root_path}")

        if idx == 6:
            self.mod_07.refresh_dashboard()

    def load_vault(self, folder, force_lock=False):
        # Onceki projenin kilidini serbest birak
        if self.db and not self.is_read_only:
            self.db.release_lock()

        new_db = PLMCoreDB(folder)
        acquired, lock_info = new_db.acquire_lock(force=force_lock)
        read_only = not acquired

        self.db = new_db
        self.current_lock_info = lock_info
        self.db.initialize_project_structure(read_only=read_only)
        self.txt_vault_path.setText(folder)

        proj_name = self._get_project_display_name(self.db, folder)

        for mod in self.modules:
            mod.set_database(self.db)

        self._apply_read_only_state(read_only)

        mode_str = "SALT-OKUNUR" if read_only else "DÜZENLEME"
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION} - {proj_name}")
        self.statusBar().showMessage(f"Aktif Proje: {proj_name} ({mode_str})  |  {folder}")

        if read_only and not force_lock:
            u = lock_info.get("user", "Bilinmiyor")
            h = lock_info.get("host", "-")
            t = lock_info.get("timestamp", "-")
            QtGui.QMessageBox.information(
                self, "Salt-Okunur Mod",
                f"Bu proje şu an başka bir kullanıcı tarafından düzenleniyor.\n\n"
                f"Kullanıcı: {u} ({h})\nBaşlangıç: {t}\n\n"
                f"Veri çakışmasını önlemek için proje Salt-Okunur modda açıldı. "
                f"Diğer kullanıcı çıktığında 'Yenile / Yetki Al' butonuna basarak düzenlemeye geçebilirsiniz."
            )

    def refresh_or_acquire_lock(self):
        if not self.db:
            return
        self.load_vault(self.db.root_path, force_lock=False)

    def force_takeover_lock(self):
        if not self.db:
            return
        info = self.current_lock_info or {}
        u = info.get("user", "Bilinmiyor")
        h = info.get("host", "-")
        reply = QtGui.QMessageBox.question(
            self, "Kilidi Devral",
            f"Bu proje '{u}' ({h}) üzerinde kilitli görünüyor.\n\n"
            f"Diğer kullanıcının programı kapandığından eminseniz kilidi devralabilirsiniz. Devam edilsin mi?",
            QtGui.QMessageBox.Yes | QtGui.QMessageBox.No,
            QtGui.QMessageBox.No
        )
        if reply == QtGui.QMessageBox.Yes:
            self.load_vault(self.db.root_path, force_lock=True)

    def select_or_create_vault(self):
        folder = QtGui.QFileDialog.getExistingDirectory(
            self, f"{APP_NAME} - Proje Klasörü Seçin"
        )
        if not folder:
            return
        self.load_vault(folder)

    def open_vault_in_explorer(self):
        if self.db and os.path.exists(self.db.root_path):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(self.db.root_path))
        else:
            QtGui.QMessageBox.warning(self, "Uyarı", "Önce bir proje klasörü seçmelisiniz.")

    def closeEvent(self, event):
        """Pencere kapatildiginda aktif duzenleme kilidini otomatik serbest birakir."""
        if self.db and not self.is_read_only:
            self.db.release_lock()
        super(PLMMainWindow, self).closeEvent(event)


_plm_instance = None

def show_plm_manager():
    global _plm_instance
    if _plm_instance is not None:
        try:
            _plm_instance.close()
        except Exception:
            pass
    main_win = FreeCADGui.getMainWindow()
    _plm_instance = PLMMainWindow(main_win)
    _plm_instance.show()
    return _plm_instance