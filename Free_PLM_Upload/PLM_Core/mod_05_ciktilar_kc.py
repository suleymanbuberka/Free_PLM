# -*- coding: utf-8 -*-
import os
import stat
from datetime import datetime
import FreeCAD
import FreeCADGui
from PySide import QtGui, QtCore

class Mod05CiktilarKCWidget(QtGui.QWidget):
    TYPE_PREFIX_MAP = {
        "Teknik Resim (PDF)": "DWG",
        "3D CAD Modeli (STEP)": "STP",
        "Sac Açınım (DXF)": "DXF",
        "Ürün Ağacı (BOM)": "BOM",
        "Montaj Talimatı (SOP)": "SOP",
        "Yerel CAD Dosyası": "CAD",
        "Diğer": "DOC"
    }

    def __init__(self, db_manager, parent=None):
        super(Mod05CiktilarKCWidget, self).__init__(parent)
        self.db = db_manager
        self._is_loading = False
        self._build_ui()

    def set_database(self, db_manager):
        self.db = db_manager
        self._seed_defaults()
        self.load_data()

    @staticmethod
    def _sanitize_filename(text, max_len=35):
        """Parca veya dosya adini guvenli, okunabilir hibrit dosya ekine donusturur."""
        if not text:
            return ""
        base = str(text).split("(")[0].strip()
        tr_map = str.maketrans("çÇğĞıİöÖşŞüÜ", "cCgGiIoOsSuU")
        base = base.translate(tr_map)
        cleaned = []
        for ch in base:
            if ch.isalnum() or ch in ("-", "_"):
                cleaned.append(ch)
            elif ch in (" ", ".", "/", "\\"):
                cleaned.append("_")
        res = "".join(cleaned)
        while "__" in res:
            res = res.replace("__", "_")
        return res.strip("_")[:max_len]

    def _get_project_short_code(self):
        if not self.db:
            return "AVX"
        try:
            conn = self.db.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT deger FROM project_meta WHERE kategori='Proje Kodu & Adı'")
            row = cursor.fetchone()
            conn.close()
            if row and row[0]:
                code_part = row[0].split("/")[0].strip()
                parts = [p.strip() for p in code_part.replace("_", "-").split("-") if p.strip()]
                if len(parts) >= 3:
                    return parts[-1].upper()
                elif len(parts) >= 1:
                    return parts[0].upper()
        except Exception:
            pass
        return "AVX"

    def _get_prefix_for_type(self, tur_text):
        tur_str = str(tur_text).strip()
        if tur_str in self.TYPE_PREFIX_MAP:
            return self.TYPE_PREFIX_MAP[tur_str]
        upper_t = tur_str.upper()
        if "RESİM" in upper_t or "PDF" in upper_t or "DWG" in upper_t:
            return "DWG"
        elif "STEP" in upper_t or "3D" in upper_t or "STP" in upper_t:
            return "STP"
        elif "DXF" in upper_t or "AÇINIM" in upper_t or "SAC" in upper_t:
            return "DXF"
        elif "BOM" in upper_t or "AĞAÇ" in upper_t or "LİSTE" in upper_t:
            return "BOM"
        elif "SOP" in upper_t or "TALİMAT" in upper_t or "MONTAJ" in upper_t:
            return "SOP"
        elif "CAD" in upper_t or "PARÇA" in upper_t:
            return "CAD"
        return "DOC"

    def _generate_next_doc_no(self, prefix, exclude_row=-1):
        proj_code = self._get_project_short_code()
        max_num = 0
        target_start = f"{prefix}-"

        for r in range(self.tbl_out.rowCount()):
            if r == exclude_row:
                continue
            item = self.tbl_out.item(r, 0)
            if item and item.text():
                txt = item.text().strip().upper()
                if txt.startswith(target_start):
                    parts = txt.split("-")
                    if parts and parts[-1].isdigit():
                        num = int(parts[-1])
                        if num > max_num:
                            max_num = num

        next_num = max_num + 1
        return f"{prefix}-{proj_code}-{next_num:03d}"

    def _on_type_changed(self, cmb_widget, new_tur_text):
        if self._is_loading:
            return

        target_row = -1
        for r in range(self.tbl_out.rowCount()):
            if self.tbl_out.cellWidget(r, 1) is cmb_widget:
                target_row = r
                break

        if target_row < 0:
            return

        item_doc = self.tbl_out.item(target_row, 0)
        if not item_doc:
            return

        new_prefix = self._get_prefix_for_type(new_tur_text)
        current_doc = item_doc.text().strip()

        if current_doc.upper().startswith(f"{new_prefix}-"):
            return

        new_doc_no = self._generate_next_doc_no(new_prefix, exclude_row=target_row)
        item_doc.setText(new_doc_no)

    def _seed_defaults(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM design_outputs")
        if cursor.fetchone()[0] == 0:
            now_str = datetime.now().strftime("%d.%m.%Y")
            defaults = [
                ("DWG-AVX-001", "Teknik Resim (PDF)", "Ana Gövde (Alt Kasa)", "Evet (CI)", "O-Ring kanal genişliği ve pürüzsüzlük (Ra 1.6)", "Rev A", "Onaylandı", "Harici CAD", "", "", now_str),
                ("STP-AVX-001", "3D CAD Modeli (STEP)", "Ana Gövde 3D Katı Model", "Evet (CI)", "Dış kontur ve montaj delik eksenleri", "Rev A", "Onaylandı", "Harici CAD", "", "", now_str),
                ("DWG-AVX-002", "Teknik Resim (PDF)", "Üst Kapak", "Hayır", "Dış form ölçüleri ve pah kırmalar", "Rev A", "Onaylandı", "Harici CAD", "", "", now_str),
                ("BOM-AVX-001", "Ürün Ağacı (BOM)", "Aviyonik Kasa Montaj Grubu", "Evet (CI)", "Vida sıkma tork değerleri (1.2 Nm ±0.1)", "Rev A", "Onaylandı", "ERP / Excel", "", "", now_str),
                ("SOP-AVX-001", "Montaj Talimatı (SOP)", "Sızdırmazlık ve Kapak Montajı", "Evet (CI)", "Sıralı torklama şemasına uyum", "Rev 01", "Hazırlanıyor", "Doküman", "", "", now_str)
            ]
            cursor.executemany(
                """INSERT INTO design_outputs 
                (dokuman_no, tur, parca_adi, kritik_kalem_ci, temel_karakteristik_kc, revizyon, onay_durumu, kaynak_cad_yazilimi, dosya_yolu, sha256_hash, eklenme_tarihi) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                defaults
            )
            conn.commit()
        conn.close()

    def _build_ui(self):
        main_layout = QtGui.QVBoxLayout(self)

        grp = QtGui.QGroupBox("06 - Tasarım Çıktıları ve Kritik Kalemler")
        lyt = QtGui.QVBoxLayout(grp)

        # Anlik Arama Cubugu
        search_layout = QtGui.QHBoxLayout()
        lbl_search = QtGui.QLabel("Ara:")
        lbl_search.setStyleSheet("font-weight: bold;")
        self.txt_search = QtGui.QLineEdit()
        self.txt_search.setPlaceholderText("Doküman No, Parça Adı, Dosya Adı veya Tür yazarak filtreleyin...")
        try:
            self.txt_search.setClearButtonEnabled(True)
        except Exception:
            pass
        self.txt_search.textChanged.connect(self.filter_table)
        search_layout.addWidget(lbl_search)
        search_layout.addWidget(self.txt_search)
        lyt.addLayout(search_layout)

        self.tbl_out = QtGui.QTableWidget(0, 11)
        self.tbl_out.setHorizontalHeaderLabels([
            "Doküman No", "Tür", "Parça / Montaj Adı", "Kritik Kalem (CI)",
            "Temel Karakteristik (KC)", "Revizyon", "Durum",
            "Kaynak Yazılım", "Dosya Yolu", "SHA-256", "Tarih"
        ])
        self.tbl_out.horizontalHeader().setStretchLastSection(True)
        self.tbl_out.setColumnWidth(0, 125)
        self.tbl_out.setColumnWidth(1, 155)
        self.tbl_out.setColumnWidth(2, 175)
        self.tbl_out.setColumnWidth(3, 110)
        self.tbl_out.setColumnWidth(4, 220)
        self.tbl_out.setColumnWidth(5, 70)
        self.tbl_out.setColumnWidth(6, 100)
        self.tbl_out.setColumnWidth(7, 110)
        self.tbl_out.setColumnWidth(8, 210)
        lyt.addWidget(self.tbl_out)

        btn_layout = QtGui.QHBoxLayout()
        self.btn_add = QtGui.QPushButton("+ Yeni Çıktı Ekle")
        self.btn_add.clicked.connect(self.add_row)

        self.btn_del = QtGui.QPushButton("- Satırı Sil")
        self.btn_del.clicked.connect(self.delete_row)

        self.btn_save = QtGui.QPushButton("Kaydet")
        self.btn_save.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold;")
        self.btn_save.clicked.connect(self.save_data)

        self.btn_checkin = QtGui.QPushButton("Dosya Yükle (Kasaya Al)")
        self.btn_checkin.setStyleSheet("background-color: #ef6c00; color: white; font-weight: bold;")
        self.btn_checkin.clicked.connect(self.checkin_cad_file)

        self.btn_checkin_fc_sel = QtGui.QPushButton("Seçili 3D Parçayı Aktar")
        self.btn_checkin_fc_sel.setStyleSheet("background-color: #6a1b9a; color: white; font-weight: bold;")
        self.btn_checkin_fc_sel.clicked.connect(self.checkin_selected_freecad_part)

        self.btn_open_os = QtGui.QPushButton("Dosyayı Aç")
        self.btn_open_os.clicked.connect(self.open_in_os)

        self.btn_open_fc = QtGui.QPushButton("3D Modeli Görüntüle")
        self.btn_open_fc.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold;")
        self.btn_open_fc.clicked.connect(self.open_in_freecad)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_del)
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_checkin)
        btn_layout.addWidget(self.btn_checkin_fc_sel)
        btn_layout.addWidget(self.btn_open_os)
        btn_layout.addWidget(self.btn_open_fc)
        btn_layout.addStretch()
        lyt.addLayout(btn_layout)

        main_layout.addWidget(grp)

    def filter_table(self, query_text):
        """Arama kutusundaki metne gore tablo satirlarini anlik olarak suzer."""
        q = str(query_text).strip().lower()
        for r in range(self.tbl_out.rowCount()):
            if not q:
                self.tbl_out.setRowHidden(r, False)
                continue
            row_texts = []
            for c in range(self.tbl_out.columnCount()):
                item = self.tbl_out.item(r, c)
                if item and item.text():
                    row_texts.append(item.text().lower())
                else:
                    w = self.tbl_out.cellWidget(r, c)
                    if w and hasattr(w, "currentText"):
                        row_texts.append(w.currentText().lower())
            matched = any(q in t for t in row_texts)
            self.tbl_out.setRowHidden(r, not matched)

    def _populate_row(self, r_idx, row_data):
        dok_no, tur, parca, ci, kc, rev, durum, kaynak, yol, sha, tarih = row_data

        self.tbl_out.setItem(r_idx, 0, QtGui.QTableWidgetItem(str(dok_no)))

        cmb_tur = QtGui.QComboBox()
        cmb_tur.setEditable(True)
        cmb_tur.addItems([
            "3D CAD Modeli (STEP)",
            "Teknik Resim (PDF)",
            "Sac Açınım (DXF)",
            "Ürün Ağacı (BOM)",
            "Montaj Talimatı (SOP)",
            "Yerel CAD Dosyası",
            "Diğer"
        ])
        cmb_tur.setEditText(str(tur))
        cmb_tur.currentIndexChanged.connect(lambda _idx, w=cmb_tur: self._on_type_changed(w, w.currentText()))
        self.tbl_out.setCellWidget(r_idx, 1, cmb_tur)

        self.tbl_out.setItem(r_idx, 2, QtGui.QTableWidgetItem(str(parca)))

        cmb_ci = QtGui.QComboBox()
        cmb_ci.addItems(["Hayır", "Evet (CI)"])
        if "Evet" in str(ci):
            cmb_ci.setCurrentIndex(1)
        self.tbl_out.setCellWidget(r_idx, 3, cmb_ci)

        self.tbl_out.setItem(r_idx, 4, QtGui.QTableWidgetItem(str(kc)))
        self.tbl_out.setItem(r_idx, 5, QtGui.QTableWidgetItem(str(rev)))

        cmb_durum = QtGui.QComboBox()
        cmb_durum.addItems(["Hazırlanıyor", "İncelemede", "Onaylandı", "Arşiv (Eski Rev)"])
        idx_d = cmb_durum.findText(str(durum))
        if idx_d >= 0:
            cmb_durum.setCurrentIndex(idx_d)
        self.tbl_out.setCellWidget(r_idx, 6, cmb_durum)

        cmb_kaynak = QtGui.QComboBox()
        cmb_kaynak.setEditable(True)
        cmb_kaynak.addItems(["Harici CAD", "SolidWorks", "Shapr3D", "Inventor / Catia", "FreeCAD", "ERP / Excel", "Doküman"])
        cmb_kaynak.setEditText(str(kaynak))
        self.tbl_out.setCellWidget(r_idx, 7, cmb_kaynak)

        item_yol = QtGui.QTableWidgetItem(str(yol) if yol else "")
        item_yol.setFlags(item_yol.flags() ^ QtCore.Qt.ItemIsEditable)
        self.tbl_out.setItem(r_idx, 8, item_yol)

        item_sha = QtGui.QTableWidgetItem(str(sha) if sha else "")
        item_sha.setFlags(item_sha.flags() ^ QtCore.Qt.ItemIsEditable)
        self.tbl_out.setItem(r_idx, 9, item_sha)

        item_tar = QtGui.QTableWidgetItem(str(tarih) if tarih else "")
        item_tar.setFlags(item_tar.flags() ^ QtCore.Qt.ItemIsEditable)
        self.tbl_out.setItem(r_idx, 10, item_tar)

        if "Evet" in str(ci):
            self.tbl_out.item(r_idx, 0).setBackground(QtGui.QColor("#ffe0b2"))
        if str(durum) == "Onaylandı":
            self.tbl_out.item(r_idx, 5).setBackground(QtGui.QColor("#c8e6c9"))

    def load_data(self):
        if not self.db:
            return
        self._is_loading = True
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("""SELECT dokuman_no, tur, parca_adi, kritik_kalem_ci, temel_karakteristik_kc, 
                          revizyon, onay_durumu, kaynak_cad_yazilimi, dosya_yolu, sha256_hash, eklenme_tarihi 
                          FROM design_outputs ORDER BY dokuman_no""")
        rows = cursor.fetchall()
        self.tbl_out.setRowCount(0)
        for r_idx, row in enumerate(rows):
            self.tbl_out.insertRow(r_idx)
            self._populate_row(r_idx, row)
        conn.close()
        self._is_loading = False
        self.filter_table(self.txt_search.text())

    def add_row(self):
        # Yeni satir eklerken aktif arama filtresini temizle ki yeni satir gorunsun
        if self.txt_search.text():
            self.txt_search.clear()
        r = self.tbl_out.rowCount()
        self.tbl_out.insertRow(r)
        now_str = datetime.now().strftime("%d.%m.%Y")
        default_tur = "3D CAD Modeli (STEP)"
        prefix = self._get_prefix_for_type(default_tur)
        next_doc_no = self._generate_next_doc_no(prefix, exclude_row=r)

        default_part_name = "Yeni Parça"
        try:
            sel = FreeCADGui.Selection.getSelection()
            if sel and hasattr(sel[0], "Label"):
                default_part_name = sel[0].Label
        except Exception:
            pass

        self._is_loading = True
        self._populate_row(
            r,
            (next_doc_no, default_tur, default_part_name, "Hayır", "Belirtilmedi", "Rev A", "Hazırlanıyor", "FreeCAD", "", "", now_str)
        )
        self._is_loading = False

    def delete_row(self):
        r = self.tbl_out.currentRow()
        if r >= 0:
            self.tbl_out.removeRow(r)

    def save_data(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM design_outputs")
        for r in range(self.tbl_out.rowCount()):
            dok_no = self.tbl_out.item(r, 0).text().strip() if self.tbl_out.item(r, 0) else f"DOC-{r+1:03d}"
            tur = self.tbl_out.cellWidget(r, 1).currentText()
            parca = self.tbl_out.item(r, 2).text() if self.tbl_out.item(r, 2) else ""
            ci = self.tbl_out.cellWidget(r, 3).currentText()
            kc = self.tbl_out.item(r, 4).text() if self.tbl_out.item(r, 4) else ""
            rev = self.tbl_out.item(r, 5).text().strip() if self.tbl_out.item(r, 5) else "Rev A"
            durum = self.tbl_out.cellWidget(r, 6).currentText()
            kaynak = self.tbl_out.cellWidget(r, 7).currentText()
            yol = self.tbl_out.item(r, 8).text() if self.tbl_out.item(r, 8) else ""
            sha = self.tbl_out.item(r, 9).text() if self.tbl_out.item(r, 9) else ""
            tarih = self.tbl_out.item(r, 10).text() if self.tbl_out.item(r, 10) else datetime.now().strftime("%d.%m.%Y")

            cursor.execute(
                """INSERT OR REPLACE INTO design_outputs 
                (dokuman_no, tur, parca_adi, kritik_kalem_ci, temel_karakteristik_kc, revizyon, onay_durumu, kaynak_cad_yazilimi, dosya_yolu, sha256_hash, eklenme_tarihi) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (dok_no, tur, parca, ci, kc, rev, durum, kaynak, yol, sha, tarih)
            )
        conn.commit()
        conn.close()
        self.load_data()
        QtGui.QMessageBox.information(self, "Bilgi", "Tasarım çıktıları kaydedildi.")

    def checkin_cad_file(self):
        if not self.db:
            return
        row = self.tbl_out.currentRow()
        if row < 0:
            QtGui.QMessageBox.warning(self, "Uyarı", "Lütfen dosya yüklemek istediğiniz satırı seçin.")
            return

        file_path, _ = QtGui.QFileDialog.getOpenFileName(
            self, "Dosya Seç", "",
            "Tüm Mühendislik Dosyaları (*.*);;STEP Modelleri (*.step *.stp);;PDF Teknik Resimler (*.pdf);;DXF Açınımlar (*.dxf)"
        )
        if not file_path:
            return

        dok_no = self.tbl_out.item(row, 0).text().strip().replace(" ", "_")
        rev = self.tbl_out.item(row, 5).text().strip().replace(" ", "")
        orig_stem, ext = os.path.splitext(os.path.basename(file_path))

        # Eger Parca Adi 'Yeni Parça' veya bossa yuklenen dosyanin kendi adini yaz
        cur_part_name = self.tbl_out.item(row, 2).text().strip() if self.tbl_out.item(row, 2) else ""
        if not cur_part_name or cur_part_name == "Yeni Parça":
            self.tbl_out.item(row, 2).setText(orig_stem)
            cur_part_name = orig_stem

        # Hibrit Dosya Adi: DokumanNo_Rev_OkunabilirIsim.ext
        safe_suffix = self._sanitize_filename(cur_part_name)
        new_name = f"{dok_no}_{rev}_{safe_suffix}{ext}" if safe_suffix else f"{dok_no}_{rev}{ext}"

        try:
            rel_path, file_hash = self.db.vault_checkin_file(file_path, 5, new_name, lock_readonly=True)
            self.tbl_out.item(row, 8).setText(rel_path)
            self.tbl_out.item(row, 9).setText(file_hash)
            self.tbl_out.item(row, 10).setText(datetime.now().strftime("%d.%m.%Y %H:%M"))

            cmb_durum = self.tbl_out.cellWidget(row, 6)
            if cmb_durum:
                idx = cmb_durum.findText("Onaylandı")
                if idx >= 0:
                    cmb_durum.setCurrentIndex(idx)

            self.save_data()
            QtGui.QMessageBox.information(
                self, "Bilgi",
                f"Dosya kasaya alındı ve kilitlendi.\n\nDosya: {new_name}\nSHA-256: {file_hash[:24]}..."
            )
        except Exception as e:
            QtGui.QMessageBox.critical(self, "Hata", str(e))

    def checkin_selected_freecad_part(self):
        if not self.db:
            QtGui.QMessageBox.warning(self, "Uyarı", "Önce bir proje klasörü seçmelisiniz.")
            return

        row = self.tbl_out.currentRow()
        if row < 0:
            QtGui.QMessageBox.warning(self, "Uyarı", "Lütfen tabloda ilgili satırı seçin.")
            return

        sel = FreeCADGui.Selection.getSelection()
        if not sel:
            QtGui.QMessageBox.warning(self, "Uyarı", "Lütfen FreeCAD ekranında bir 3D parça seçin.")
            return

        valid_objs = [o for o in sel if hasattr(o, "Shape") and o.Shape and not o.Shape.isNull()]
        if not valid_objs:
            QtGui.QMessageBox.warning(self, "Uyarı", "Seçilen öğede 3D geometri bulunamadı.")
            return

        dok_no = self.tbl_out.item(row, 0).text().strip().replace(" ", "_")
        rev = self.tbl_out.item(row, 5).text().strip().replace(" ", "")

        try:
            if len(valid_objs) == 1:
                obj = valid_objs[0]
                shape_to_export = obj.Shape
                part_label = obj.Label
            else:
                import Part
                shape_to_export = Part.makeCompound([o.Shape for o in valid_objs])
                part_label = " + ".join([o.Label for o in valid_objs[:3]])

            bb = shape_to_export.BoundBox
            dim_info = f"{bb.XLength:.1f} x {bb.YLength:.1f} x {bb.ZLength:.1f} mm"

            cur_part_name = self.tbl_out.item(row, 2).text().strip() if self.tbl_out.item(row, 2) else ""
            if not cur_part_name or cur_part_name == "Yeni Parça":
                self.tbl_out.item(row, 2).setText(f"{part_label} ({dim_info})")
                suffix_source = part_label
            else:
                suffix_source = cur_part_name

            safe_suffix = self._sanitize_filename(suffix_source)
            new_name = f"{dok_no}_{rev}_{safe_suffix}.step" if safe_suffix else f"{dok_no}_{rev}.step"

            target_dir = os.path.join(self.db.root_path, self.db.FOLDERS[5])
            dest_path = os.path.join(target_dir, new_name)

            if os.path.exists(dest_path):
                os.chmod(dest_path, stat.S_IWRITE)

            shape_to_export.exportStep(dest_path)

            file_hash = self.db.calculate_sha256(dest_path)
            os.chmod(dest_path, stat.S_IREAD)
            rel_path = os.path.relpath(dest_path, self.db.root_path)

            cmb_kaynak = self.tbl_out.cellWidget(row, 7)
            if cmb_kaynak:
                cmb_kaynak.setEditText("FreeCAD")

            cmb_durum = self.tbl_out.cellWidget(row, 6)
            if cmb_durum:
                idx = cmb_durum.findText("Onaylandı")
                if idx >= 0:
                    cmb_durum.setCurrentIndex(idx)

            self.tbl_out.item(row, 8).setText(rel_path)
            self.tbl_out.item(row, 9).setText(file_hash)
            self.tbl_out.item(row, 10).setText(datetime.now().strftime("%d.%m.%Y %H:%M"))

            self.save_data()
            QtGui.QMessageBox.information(
                self, "Bilgi",
                f"Seçili 3D parça kasaya aktarıldı.\n\nParça: {part_label}\nÖlçüler: {dim_info}\nDosya: {new_name}"
            )
        except Exception as e:
            QtGui.QMessageBox.critical(self, "Hata", str(e))

    def open_in_os(self):
        if not self.db:
            return
        row = self.tbl_out.currentRow()
        if row < 0:
            return
        rel_path = self.tbl_out.item(row, 8).text()
        if not rel_path:
            QtGui.QMessageBox.warning(self, "Uyarı", "Bu satıra henüz bir dosya yüklenmemiş.")
            return
        full_path = os.path.join(self.db.root_path, rel_path)
        if os.path.exists(full_path):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(full_path))
        else:
            QtGui.QMessageBox.critical(self, "Hata", f"Dosya bulunamadı:\n{full_path}")

    def open_in_freecad(self):
        if not self.db:
            return
        row = self.tbl_out.currentRow()
        if row < 0:
            QtGui.QMessageBox.warning(self, "Uyarı", "Lütfen bir satır seçin.")
            return

        rel_path = self.tbl_out.item(row, 8).text()
        if not rel_path:
            QtGui.QMessageBox.warning(self, "Uyarı", "Bu satıra bağlı bir 3D model dosyası yok.")
            return

        full_path = os.path.join(self.db.root_path, rel_path)
        if not os.path.exists(full_path):
            QtGui.QMessageBox.critical(self, "Hata", f"Dosya bulunamadı:\n{full_path}")
            return

        ext = os.path.splitext(full_path)[1].lower()
        try:
            if ext == ".fcstd":
                FreeCAD.openDocument(full_path)
            elif ext in (".step", ".stp", ".iges", ".igs", ".brep"):
                import ImportGui
                ImportGui.open(full_path)
            else:
                QtGui.QMessageBox.warning(
                    self, "Uyarı",
                    f"'{ext}' dosyaları 3D görüntüleyicide açılamaz. 'Dosyayı Aç' butonunu kullanın."
                )
        except Exception as e:
            QtGui.QMessageBox.critical(self, "Hata", str(e))