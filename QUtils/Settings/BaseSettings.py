from qgis.core import QgsSettings
from qgis.PyQt import sip
from qgis.PyQt.QtWidgets import QCheckBox, QVBoxLayout, QLabel, QLayout, QWidget, QHBoxLayout, QButtonGroup, QRadioButton, QSlider, QComboBox
from qgis.PyQt.QtGui import QColor, QPalette
from qgis.PyQt.QtCore import pyqtSignal, pyqtBoundSignal, QTimer, QObject, Qt
from qgis.gui import QgsSpinBox, QgsDoubleSpinBox
from typing import Any, Callable, overload, Protocol, Final
from enum import Enum
from dataclasses import dataclass
from functools import wraps

from QUtils.Internal.BaseWidgets import ColourWidget, SimpleLineEdit, simpleGridLayout, argMaker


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

def ShownSettings(outer):
    def __init_subclass__(cls, **kwargs):
        super(outer, cls).__init_subclass__(**kwargs)

        @IgnoreGlobalOverides
        class ShownSetting(Settings):
            settingsisUI = False
            settingsdefault = 0
            settingstype = int
            settingChanged = pyqtSignal(int)
        
        ShownSetting.__qualname__ = f"{cls.__qualname__}.ShownSetting"
        ShownSetting.__module__ = cls.__module__
        cls.ShownSetting = ShownSetting
        cls.ShownSetting.settingskey = getattr(cls, "shownsettingkey", f"{cls.__name__}/Shown_Setting")

    outer.__init_subclass__ = classmethod(__init_subclass__)
    return outer

def LateBind(outer):
    def lateBind(self, setter: Callable[[Any], None], changesignal: pyqtBoundSignal):
        self._setter_save = setter
        self._change_signal_save = changesignal

    def __init_subclass__(cls, **kwargs):
        super(outer, cls).__init_subclass__(**kwargs)
        original_init = cls.__init__

        @wraps(original_init)
        def __init__(self, *args, **kwargs):
            original_init(self, *args, **kwargs)
            if type(self) is cls:
                self.bind(self._setter_save, self._change_signal_save)

        cls.__init__ = __init__

    outer.lateBind = lateBind
    outer.__init_subclass__ = classmethod(__init_subclass__)
    return outer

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
        self.settings: list[Settings] = [setting() for setting in self.settings if setting.settingsisUI]
        if not self.settings: return None
        for i, setting in enumerate(self.settings):
            self.addWidget(setting, i)

class BaseVGridSection(QVBoxLayout):
    sectionname: str
    setcollapsed: bool = True
    def __init__(self, parent):
        super().__init__(parent)
        self.settings: list[Settings] = [setting() for setting in self.settings if setting.settingsisUI]

    def addType(self, type: type[Settings] | tuple[type[Settings]], columns: int = 4):
        layout = simpleGridLayout(columns=columns)
        for i, setting in enumerate([setting for setting in self.settings if isinstance(setting, type)]):
            layout.addWidget(setting, i)
        self.addLayout(layout)

@ShownSettings
class BaseRadioSection(QVBoxLayout):
    sectionname: str
    setcollapsed: bool = True
    shownsettingkey: str
    def __init__(self, parent, starbuttons = True):
        super().__init__(parent)
        self.settings: list[Settings] = [setting() for setting in self.settings if setting.settingsisUI]
        if not self.settings: return None
        self.buttons_layout = simpleGridLayout()
        self.settings_layout = QHBoxLayout()
        self.addLayout(self.buttons_layout)
        self.addLayout(self.settings_layout)
        self.buttons = QButtonGroup()
        for id, setting in enumerate(self.settings):
            self.settings_layout.addWidget(setting)
            setting.hide()
            button = QRadioButton()
            button.setToolTip(getattr(button, "buttontooltip", ""))
            button.setText(setting.settingslabel)
            if starbuttons:
                setting.settingStaged.connect(lambda *x, s=setting, b=button: self.starButton(s, b))
                setting.settingChanged.connect(lambda *x, s=setting, b=button: self.starButton(s, b))
            self.buttons_layout.addWidget(button, id)
            self.buttons.addButton(button,  id)

        self.buttons.idClicked.connect(self.setButton)
        currentid: int = max(0, min(self.ShownSetting.setting(), len(self.settings) - 1))
        self.buttons.button(currentid).setChecked(True)
        self.settings[currentid].show()

    def starButton(self, setting: Settings, button: QRadioButton):
        if self.__class__ in setting.getSettingsStaging().keys():
            button.setText(button.text().removeprefix("● "))
        elif "●" not in button.text():
            button.setText("● " + button.text())

    def setButton(self, id: int):
        for setting in self.settings:
            setting.hide()
        self.settings[id].show()
        self.ShownSetting.setting(id)

    def collapseHook(self, collapsed: bool):
        if not collapsed:
            self.setButton(self.buttons.checkedId())

    collapsehook = collapseHook

    #-------------------------------------------------------#
    #>>>>>>>>>>>>>>>>>>>  Base Widgets  <<<<<<<<<<<<<<<<<<<<#
    #-------------------------------------------------------#

