# -*- coding: utf-8 -*-
# Program Adi: Free_PLM V1.0
# Lisans: MIT / LGPL Uyumlu Standart Kutuphaneler

import sys
import os
import importlib
import traceback
import FreeCAD
import FreeCADGui

try:
    from PySide import QtGui as QtWidgets
except ImportError:
    try:
        from PySide6 import QtWidgets
    except ImportError:
        from PySide2 import QtWidgets

# PLM_Core klasorunu sirasiyla Makro dizininde, calisma dizininde ve Masaustunde ara
candidate_roots = []
try:
    candidate_roots.append(os.path.dirname(os.path.abspath(__file__)))
except NameError:
    pass

try:
    candidate_roots.append(FreeCAD.getUserMacroDir(True))
except Exception:
    pass

candidate_roots.append(os.path.join(os.path.expanduser("~"), "Desktop"))

base_path = None
for root in candidate_roots:
    if root and os.path.isdir(os.path.join(root, "PLM_Core")):
        base_path = root
        break

if not base_path:
    QtWidgets.QMessageBox.critical(
        None,
        "Free_PLM V1.0 - Modül Klasörü Bulunamadı",
        "PLM_Core klasörü bulunamadı.\n\n"
        "Lütfen 'PLM_Core' klasörünü FreeCAD Makro dizinine veya Masaüstüne kopyalayın."
    )
else:
    if base_path not in sys.path:
        sys.path.insert(0, base_path)

    try:
        import PLM_Core.core_db as core_db
        import PLM_Core.mod_01_proje as mod_01_proje
        import PLM_Core.mod_02_girdiler as mod_02_girdiler
        import PLM_Core.mod_03_dfmea as mod_03_dfmea
        import PLM_Core.mod_04_dogrulama as mod_04_dogrulama
        import PLM_Core.mod_05_ciktilar_kc as mod_05_ciktilar_kc
        import PLM_Core.mod_06_eco as mod_06_eco
        import PLM_Core.mod_07_rapor as mod_07_rapor

        importlib.reload(core_db)
        importlib.reload(mod_01_proje)
        importlib.reload(mod_02_girdiler)
        importlib.reload(mod_03_dfmea)
        importlib.reload(mod_04_dogrulama)
        importlib.reload(mod_05_ciktilar_kc)
        importlib.reload(mod_06_eco)
        importlib.reload(mod_07_rapor)

        import PLM_Core.main_ui as main_ui
        importlib.reload(main_ui)

        plm_window = main_ui.show_plm_manager()

    except Exception as e:
        hata_detayi = traceback.format_exc()
        FreeCAD.Console.PrintError(hata_detayi + "\n")
        QtWidgets.QMessageBox.critical(
            None,
            "Free_PLM V1.0 - Başlatma Hatası",
            f"Makro çalıştırılırken bir hata oluştu:\n\n{str(e)}\n\nDetay:\n{hata_detayi}"
        )