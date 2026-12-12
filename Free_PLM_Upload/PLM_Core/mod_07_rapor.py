# -*- coding: utf-8 -*-
import os
import stat
import html
from datetime import datetime
from PySide import QtGui, QtCore

class Mod07RaporWidget(QtGui.QWidget):
    def __init__(self, db_manager, parent=None):
        super(Mod07RaporWidget, self).__init__(parent)
        self.db = db_manager
        self._build_ui()

    def set_database(self, db_manager):
        self.db = db_manager
        self.refresh_dashboard()

    def _build_ui(self):
        main_layout = QtGui.QVBoxLayout(self)

        grp_dash = QtGui.QGroupBox("08 - Proje Özeti ve Raporlama")
        lyt = QtGui.QVBoxLayout(grp_dash)

        self.txt_summary = QtGui.QTextBrowser()
        self.txt_summary.setMinimumHeight(340)
        lyt.addWidget(self.txt_summary)

        prot_layout = QtGui.QHBoxLayout()
        self.chk_protect = QtGui.QCheckBox("Sayfa ve Dosya Korumasını Etkinleştir (Salt-Okunur)")
        self.chk_protect.setChecked(True)
        self.chk_protect.setStyleSheet("font-weight: bold; color: #b71c1c;")
        prot_layout.addWidget(self.chk_protect)
        prot_layout.addStretch()
        lyt.addLayout(prot_layout)

        btn_layout = QtGui.QHBoxLayout()

        self.btn_refresh = QtGui.QPushButton("Yenile")
        self.btn_refresh.clicked.connect(self.refresh_dashboard)

        self.btn_export_excel = QtGui.QPushButton("Tasarım Dosyası (Excel)")
        self.btn_export_excel.setStyleSheet("background-color: #1b5e20; color: white; font-weight: bold; padding: 7px 14px;")
        self.btn_export_excel.clicked.connect(self.export_locked_multisheet_excel)

        self.btn_export_html = QtGui.QPushButton("Proje Özet Raporu (PDF/HTML)")
        self.btn_export_html.setStyleSheet("background-color: #1565c0; color: white; font-weight: bold; padding: 7px 14px;")
        self.btn_export_html.clicked.connect(self.export_audit_html_report)

        self.btn_open_export_dir = QtGui.QPushButton("Rapor Klasörünü Aç")
        self.btn_open_export_dir.clicked.connect(self.open_export_folder)

        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addWidget(self.btn_export_excel)
        btn_layout.addWidget(self.btn_export_html)
        btn_layout.addWidget(self.btn_open_export_dir)
        btn_layout.addStretch()
        lyt.addLayout(btn_layout)

        main_layout.addWidget(grp_dash)

    def refresh_dashboard(self):
        if not self.db:
            self.txt_summary.setHtml("<h3>Lütfen bir Proje Kasa Dizini seçin.</h3>")
            return

        conn = self.db.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT deger FROM project_meta WHERE kategori='Proje Kodu & Adı'")
        r_proj = cursor.fetchone()
        proj_name = r_proj[0] if r_proj else "Belirtilmedi"

        cursor.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN durum='Tamamlandı' THEN 1 ELSE 0 END),
                   SUM(CASE WHEN tur LIKE '%Kilometre%' THEN 1 ELSE 0 END)
            FROM design_plan
        """)
        plan_total, plan_done, plan_ms = cursor.fetchone()

        cursor.execute("SELECT COUNT(*), SUM(CASE WHEN durum='Doğrulandı' THEN 1 ELSE 0 END), SUM(CASE WHEN kritiklik_etkisi LIKE '%Evet%' THEN 1 ELSE 0 END) FROM requirements")
        req_total, req_ver, req_crit = cursor.fetchone()

        cursor.execute("SELECT COUNT(*), MAX(rpn), SUM(CASE WHEN rpn>=100 OR siddet>=9 THEN 1 ELSE 0 END) FROM dfmea")
        dfmea_total, max_rpn, dfmea_crit = cursor.fetchone()

        cursor.execute("SELECT COUNT(*), SUM(CASE WHEN sha256_hash != '' THEN 1 ELSE 0 END) FROM reviews_verifications")
        rev_total, rev_sealed = cursor.fetchone()

        cursor.execute("SELECT COUNT(*), SUM(CASE WHEN kritik_kalem_ci LIKE '%Evet%' THEN 1 ELSE 0 END), SUM(CASE WHEN sha256_hash != '' THEN 1 ELSE 0 END) FROM design_outputs")
        out_total, out_ci, out_sealed = cursor.fetchone()

        cursor.execute("SELECT COUNT(*), SUM(CASE WHEN durum='Tamamlandı' THEN 1 ELSE 0 END) FROM eco_tracking")
        eco_total, eco_done = cursor.fetchone()

        conn.close()

        html_summary = f"""
        <h2 style='color:#1565c0; margin-bottom:4px;'>Proje Durum Özeti</h2>
        <p><b>Proje:</b> {html.escape(str(proj_name))}<br>
        <b>Dizin:</b> {html.escape(self.db.root_path)}</p>
        <hr>
        <table border='1' cellspacing='0' cellpadding='6' width='100%' style='border-collapse:collapse; font-size:13px;'>
            <tr style='background-color:#e3f2fd; font-weight:bold;'>
                <td>Modül</td>
                <td>Toplam Kayıt</td>
                <td>Tamamlanan / Onaylı</td>
                <td>Öne Çıkanlar</td>
            </tr>
            <tr>
                <td><b>02 - Proje Planı</b></td>
                <td>{plan_total or 0} Aşama</td>
                <td>{plan_done or 0} Tamamlandı</td>
                <td style='color:#b26a00;'><b>{plan_ms or 0} ◆ Kilometre Taşı</b></td>
            </tr>
            <tr>
                <td><b>03 - Tasarım Girdileri</b></td>
                <td>{req_total or 0} Gereksinim</td>
                <td>{req_ver or 0} Doğrulandı</td>
                <td style='color:#c62828;'><b>{req_crit or 0} Emniyet Kritik</b></td>
            </tr>
            <tr>
                <td><b>04 - DFMEA Risk Matrisi</b></td>
                <td>{dfmea_total or 0} Hata Türü</td>
                <td>Maks. RÖS: <b>{max_rpn or 0}</b></td>
                <td style='color:#c62828;'><b>{dfmea_crit or 0} Yüksek Risk</b></td>
            </tr>
            <tr>
                <td><b>05 - Gözden Geçirme ve Doğrulama</b></td>
                <td>{rev_total or 0} Kayıt</td>
                <td>{rev_sealed or 0} Mühürlü Rapor</td>
                <td>-</td>
            </tr>
            <tr>
                <td><b>06 - Tasarım Çıktıları</b></td>
                <td>{out_total or 0} Çıktı</td>
                <td>{out_sealed or 0} Kasada Kilitli</td>
                <td style='color:#e65100;'><b>{out_ci or 0} Kritik Kalem (CI)</b></td>
            </tr>
            <tr>
                <td><b>07 - Değişiklik Yönetimi (ECO)</b></td>
                <td>{eco_total or 0} ECO</td>
                <td>{eco_done or 0} Tamamlandı</td>
                <td>-</td>
            </tr>
        </table>
        """
        self.txt_summary.setHtml(html_summary)

    def _build_xml_sheet(self, sheet_name, headers, rows, protect_sheet=True):
        prot_attr = ' ss:Protected="1"' if protect_sheet else ''
        xml = [f' <Worksheet ss:Name="{html.escape(sheet_name)}"{prot_attr}>']
        xml.append('  <Table>')

        # Otomatik sutun genisligi hesaplama
        for c_idx, h in enumerate(headers):
            max_len = len(str(h))
            for r in rows:
                if c_idx < len(r) and r[c_idx] is not None:
                    val_len = len(str(r[c_idx]))
                    if val_len > max_len:
                        max_len = val_len
            w = max(55.0, min(280.0, max_len * 6.5 + 16.0))
            xml.append(f'   <Column ss:AutoFitWidth="0" ss:Width="{w:.1f}"/>')

        xml.append('   <Row ss:Height="24" ss:StyleID="sHeader">')
        for h in headers:
            xml.append(f'    <Cell><Data ss:Type="String">{html.escape(str(h))}</Data></Cell>')
        xml.append('   </Row>')

        for row in rows:
            xml.append('   <Row ss:Height="20">')
            for val in row:
                v_str = "" if val is None else str(val)
                xml.append(f'    <Cell ss:StyleID="sLockedCell"><Data ss:Type="String">{html.escape(v_str)}</Data></Cell>')
            xml.append('   </Row>')

        xml.append('  </Table>')
        if protect_sheet:
            xml.append('  <WorksheetOptions xmlns="urn:schemas-microsoft-com:office:excel">')
            xml.append('   <ProtectObjects>True</ProtectObjects>')
            xml.append('   <ProtectScenarios>True</ProtectScenarios>')
            xml.append('  </WorksheetOptions>')
        xml.append(' </Worksheet>')
        return "\n".join(xml)

    def export_locked_multisheet_excel(self):
        if not self.db:
            return

        conn = self.db.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT kategori, deger, sorumlu_birim, son_guncelleme FROM project_meta ORDER BY id")
        s1_rows = cursor.fetchall()

        cursor.execute("""
            SELECT asama_no, tur, gorev_adi, sorumlu, baslangic_tarihi, hedef_tarih, ilerleme, kontrol_kapisi, durum, kanit_dosya
            FROM design_plan ORDER BY id
        """)
        s2_rows = cursor.fetchall()

        cursor.execute("SELECT req_id, kategori, tanim, dogrulama_yontemi, kabul_kriteri, kritiklik_etkisi, durum, kanit_dosya FROM requirements ORDER BY req_id")
        s3_rows = cursor.fetchall()

        cursor.execute("SELECT parca_islev, hata_turu, hata_etkisi, siddet, olasi_neden, olasilik, mevcut_kontrol, kesfedilebilirlik, rpn, onerilen_aksiyon, sorumlu FROM dfmea ORDER BY id")
        s4_rows = cursor.fetchall()

        cursor.execute("SELECT inceleme_tipi, kriter_kapsam, sorumlu_muhendis, kanit_dokuman_no, tamamlanma_tarihi, onay_durumu, dosya_yolu, sha256_hash FROM reviews_verifications ORDER BY id")
        s5_rows = cursor.fetchall()

        cursor.execute("SELECT dokuman_no, tur, parca_adi, kritik_kalem_ci, temel_karakteristik_kc, revizyon, onay_durumu, kaynak_cad_yazilimi, dosya_yolu, sha256_hash FROM design_outputs ORDER BY dokuman_no")
        s6_rows = cursor.fetchall()

        cursor.execute("SELECT eco_no, etkilenen_dokuman, eski_yeni_rev, degisiklik_nedeni, etki_analizi, onaylayan, tarih, durum FROM eco_tracking ORDER BY eco_no")
        s7_rows = cursor.fetchall()

        conn.close()

        protect = self.chk_protect.isChecked()

        xml_parts = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<?mso-application progid="Excel.Sheet"?>',
            '<Workbook xmlns="urn:schemas-microsoft-com:office:spreadsheet"',
            ' xmlns:o="urn:schemas-microsoft-com:office:office"',
            ' xmlns:x="urn:schemas-microsoft-com:office:excel"',
            ' xmlns:ss="urn:schemas-microsoft-com:office:spreadsheet">',
            ' <Styles>',
            '  <Style ss:ID="Default" ss:Name="Normal">',
            '   <Alignment ss:Vertical="Center"/>',
            '   <Font ss:FontName="Calibri" ss:Size="10"/>',
            '  </Style>',
            '  <Style ss:ID="sHeader">',
            '   <Alignment ss:Vertical="Center" ss:WrapText="1"/>',
            '   <Font ss:FontName="Calibri" ss:Size="10" ss:Bold="1" ss:Color="#FFFFFF"/>',
            '   <Interior ss:Color="#1565C0" ss:Pattern="Solid"/>',
            '   <Protection ss:Protected="1"/>',
            '  </Style>',
            '  <Style ss:ID="sLockedCell">',
            '   <Alignment ss:Vertical="Center" ss:WrapText="1"/>',
            '   <Borders>',
            '    <Border ss:Position="Bottom" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#CCCCCC"/>',
            '    <Border ss:Position="Right" ss:LineStyle="Continuous" ss:Weight="1" ss:Color="#CCCCCC"/>',
            '   </Borders>',
            f'   <Protection ss:Protected="{"1" if protect else "0"}"/>',
            '  </Style>',
            ' </Styles>'
        ]

        xml_parts.append(self._build_xml_sheet("01 Kapak ve Onaylar", ["Kategori", "Değer / Açıklama", "Sorumlu / Birim", "Son Güncelleme"], s1_rows, protect))
        xml_parts.append(self._build_xml_sheet("02 Proje Plani", ["Aşama No", "Tür", "Aşama / Görev Adı", "Sorumlu", "Başlangıç", "Hedef Tarih", "İlerleme", "Kontrol Kapısı", "Durum", "Kanıt Dosya"], s2_rows, protect))
        xml_parts.append(self._build_xml_sheet("03 Tasarim Girdileri", ["Gereksinim ID", "Kategori", "Gereksinim Tanımı", "Doğrulama Yöntemi", "Kabul Kriteri", "Güvenlik Etkisi", "Durum", "Kanıt Dosya"], s3_rows, protect))
        xml_parts.append(self._build_xml_sheet("04 DFMEA", ["Parça / İşlev", "Hata Türü", "Hata Etkisi", "Şiddet", "Olası Neden", "Olasılık", "Mevcut Kontrol", "Keşfedilebilirlik", "RÖS", "Önerilen Aksiyon", "Sorumlu"], s4_rows, protect))
        xml_parts.append(self._build_xml_sheet("05 Dogrulama", ["İnceleme Tipi", "Kapsam", "Sorumlu", "Doküman No", "Tarih", "Durum", "Dosya Yolu", "SHA-256"], s5_rows, protect))
        xml_parts.append(self._build_xml_sheet("06 Tasarim Ciktilari", ["Doküman No", "Tür", "Parça / Montaj Adı", "Kritik Kalem (CI)", "Temel Karakteristik (KC)", "Revizyon", "Durum", "Kaynak Yazılım", "Dosya Yolu", "SHA-256"], s6_rows, protect))
        xml_parts.append(self._build_xml_sheet("07 ECO", ["ECO No", "Etkilenen Doküman", "Revizyon Geçişi", "Değişiklik Nedeni", "Etki Analizi", "Onaylayan", "Tarih", "Durum"], s7_rows, protect))

        if protect:
            xml_parts.append(' <ExcelWorkbook xmlns="urn:schemas-microsoft-com:office:excel">')
            xml_parts.append('  <ProtectStructure>True</ProtectStructure>')
            xml_parts.append('  <ProtectWindows>False</ProtectWindows>')
            xml_parts.append(' </ExcelWorkbook>')

        xml_parts.append('</Workbook>')

        export_dir = os.path.join(self.db.root_path, self.db.FOLDERS[7])
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        file_name = f"Tasarim_Dosyasi_{timestamp}.xls"
        full_path = os.path.join(export_dir, file_name)

        if os.path.exists(full_path):
            os.chmod(full_path, stat.S_IWRITE)

        with open(full_path, "w", encoding="utf-8") as f:
            f.write("\n".join(xml_parts))

        if protect:
            os.chmod(full_path, stat.S_IREAD)

        file_hash = self.db.calculate_sha256(full_path)

        QtGui.QMessageBox.information(
            self, "Bilgi",
            f"Tasarım Dosyası oluşturuldu.\n\nKonum:\n{full_path}\n\n"
            f"Koruma: {'Etkin' if protect else 'Kapalı'}\nSHA-256: {file_hash[:24]}..."
        )
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(export_dir))

    def export_audit_html_report(self):
        if not self.db:
            return
        self.refresh_dashboard()
        export_dir = os.path.join(self.db.root_path, self.db.FOLDERS[7])
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        file_name = f"Proje_Ozet_Raporu_{timestamp}.html"
        full_path = os.path.join(export_dir, file_name)

        html_content = f"""<!DOCTYPE html>
        <html lang="tr"><head><meta charset="utf-8"><title>Proje Özet Raporu</title>
        <style>
            body {{ font-family: 'Segoe UI', Arial, sans-serif; margin: 25px; color: #263238; }}
            .print-btn {{ background: #1565c0; color: white; border: none; padding: 7px 14px; font-weight: bold; border-radius: 4px; cursor: pointer; float: right; }}
            @media print {{ .no-print {{ display: none; }} }}
        </style>
        </head><body>
        <button class="print-btn no-print" onclick="window.print()">Yazdır / PDF</button>
        {self.txt_summary.toHtml()}
        <p style='margin-top:20px; font-size:12px; color:#555;'>
        Tarih: {datetime.now().strftime('%d.%m.%Y %H:%M')} | Free_PLM V1.0
        </p></body></html>"""

        with open(full_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(full_path))

    def open_export_folder(self):
        if not self.db:
            return
        export_dir = os.path.join(self.db.root_path, self.db.FOLDERS[7])
        if os.path.exists(export_dir):
            QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(export_dir))