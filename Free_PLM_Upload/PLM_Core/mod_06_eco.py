# -*- coding: utf-8 -*-
import os
import shutil
import stat
from datetime import datetime
from PySide import QtGui, QtCore

class Mod06ECOWidget(QtGui.QWidget):
    def __init__(self, db_manager, on_eco_applied_callback=None, parent=None):
        super(Mod06ECOWidget, self).__init__(parent)
        self.db = db_manager
        self.on_eco_applied_callback = on_eco_applied_callback
        self._is_loading = False
        self._build_ui()

    def set_database(self, db_manager):
        self.db = db_manager
        self._seed_defaults()
        self.load_data()

    @staticmethod
    def calculate_next_revision(current_rev):
        rev_str = str(current_rev).strip()
        if not rev_str:
            return "Rev A"

        parts = rev_str.split(" ")
        last_part = parts[-1].strip()
        prefix = " ".join(parts[:-1])
        if prefix:
            prefix += " "

        if last_part.isdigit():
            length = len(last_part)
            next_num = int(last_part) + 1
            return f"{prefix}{next_num:0{length}d}"

        if len(last_part) == 1 and last_part.isalpha():
            if last_part.upper() == "Z":
                return f"{prefix}AA"
            next_char = chr(ord(last_part.upper()) + 1)
            return f"{prefix}{next_char}"

        return f"{rev_str}_Yeni"

    def _get_doc_current_rev(self, doc_no):
        if not self.db or not doc_no:
            return "Rev A"
        clean_doc = str(doc_no).strip().split(" ")[0]
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT revizyon FROM design_outputs WHERE dokuman_no=?", (clean_doc,))
        row = cursor.fetchone()
        conn.close()
        return row[0] if (row and row[0]) else "Rev A"

    def _get_next_eco_no(self):
        max_num = 0
        for r in range(self.tbl_eco.rowCount()):
            item = self.tbl_eco.item(r, 0)
            if item and item.text():
                parts = item.text().strip().split("-")
                if parts and parts[-1].isdigit():
                    num = int(parts[-1])
                    if num > max_num:
                        max_num = num
        return f"ECO-2026-{max_num + 1:03d}"

    def _on_doc_selection_changed(self, cmb_widget, selected_doc):
        if self._is_loading:
            return

        target_row = -1
        for r in range(self.tbl_eco.rowCount()):
            if self.tbl_eco.cellWidget(r, 1) is cmb_widget:
                target_row = r
                break

        if target_row < 0:
            return

        cur_rev = self._get_doc_current_rev(selected_doc)
        next_rev = self.calculate_next_revision(cur_rev)
        rev_item = self.tbl_eco.item(target_row, 2)
        if rev_item:
            rev_item.setText(f"{cur_rev} -> {next_rev}")

    def _seed_defaults(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM eco_tracking")
        if cursor.fetchone()[0] == 0:
            defaults = [
                ("ECO-2026-001", "DWG-AVX-001", "Rev A -> Rev B", "Üretim tarafında frezeleme süresini düşürmek için köşe radyüslerinin R2mm'den R3mm'ye büyütülmesi.", "Yapısal mukavemete etkisi ihmal edilebilir. Üretim süresi %12 kısalacak.", "Mekanik Lideri & Kalite Bşk.", "05.07.2026", "Tamamlandı"),
                ("ECO-2026-002", "BOM-AVX-001", "Rev A -> Rev B", "Tedarik zinciri aksaması nedeniyle A2 paslanmaz cıvataların Titanium Grade 5 cıvata ile değiştirilmesi.", "Maliyet %8 artacak ancak toplam ağırlık 12 gram hafifleyecek.", "Proje Yöneticisi & Müşteri", "12.08.2026", "Onay Bekliyor")
            ]
            cursor.executemany(
                """INSERT INTO eco_tracking 
                (eco_no, etkilenen_dokuman, eski_yeni_rev, degisiklik_nedeni, etki_analizi, onaylayan, tarih, durum) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                defaults
            )
            conn.commit()
        conn.close()

    def _build_ui(self):
        main_layout = QtGui.QVBoxLayout(self)

        grp = QtGui.QGroupBox("07 - Değişiklik Yönetimi (ECO)")
        lyt = QtGui.QVBoxLayout(grp)

        self.tbl_eco = QtGui.QTableWidget(0, 8)
        self.tbl_eco.setHorizontalHeaderLabels([
            "ECO No", "Etkilenen Doküman", "Revizyon Geçişi",
            "Değişiklik Nedeni", "Etki Analizi",
            "Onaylayan", "Tarih", "Durum"
        ])
        self.tbl_eco.horizontalHeader().setStretchLastSection(True)
        self.tbl_eco.setColumnWidth(0, 110)
        self.tbl_eco.setColumnWidth(1, 155)
        self.tbl_eco.setColumnWidth(2, 125)
        self.tbl_eco.setColumnWidth(3, 250)
        self.tbl_eco.setColumnWidth(4, 240)
        self.tbl_eco.setColumnWidth(5, 160)
        self.tbl_eco.setColumnWidth(6, 95)
        lyt.addWidget(self.tbl_eco)

        btn_layout = QtGui.QHBoxLayout()
        self.btn_add = QtGui.QPushButton("+ Yeni ECO Talebi")
        self.btn_add.clicked.connect(self.add_row)

        self.btn_del = QtGui.QPushButton("- Satırı Sil")
        self.btn_del.clicked.connect(self.delete_row)

        self.btn_save = QtGui.QPushButton("Kaydet")
        self.btn_save.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold;")
        self.btn_save.clicked.connect(self.save_data)

        self.btn_apply_eco = QtGui.QPushButton("ECO'yu Uygula")
        self.btn_apply_eco.setStyleSheet("background-color: #c62828; color: white; font-weight: bold;")
        self.btn_apply_eco.clicked.connect(self.execute_selected_eco)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_del)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_apply_eco)
        btn_layout.addStretch()
        lyt.addLayout(btn_layout)

        main_layout.addWidget(grp)

    def _get_output_doc_list(self):
        if not self.db:
            return ["DWG-AVX-001", "STP-AVX-001", "DWG-AVX-002", "BOM-AVX-001"]
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT dokuman_no FROM design_outputs ORDER BY dokuman_no")
        docs = [r[0] for r in cursor.fetchall()]
        conn.close()
        return docs if docs else ["DWG-AVX-001"]

    def _populate_row(self, r_idx, row_data):
        eco_no, dok, rev_str, neden, etki, onay, tarih, durum = row_data

        self.tbl_eco.setItem(r_idx, 0, QtGui.QTableWidgetItem(str(eco_no)))

        cmb_dok = QtGui.QComboBox()
        cmb_dok.setEditable(True)
        cmb_dok.addItems(self._get_output_doc_list())
        cmb_dok.setEditText(str(dok))
        cmb_dok.currentIndexChanged.connect(lambda _i, w=cmb_dok: self._on_doc_selection_changed(w, w.currentText()))
        self.tbl_eco.setCellWidget(r_idx, 1, cmb_dok)

        self.tbl_eco.setItem(r_idx, 2, QtGui.QTableWidgetItem(str(rev_str)))
        self.tbl_eco.setItem(r_idx, 3, QtGui.QTableWidgetItem(str(neden)))
        self.tbl_eco.setItem(r_idx, 4, QtGui.QTableWidgetItem(str(etki)))
        self.tbl_eco.setItem(r_idx, 5, QtGui.QTableWidgetItem(str(onay)))
        self.tbl_eco.setItem(r_idx, 6, QtGui.QTableWidgetItem(str(tarih)))

        cmb_durum = QtGui.QComboBox()
        cmb_durum.addItems(["Taslak", "Onay Bekliyor", "Onaylandı", "Tamamlandı", "Reddedildi"])
        idx = cmb_durum.findText(str(durum))
        if idx >= 0:
            cmb_durum.setCurrentIndex(idx)
        self.tbl_eco.setCellWidget(r_idx, 7, cmb_durum)

        if str(durum) == "Tamamlandı":
            self.tbl_eco.item(r_idx, 0).setBackground(QtGui.QColor("#c8e6c9"))
        elif "Bekliyor" in str(durum):
            self.tbl_eco.item(r_idx, 0).setBackground(QtGui.QColor("#fff9c4"))

    def load_data(self):
        if not self.db:
            return
        self._is_loading = True
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT eco_no, etkilenen_dokuman, eski_yeni_rev, degisiklik_nedeni, etki_analizi, onaylayan, tarih, durum FROM eco_tracking ORDER BY eco_no")
        rows = cursor.fetchall()
        self.tbl_eco.setRowCount(0)
        for r_idx, row in enumerate(rows):
            self.tbl_eco.insertRow(r_idx)
            self._populate_row(r_idx, row)
        conn.close()
        self._is_loading = False

    def add_row(self):
        r = self.tbl_eco.rowCount()
        self.tbl_eco.insertRow(r)
        now_str = datetime.now().strftime("%d.%m.%Y")
        next_eco = self._get_next_eco_no()
        docs = self._get_output_doc_list()
        first_doc = docs[0] if docs else "DWG-AVX-001"
        cur_rev = self._get_doc_current_rev(first_doc)
        next_rev = self.calculate_next_revision(cur_rev)

        self._is_loading = True
        self._populate_row(
            r,
            (next_eco, first_doc, f"{cur_rev} -> {next_rev}", "", "", "Mekanik Lideri & Kalite", now_str, "Onay Bekliyor")
        )
        self._is_loading = False

    def delete_row(self):
        r = self.tbl_eco.currentRow()
        if r >= 0:
            self.tbl_eco.removeRow(r)

    def save_data(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM eco_tracking")
        for r in range(self.tbl_eco.rowCount()):
            eco_no = self.tbl_eco.item(r, 0).text().strip() if self.tbl_eco.item(r, 0) else f"ECO-{r+1:03d}"
            dok = self.tbl_eco.cellWidget(r, 1).currentText().strip()
            rev_str = self.tbl_eco.item(r, 2).text().strip() if self.tbl_eco.item(r, 2) else "Rev A -> Rev B"
            neden = self.tbl_eco.item(r, 3).text() if self.tbl_eco.item(r, 3) else ""
            etki = self.tbl_eco.item(r, 4).text() if self.tbl_eco.item(r, 4) else ""
            onay = self.tbl_eco.item(r, 5).text() if self.tbl_eco.item(r, 5) else ""
            tarih = self.tbl_eco.item(r, 6).text() if self.tbl_eco.item(r, 6) else ""
            durum = self.tbl_eco.cellWidget(r, 7).currentText()

            cursor.execute(
                """INSERT OR REPLACE INTO eco_tracking 
                (eco_no, etkilenen_dokuman, eski_yeni_rev, degisiklik_nedeni, etki_analizi, onaylayan, tarih, durum) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (eco_no, dok, rev_str, neden, etki, onay, tarih, durum)
            )
        conn.commit()
        conn.close()
        self.load_data()
        QtGui.QMessageBox.information(self, "Bilgi", "ECO kayıtları kaydedildi.")

    def execute_selected_eco(self):
        if not self.db:
            return
        row = self.tbl_eco.currentRow()
        if row < 0:
            QtGui.QMessageBox.warning(self, "Uyarı", "Lütfen uygulamak istediğiniz ECO satırını seçin.")
            return

        eco_no = self.tbl_eco.item(row, 0).text().strip()
        target_doc = self.tbl_eco.cellWidget(row, 1).currentText().strip().split(" ")[0]
        rev_transition = self.tbl_eco.item(row, 2).text().strip()

        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT revizyon, dosya_yolu FROM design_outputs WHERE dokuman_no=?", (target_doc,))
        doc_row = cursor.fetchone()

        if not doc_row:
            conn.close()
            QtGui.QMessageBox.warning(
                self, "Uyarı",
                f"'{target_doc}' dokümanı Tasarım Çıktıları tablosunda bulunamadı."
            )
            return

        old_rev, old_rel_path = doc_row
        old_rev = str(old_rev).strip()

        if "->" in rev_transition:
            candidate_rev = rev_transition.split("->")[-1].strip()
        else:
            candidate_rev = ""

        if not candidate_rev or candidate_rev.upper() == old_rev.upper():
            new_rev = self.calculate_next_revision(old_rev)
            self.tbl_eco.item(row, 2).setText(f"{old_rev} -> {new_rev}")
        else:
            new_rev = candidate_rev

        archive_msg = "Arşivlenecek mevcut dosya bulunmadı."

        if old_rel_path:
            old_full_path = os.path.join(self.db.root_path, old_rel_path)
            if os.path.exists(old_full_path):
                archive_dir = os.path.join(self.db.root_path, self.db.FOLDERS[6])
                base_name = os.path.basename(old_full_path)
                archive_name = f"ARSIV_{eco_no}_{base_name}"
                archive_dest = os.path.join(archive_dir, archive_name)

                if os.path.exists(archive_dest):
                    os.chmod(archive_dest, stat.S_IWRITE)
                shutil.copy2(old_full_path, archive_dest)
                os.chmod(archive_dest, stat.S_IREAD)
                archive_msg = f"Arşiv: 07_ECO_Degisiklik_ve_Arsiv/{archive_name}"

        cursor.execute(
            "UPDATE design_outputs SET revizyon=?, onay_durumu=?, dosya_yolu='', sha256_hash='', eklenme_tarihi=? WHERE dokuman_no=?",
            (new_rev, "Hazırlanıyor", datetime.now().strftime("%d.%m.%Y %H:%M"), target_doc)
        )
        conn.commit()
        conn.close()

        cmb_durum = self.tbl_eco.cellWidget(row, 7)
        idx = cmb_durum.findText("Tamamlandı")
        if idx >= 0:
            cmb_durum.setCurrentIndex(idx)
        self.save_data()

        if self.on_eco_applied_callback:
            self.on_eco_applied_callback()

        QtGui.QMessageBox.information(
            self, "ECO Uygulandı",
            f"ECO No: {eco_no}\nDoküman: {target_doc}\nRevizyon: {old_rev} -> {new_rev}\n\n{archive_msg}"
        )