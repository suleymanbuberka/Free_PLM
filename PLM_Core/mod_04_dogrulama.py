# -*- coding: utf-8 -*-
import os
from datetime import datetime
from PySide import QtGui, QtCore

class Mod04DogrulamaWidget(QtGui.QWidget):
    def __init__(self, db_manager, parent=None):
        super(Mod04DogrulamaWidget, self).__init__(parent)
        self.db = db_manager
        self._build_ui()

    def set_database(self, db_manager):
        self.db = db_manager
        self._seed_defaults()
        self.load_data()

    def _seed_defaults(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM reviews_verifications")
        if cursor.fetchone()[0] == 0:
            defaults = [
                ("PDR - Ön Tasarım Gözden Geçirme", "Tüm tasarım girdilerinin karşılanabilirliğinin incelenmesi", "Ahmet Yılmaz", "RPR-PDR-2026-01", "", "", "15.03.2026", "Onaylandı"),
                ("Yapısal FEM Analizi (Verification)", "20G Şok altında Von-Mises gerilmelerinin akma sınırının altında kalması", "Canan Demir", "ANSYS-FEM-RPR-02", "", "", "10.04.2026", "Onaylandı"),
                ("Termal CFD Analizi (Verification)", "+71°C ortamda bileşen sıcaklıklarının < 100°C kalması", "Canan Demir", "ANSYS-CFD-RPR-03", "", "", "20.04.2026", "Devam Ediyor"),
                ("CDR - Kritik Tasarım Gözden Geçirme", "Üretim çizimlerinin ve DFMEA'nın dondurulması", "Tüm Ekip", "RPR-CDR-2026-01", "", "", "15.06.2026", "Beklemede"),
                ("Çevresel Titreşim Testi (Validation)", "Prototip kasasının sarsıntı tablasında fiili testi", "Test Müh. / Kalite", "TST-MIL810-RPR-01", "", "", "15.10.2026", "Beklemede")
            ]
            cursor.executemany(
                """INSERT INTO reviews_verifications 
                (inceleme_tipi, kriter_kapsam, sorumlu_muhendis, kanit_dokuman_no, dosya_yolu, sha256_hash, tamamlanma_tarihi, onay_durumu) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                defaults
            )
            conn.commit()
        conn.close()

    def _build_ui(self):
        main_layout = QtGui.QVBoxLayout(self)

        grp = QtGui.QGroupBox("05 - Tasarım Gözden Geçirme, Analiz (Verification) ve Test (Validation) Kayıtları")
        lyt = QtGui.QVBoxLayout(grp)

        lbl_info = QtGui.QLabel(
            "<i>Not: Analiz ve Gözden Geçirme (PDR/CDR/FEM) dosyaları otomatik olarak '04_Gozden_Gecirme_ve_Analizler' klasörüne, "
            "Prototip/Validation Test raporları ise '05_Prototip_ve_Test_Raporlari' klasörüne SHA-256 mührüyle kilitlenir.</i>"
        )
        lyt.addWidget(lbl_info)

        self.tbl_rev = QtGui.QTableWidget(0, 8)
        self.tbl_rev.setHorizontalHeaderLabels([
            "Kontrol / İnceleme Tipi", "Kriter / Kapsam", "Sorumlu Mühendis",
            "Kanıt Doküman No", "Tarih", "Onay Durumu", "Kasa Dosya Yolu", "SHA-256 Dijital Mühür"
        ])
        self.tbl_rev.horizontalHeader().setStretchLastSection(True)
        self.tbl_rev.setColumnWidth(0, 210)
        self.tbl_rev.setColumnWidth(1, 250)
        self.tbl_rev.setColumnWidth(2, 120)
        self.tbl_rev.setColumnWidth(3, 130)
        self.tbl_rev.setColumnWidth(4, 90)
        self.tbl_rev.setColumnWidth(5, 110)
        self.tbl_rev.setColumnWidth(6, 180)
        lyt.addWidget(self.tbl_rev)

        btn_layout = QtGui.QHBoxLayout()
        self.btn_add = QtGui.QPushButton("+ Yeni Doğrulama / Test Satırı Ekle")
        self.btn_add.clicked.connect(self.add_row)

        self.btn_del = QtGui.QPushButton("- Seçili Satırı Sil")
        self.btn_del.clicked.connect(self.delete_row)

        self.btn_save = QtGui.QPushButton("Tabloyu Kaydet")
        self.btn_save.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold;")
        self.btn_save.clicked.connect(self.save_data)

        self.btn_attach = QtGui.QPushButton("Rapor / Kanıt Yükle ve Mühürle")
        self.btn_attach.clicked.connect(self.attach_report)

        self.btn_open = QtGui.QPushButton("Raporu Aç")
        self.btn_open.clicked.connect(self.open_report)

        self.btn_verify_hash = QtGui.QPushButton("Dosya Bütünlüğünü (SHA-256) Denetle")
        self.btn_verify_hash.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold;")
        self.btn_verify_hash.clicked.connect(self.verify_all_hashes)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_del)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_attach)
        btn_layout.addWidget(self.btn_open)
        btn_layout.addWidget(self.btn_verify_hash)
        btn_layout.addStretch()
        lyt.addLayout(btn_layout)

        main_layout.addWidget(grp)

    def _populate_row(self, r_idx, row_data):
        tip, kriter, sorumlu, dok_no, yol, sha, tarih, durum = row_data

        cmb_tip = QtGui.QComboBox()
        cmb_tip.setEditable(True)
        cmb_tip.addItems([
            "PDR - Ön Tasarım Gözden Geçirme",
            "CDR - Kritik Tasarım Gözden Geçirme",
            "Yapısal FEM Analizi (Verification)",
            "Termal CFD Analizi (Verification)",
            "Tolerans Analizi (Verification)",
            "Çevresel Titreşim Testi (Validation)",
            "Sıcaklık / İklimlendirme Testi (Validation)",
            "IP Sızdırmazlık Testi (Validation)",
            "EMC / EMI Testi (Validation)",
            "FAI - İlk Numune Muayene (AS9102)"
        ])
        cmb_tip.setEditText(str(tip))
        self.tbl_rev.setCellWidget(r_idx, 0, cmb_tip)

        self.tbl_rev.setItem(r_idx, 1, QtGui.QTableWidgetItem(str(kriter)))
        self.tbl_rev.setItem(r_idx, 2, QtGui.QTableWidgetItem(str(sorumlu)))
        self.tbl_rev.setItem(r_idx, 3, QtGui.QTableWidgetItem(str(dok_no)))
        self.tbl_rev.setItem(r_idx, 4, QtGui.QTableWidgetItem(str(tarih)))

        cmb_durum = QtGui.QComboBox()
        cmb_durum.addItems(["Beklemede", "Devam Ediyor", "Onaylandı", "Şartlı Onay", "Reddedildi"])
        idx = cmb_durum.findText(str(durum))
        if idx >= 0:
            cmb_durum.setCurrentIndex(idx)
        self.tbl_rev.setCellWidget(r_idx, 5, cmb_durum)

        item_yol = QtGui.QTableWidgetItem(str(yol) if yol else "")
        item_yol.setFlags(item_yol.flags() ^ QtCore.Qt.ItemIsEditable)
        self.tbl_rev.setItem(r_idx, 6, item_yol)

        item_sha = QtGui.QTableWidgetItem(str(sha) if sha else "")
        item_sha.setFlags(item_sha.flags() ^ QtCore.Qt.ItemIsEditable)
        self.tbl_rev.setItem(r_idx, 7, item_sha)

        if str(durum) == "Onaylandı":
            self.tbl_rev.item(r_idx, 3).setBackground(QtGui.QColor("#c8e6c9"))

    def load_data(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT inceleme_tipi, kriter_kapsam, sorumlu_muhendis, kanit_dokuman_no, dosya_yolu, sha256_hash, tamamlanma_tarihi, onay_durumu FROM reviews_verifications ORDER BY id")
        rows = cursor.fetchall()
        self.tbl_rev.setRowCount(0)
        for r_idx, row in enumerate(rows):
            self.tbl_rev.insertRow(r_idx)
            self._populate_row(r_idx, row)
        conn.close()

    def add_row(self):
        r = self.tbl_rev.rowCount()
        self.tbl_rev.insertRow(r)
        now_str = datetime.now().strftime("%d.%m.%Y")
        self._populate_row(r, ("Yapısal FEM Analizi (Verification)", "Kabul kriteri...", "Analiz Müh.", f"RPR-2026-{r+1:02d}", "", "", now_str, "Beklemede"))

    def delete_row(self):
        r = self.tbl_rev.currentRow()
        if r >= 0:
            self.tbl_rev.removeRow(r)

    def save_data(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM reviews_verifications")
        for r in range(self.tbl_rev.rowCount()):
            tip = self.tbl_rev.cellWidget(r, 0).currentText()
            kriter = self.tbl_rev.item(r, 1).text() if self.tbl_rev.item(r, 1) else ""
            sorumlu = self.tbl_rev.item(r, 2).text() if self.tbl_rev.item(r, 2) else ""
            dok_no = self.tbl_rev.item(r, 3).text() if self.tbl_rev.item(r, 3) else ""
            tarih = self.tbl_rev.item(r, 4).text() if self.tbl_rev.item(r, 4) else ""
            durum = self.tbl_rev.cellWidget(r, 5).currentText()
            yol = self.tbl_rev.item(r, 6).text() if self.tbl_rev.item(r, 6) else ""
            sha = self.tbl_rev.item(r, 7).text() if self.tbl_rev.item(r, 7) else ""

            cursor.execute(
                """INSERT INTO reviews_verifications 
                (inceleme_tipi, kriter_kapsam, sorumlu_muhendis, kanit_dokuman_no, dosya_yolu, sha256_hash, tamamlanma_tarihi, onay_durumu) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (tip, kriter, sorumlu, dok_no, yol, sha, tarih, durum)
            )
        conn.commit()
        conn.close()
        self.load_data()
        QtGui.QMessageBox.information(self, "Kaydedildi", "Doğrulama ve Test kayıtları güncellendi.")

    def attach_report(self):
        if not self.db:
            return
        row = self.tbl_rev.currentRow()
        if row < 0:
            QtGui.QMessageBox.warning(self, "Uyarı", "Lütfen rapor eklemek istediğiniz satırı seçin.")
            return

        file_path, _ = QtGui.QFileDialog.getOpenFileName(self, "Analiz veya Test Raporu Seç (PDF, Word, ZIP vb.)", "", "Tüm Dosyalar (*.*)")
        if not file_path:
            return

        tip_text = self.tbl_rev.cellWidget(row, 0).currentText()
        dok_no = self.tbl_rev.item(row, 3).text().strip().replace(" ", "_")
        if not dok_no:
            dok_no = f"RPR_{row+1:02d}"

        ext = os.path.splitext(file_path)[1]
        new_name = f"{dok_no}{ext}"

        # Validation/Test ise 05 klasorune (indeks 4), Verification/PDR/CDR ise 04 klasorune (indeks 3)
        folder_idx = 4 if ("Validation" in tip_text or "Test" in tip_text or "FAI" in tip_text) else 3

        try:
            rel_path, file_hash = self.db.vault_checkin_file(file_path, folder_idx, new_name, lock_readonly=True)
            self.tbl_rev.item(row, 6).setText(rel_path)
            self.tbl_rev.item(row, 7).setText(file_hash)
            self.save_data()
            QtGui.QMessageBox.information(
                self, "Rapor Kasaya Kilitlendi",
                f"Rapor ilgili klasöre kopyalandı ve Salt-Okunur yapıldı.\n\nDosya: {rel_path}\nSHA-256: {file_hash}"
            )
        except Exception as e:
            QtGui.QMessageBox.critical(self, "Hata", str(e))

    def open_report(self):
        if not self.db:
            return
        row = self.tbl_rev.currentRow()
        if row < 0:
            return
        rel_path = self.tbl_rev.item(row, 6).text()
        if not rel_path:
            QtGui.QMessageBox.warning(self, "Bilgi", "Bu satıra henüz bir rapor yüklenmemiş.")
            return
        full_path = os.path.join(self.db.root_path, rel_path)
        if os.path.exists(full_path):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(full_path))
        else:
            QtGui.QMessageBox.critical(self, "Bulunamadı", f"Dosya diskte bulunamadı:\n{full_path}")

    def verify_all_hashes(self):
        """Kasadaki raporlarin disaridan degistirilip degistirilmedigini SHA-256 ile denetler."""
        if not self.db:
            return
        checked = 0
        corrupted = []
        missing = []

        for r in range(self.tbl_rev.rowCount()):
            rel_path = self.tbl_rev.item(r, 6).text()
            recorded_hash = self.tbl_rev.item(r, 7).text()
            dok_no = self.tbl_rev.item(r, 3).text()
            if rel_path and recorded_hash:
                checked += 1
                full_path = os.path.join(self.db.root_path, rel_path)
                if not os.path.exists(full_path):
                    missing.append(dok_no)
                else:
                    current_hash = self.db.calculate_sha256(full_path)
                    if current_hash != recorded_hash:
                        corrupted.append(dok_no)

        if checked == 0:
            QtGui.QMessageBox.information(self, "Bütünlük Kontrolü", "Henüz SHA-256 mührü alınmış bir rapor bulunmuyor.")
        elif not corrupted and not missing:
            QtGui.QMessageBox.information(
                self, "Bütünlük Onaylandı (%100 Güvenli)",
                f"Toplam {checked} adet raporun SHA-256 dijital mühürleri kontrol edildi.\nHiçbir dosyada yetkisiz değişiklik veya bozulma saptanmadı."
            )
        else:
            msg = f"Kontrol edilen: {checked}\n"
            if missing:
                msg += f"Silinmiş/Eksik Dosyalar: {', '.join(missing)}\n"
            if corrupted:
                msg += f"DEĞİŞTİRİLMİŞ (Mührü Bozulmuş) Dosyalar: {', '.join(corrupted)}"
            QtGui.QMessageBox.critical(self, "GÜVENLİK İHLALİ / UYARI", msg)