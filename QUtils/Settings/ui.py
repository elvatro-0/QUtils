"""I've played these games before!!"""

from qgis.core import QgsApplication
from qgis.utils import iface
from qgis.gui import QgisInterface, QgsCollapsibleGroupBox
from qgis.PyQt import sip
from qgis.PyQt.QtCore import Qt, QSize, QTimer
from qgis.PyQt.QtWidgets import QWidget, QFormLayout, QAction, QApplication, QLayout, QVBoxLayout, QLabel, QHBoxLayout
from qgis.PyQt.QtGui import QPalette, QShortcut, QKeySequence
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from PyQt5.QtWidgets import QAction
    class iface(QgisInterface):
        pass

from QUtils import QUtilsIcon
from QUtils.Widgets import paintedSimpleInfoWidget, PushButton, ToolButton
from QUtils.Internal.BaseWidgets import TopMessageWidget, simpleCollapsibleGroupBox
from .settings import Settings, GlobalDefaultValues, HeadlessBound
widgets = Settings.__subclasses__()

class SettingsWidget(QWidget):
    def __init__(self):
        super().__init__(iface.mainWindow(), Qt.WindowType.Window)
        screen = QApplication.primaryScreen().size()
        self.setMinimumSize(int(screen.width() * 0.3), int(screen.height() * 0.3))
        self.move(iface.mainWindow().x() + int(self.width() // 2), iface.mainWindow().y() + int(self.height() // 2))
        self.setWindowTitle("QUtils Settings")
        self.setWindowIcon(QUtilsIcon)
        self.page = QVBoxLayout(self)
        self.page.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.box = QFormLayout()
        self.box.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self.registered_settings: dict[str, Settings] = {}
        self.registered_settings_sections: dict[str | type, QgsCollapsibleGroupBox] = {}
        self.registered_headless_settings: dict[str, Settings] = {}

        def connect(setting: Settings, section: QgsCollapsibleGroupBox = None):
            if setting.settingsCanceled is not None:
                self.cancelbutton.clickedBool.connect(setting.settingsCanceled.emit)
            setting.settingStaged.connect(self.starTitle)
            setting.settingChanged.connect(self.starTitle)
            if section is not None:
                setting.settingStaged.connect(lambda *x, s=section: self.starSection(s))
                setting.settingChanged.connect(lambda *x, s=section: self.starSection(s))

        def newSection(widget: type[Settings]):
            section = widget.settingssection
            sectionname = getattr(section, "sectionname", section)
            if sectionname in self.registered_settings_sections.keys():
                if isinstance(section, str):
                    setting = self.registered_settings[widget.settingskey]
                    collapsebox = self.registered_settings_sections[sectionname]
                    collapsebox._layout.settings.append(setting)
                    collapsebox._layout.addRow(f"<b>{widget.settingslabel}</b>", setting)
                    connect(setting, collapsebox)
                return None
            
            collapsebox = simpleCollapsibleGroupBox(f"<b>{sectionname}</b>")
            self.registered_settings_sections[sectionname] = collapsebox
            collapsebox.setCollapsed(getattr(section, "setcollapsed", True))

            if isinstance(section, type) and issubclass(section, QLayout):
                collapsebox._layout = section(collapsebox)
                for setting in collapsebox._layout.settings:
                    self.registered_settings[setting.settingskey] = setting
                    connect(setting, collapsebox)
            else:
                collapsebox._layout = QFormLayout(collapsebox)
                collapsebox._layout.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
                setting = self.registered_settings[widget.settingskey]
                collapsebox._layout.settings = [setting]
                collapsebox._layout.addRow(f"<b>{widget.settingslabel}</b>", setting)
                connect(setting, collapsebox)

            collapsehook = getattr(collapsebox._layout, "collapsehook", None)
            if collapsehook is not None:
                collapsebox.collapsedStateChanged.connect(collapsehook)

            collapsebox.collapsedStateChanged.connect(self.fitSize)
            
            return collapsebox

        self.bottom = paintedSimpleInfoWidget(self, colour=self.palette().color(QPalette.ColorRole.Button).name(), roundness=(6, 6), raised=True)
        self.bottomlayout = QHBoxLayout(self.bottom)
        self.bottomlayout.setAlignment(Qt.AlignmentFlag.AlignBottom)
        careful = QLabel('<div style="font-size: 10pt;"><b>Stuff Can Break! ~&gt;.&lt;~</b></div>')
        buttonsize = QSize(int(self.minimumWidth() * 0.1), int(self.minimumHeight() * 0.07))
        self.cancelbutton = PushButton(buttonsize, "Cancel", tooltip="Ctrl+Click to Cancel without closing")
        self.okbutton = PushButton(buttonsize, "Ok")
        self.applybutton = PushButton(buttonsize, "Apply")
        self.defaultsbutton = PushButton(buttonsize, "Reset", tooltip="Reset all settings to their default value")
        self.bottomlayout.addWidget(careful)
        self.bottomlayout.addStretch(1)
        self.bottomlayout.addWidget(self.okbutton)
        self.bottomlayout.addWidget(self.cancelbutton)
        self.bottomlayout.addWidget(self.applybutton)
        self.bottomlayout.addWidget(self.defaultsbutton)

        self.cancelbutton.clickedBool.connect(lambda close: self.close() if not QApplication.keyboardModifiers() == Qt.KeyboardModifier.ControlModifier and close else Settings.cancelStage())
        self.applybutton.clicked.connect(lambda: self.applySettings())
        self.okbutton.clicked.connect(lambda: self.applySettings(True))
        self.defaultsbutton.clicked.connect(self.resetSettings)

        for widget in widgets:
            if widget.settingskey == "Use_Global_Default_Values":
                self.globalOveride = widget(self)
                self.globalOveride.settingChanged.connect(self.settingsDisabled)
                continue

            if not widget.settingsisUI:
                if issubclass(widget, HeadlessBound):
                    self.registered_headless_settings[widget.settingskey] = widget(self)
                continue
            
            if not isinstance(widget.settingssection, type):
                setting = widget()
                self.registered_settings[widget.settingskey] = setting
                rowargs = (f"<b>{widget.settingslabel}</b>", setting)
            if widget.settingssection is not None:
                section = newSection(widget)
                if section is None: continue
                rowargs = (section,)
            else:
                connect(setting)
            self.box.addRow(*rowargs)

        self.setglobalskeybind =  QShortcut(QKeySequence(Qt.Modifier.CTRL | Qt.Modifier.ALT | Qt.Key.Key_G), self, lambda: GlobalDefaultValues.setting(True))

        self.messagebar = TopMessageWidget(raised=True, parent=self, roundness=(6, 6), colour="#263850", textcolour="#e7e7e7", border="#252C36", stretch=10)
        self.messagebar.hide()
        self.messagetimer = QTimer(self)
        self.messagetimer.timeout.connect(self.hideMessageBar)
        self.messagebar.closebutton = ToolButton(QSize(int(self.messagebar.height() * 1.5), int(self.messagebar.height() * 1.5)), parent=self.messagebar, tooltip="Close", icon=QgsApplication.getThemeIcon('/mIconClose.svg'))
        self.messagebar.closebutton.setCursor(Qt.CursorShape.PointingHandCursor)
        self.messagebar.closebutton.setStyleSheet('QToolButton { border: none; background: transparent; }')
        self.messagebar.closebutton.clicked.connect(self.hideMessageBar)
        self.messagebar.page.addStretch(1)
        self.messagebar.page.addWidget(self.messagebar.closebutton)

        self.globalsmessage = paintedSimpleInfoWidget(self, colour="#263850", border="#252C36", roundness=(6, 6), raised=True)
        self.globalsmessage_layout = QHBoxLayout(self.globalsmessage)
        self.globalsmessage.endglobalbutton = PushButton(self.okbutton.size(), "Stop", parent=self.messagebar, tooltip="Stop Global Default Overrides")
        self.globalsmessage.endglobalbutton.clicked.connect(lambda: self.globalOveride.setting(False))
        self.globalsmessage.label = QLabel(f'<div style="font-size: 10pt;"><b>Global Defaults Are Set</b></div>', self.globalsmessage)
        self.globalsmessage_layout.addWidget(self.globalsmessage.label)
        self.globalsmessage_layout.addStretch(0)
        self.globalsmessage_layout.addWidget(self.globalsmessage.endglobalbutton)

        self.messagequeue: list[tuple[str, int | None]] = []

        self.page.addWidget(self.messagebar)
        self.page.addSpacing(10)
        self.page.addLayout(self.box)
        self.page.addStretch(1)
        self.page.addWidget(self.globalsmessage, alignment=Qt.AlignmentFlag.AlignBottom)
        self.page.addWidget(self.bottom, alignment=Qt.AlignmentFlag.AlignBottom)

        self.settingsDisabled(self.globalOveride.setting())

        global SETTINGSWIDGET
        SETTINGSWIDGET = self

    def show(self):
        super().show()
        self.fitSize()
        if self.messagequeue and self.messagebar.isHidden():
            self.pushMessage(*self.messagequeue.pop(0))

    def fitSize(self):
        if not (self.isMaximized() or self.isFullScreen()):
            QTimer.singleShot(0, lambda: self.resize(self.width(), self.page.minimumSize().height()))

    def pushMessage(self, message: str, msc: int = None):
        if not self.messagebar.isHidden() or not self.isVisible():
            self.messagequeue.append((message, msc))
            return None
        self.messagetimer.stop()
        self.messagebar.setMessage(message)
        self.messagebar.show()
        if msc is not None:
            self.messagetimer.start(msc)

    def hideMessageBar(self):
        self.messagetimer.stop()
        self.messagebar.hide()
        if self.messagequeue and not self.isHidden():
            self.pushMessage(*self.messagequeue.pop(0))

    def settingsDisabled(self, disable: bool):
        for setting in self.registered_settings.values():
            setting.setEnabled(not disable)
        self.bottom.setVisible(not disable)
        self.globalsmessage.setVisible(disable)
        self.fitSize()

    def applySettings(self, close = False):
        Settings.applyStage()
        if close: self.close()
        self.setWindowTitle(self.windowTitle().removeprefix("● "))

    def starTitle(self):
        if not Settings.getSettingsStaging():
            self.setWindowTitle(self.windowTitle().removeprefix("● "))
            return None
        elif "●" not in self.windowTitle():
            self.setWindowTitle(f"● {self.windowTitle()}")

    @staticmethod
    def starSection(section: QgsCollapsibleGroupBox):
        if not any([bool(setting.__class__ in Settings.getSettingsStaging().keys()) for setting in section._layout.settings]):
            section.setTitle(section.title().removeprefix("● "))
        elif "●" not in section.title():
            section.setTitle(f"● {section.title()}")

    def resetSettings(self):
        for setting in self.registered_settings.values():
            setting.stage(setting.settingsdefault)

    def resizeEvent(self, a0):
        fit = False
        if self.isMaximized() or self.isFullScreen():
            fit = True
        super().resizeEvent(a0)
        if fit: self.fitSize()

    def closeEvent(self, a0):
        self.cancelbutton.clickedBool.emit(False)
        self.setWindowTitle(self.windowTitle().removeprefix("● "))
        return super().closeEvent(a0)

    def deleteLater(self):
        global SETTINGSWIDGET
        SETTINGSWIDGET = None
        return super().deleteLater()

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

global SETTINGSWIDGET
SETTINGSWIDGET: SettingsWidget | None = None

def getSettingsWidget():
    return SETTINGSWIDGET