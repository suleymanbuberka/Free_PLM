# -*- coding: utf-8 -*-
from PySide import QtGui, QtCore

class Mod03DFMEAWidget(QtGui.QWidget):
    def __init__(self, db_manager, parent=None):
        super(Mod03DFMEAWidget, self).__init__(parent)
        self.db = db_manager
        self._is_loading = False
        self._build_ui()

    def set_database(self, db_manager):
        self.db = db_manager
        self._seed_default_dfmea()
        self.load_data()

    def _seed_default_dfmea(self):
        """Eger DFMEA tablosu bossa Excel'deki ornek verileri yukler."""
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM dfmea")
        if cursor.fetchone()[0] == 0:
            defaults = [
                ("Kasa Kapağı Conta Kanalı", "Contanın aşırı sıkışması veya sızdırmazlık kaybı", "İçeriye nem girmesi, elektroniğin kısa devre yapması", 8, "Tolerans zincir hatası veya yanlış kanal derinliği", 3, "3D CAD Tolerans Analizi Simülasyonu", 4, 96, "Kanal toleransları ±0.05 mm'ye çekilecek, O-Ring sıkışma %20-25'e sabitlenecek", "Ahmet Yılmaz"),
                ("Elektronik Kart Montaj Boss'ları", "Titreşim altında vida gevşemesi / yalama olması", "Kartın kasaya çarpması, mekanik hasar", 9, "Yetersiz diş tutma boyu veya tork aşımı", 2, "Helicoil (Diş Burcu) kullanımı ve tork hesabı", 3, 54, "Tüm montaj noktalarında Helicoil kullanımı zorunlu kılınacak", "Ahmet Yılmaz"),
                ("Isı Alıcı (Heat Sink) Kanatçıklar", "Yetersiz ısı iletimi", "İşlemcinin aşırı ısınarak kendini kapatması", 7, "Yetersiz yüzey alanı veya termal macun boşluğu", 4, "ANSYS Termal Analiz Simülasyonu", 3, 84, "Kanatçık sayısı %15 artırılacak, termal arayüz malzemesi (TIM) iyileştirilecek", "Canan Demir")
            ]
            cursor.executemany(
                """INSERT INTO dfmea 
                (parca_islev, hata_turu, hata_etkisi, siddet, olasi_neden, olasilik, mevcut_kontrol, kesfedilebilirlik, rpn, onerilen_aksiyon, sorumlu) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                defaults
            )
            conn.commit()
        conn.close()

    def _build_ui(self):
        main_layout = QtGui.QVBoxLayout(self)

        grp = QtGui.QGroupBox("04 - DFMEA (Tasarım Hata Türü ve Etkileri Analizi) Risk Matrisi")
        lyt = QtGui.QVBoxLayout(grp)

        # Ust Bilgi ve Istatistik Cubugu
        stat_layout = QtGui.QHBoxLayout()
        self.lbl_summary = QtGui.QLabel("<b>Risk Özeti:</b> Yükleniyor...")
        lbl_legend = QtGui.QLabel(
            "<span style='background-color:#ffcdd2; padding:2px 6px;'><b>Kritik Risk (RÖS ≥ 100 veya Şiddet ≥ 9)</b></span>  "
            "<span style='background-color:#fff9c4; padding:2px 6px;'><b>Orta Risk (50 ≤ RÖS < 100)</b></span>  "
            "<span style='background-color:#c8e6c9; padding:2px 6px;'><b>Düşük Risk (RÖS < 50)</b></span>"
        )
        stat_layout.addWidget(self.lbl_summary)
        stat_layout.addStretch()
        stat_layout.addWidget(lbl_legend)
        lyt.addLayout(stat_layout)

        self.tbl_dfmea = QtGui.QTableWidget(0, 11)
        self.tbl_dfmea.setHorizontalHeaderLabels([
            "Parça / İşlev", "Olası Hata Türü", "Hatanın Etkisi", "Şiddet (S)",
            "Olası Neden", "Olasılık (O)", "Mevcut Kontrol Yöntemi", "Keşfedilebilirlik (D)",
            "RÖS (RPN)", "Önerilen Aksiyon", "Sorumlu"
        ])
        self.tbl_dfmea.horizontalHeader().setStretchLastSection(True)
        self.tbl_dfmea.setColumnWidth(0, 150)
        self.tbl_dfmea.setColumnWidth(1, 160)
        self.tbl_dfmea.setColumnWidth(2, 160)
        self.tbl_dfmea.setColumnWidth(3, 70)
        self.tbl_dfmea.setColumnWidth(4, 150)
        self.tbl_dfmea.setColumnWidth(5, 75)
        self.tbl_dfmea.setColumnWidth(6, 150)
        self.tbl_dfmea.setColumnWidth(7, 110)
        self.tbl_dfmea.setColumnWidth(8, 80)
        self.tbl_dfmea.setColumnWidth(9, 200)
        lyt.addWidget(self.tbl_dfmea)

        btn_layout = QtGui.QHBoxLayout()
        self.btn_add = QtGui.QPushButton("+ Yeni Hata Türü (DFMEA Satırı) Ekle")
        self.btn_add.clicked.connect(self.add_row)

        self.btn_del = QtGui.QPushButton("- Seçili Satırı Sil")
        self.btn_del.clicked.connect(self.delete_row)

        self.btn_save = QtGui.QPushButton("DFMEA Matrisini Kaydet")
        self.btn_save.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold;")
        self.btn_save.clicked.connect(self.save_data)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_del)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addStretch()
        lyt.addLayout(btn_layout)

        main_layout.addWidget(grp)

    def _create_spinbox(self, val, row_idx):
        spn = QtGui.QSpinBox()
        spn.setRange(1, 10)
        spn.setValue(int(val))
        spn.setAlignment(QtCore.Qt.AlignCenter)
        spn.valueChanged.connect(lambda _: self.recalculate_row_rpn(row_idx))
        return spn

    def _insert_dfmea_row(self, r_idx, row_data):
        parca, tur, etki, s, neden, o, kontrol, d, rpn, aksiyon, sorumlu = row_data

        self.tbl_dfmea.setItem(r_idx, 0, QtGui.QTableWidgetItem(str(parca)))
        self.tbl_dfmea.setItem(r_idx, 1, QtGui.QTableWidgetItem(str(tur)))
        self.tbl_dfmea.setItem(r_idx, 2, QtGui.QTableWidgetItem(str(etki)))
        
        self.tbl_dfmea.setCellWidget(r_idx, 3, self._create_spinbox(s, r_idx))
        self.tbl_dfmea.setItem(r_idx, 4, QtGui.QTableWidgetItem(str(neden)))
        self.tbl_dfmea.setCellWidget(r_idx, 5, self._create_spinbox(o, r_idx))
        self.tbl_dfmea.setItem(r_idx, 6, QtGui.QTableWidgetItem(str(kontrol)))
        self.tbl_dfmea.setCellWidget(r_idx, 7, self._create_spinbox(d, r_idx))

        item_rpn = QtGui.QTableWidgetItem(str(rpn))
        item_rpn.setTextAlignment(QtCore.Qt.AlignCenter)
        item_rpn.setFlags(item_rpn.flags() ^ QtCore.Qt.ItemIsEditable)
        font = item_rpn.font()
        font.setBold(True)
        item_rpn.setFont(font)
        self.tbl_dfmea.setItem(r_idx, 8, item_rpn)

        self.tbl_dfmea.setItem(r_idx, 9, QtGui.QTableWidgetItem(str(aksiyon)))
        self.tbl_dfmea.setItem(r_idx, 10, QtGui.QTableWidgetItem(str(sorumlu)))

        self.recalculate_row_rpn(r_idx)

    def recalculate_row_rpn(self, r_idx):
        spn_s = self.tbl_dfmea.cellWidget(r_idx, 3)
        spn_o = self.tbl_dfmea.cellWidget(r_idx, 5)
        spn_d = self.tbl_dfmea.cellWidget(r_idx, 7)
        item_rpn = self.tbl_dfmea.item(r_idx, 8)

        if not (spn_s and spn_o and spn_d and item_rpn):
            return

        s = spn_s.value()
        o = spn_o.value()
        d = spn_d.value()
        rpn = s * o * d
        item_rpn.setText(str(rpn))

        # Renk kodlamasi
        if rpn >= 100 or s >= 9:
            item_rpn.setBackground(QtGui.QColor("#ffcdd2"))  # Kirmizi (Kritik)
        elif rpn >= 50:
            item_rpn.setBackground(QtGui.QColor("#fff9c4"))  # Sari (Orta)
        else:
            item_rpn.setBackground(QtGui.QColor("#c8e6c9"))  # Yesil (Dusuk)

        if not self._is_loading:
            self.update_summary_banner()

    def update_summary_banner(self):
        total = self.tbl_dfmea.rowCount()
        high_risk = 0
        max_rpn = 0
        for r in range(total):
            spn_s = self.tbl_dfmea.cellWidget(r, 3)
            item_rpn = self.tbl_dfmea.item(r, 8)
            if spn_s and item_rpn:
                rpn = int(item_rpn.text())
                s = spn_s.value()
                if rpn > max_rpn:
                    max_rpn = rpn
                if rpn >= 100 or s >= 9:
                    high_risk += 1
        self.lbl_summary.setText(
            f"<b>Toplam Risk Satırı:</b> {total}  |  <b>Kritik Risk Sayısı (Aksiyon Zorunlu):</b> <span style='color:#c62828;'><b>{high_risk}</b></span>  |  <b>Maksimum RÖS (RPN):</b> {max_rpn}"
        )

    def load_data(self):
        if not self.db:
            return
        self._is_loading = True
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT parca_islev, hata_turu, hata_etkisi, siddet, olasi_neden, olasilik, mevcut_kontrol, kesfedilebilirlik, rpn, onerilen_aksiyon, sorumlu FROM dfmea ORDER BY id")
        rows = cursor.fetchall()
        self.tbl_dfmea.setRowCount(0)
        for r_idx, row in enumerate(rows):
            self.tbl_dfmea.insertRow(r_idx)
            self._insert_dfmea_row(r_idx, row)
        conn.close()
        self._is_loading = False
        self.update_summary_banner()

    def add_row(self):
        r = self.tbl_dfmea.rowCount()
        self.tbl_dfmea.insertRow(r)
        default_row = ("Yeni Alt Parça", "Olası hata...", "Hata etkisi...", 5, "Kök neden...", 3, "CAD / Analiz Kontrolü", 3, 45, "Alınacak önlem...", "İlgili Mühendis")
        self._insert_dfmea_row(r, default_row)
        self.update_summary_banner()

    def delete_row(self):
        row = self.tbl_dfmea.currentRow()
        if row >= 0:
            self.tbl_dfmea.removeRow(row)
            # Kalan satirlarin spinbox baglantilarini yenilemek icin kaydet ve yukle
            self.update_summary_banner()

    def save_data(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM dfmea")
        for r in range(self.tbl_dfmea.rowCount()):
            parca = self.tbl_dfmea.item(r, 0).text() if self.tbl_dfmea.item(r, 0) else ""
            tur = self.tbl_dfmea.item(r, 1).text() if self.tbl_dfmea.item(r, 1) else ""
            etki = self.tbl_dfmea.item(r, 2).text() if self.tbl_dfmea.item(r, 2) else ""
            s = self.tbl_dfmea.cellWidget(r, 3).value()
            neden = self.tbl_dfmea.item(r, 4).text() if self.tbl_dfmea.item(r, 4) else ""
            o = self.tbl_dfmea.cellWidget(r, 5).value()
            kontrol = self.tbl_dfmea.item(r, 6).text() if self.tbl_dfmea.item(r, 6) else ""
            d = self.tbl_dfmea.cellWidget(r, 7).value()
            rpn = s * o * d
            aksiyon = self.tbl_dfmea.item(r, 9).text() if self.tbl_dfmea.item(r, 9) else ""
            sorumlu = self.tbl_dfmea.item(r, 10).text() if self.tbl_dfmea.item(r, 10) else ""

            cursor.execute(
                """INSERT INTO dfmea 
                (parca_islev, hata_turu, hata_etkisi, siddet, olasi_neden, olasilik, mevcut_kontrol, kesfedilebilirlik, rpn, onerilen_aksiyon, sorumlu) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (parca, tur, etki, s, neden, o, kontrol, d, rpn, aksiyon, sorumlu)
            )
        conn.commit()
        conn.close()
        self.load_data()
        QtGui.QMessageBox.information(self, "Kaydedildi", "DFMEA Risk Matrisi güncellendi.")