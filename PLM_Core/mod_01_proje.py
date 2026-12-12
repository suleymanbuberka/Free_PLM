# -*- coding: utf-8 -*-
import os
import html
import getpass
from datetime import datetime, timedelta
from PySide import QtGui, QtCore

class Mod01ProjeWidget(QtGui.QWidget):
    def __init__(self, db_manager, parent=None):
        super(Mod01ProjeWidget, self).__init__(parent)
        self.db = db_manager
        self._build_ui()

    def set_database(self, db_manager):
        self.db = db_manager
        self.load_data()

    @staticmethod
    def _parse_date(date_str):
        if not date_str:
            return None
        s = str(date_str).strip()
        for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(s, fmt)
            except Exception:
                pass
        return None

    def _build_ui(self):
        main_layout = QtGui.QVBoxLayout(self)

        # 01 - Proje Kunyesi
        grp_meta = QtGui.QGroupBox("01 - Proje Künyesi ve Onay Makamları")
        meta_layout = QtGui.QVBoxLayout(grp_meta)

        self.tbl_meta = QtGui.QTableWidget(0, 4)
        self.tbl_meta.setHorizontalHeaderLabels(["Kategori", "Değer / Açıklama", "Sorumlu / Birim", "Son Güncelleme"])
        self.tbl_meta.horizontalHeader().setStretchLastSection(True)
        self.tbl_meta.setColumnWidth(0, 200)
        self.tbl_meta.setColumnWidth(1, 340)
        self.tbl_meta.setColumnWidth(2, 200)
        meta_layout.addWidget(self.tbl_meta)

        btn_meta_layout = QtGui.QHBoxLayout()
        self.btn_save_meta = QtGui.QPushButton("Künyeyi Kaydet")
        self.btn_save_meta.clicked.connect(self.save_meta_data)

        self.btn_sign_row = QtGui.QPushButton("Dijital Onayla")
        self.btn_sign_row.setStyleSheet("background-color: #2e7d32; color: white; font-weight: bold;")
        self.btn_sign_row.clicked.connect(self.sign_selected_meta_row)

        btn_meta_layout.addWidget(self.btn_save_meta)
        btn_meta_layout.addWidget(self.btn_sign_row)
        btn_meta_layout.addStretch()
        meta_layout.addLayout(btn_meta_layout)

        # 02 - Proje Plani ve Zaman Cizelgesi
        grp_plan = QtGui.QGroupBox("02 - Proje Planı ve Zaman Çizelgesi")
        plan_layout = QtGui.QVBoxLayout(grp_plan)

        self.tbl_plan = QtGui.QTableWidget(0, 10)
        self.tbl_plan.setHorizontalHeaderLabels([
            "Aşama No", "Tür", "Aşama / Görev Adı", "Sorumlu",
            "Başlangıç (GG.AA.YYYY)", "Hedef Tarih (GG.AA.YYYY)", "İlerleme",
            "Kontrol Kapısı", "Durum", "Kanıt Doküman"
        ])
        self.tbl_plan.horizontalHeader().setStretchLastSection(True)
        self.tbl_plan.setColumnWidth(0, 70)
        self.tbl_plan.setColumnWidth(1, 130)
        self.tbl_plan.setColumnWidth(2, 230)
        self.tbl_plan.setColumnWidth(3, 110)
        self.tbl_plan.setColumnWidth(4, 130)
        self.tbl_plan.setColumnWidth(5, 135)
        self.tbl_plan.setColumnWidth(6, 70)
        self.tbl_plan.setColumnWidth(7, 155)
        self.tbl_plan.setColumnWidth(8, 105)
        plan_layout.addWidget(self.tbl_plan)

        # Plan Butonlari - Satir 1
        btn_plan_row1 = QtGui.QHBoxLayout()
        self.btn_add_task = QtGui.QPushButton("+ Görev Ekle")
        self.btn_add_task.clicked.connect(lambda: self.add_plan_row("Görev"))

        self.btn_add_ms = QtGui.QPushButton("+ Kilometre Taşı Ekle")
        self.btn_add_ms.setStyleSheet("background-color: #f9a825; color: black; font-weight: bold;")
        self.btn_add_ms.clicked.connect(lambda: self.add_plan_row("◆ Kilometre Taşı"))

        self.btn_del_plan = QtGui.QPushButton("- Satırı Sil")
        self.btn_del_plan.clicked.connect(self.delete_plan_row)

        self.btn_save_plan = QtGui.QPushButton("Planı Kaydet")
        self.btn_save_plan.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold;")
        self.btn_save_plan.clicked.connect(self.save_plan_data)

        self.btn_attach_plan_doc = QtGui.QPushButton("Kanıt Ekle")
        self.btn_attach_plan_doc.clicked.connect(self.attach_evidence_to_plan)

        self.btn_open_plan_doc = QtGui.QPushButton("Kanıtı Görüntüle")
        self.btn_open_plan_doc.clicked.connect(self.open_plan_evidence)

        btn_plan_row1.addWidget(self.btn_add_task)
        btn_plan_row1.addWidget(self.btn_add_ms)
        btn_plan_row1.addWidget(self.btn_del_plan)
        btn_plan_row1.addWidget(self.btn_save_plan)
        btn_plan_row1.addWidget(self.btn_attach_plan_doc)
        btn_plan_row1.addWidget(self.btn_open_plan_doc)
        btn_plan_row1.addStretch()
        plan_layout.addLayout(btn_plan_row1)

        # Plan Cikti Butonlari - Satir 2
        btn_plan_row2 = QtGui.QHBoxLayout()
        self.btn_export_gantt_pdf = QtGui.QPushButton("Zaman Çizelgesi (PDF/HTML)")
        self.btn_export_gantt_pdf.setStyleSheet("background-color: #6a1b9a; color: white; font-weight: bold; padding: 5px 14px;")
        self.btn_export_gantt_pdf.clicked.connect(self.export_gantt_html_pdf)

        self.btn_export_gantt_xls = QtGui.QPushButton("Zaman Çizelgesi (Excel)")
        self.btn_export_gantt_xls.setStyleSheet("background-color: #1b5e20; color: white; font-weight: bold; padding: 5px 14px;")
        self.btn_export_gantt_xls.clicked.connect(self.export_gantt_excel)

        btn_plan_row2.addWidget(self.btn_export_gantt_pdf)
        btn_plan_row2.addWidget(self.btn_export_gantt_xls)
        btn_plan_row2.addStretch()
        plan_layout.addLayout(btn_plan_row2)

        main_layout.addWidget(grp_meta, 2)
        main_layout.addWidget(grp_plan, 3)

    def _populate_plan_row(self, r_idx, row_data):
        asama, tur, gorev, sorumlu, bas_tar, hedef_tar, ilerleme, kapi, durum, kanit = row_data
        is_ms = ("Kilometre" in str(tur))

        dt_hedef = self._parse_date(hedef_tar)
        is_overdue = bool(dt_hedef and dt_hedef.date() < datetime.now().date() and str(durum) != "Tamamlandı")

        item_asama = QtGui.QTableWidgetItem(str(asama))
        self.tbl_plan.setItem(r_idx, 0, item_asama)

        cmb_tur = QtGui.QComboBox()
        cmb_tur.addItems(["Görev", "◆ Kilometre Taşı"])
        cmb_tur.setCurrentIndex(1 if is_ms else 0)
        self.tbl_plan.setCellWidget(r_idx, 1, cmb_tur)

        item_gorev = QtGui.QTableWidgetItem(str(gorev))
        if is_ms:
            f = item_gorev.font()
            f.setBold(True)
            item_gorev.setFont(f)
            item_gorev.setBackground(QtGui.QColor("#fff8e1"))
            item_asama.setBackground(QtGui.QColor("#ffe082"))
        self.tbl_plan.setItem(r_idx, 2, item_gorev)

        self.tbl_plan.setItem(r_idx, 3, QtGui.QTableWidgetItem(str(sorumlu)))
        self.tbl_plan.setItem(r_idx, 4, QtGui.QTableWidgetItem(str(bas_tar) if bas_tar else str(hedef_tar)))

        item_hedef = QtGui.QTableWidgetItem(str(hedef_tar))
        if is_overdue:
            item_hedef.setBackground(QtGui.QColor("#ffcdd2"))
            item_hedef.setToolTip("Hedef tarih geçti.")
        elif str(durum) == "Tamamlandı":
            item_hedef.setBackground(QtGui.QColor("#c8e6c9"))
        self.tbl_plan.setItem(r_idx, 5, item_hedef)

        spn_prog = QtGui.QSpinBox()
        spn_prog.setRange(0, 100)
        spn_prog.setSingleStep(10)
        spn_prog.setSuffix("%")
        try:
            spn_prog.setValue(int(ilerleme) if ilerleme is not None else 0)
        except Exception:
            spn_prog.setValue(0)
        self.tbl_plan.setCellWidget(r_idx, 6, spn_prog)

        self.tbl_plan.setItem(r_idx, 7, QtGui.QTableWidgetItem(str(kapi)))

        cmb_durum = QtGui.QComboBox()
        cmb_durum.addItems(["Başlamadı", "Devam Ediyor", "Tamamlandı", "Askıda"])
        idx = cmb_durum.findText(str(durum))
        if idx >= 0:
            cmb_durum.setCurrentIndex(idx)
        self.tbl_plan.setCellWidget(r_idx, 8, cmb_durum)

        item_doc = QtGui.QTableWidgetItem(str(kanit) if kanit else "")
        item_doc.setFlags(item_doc.flags() ^ QtCore.Qt.ItemIsEditable)
        self.tbl_plan.setItem(r_idx, 9, item_doc)

    def load_data(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT kategori, deger, sorumlu_birim, son_guncelleme FROM project_meta ORDER BY id")
        rows = cursor.fetchall()
        self.tbl_meta.setRowCount(0)
        for r_idx, row in enumerate(rows):
            self.tbl_meta.insertRow(r_idx)
            for c_idx, val in enumerate(row):
                item = QtGui.QTableWidgetItem(str(val))
                if c_idx in (0, 3):
                    item.setFlags(item.flags() ^ QtCore.Qt.ItemIsEditable)
                if "ONAYLANDI" in str(val):
                    item.setBackground(QtGui.QColor("#c8e6c9"))
                elif "BEKLİYOR" in str(val):
                    item.setBackground(QtGui.QColor("#fff9c4"))
                self.tbl_meta.setItem(r_idx, c_idx, item)

        cursor.execute("""
            SELECT asama_no, tur, gorev_adi, sorumlu, baslangic_tarihi, hedef_tarih, ilerleme, kontrol_kapisi, durum, kanit_dosya
            FROM design_plan ORDER BY id
        """)
        p_rows = cursor.fetchall()
        self.tbl_plan.setRowCount(0)
        for r_idx, row in enumerate(p_rows):
            self.tbl_plan.insertRow(r_idx)
            self._populate_plan_row(r_idx, row)

        conn.close()

    def save_meta_data(self):
        if not self.db:
            return
        now = datetime.now().strftime("%d.%m.%Y %H:%M")
        conn = self.db.get_connection()
        cursor = conn.cursor()
        for r in range(self.tbl_meta.rowCount()):
            kat = self.tbl_meta.item(r, 0).text()
            deg = self.tbl_meta.item(r, 1).text()
            sor = self.tbl_meta.item(r, 2).text()
            cursor.execute(
                "UPDATE project_meta SET deger=?, sorumlu_birim=?, son_guncelleme=? WHERE kategori=?",
                (deg, sor, now, kat)
            )
        conn.commit()
        conn.close()
        self.load_data()
        QtGui.QMessageBox.information(self, "Bilgi", "Proje künyesi kaydedildi.")

    def sign_selected_meta_row(self):
        if not self.db:
            return
        row = self.tbl_meta.currentRow()
        if row < 0:
            QtGui.QMessageBox.warning(self, "Uyarı", "Lütfen bir onay satırı seçin.")
            return

        kat = self.tbl_meta.item(row, 0).text()
        if not kat.startswith("ONAY:"):
            QtGui.QMessageBox.warning(self, "Uyarı", "Sadece 'ONAY:' satırları dijital olarak imzalanabilir.")
            return

        os_user = getpass.getuser()
        signer_name, ok = QtGui.QInputDialog.getText(
            self, "Dijital Onay",
            f"Oturum: {os_user}\nOnaylayan Adı Soyadı ve Unvanı:",
            QtGui.QLineEdit.Normal, f"{os_user}"
        )
        if ok and signer_name.strip():
            now_str = datetime.now().strftime("%d.%m.%Y %H:%M")
            stamp = f"ONAYLANDI - {signer_name.strip()} ({os_user} | {now_str})"
            self.tbl_meta.item(row, 1).setText(stamp)
            self.save_meta_data()

    def add_plan_row(self, tur_tipi="Görev"):
        r = self.tbl_plan.rowCount()
        self.tbl_plan.insertRow(r)
        today_str = datetime.now().strftime("%d.%m.%Y")
        next_str = (datetime.now() + timedelta(days=14)).strftime("%d.%m.%Y")
        if "Kilometre" in tur_tipi:
            bas_tar, hedef_tar, ad, kapi = next_str, next_str, "Yeni Kilometre Taşı", "Kontrol Kapısı"
        else:
            bas_tar, hedef_tar, ad, kapi = today_str, next_str, "Yeni Görev", "Gözden Geçirme"

        self._populate_plan_row(
            r,
            (f"{r+1}.0", tur_tipi, ad, "İlgili Mühendis", bas_tar, hedef_tar, 0, kapi, "Başlamadı", "")
        )

    def delete_plan_row(self):
        r = self.tbl_plan.currentRow()
        if r >= 0:
            self.tbl_plan.removeRow(r)

    def save_plan_data(self):
        if not self.db:
            return
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM design_plan")
        for r in range(self.tbl_plan.rowCount()):
            asama = self.tbl_plan.item(r, 0).text() if self.tbl_plan.item(r, 0) else ""
            tur = self.tbl_plan.cellWidget(r, 1).currentText()
            gorev = self.tbl_plan.item(r, 2).text() if self.tbl_plan.item(r, 2) else ""
            sorumlu = self.tbl_plan.item(r, 3).text() if self.tbl_plan.item(r, 3) else ""
            bas_tar = self.tbl_plan.item(r, 4).text().strip() if self.tbl_plan.item(r, 4) else ""
            hedef_tar = self.tbl_plan.item(r, 5).text().strip() if self.tbl_plan.item(r, 5) else ""
            ilerleme = self.tbl_plan.cellWidget(r, 6).value()
            kapi = self.tbl_plan.item(r, 7).text() if self.tbl_plan.item(r, 7) else ""
            durum = self.tbl_plan.cellWidget(r, 8).currentText()
            kanit = self.tbl_plan.item(r, 9).text() if self.tbl_plan.item(r, 9) else ""

            if "Kilometre" in tur and hedef_tar:
                bas_tar = hedef_tar

            cursor.execute(
                """INSERT INTO design_plan
                (asama_no, tur, gorev_adi, sorumlu, baslangic_tarihi, hedef_tarih, ilerleme, kontrol_kapisi, durum, kanit_dosya)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (asama, tur, gorev, sorumlu, bas_tar, hedef_tar, ilerleme, kapi, durum, kanit)
            )
        conn.commit()
        conn.close()
        self.load_data()
        QtGui.QMessageBox.information(self, "Bilgi", "Proje planı kaydedildi.")

    def attach_evidence_to_plan(self):
        if not self.db:
            return
        row = self.tbl_plan.currentRow()
        if row < 0:
            QtGui.QMessageBox.warning(self, "Uyarı", "Lütfen kanıt eklemek istediğiniz satırı seçin.")
            return

        file_path, _ = QtGui.QFileDialog.getOpenFileName(
            self, "Kanıt Dokümanı Seç", "", "Tüm Dosyalar (*.*)"
        )
        if not file_path:
            return

        asama_no = self.tbl_plan.item(row, 0).text().replace(".", "_")
        ext = os.path.splitext(file_path)[1]
        orig_name = os.path.splitext(os.path.basename(file_path))[0]
        new_name = f"PLAN_ASAMA_{asama_no}_{orig_name}{ext}"

        try:
            rel_path, file_hash = self.db.vault_checkin_file(file_path, 0, new_name, lock_readonly=True)
            self.tbl_plan.item(row, 9).setText(rel_path)
            self.save_plan_data()
            QtGui.QMessageBox.information(
                self, "Bilgi",
                f"Kanıt dokümanı kasaya eklendi ve kilitlendi.\n\nKonum: {rel_path}\nSHA-256: {file_hash[:24]}..."
            )
        except Exception as e:
            QtGui.QMessageBox.critical(self, "Hata", f"Dosya eklenirken hata oluştu:\n{str(e)}")

    def open_plan_evidence(self):
        if not self.db:
            return
        row = self.tbl_plan.currentRow()
        if row < 0:
            return
        rel_path = self.tbl_plan.item(row, 9).text()
        if not rel_path:
            QtGui.QMessageBox.warning(self, "Bilgi", "Bu satıra bağlı bir kanıt dokümanı yok.")
            return
        full_path = os.path.join(self.db.root_path, rel_path)
        if os.path.exists(full_path):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(full_path))
        else:
            QtGui.QMessageBox.critical(self, "Hata", f"Dosya bulunamadı:\n{full_path}")

    def _collect_plan_items_for_export(self):
        items = []
        for r in range(self.tbl_plan.rowCount()):
            asama = self.tbl_plan.item(r, 0).text() if self.tbl_plan.item(r, 0) else ""
            tur = self.tbl_plan.cellWidget(r, 1).currentText()
            gorev = self.tbl_plan.item(r, 2).text() if self.tbl_plan.item(r, 2) else ""
            sorumlu = self.tbl_plan.item(r, 3).text() if self.tbl_plan.item(r, 3) else ""
            bas_str = self.tbl_plan.item(r, 4).text().strip() if self.tbl_plan.item(r, 4) else ""
            bit_str = self.tbl_plan.item(r, 5).text().strip() if self.tbl_plan.item(r, 5) else ""
            ilerleme = self.tbl_plan.cellWidget(r, 6).value()
            kapi = self.tbl_plan.item(r, 7).text() if self.tbl_plan.item(r, 7) else ""
            durum = self.tbl_plan.cellWidget(r, 8).currentText()

            dt_bit = self._parse_date(bit_str) or datetime.now()
            dt_bas = self._parse_date(bas_str) or dt_bit
            if dt_bas > dt_bit:
                dt_bas = dt_bit

            items.append({
                "asama": asama,
                "tur": tur,
                "is_ms": ("Kilometre" in tur),
                "gorev": gorev,
                "sorumlu": sorumlu,
                "bas_str": dt_bas.strftime("%d.%m.%Y"),
                "bit_str": dt_bit.strftime("%d.%m.%Y"),
                "dt_bas": dt_bas,
                "dt_bit": dt_bit,
                "ilerleme": ilerleme,
                "kapi": kapi,
                "durum": durum
            })
        return items

    def _get_project_title(self):
        if not self.db:
            return "Mühendislik Projesi"
        conn = self.db.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT deger FROM project_meta WHERE kategori='Proje Kodu & Adı'")
        r = cursor.fetchone()
        conn.close()
        return r[0] if r else "Mühendislik Projesi"

    def export_gantt_html_pdf(self):
        if not self.db:
            QtGui.QMessageBox.warning(self, "Uyarı", "Önce bir proje klasörü seçmelisiniz.")
            return

        items = self._collect_plan_items_for_export()
        if not items:
            QtGui.QMessageBox.warning(self, "Uyarı", "Plan tablosunda veri bulunamadı.")
            return

        proj_title = self._get_project_title()
        min_date = min(it["dt_bas"] for it in items) - timedelta(days=5)
        max_date = max(it["dt_bit"] for it in items) + timedelta(days=15)
        total_days = max((max_date - min_date).days, 1)

        left_w = 340
        chart_w = 780
        right_pad = 145
        svg_w = left_w + chart_w + right_pad
        row_h = 36
        header_h = 52
        svg_h = header_h + len(items) * row_h + 30

        def date_to_x(dt):
            ratio = (dt - min_date).days / float(total_days)
            return left_w + ratio * chart_w

        svg_lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" style="font-family:Segoe UI, Arial, sans-serif; background:#ffffff; border:1px solid #d0d7de;">',
            f'<rect x="0" y="0" width="{svg_w}" height="{header_h}" fill="#1565c0"/>',
            f'<text x="14" y="32" fill="#ffffff" font-size="13" font-weight="bold">Proje Aşamaları</text>'
        ]

        cur = datetime(min_date.year, min_date.month, 1)
        ay_adlari = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
        while cur <= max_date:
            if cur >= min_date:
                gx = date_to_x(cur)
                svg_lines.append(f'<line x1="{gx:.1f}" y1="{header_h}" x2="{gx:.1f}" y2="{svg_h - 15}" stroke="#e0e0e0" stroke-width="1"/>')
                label = f"{ay_adlari[cur.month - 1]} {str(cur.year)[2:]}"
                svg_lines.append(f'<text x="{gx + 4:.1f}" y="32" fill="#ffffff" font-size="11" font-weight="bold">{label}</text>')
            if cur.month == 12:
                cur = datetime(cur.year + 1, 1, 1)
            else:
                cur = datetime(cur.year, cur.month + 1, 1)

        today_dt = datetime.now()
        for idx, it in enumerate(items):
            y = header_h + idx * row_h
            bg = "#fffde7" if it["is_ms"] else ("#f8f9fa" if idx % 2 == 0 else "#ffffff")
            svg_lines.append(f'<rect x="0" y="{y}" width="{svg_w}" height="{row_h}" fill="{bg}"/>')
            svg_lines.append(f'<line x1="0" y1="{y + row_h}" x2="{svg_w}" y2="{y + row_h}" stroke="#eceff1" stroke-width="1"/>')

            short_name = it["gorev"][:38] + ("..." if len(it["gorev"]) > 38 else "")
            prefix_icon = "◆ " if it["is_ms"] else ""
            fw = "bold" if it["is_ms"] else "normal"
            txt_color = "#b26a00" if it["is_ms"] else "#263238"
            svg_lines.append(
                f'<text x="12" y="{y + 22}" fill="{txt_color}" font-size="11.5" font-weight="{fw}">'
                f'{html.escape(it["asama"])} {prefix_icon}{html.escape(short_name)}</text>'
            )

            x1 = date_to_x(it["dt_bas"])
            x2 = date_to_x(it["dt_bit"])
            cy = y + row_h / 2.0

            is_overdue = (it["dt_bit"].date() < today_dt.date() and it["durum"] != "Tamamlandı")

            if it["is_ms"]:
                fill_ms = "#2e7d32" if it["durum"] == "Tamamlandı" else ("#c62828" if is_overdue else "#f9a825")
                pts = f"{x2:.1f},{cy - 9:.1f} {x2 + 9:.1f},{cy:.1f} {x2:.1f},{cy + 9:.1f} {x2 - 9:.1f},{cy:.1f}"
                svg_lines.append(f'<polygon points="{pts}" fill="{fill_ms}" stroke="#3e2723" stroke-width="1.2"/>')
                svg_lines.append(f'<text x="{x2 + 13:.1f}" y="{cy + 4:.1f}" fill="#37474f" font-size="10.5" font-weight="bold">{it["bit_str"]}</text>')
            else:
                bar_w = max(x2 - x1, 8.0)
                bar_color = "#2e7d32" if it["durum"] == "Tamamlandı" else ("#c62828" if is_overdue else "#1976d2")
                svg_lines.append(f'<rect x="{x1:.1f}" y="{y + 9}" width="{bar_w:.1f}" height="18" rx="4" fill="#bbdefb" stroke="{bar_color}" stroke-width="1"/>')
                prog_w = bar_w * (it["ilerleme"] / 100.0)
                if prog_w > 0:
                    svg_lines.append(f'<rect x="{x1:.1f}" y="{y + 9}" width="{prog_w:.1f}" height="18" rx="4" fill="{bar_color}"/>')
                svg_lines.append(f'<text x="{x1 + bar_w + 6:.1f}" y="{cy + 4:.1f}" fill="#37474f" font-size="10">%{it["ilerleme"]} ({it["bit_str"]})</text>')

        if min_date <= today_dt <= max_date:
            tx = date_to_x(today_dt)
            svg_lines.append(f'<line x1="{tx:.1f}" y1="{header_h}" x2="{tx:.1f}" y2="{svg_h - 15}" stroke="#d32f2f" stroke-width="1.8" stroke-dasharray="5,3"/>')
            svg_lines.append(f'<text x="{tx + 3:.1f}" y="{header_h + 13}" fill="#d32f2f" font-size="10" font-weight="bold">Bugün ({today_dt.strftime("%d.%m.%Y")})</text>')

        svg_lines.append('</svg>')
        svg_str = "\n".join(svg_lines)

        table_rows = []
        for it in items:
            row_style = "background-color:#fff8e1; font-weight:bold;" if it["is_ms"] else ""
            table_rows.append(
                f"<tr style='{row_style}'>"
                f"<td>{html.escape(it['asama'])}</td>"
                f"<td>{html.escape(it['tur'])}</td>"
                f"<td>{html.escape(it['gorev'])}</td>"
                f"<td>{html.escape(it['sorumlu'])}</td>"
                f"<td>{it['bas_str']}</td>"
                f"<td>{it['bit_str']}</td>"
                f"<td>%{it['ilerleme']}</td>"
                f"<td>{html.escape(it['kapi'])}</td>"
                f"<td>{html.escape(it['durum'])}</td>"
                f"</tr>"
            )

        html_doc = f"""<!DOCTYPE html>
        <html lang="tr">
        <head>
            <meta charset="utf-8">
            <title>Proje Zaman Çizelgesi</title>
            <style>
                body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 22px; color: #263238; }}
                .top-bar {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #1565c0; padding-bottom: 10px; margin-bottom: 16px; }}
                .print-btn {{ background: #1565c0; color: white; border: none; padding: 8px 16px; font-weight: bold; border-radius: 4px; cursor: pointer; }}
                table {{ border-collapse: collapse; width: 100%; margin-top: 18px; font-size: 12px; }}
                th, td {{ border: 1px solid #cfd8dc; padding: 6px 8px; text-align: left; }}
                th {{ background-color: #1565c0; color: white; }}
                .legend {{ margin: 10px 0; font-size: 12px; }}
                .badge {{ display: inline-block; padding: 2px 8px; border-radius: 3px; margin-right: 10px; font-weight: bold; }}
                @media print {{ .no-print {{ display: none; }} @page {{ size: landscape; margin: 10mm; }} }}
            </style>
        </head>
        <body>
            <div class="top-bar">
                <div>
                    <h2 style="margin:0; color:#1565c0;">Proje Zaman Çizelgesi</h2>
                    <div style="font-size:13px; margin-top:4px;"><b>Proje:</b> {html.escape(proj_title)} | <b>Tarih:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}</div>
                </div>
                <button class="print-btn no-print" onclick="window.print()">Yazdır / PDF</button>
            </div>
            <div class="legend">
                <span class="badge" style="background:#f9a825; color:#000;">◆ Kilometre Taşı</span>
                <span class="badge" style="background:#2e7d32; color:#fff;">Tamamlandı</span>
                <span class="badge" style="background:#1976d2; color:#fff;">Planlı / Devam Ediyor</span>
                <span class="badge" style="background:#c62828; color:#fff;">Gecikmiş</span>
            </div>
            <div style="overflow-x:auto;">{svg_str}</div>
            <table>
                <thead>
                    <tr>
                        <th>Aşama</th><th>Tür</th><th>Aşama / Görev Adı</th><th>Sorumlu</th>
                        <th>Başlangıç</th><th>Hedef Tarih</th><th>İlerleme</th><th>Kontrol Kapısı</th><th>Durum</th>
                    </tr>
                </thead>
                <tbody>
                    {''.join(table_rows)}
                </tbody>
            </table>
        </body>
        </html>"""

        export_dir = os.path.join(self.db.root_path, self.db.FOLDERS[7])
        ts = datetime.now().strftime("%Y%m%d_%H%M")
        out_path = os.path.join(export_dir, f"Proje_Zaman_Cizelgesi_{ts}.html")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(html_doc)

        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(out_path))

    def export_gantt_excel(self):
        if not self.db:
            QtGui.QMessageBox.warning(self, "Uyarı", "Önce bir proje klasörü seçmelisiniz.")
            return

        items = self._collect_plan_items_for_export()
        if not items:
            QtGui.QMessageBox.warning(self, "Uyarı", "Plan tablosunda veri bulunamadı.")
            return

        min_dt = min(it["dt_bas"] for it in items)
        max_dt = max(it["dt_bit"] for it in items)

        months = []
        ay_adlari = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]
        cur_y, cur_m = min_dt.year, min_dt.month
        while (cur_y < max_dt.year) or (cur_y == max_dt.year and cur_m <= max_dt.month):
            months.append((cur_y, cur_m, f"{ay_adlari[cur_m - 1]} {str(cur_y)[2:]}"))
            if cur_m == 12:
                cur_m = 1
                cur_y += 1
            else:
                cur_m += 1

        def calc_col_widths(headers, rows_matrix, min_w=45.0, max_w=320.0):
            widths = []
            for c_idx, h in enumerate(headers):
                max_len = len(str(h))
                for r in rows_matrix:
                    if c_idx < len(r):
                        val_len = len(str(r[c_idx]))
                        if val_len > max_len:
                            max_len = val_len
                w = max_len * 6.8 + 16.0
                widths.append(max(min_w, min(max_w, w)))
            return widths

        xml = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<?mso-application progid="Excel.Sheet"?>',
            '<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"',
            ' xmlns:o="urn:schemas-microsoft-com:office:office"',
            ' xmlns:x="urn:schemas-microsoft-com:office:excel"',
            ' xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">',
            ' <Styles>',
            '  <Style ss:ID="Default" ss:Name="Normal"><Alignment ss:Vertical="Center"/><Font ss:FontName="Calibri" ss:Size="10"/></Style>',
            '  <Style ss:ID="sHeader"><Alignment ss:Vertical="Center" ss:Horizontal="Center" ss:WrapText="1"/><Font ss:FontName="Calibri" ss:Size="10" ss:Bold="1" ss:Color="#FFFFFF"/><Interior ss:Color="#1565C0" ss:Pattern="Solid"/></Style>',
            '  <Style ss:ID="sCell"><Alignment ss:Vertical="Center"/><Borders><Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#CFD8DC"/><Border ss:Position="Right" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#CFD8DC"/></Borders></Style>',
            '  <Style ss:ID="sMsRow"><Alignment ss:Vertical="Center"/><Font ss:FontName="Calibri" ss:Size="10" ss:Bold="1"/><Interior ss:Color="#FFF8E1" ss:Pattern="Solid"/><Borders><Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#CFD8DC"/><Border ss:Position="Right" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#CFD8DC"/></Borders></Style>',
            '  <Style ss:ID="sBarBlue"><Alignment ss:Horizontal="Center" ss:Vertical="Center"/><Font ss:FontName="Calibri" ss:Size="9" ss:Bold="1" ss:Color="#FFFFFF"/><Interior ss:Color="#1976D2" ss:Pattern="Solid"/></Style>',
            '  <Style ss:ID="sBarGreen"><Alignment ss:Horizontal="Center" ss:Vertical="Center"/><Font ss:FontName="Calibri" ss:Size="9" ss:Bold="1" ss:Color="#FFFFFF"/><Interior ss:Color="#2E7D32" ss:Pattern="Solid"/></Style>',
            '  <Style ss:ID="sBarMs"><Alignment ss:Horizontal="Center" ss:Vertical="Center"/><Font ss:FontName="Calibri" ss:Size="10" ss:Bold="1" ss:Color="#000000"/><Interior ss:Color="#F9A825" ss:Pattern="Solid"/></Style>',
            ' </Styles>'
        ]

        # Sekme 1: Proje Plani
        headers1 = ["Aşama No", "Tür", "Aşama / Görev Adı", "Sorumlu", "Başlangıç", "Hedef Tarih", "İlerleme", "Kontrol Kapısı", "Durum"]
        rows1 = [
            [it["asama"], it["tur"], it["gorev"], it["sorumlu"], it["bas_str"], it["bit_str"], f"%{it['ilerleme']}", it["kapi"], it["durum"]]
            for it in items
        ]
        widths1 = calc_col_widths(headers1, rows1)

        xml.append(' <Worksheet ss:Name="01 Proje Plani">')
        xml.append('  <Table>')
        for w in widths1:
            xml.append(f'   <Column ss:AutoFitWidth="0" ss:Width="{w:.1f}"/>')

        xml.append('   <Row ss:Height="24" ss:StyleID="sHeader">')
        for h in headers1:
            xml.append(f'    <Cell><Data ss:Type="String">{html.escape(h)}</Data></Cell>')
        xml.append('   </Row>')

        for idx, it in enumerate(items):
            st = "sMsRow" if it["is_ms"] else "sCell"
            xml.append('   <Row ss:Height="20">')
            for v in rows1[idx]:
                xml.append(f'    <Cell ss:StyleID="{st}"><Data ss:Type="String">{html.escape(str(v))}</Data></Cell>')
            xml.append('   </Row>')
        xml.append('  </Table>')
        xml.append(' </Worksheet>')

        # Sekme 2: Zaman Cizelgesi
        headers2_fixed = ["Aşama", "Tür", "Aşama / Görev Adı", "Hedef Tarih", "İlerleme"]
        rows2_fixed = [
            [it["asama"], it["tur"], it["gorev"], it["bit_str"], f"%{it['ilerleme']}"]
            for it in items
        ]
        widths2_fixed = calc_col_widths(headers2_fixed, rows2_fixed)

        xml.append(' <Worksheet ss:Name="02 Zaman Cizelgesi">')
        xml.append('  <Table>')
        for w in widths2_fixed:
            xml.append(f'   <Column ss:AutoFitWidth="0" ss:Width="{w:.1f}"/>')
        for _ in months:
            xml.append('   <Column ss:AutoFitWidth="0" ss:Width="60.0"/>')

        xml.append('   <Row ss:Height="24" ss:StyleID="sHeader">')
        for h in headers2_fixed:
            xml.append(f'    <Cell><Data ss:Type="String">{html.escape(h)}</Data></Cell>')
        for _, _, m_label in months:
            xml.append(f'    <Cell><Data ss:Type="String">{html.escape(m_label)}</Data></Cell>')
        xml.append('   </Row>')

        for idx, it in enumerate(items):
            st = "sMsRow" if it["is_ms"] else "sCell"
            xml.append('   <Row ss:Height="20">')
            for v in rows2_fixed[idx]:
                xml.append(f'    <Cell ss:StyleID="{st}"><Data ss:Type="String">{html.escape(str(v))}</Data></Cell>')

            bas_ym = (it["dt_bas"].year, it["dt_bas"].month)
            bit_ym = (it["dt_bit"].year, it["dt_bit"].month)

            for my, mm, _ in months:
                cur_ym = (my, mm)
                if it["is_ms"] and cur_ym == bit_ym:
                    xml.append('    <Cell ss:StyleID="sBarMs"><Data ss:Type="String">◆ KM</Data></Cell>')
                elif (not it["is_ms"]) and (bas_ym <= cur_ym <= bit_ym):
                    bar_st = "sBarGreen" if it["durum"] == "Tamamlandı" else "sBarBlue"
                    xml.append(f'    <Cell ss:StyleID="{bar_st}"><Data ss:Type="String">■</Data></Cell>')
                else:
                    xml.append(f'    <Cell ss:StyleID="{st}"><Data ss:Type="String"></Data></Cell>')
            xml.append('   </Row>')

        xml.append('  </Table>')
        xml.append(' </Worksheet>')
        xml.append('</Workbook>')

        export_dir = os.path.join(self.db.root_path, self.db.FOLDERS[7])
        ts = datetime.now().strftime("%Y%m%d_%H%M")
        out_path = os.path.join(export_dir, f"Proje_Zaman_Cizelgesi_{ts}.xls")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("\n".join(xml))

        QtGui.QMessageBox.information(
            self, "Bilgi",
            f"Proje Zaman Çizelgesi oluşturuldu.\n\nKonum:\n{out_path}"
        )
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(export_dir))