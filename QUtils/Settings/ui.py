"""I've played these games before!!"""

from qgis.core import QgsApplication
from qgis.utils import iface
from qgis.PyQt import sip
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QWidget, QFormLayout, QAction, QApplication
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from PyQt5.QtWidgets import QAction

from QUtils import QUtilsIcon
from . import settings
widgets = settings.Settings.__subclasses__()

class SettingsWidget(QWidget):
    def __init__(self):
        super().__init__(iface.mainWindow(), Qt.WindowType.Window)
        screen = QApplication.primaryScreen().size()
        self.setMinimumSize(int(screen.width() * 0.48), int(screen.height() * 0.48))
        self.resize(iface.mainWindow().size() * 0.6)
        self.setWindowTitle("QUtils Settings")
        self.setWindowIcon(QUtilsIcon)
        self.box = QFormLayout(self)
        self.box.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self.registeredsettings = {}
        for widget in widgets:
            widget = widget()
            self.registeredsettings[widget.settingskey] = widget
            self.box.addRow(f"<b>{widget.settingslabel}</b>", widget)

class SettingsAction(QAction):
    def __init__(self, iface):
        super().__init__(QgsApplication.getThemeIcon("/processingAlgorithm.svg"), "Settings")
        self.iface = iface
        self.widget = SettingsWidget()
        self.triggered.connect(self.widget.show)

    def unload(self):
        if not sip.isdeleted(self.widget):
            self.widget.close()
        if not sip.isdeleted(self.widget):
            self.widget.deleteLater()
        self.iface.removeToolBarIcon(self)