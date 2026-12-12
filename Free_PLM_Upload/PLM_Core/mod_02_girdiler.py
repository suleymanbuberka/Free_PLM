# -*- coding: utf-8 -*-
import os
from PySide import QtGui, QtCore

class Mod02GirdilerWidget(QtGui.QWidget):
    def __init__(self, db_manager, parent=None):
        super(Mod02GirdilerWidget, self).__init__(parent)
        self.db = db_manager
        self._build_ui()

    def set_database(self, db_manager):
        self.db = db_manager
        self._seed_default_requirements()
        self.load_data()

    def _seed_default_requirements(self):
        """Eger tablo bossa ornek gereksinimleri yukler."""
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM requirements")
        if cursor.fetchone()[0] == 0:
            defaults = [
                ("REQ-M-001", "Fiziksel/Geometrik", "Kasa dış boyutları maksimum 220 x 180 x 120 mm olmalıdır.", "Muayene (CAD)", "Ölçü aralığında olması", "Hayır", "Doğrulandı", ""),
                ("REQ-M-002", "Kütle/Ağırlık", "Toplam mekanik kasa ağırlığı (bağlantı elemanları dahil) <= 1.85 kg olmalıdır.", "Analiz / Ölçüm", "<= 1.85 kg", "Hayır", "Açık", ""),
                ("REQ-M-003", "Çevresel (Sıcaklık)", "Çalışma Sıcaklığı: -40°C ile +71°C (MIL-STD-810H Metot 501.7/502.7)", "Test", "Fonksiyonel kayıp olmaması", "Evet (Kritik)", "Açık", ""),
                ("REQ-M-004", "Çevresel (Titreşim)", "MIL-STD-810H Metot 514.8 Kategori 24 Rastgele Titreşim şartlarını sağlamalıdır.", "Analiz + Test", "Yapısal kırılma olmaması", "Evet (Kritik)", "Açık", ""),
                ("REQ-M-005", "Malzeme/Korozyon", "Gövde Alüminyum 6061-T6 veya 7075-T6 olmalı, MIL-A-8625 Tip II Anodize kaplanmalıdır.", "Sertifika Muayenesi", "MIL standart uygunluğu", "Hayır", "Doğrulandı", ""),
                ("REQ-M-006", "Sızdırmazlık", "Kasa gövde-kapak birleşimi IP67 sızdırmazlık seviyesinde olmalıdır.", "Test", "Su/Toz nüfuz etmemeli", "Evet (Kritik)", "Açık", "")
            ]
            cursor.executemany(
                "INSERT INTO requirements (req_id, kategori, tanim, dogrulama_yontemi, kabul_kriteri, kritiklik_etkisi, durum, kanit_dosya) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                defaults
            )
            conn.commit()
        conn.close()

    def _build_ui(self):
        main_layout = QtGui.QVBoxLayout(self)

        grp = QtGui.QGroupBox("03 - Tasarım Girdileri ve Gereksinim İzlenebilirlik Matrisi")
        lyt = QtGui.QVBoxLayout(grp)

        # Bilgi satiri
        lbl_info = QtGui.QLabel(
            "<i>Not: Ürün güvenliğini veya uçuş/sistem emniyetini doğrudan etkileyen gereksinimleri 'Ürün Güvenliği Etkisi' sütununda 'Evet (Kritik)' olarak işaretleyin.</i>"
        )
        lyt.addWidget(lbl_info)

        self.tbl_req = QtGui.QTableWidget(0, 8)
        self.tbl_req.setHorizontalHeaderLabels([
            "Gereksinim ID", "Kategori", "Gereksinim Tanımı", "Doğrulama Yöntemi",
            "Kabul Kriteri", "Ürün Güvenliği Etkisi", "Durum", "Şartname / Kanıt (Vault)"
        ])
        self.tbl_req.horizontalHeader().setStretchLastSection(True)
        self.tbl_req.setColumnWidth(0, 95)
        self.tbl_req.setColumnWidth(1, 130)
        self.tbl_req.setColumnWidth(2, 280)
        self.tbl_req.setColumnWidth(3, 120)
        self.tbl_req.setColumnWidth(4, 150)
        self.tbl_req.setColumnWidth(5, 130)
        self.tbl_req.setColumnWidth(6, 100)
        lyt.addWidget(self.tbl_req)

        btn_layout = QtGui.QHBoxLayout()
        self.btn_add = QtGui.QPushButton("+ Yeni Gereksinim Ekle")
        self.btn_add.clicked.connect(self.add_row)

        self.btn_del = QtGui.QPushButton("- Seçili Satırı Sil")
        self.btn_del.clicked.connect(self.delete_row)

        self.btn_save = QtGui.QPushButton("Gereksinimleri Kaydet")
        self.btn_save.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold;")
        self.btn_save.clicked.connect(self.save_data)

        self.btn_attach = QtGui.QPushButton("Şartname / Kanıt Dokümanı Bağla ve Kilitle")
        self.btn_attach.clicked.connect(self.attach_document)

        self.btn_open = QtGui.QPushButton("Bağlı Dokümanı Aç")
        self.btn_open.clicked.connect(self.open_document)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_del)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_attach)
        btn_layout.addWidget(self.btn_open)
        btn_layout.addStretch()
        lyt.addLayout(btn_layout)

        main_layout.addWidget(grp)

    def _populate_row_widgets(self, r_idx, row_data):
        req_id, kat, tanim, yontem, kriter, kritik, durum, kanit = row_data

        self.tbl_req.setItem(r_idx, 0, QtGui.QTableWidgetItem(str(req_id)))
        
        cmb_kat = QtGui.QComboBox()
        cmb_kat.setEditable(True)
        cmb_kat.addItems([
            "Fiziksel/Geometrik", "Kütle/Ağırlık", "Çevresel (Sıcaklık)", 
            "Çevresel (Titreşim)", "Malzeme/Korozyon", "Sızdırmazlık", 
            "Elektriksel/EMI", "Yasal/Standart"
        ])
        cmb_kat.setEditText(str(kat))
        self.tbl_req.setCellWidget(r_idx, 1, cmb_kat)

        self.tbl_req.setItem(r_idx, 2, QtGui.QTableWidgetItem(str(tanim)))

        cmb_yon = QtGui.QComboBox()
        cmb_yon.setEditable(True)
        cmb_yon.addItems(["Muayene (CAD)", "Analiz / Ölçüm", "Test", "Analiz + Test", "Sertifika Muayenesi"])
        cmb_yon.setEditText(str(yontem))
        self.tbl_req.setCellWidget(r_idx, 3, cmb_yon)

        self.tbl_req.setItem(r_idx, 4, QtGui.QTableWidgetItem(str(kriter)))

        cmb_kritik = QtGui.QComboBox()
        cmb_kritik.addItems(["Hayır", "Evet (Kritik)"])
        if "Evet" in str(kritik):
            cmb_kritik.setCurrentIndex(1)
        self.tbl_req.setCellWidget(r_idx, 5, cmb_kritik)

        cmb_durum = QtGui.QComboBox()
        cmb_durum.addItems(["Açık", "Doğrulandı", "İptal / Feragat", "Uygunsuz"])
        idx_d = cmb_durum.findText(str(durum))
        if idx_d >= 0:
            cmb_durum.setCurrentIndex(idx_d)
        self.tbl_req.setCellWidget(r_idx, 6, cmb_durum)

        item_kanit = QtGui.QTableWidgetItem(str(kanit) if kanit else "")
        item_kanit.setFlags(item_kanit.flags() ^ QtCore.Qt.ItemIsEditable)
        self.tbl_req.setItem(r_idx, 7, item_kanit)

        # Renklendirme
        if str(durum) == "Doğrulandı":
            self.tbl_req.item(r_idx, 0).setBackground(QtGui.QColor("#c8e6c9"))
        elif "Evet" in str(kritik):
            self.tbl_req.item(r_idx, 0).setBackground(QtGui.QColor("#ffcdd2"))

    def load_data(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT req_id, kategori, tanim, dogrulama_yontemi, kabul_kriteri, kritiklik_etkisi, durum, kanit_dosya FROM requirements ORDER BY req_id")
        rows = cursor.fetchall()
        self.tbl_req.setRowCount(0)
        for r_idx, row in enumerate(rows):
            self.tbl_req.insertRow(r_idx)
            self._populate_row_widgets(r_idx, row)
        conn.close()

    def add_row(self):
        r = self.tbl_req.rowCount()
        self.tbl_req.insertRow(r)
        new_id = f"REQ-M-{r+1:03d}"
        self._populate_row_widgets(r, (new_id, "Fiziksel/Geometrik", "Yeni gereksinim tanımı...", "Muayene (CAD)", "Kabul kriteri...", "Hayır", "Açık", ""))

    def delete_row(self):
        row = self.tbl_req.currentRow()
        if row >= 0:
            self.tbl_req.removeRow(row)

    def save_data(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM requirements")
        for r in range(self.tbl_req.rowCount()):
            req_id = self.tbl_req.item(r, 0).text().strip() if self.tbl_req.item(r, 0) else f"REQ-{r+1}"
            kat = self.tbl_req.cellWidget(r, 1).currentText()
            tanim = self.tbl_req.item(r, 2).text() if self.tbl_req.item(r, 2) else ""
            yontem = self.tbl_req.cellWidget(r, 3).currentText()
            kriter = self.tbl_req.item(r, 4).text() if self.tbl_req.item(r, 4) else ""
            kritik = self.tbl_req.cellWidget(r, 5).currentText()
            durum = self.tbl_req.cellWidget(r, 6).currentText()
            kanit = self.tbl_req.item(r, 7).text() if self.tbl_req.item(r, 7) else ""

            cursor.execute(
                "INSERT OR REPLACE INTO requirements (req_id, kategori, tanim, dogrulama_yontemi, kabul_kriteri, kritiklik_etkisi, durum, kanit_dosya) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (req_id, kat, tanim, yontem, kriter, kritik, durum, kanit)
            )
        conn.commit()
        conn.close()
        self.load_data()
        QtGui.QMessageBox.information(self, "Kaydedildi", "Tasarım girdileri veri tabanına kaydedildi.")

    def attach_document(self):
        if not self.db:
            return
        row = self.tbl_req.currentRow()
        if row < 0:
            QtGui.QMessageBox.warning(self, "Uyarı", "Lütfen doküman bağlamak istediğiniz gereksinim satırını seçin.")
            return

        file_path, _ = QtGui.QFileDialog.getOpenFileName(self, "Şartname veya Kanıt Dosyası Seç", "", "Tüm Dosyalar (*.*)")
        if not file_path:
            return

        req_id = self.tbl_req.item(row, 0).text().strip().replace("-", "_")
        ext = os.path.splitext(file_path)[1]
        orig_name = os.path.splitext(os.path.basename(file_path))[0]
        new_name = f"SARTNAME_{req_id}_{orig_name}{ext}"

        try:
            # 1 indeksli klasor: 02_Tasarim_Girdileri_Sartnameler
            rel_path, file_hash = self.db.vault_checkin_file(file_path, 1, new_name, lock_readonly=True)
            self.tbl_req.item(row, 7).setText(rel_path)
            self.save_data()
            QtGui.QMessageBox.information(
                self, "Şartname Kasaya Kilitlendi",
                f"Doküman '02_Tasarim_Girdileri_Sartnameler' klasörüne kopyalandı ve Salt-Okunur yapıldı.\n\nSHA-256: {file_hash[:24]}..."
            )
        except Exception as e:
            QtGui.QMessageBox.critical(self, "Hata", str(e))

    def open_document(self):
        if not self.db:
            return
        row = self.tbl_req.currentRow()
        if row < 0:
            return
        rel_path = self.tbl_req.item(row, 7).text()
        if not rel_path:
            QtGui.QMessageBox.warning(self, "Uyarı", "Bu satıra bağlı bir dosya yok.")
            return
        full_path = os.path.join(self.db.root_path, rel_path)
        if os.path.exists(full_path):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(full_path))
        else:
            QtGui.QMessageBox.critical(self, "Hata", f"Dosya bulunamadı:\n{full_path}")