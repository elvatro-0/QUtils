"""I've played these games before!!"""

from qgis.core import QgsApplication
from qgis.utils import iface
from qgis.gui import QgisInterface, QgsCollapsibleGroupBox
from qgis.PyQt import sip
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QWidget, QFormLayout, QAction, QApplication, QLayout
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from PyQt5.QtWidgets import QAction
    class iface(QgisInterface):
        pass

from QUtils import QUtilsIcon
from .settings import Settings
widgets = Settings.__subclasses__()

class SettingsWidget(QWidget):
    def __init__(self):
        super().__init__(iface.mainWindow(), Qt.WindowType.Window)
        screen = QApplication.primaryScreen().size()
        self.setMinimumSize(int(screen.width() * 0.3), int(screen.height() * 0.3))
        self.resize(iface.mainWindow().size() * 0.3)
        self.move(iface.mainWindow().x() + int(self.width() // 2), iface.mainWindow().y() + int(self.height() // 2))
        self.setWindowTitle("QUtils Settings")
        self.setWindowIcon(QUtilsIcon)
        self.box = QFormLayout(self)
        self.box.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self.registeredsettings = {}
        self.registeredsettings_sections = {}
        for widget in widgets:
            if not widget.settingsisUI:
                continue
            section = widget.settingssection
            if isinstance(section, type) and issubclass(section, QLayout):
                sectionname = section.sectionname
                if sectionname in self.registeredsettings_sections.keys():
                    continue
                collapsebox = QgsCollapsibleGroupBox(sectionname)
                collapsebox.setCollapsed(False)
                collapsebox._layout = section(collapsebox)
                self.registeredsettings_sections[sectionname] = collapsebox
                for setting in collapsebox._layout.settings:
                    self.registeredsettings[setting.settingskey] = setting
                self.box.addRow(collapsebox)
                continue
            widget = widget()
            rowargs = (f"<b>{widget.settingslabel}</b>", widget)
            self.registeredsettings[widget.settingskey] = widget
            if widget.settingssection is not None:
                if section in self.registeredsettings_sections.keys():
                    collapsebox = self.registeredsettings_sections[section]
                    collapsebox._layout.addRow(f"<b>{widget.settingslabel}</b>", widget)
                    continue
                collapsebox = QgsCollapsibleGroupBox(section)
                collapsebox.setCollapsed(False)
                collapsebox._layout = QFormLayout(collapsebox)
                collapsebox._layout.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
                collapsebox._layout.addRow(f"<b>{widget.settingslabel}</b>", widget)
                self.registeredsettings_sections[section] = collapsebox
                rowargs = (collapsebox,)
            self.box.addRow(*rowargs)

class SettingsAction(QAction):
    def __init__(self, iface):
        super().__init__(QgsApplication.getThemeIcon("/processingAlgorithm.svg"), "Settings")
        self.iface = iface
        self.widget = SettingsWidget()
        self.triggered.connect(lambda: (self.widget.show(), self.widget.raise_(), self.widget.activateWindow()))

    def unload(self):
        if not sip.isdeleted(self.widget):
            self.widget.close()
        if not sip.isdeleted(self.widget):
            self.widget.deleteLater()
        self.iface.removeToolBarIcon(self)