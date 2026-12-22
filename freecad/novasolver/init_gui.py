# SPDX-License-Identifier: GPL-3.0-or-later
# NovaSolver Studio workbench: send the part to Studio, bring the Genesis shape back. The buttons can also be put on
# other toolbars with Tools > Customize > Toolbars once the workbench has been opened.
#
from pathlib import Path
import FreeCADGui
from PySide.QtCore import QCoreApplication


class NovaSolverStudioWorkbench(FreeCADGui.Workbench):
    MenuText = QCoreApplication.translate("NSS", "NovaSolver Studio")
    ToolTip = QCoreApplication.translate("NSS", "Analyse the part and run Genesis in NovaSolver Studio (free, local)")

    Icon = str(Path(__file__).resolve().parents[2] / "Resources/icons/NovaSolverStudio.svg")

    def Initialize(self):
        from . import nss_commands
        cmds = nss_commands.register()
        self.appendToolbar("NovaSolver Studio", cmds)
        self.appendMenu("NovaSolver Studio", cmds)

    def GetClassName(self):
        return "Gui::PythonWorkbench"


FreeCADGui.addWorkbench(NovaSolverStudioWorkbench())