class BaseSettingsWidget:
    tooltip: str = None
    def __init__(self):
        if self.tooltip: self.setToolTip(self.tooltip)

class BaseVLabelLayout(QVBoxLayout):
    def __init__(self, label: str, parent: QWidget = None):
        super().__init__(*argMaker(parent))
        self.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.label = QLabel(label)
        self.label.adjustSize()
        self.addWidget(self.label)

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
        self.page = BaseVLabelLayout(self.settingslabel, self)
        self.lineedit = SimpleLineEdit(self)
        self.page.addWidget(self.lineedit)
        self.bind(self.lineedit.setText, self.lineedit.textChanged)

@LateBind
class BaseSlider(QWidget, BaseSettingsWidget):
    settingstype = int
    settingChanged = pyqtSignal(int)
    settingStaged = pyqtSignal(int)
    def __init__(self, orientation: Qt.Orientation = None):
        super().__init__()
        self.page = QVBoxLayout(self)
        self.page.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.slider = QSlider(*argMaker(orientation))
        self.slider.setRange(0, 1)
        self.slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.slider.setTickInterval(1)
        self.slider.setPageStep(1)
        palette = self.slider.palette()
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#5F095F"))
        self.slider.setPalette(palette)

        self.label_layout = QHBoxLayout()
        self.label_layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.page.addLayout(self.label_layout)
        self.page.addWidget(self.slider)
        self.options: list[QLabel] = []
        self.maxlabelwidth = 0

        self.lateBind(self.slider.setValue, self.slider.valueChanged)

    def addOption(self, label: str, tooltip: str):
        _label = QLabel(label, self)
        _label.setToolTip(tooltip)
        _label.adjustSize()
        _label.setAlignment(Qt.AlignmentFlag.AlignRight)
        if _label.width() > self.maxlabelwidth:
            self.maxlabelwidth = _label.width()
            for option in self.options:
                option.setFixedWidth(self.maxlabelwidth)
        else:
            _label.setFixedWidth(self.maxlabelwidth)
        self.options.append(_label)
        if len(self.options) > 2:
            self.slider.setRange(0, self.slider.maximum() + 1)
            self.options[-2].setAlignment(Qt.AlignmentFlag.AlignHCenter)
        if len(self.options) > 1:
            self.label_layout.addStretch(1)
        else:
            _label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.label_layout.addWidget(_label)

    def setEnabled(self, enable: bool):
        for option in self.options:
            option.setEnabled(enable)
        super().setEnabled(enable)

@LateBind
class BaseComboBox(QWidget, BaseSettingsWidget):
    settingslabel: str
    settingstype = int
    settingChanged = pyqtSignal(int)
    settingStaged = pyqtSignal(int)
    def __init__(self):
        super().__init__()
        self.page = BaseVLabelLayout(self.settingslabel, self)
        self.combobox = QComboBox()
        self.page.addWidget(self.combobox)

        self.lateBind(self.combobox.setCurrentIndex, self.combobox.currentIndexChanged)

    def addItem(self, text: str):
        self.combobox.addItem(text)

class BaseIntBox(QWidget, BaseSettingsWidget):
    settingslabel: str
    minvalue: int
    maxvalue: int
    settingstype = int
    settingChanged = pyqtSignal(int)
    settingStaged = pyqtSignal(int)
    def __init__(self):
        super().__init__()
        self.page = BaseVLabelLayout(self.settingslabel, self)
        self.spinbox = QgsSpinBox()
        self.spinbox.setRange(self.minvalue, self.maxvalue)
        self.page.addWidget(self.spinbox)

        self.bind(self.spinbox.setValue, self.spinbox.valueChanged)

class BaseFloatBox(QWidget, BaseSettingsWidget):
    settingslabel: str
    minvalue: float
    maxvalue: float
    settingstype = float
    settingChanged = pyqtSignal(float)
    settingStaged = pyqtSignal(float)
    def __init__(self):
        super().__init__()
        self.page = BaseVLabelLayout(self.settingslabel, self)
        self.spinbox = QgsDoubleSpinBox()
        self.spinbox.setRange(self.minvalue, self.maxvalue)
        self.page.addWidget(self.spinbox)

        self.bind(self.spinbox.setValue, self.spinbox.valueChanged)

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