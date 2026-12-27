from qgis.core import QgsSettings
from qgis.PyQt import sip
from qgis.PyQt.QtWidgets import QCheckBox, QGridLayout, QVBoxLayout, QLabel, QLayout, QWidget
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtCore import pyqtSignal, pyqtBoundSignal, QTimer, QObject
from typing import Any, Callable, overload, Protocol, Final
from enum import Enum
from dataclasses import dataclass

from QUtils.Internal.BaseWidgets import ColourWidget, SimpleLineEdit, simpleGridLayout


#========================================================================================================#
#-----------------------------------------------Framework------------------------------------------------#
#===============================================>      <=================================================#

def _Set(setting: str, value):
    QgsSettings().setValue(f"QUtils/Settings/{setting}", value)
def _Get(setting: str, default, type):
    return QgsSettings().value(f"QUtils/Settings/{setting}", default, type)

    #-------------------------------------------------------#
    #>>>>>>>>>>>>>>>>>>>>>  Decorators  <<<<<<<<<<<<<<<<<<<<#
    #-------------------------------------------------------#

def ClassSection(outer):
    outer.settings = []
    outer.setcollapsed = getattr(outer, "setcollapsed", False)
    outer.collapsehook = getattr(outer, "collapsehook", None)
    for value in vars(outer).values():
        if isinstance(value, type) and issubclass(value, Settings):
            value.settingssection = outer
            outer.settings.append(value)
    return outer

ignoreGlobalOverides = []
def IgnoreGlobalOverides(cls):
    ignoreGlobalOverides.append(cls)
    return cls

    #-------------------------------------------------------#
    #>>>>>>>>>>>>>>>>>>>>>  Settings!  <<<<<<<<<<<<<<<<<<<<<#
    #-------------------------------------------------------#

class SettingsType[S](Protocol):
    settingstype: type[S]

class Settings:
    settingskey: str
    settingslabel: str
    settingsdefault: Any
    settingstype: type[object]
    settingChanged: pyqtBoundSignal
    settingStaged: pyqtBoundSignal
    settingsCanceled: pyqtBoundSignal | None = None
    settingssection: str | type | None = None
    CancelHook: Callable[[], None] | None = None
    settingsisUI = True
    instance = None

    @overload
    @classmethod
    def setting[S](cls: type[SettingsType[S]]) -> S: ...
    @overload
    @classmethod
    def setting[S](cls: type[SettingsType[S]], value: S) -> None: ...

    @classmethod
    def setting(cls, value = None):
        if value is None:
            if Settings.isGlobalOveride() and cls not in ignoreGlobalOverides:
                return cls.settingsdefault
            return cls._getCurrentSetting()
        popped = settingsStaging.pop(cls, None)
        if value == cls._getCurrentSetting():
            if popped is not None and cls.instanceValid(): #passes when cls is staged and setting(value) is called in code.
                cls.instance.settingStaged.emit(value)
            if not Settings.isGlobalOveride(): return None #Allows UI changes from setting changes in code when a setting is staged before globals are set
        _Set(cls.settingskey, value)
        cls._sync(cls._getCurrentSetting())

    @classmethod
    def _getCurrentSetting(cls):
        return _Get(cls.settingskey, cls.settingsdefault, cls.settingstype)

    @classmethod
    def _sync(cls, value):
        if cls.instanceValid():
            cls.instance.settingChanged.emit(value)

    @classmethod
    def instanceValid(cls) -> bool:
        if cls.instance is None:
            return False
        if sip.isdeleted(cls.instance):
            cls.instance = None
            return False
        return True

    @staticmethod
    def isGlobalOveride() -> bool:
        return _Get(GlobalDefaultValues.settingskey, GlobalDefaultValues.settingsdefault, GlobalDefaultValues.settingstype)

    @classmethod
    def stage(cls, value):
        if Settings.isGlobalOveride():
            if cls.instanceValid():
                cls.instance.settingStaged.emit(cls._getCurrentSetting())
            return None
        if value == cls._getCurrentSetting():
            settingsStaging.pop(cls, None)
        else:
            settingsStaging[cls] = value
        if cls.instanceValid():
            cls.instance.settingStaged.emit(value)

    @staticmethod
    def applyStage():
        stage = settingsStaging.copy()
        settingsStaging.clear()
        for cls, value in list(stage.items()):
            cls.setting(value)

    @staticmethod
    def cancelStage():
        clss = list(settingsStaging.keys())
        for cls in clss:
            cls.stage(cls.setting())
            if cls.instanceValid() and cls.CancelHook is not None:
                cls.instance.CancelHook()
        settingsStaging.clear()

    @staticmethod
    def getSettingsStaging():
        return settingsStaging

    @classmethod
    def settingChangedHook(cls, callable: Callable[[Any], None]):
        if cls.instanceValid():
            cls.instance.settingChanged.connect(callable)
            return True
        return False
    
    def bind(self, setter: Callable[[Any], None], changesignal: pyqtBoundSignal):
        type(self).instance = self
        setter(self._getCurrentSetting())
        changesignal.connect(self.stage)
        self.settingChanged.connect(setter)
        if self.settingsisUI:
            self.settingStaged.connect(setter)

settingsStaging: dict[type[Settings], Any] = {}

    #-------------------------------------------------------#
    #>>>>>>>>>>>>>>>>>  Global Defaults  <<<<<<<<<<<<<<<<<<<#
    #-------------------------------------------------------#

@IgnoreGlobalOverides
class GlobalDefaultValues(QObject, Settings):
    settingskey = "Use_Global_Default_Values"
    settingsdefault = False
    settingstype = bool
    settingChanged = pyqtSignal(bool)
    settingsisUI = False
    def __init__(self, parent):
        super().__init__(parent)
        none = lambda x: None
        none.connect = lambda *x: None
        self.bind(none, none)

#========================================================================================================#
#---------------------------------------------Base Sections----------------------------------------------#
#===============================================>      <=================================================#

class BaseCheckBoxSection(simpleGridLayout):
    sectionname: str
    setcollapsed: bool = True
    def __init__(self, parent):
        super().__init__(parent)
        self.settings = [setting() for setting in self.settings]
        if not self.settings: return None
        for i, setting in enumerate(self.settings):
            self.addWidget(setting, i)

class BaseVGridSection(QVBoxLayout):
    sectionname: str
    setcollapsed: bool = True
    def __init__(self, parent):
        super().__init__(parent)
        self.settings = [setting() for setting in self.settings]

    def addType(self, type: type[Settings], columns: int = 4):
        layout = simpleGridLayout(columns=columns)
        for i, setting in enumerate([setting for setting in self.settings if isinstance(setting, type)]):
            layout.addWidget(setting, i)
        self.addLayout(layout)

    #-------------------------------------------------------#
    #>>>>>>>>>>>>>>>>>>>  Base Widgets  <<<<<<<<<<<<<<<<<<<<#
    #-------------------------------------------------------#

class BaseSettingsWidget:
    tooltip: str = None
    def __init__(self):
        if self.tooltip: self.setToolTip(self.tooltip)

class BaseCheckBox(QCheckBox, BaseSettingsWidget):
    settingslabel: str
    settingstype = bool
    settingChanged = pyqtSignal(bool)
    settingStaged = pyqtSignal(bool)
    def __init__(self):
        super().__init__(self.settingslabel)
        self.bind(self.setChecked, self.toggled)

class ColourPickerBase(ColourWidget, BaseSettingsWidget):
    settingstype = str
    settingChanged = pyqtSignal(str)
    settingStaged = pyqtSignal(str)
    colourChanged_str = pyqtSignal(str)
    settingsCanceled = pyqtSignal()
    def __init__(self):
        super().__init__()
        self.colorChanged.connect(lambda qcolor: self.colourChanged_str.emit(qcolor.name()))
        self.bind(self._setColor, self.colourChanged_str)
        QTimer.singleShot(100, lambda: self.setFixedHeight(self.height()))
        self.settingsCanceled.connect(self.cancelColour)

    def _setColor(self, colourstring: str):
        colour = QColor(colourstring)
        self.setColor(colour)
        self.applyColour()

    def cancelHook(self):
        self.setColor(QColor(self._getCurrentSetting()))
        self.applyColour()

    CancelHook = cancelHook

class BaseLineEdit(QWidget, BaseSettingsWidget):
    settingslabel: str
    settingstype = str
    settingChanged = pyqtSignal(str)
    settingStaged = pyqtSignal(str)
    def __init__(self):
        super().__init__()
        self.page = QVBoxLayout(self)
        self.page.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.label = QLabel(self.settingslabel)
        self.lineedit = SimpleLineEdit(self)
        self.page.addWidget(self.label)
        self.page.addWidget(self.lineedit)
        self.bind(self.lineedit.setText, self.lineedit.textChanged)


#========================================================================================================#
#---------------------------------------------FROM SETTINGS----------------------------------------------#
#===============================================>      <=================================================#

@dataclass(frozen=True)
class FromSettings[S]:
    setting: type[SettingsType[S]]
    def __call__(self) -> S:
        return self.setting.setting()

    def __repr__(self):
        return f"FROM_SETTINGS_~⪖◞⪕~[{self.setting.__name__}]"

    def __bool__(self):
        raise TypeError(f"{self!r} wasn't resolved")

class SettingsFlag(Enum):
    FROM_SETTINGS = "QUTILS_SETTINGS_~⪖◞⪕~"
    def __repr__(self):
        return self.name

    def __getitem__[S](self, setting: type[SettingsType[S]]) -> FromSettings[S]:
        return FromSettings(setting)

    @staticmethod
    @overload
    def __ror__[S](other: FromSettings[S]) -> S: ...
    @staticmethod
    @overload
    def __ror__[O](other: O) -> O: ...
    @staticmethod
    def __ror__(other):
        return other() if isinstance(other, FromSettings) else other 
    
FROM_SETTINGS: Final = SettingsFlag.FROM_SETTINGS