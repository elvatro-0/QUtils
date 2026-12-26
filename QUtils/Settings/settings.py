"""This will drastically affect fishing season!"""

from qgis.core import QgsSettings
from qgis.PyQt import sip
from qgis.PyQt.QtWidgets import QSlider, QVBoxLayout, QLabel, QHBoxLayout, QCheckBox, QRadioButton, QButtonGroup, QGridLayout, QWidget
from qgis.PyQt.QtGui import QPalette, QColor
from qgis.PyQt.QtCore import Qt, pyqtSignal, pyqtBoundSignal, QTimer, QSize, QObject
from typing import Any, Callable, overload, Protocol, Final
from enum import Enum
from dataclasses import dataclass
import math

from QUtils.Internal.BaseWidgets import ColourWidget, PushButton

def _Set(setting: str, value):
    QgsSettings().setValue(f"QUtils/Settings/{setting}", value)
def _Get(setting: str, default, type):
    return QgsSettings().value(f"QUtils/Settings/{setting}", default, type)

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

class SettingsType[S](Protocol):
    settingstype: type[S]

class Settings:
    settingskey: str
    settingslabel: str
    settingsdefault: Any
    settingstype: type[Any]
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
            if not Settings.isGlobalOveride(): return None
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

@IgnoreGlobalOverides
class GlobalDefaultValues(QObject, Settings):
    settingskey = "Use_Global_Default_Values"
    settingsdefault = False
    settingstype = bool
    settingChanged = pyqtSignal(bool)
    changeSignal = pyqtSignal(bool)
    settingsisUI = False
    def __init__(self, parent):
        super().__init__(parent)
        none = lambda x: None
        self.bind(none, self.changeSignal)

class BaseSettingsWidget:
    tooltip: str = None
    def __init__(self):
        if self.tooltip: self.setToolTip(self.tooltip)

class BaseCheckBoxSection(QGridLayout):
    sectionname: str
    setcollapsed: bool = True
    def __init__(self, parent):
        super().__init__(parent)
        self.settings = [setting() for setting in self.settings]
        for i, setting in enumerate(self.settings):
            self.addWidget(setting, i // 4, i % 4)
        if self.settings:
            for i in range(1, self.count() % 4 + 1):
                self.addWidget(QWidget(), self.rowCount() - 1, 4 - i)

class BaseCheckBox(QCheckBox, BaseSettingsWidget):
    settingslabel: str
    settingstype = bool
    settingChanged = pyqtSignal(bool)
    settingStaged = pyqtSignal(bool)
    def __init__(self):
        super().__init__(self.settingslabel)
        self.bind(self.setChecked, self.toggled)

@ClassSection
class GenericProcessingSettings(BaseCheckBoxSection):
    sectionname = "General Processing Settings"
    setcollapsed = False

    class PrintFeedback(BaseCheckBox, Settings):
        settingskey = "Processing/Generic/Print_Feedback"
        settingslabel = "Print Feedback"
        settingsdefault = True
        tooltip = "The default PrintFeedback value for all Processing Methods"

    class CompleteOnLoadLayer(BaseCheckBox, Settings):
        settingskey = "Processing/Generic/Complete_On_Load_Layer"
        settingslabel = "Complete on loadLayer"
        settingsdefault = False
        tooltip = "The default value for loadLayer's complete argument"

@ClassSection
class FeatureProcessingSettings(BaseCheckBoxSection):
    sectionname = "Feature Processing"

    class FeatureIdReturn(BaseCheckBox, Settings):
        settingskey = "Feature_Id_Return"
        settingslabel = "Feature Id Return"
        settingsdefault = False
        tooltip = "The default value for all FeatureProcessing container-construction's featureIdReturn flag"

    class ConnectFeatures(BaseCheckBox, Settings):
        settingskey = "Connected_Features"
        settingslabel = "Connected Features"
        settingsdefault = False
        tooltip = "The default value for all FeatureProcessings (cursor and container construction) connectfeatures flag"

    class MaintainContainer(BaseCheckBox, Settings):
        settingskey = "FP_Maintain_Container"
        settingslabel = "Maintain Container"
        settingsdefault = False
        tooltip = "The default maintaincontainer argument when creating a FeatureProcessing through VectorProcessing.Features()"

    class BulkBufferUpdate(BaseCheckBox, Settings):
        settingskey =  "FP_Bulk_Buffer_update"
        settingslabel = "Bulk Buffer Updating"
        settingsdefault = False
        tooltip = "The default value for all FeatureProcessings (cursor and container construction) BulkBufferUpdate flag"

@ClassSection
class FeedbackWidgetSettings(BaseCheckBoxSection):
    sectionname = "Feedback Widget Settings"

    class WithTabs(BaseCheckBox, Settings):
        settingskey = "Feedback_Widget_Settings/With_Tabs"
        settingslabel = "With Tabs"
        settingsdefault = False
        tooltip = "The default value for FeedbackWidget's withtabs argument"

    class WrapText(BaseCheckBox, Settings):
        settingskey = "Feedback_Widget_Settings/Wrap_Text"
        settingslabel = "Wrap Text"
        settingsdefault = True
        tooltip = "The default text wrapping mode for FeedbackWidget's main log"

class PrettyErrorHandling(QVBoxLayout, Settings):
    settingskey = "Pretty_Error_Handling"
    settingslabel = "Pretty Error Handling"
    settingsdefault = 1
    settingstype = int
    settingChanged = pyqtSignal(int)
    settingStaged = pyqtSignal(int)
    def __init__(self):
        super().__init__()
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 2)
        self.slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.slider.setTickInterval(1)
        self.slider.setPageStep(1)
        palette = self.slider.palette()
        palette.setColor(QPalette.ColorRole.Highlight, QColor("#5F095F"))
        self.slider.setPalette(palette)
        self.bind(self.slider.setValue, self.slider.valueChanged)

        self.label_boring = QLabel("Boring")
        self.label_boring.setToolTip("No pretty errors at all. After all that effort for you... ~⪖ ‸⪕~")
        self.label_boring.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.label_selective = QLabel("Selective")
        self.label_selective.setToolTip("Only pretty for errors in functions that are decorated")
        self.label_selective.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.label_all = QLabel("All Pretty!!")
        self.label_all.setToolTip("Every error is pretty! As it should be!")
        self.label_all.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.labelbox = QHBoxLayout()
        self.labelbox.addWidget(self.label_boring, 1)
        self.labelbox.addWidget(self.label_selective, 1)
        self.labelbox.addWidget(self.label_all, 1)

        self.addLayout(self.labelbox)
        self.addWidget(self.slider)

    def setEnabled(self, enable: bool):
        for widget in (self.slider, self.label_boring, self.label_selective, self.label_all):
            widget.setEnabled(enable)

    class PrettyLevel:
        Boring = 0
        Selective = 1
        All = 2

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

@ClassSection
class ColourSettings(QVBoxLayout):
    sectionname = "Colour Settings"
    setcollapsed = True
    def __init__(self, parent):
        super().__init__(parent)
        self.settings: list[ColourPickerBase | Settings] = [setting() for setting in self.settings if setting.settingsisUI]
        if len(self.settings) == 0: return None
        self.buttons_layout = QGridLayout()
        self.settings_layout = QHBoxLayout()
        self.addLayout(self.buttons_layout)
        self.addLayout(self.settings_layout)
        self.buttons = QButtonGroup()
        buttonsize = QSize(int(self.settings[0].minimumWidth() * 0.13), int(self.settings[0].minimumHeight() * 0.08))
        for id, setting in enumerate(self.settings):
            setting.resetbutton = PushButton(buttonsize, "Reset")
            setting.resetbutton.setToolTip("Reset To Default Colour")
            setting.resetbutton.clicked.connect(lambda: self.settings[self.buttons.checkedId()].setColor(QColor(self.settings[self.buttons.checkedId()].settingsdefault)))
            setting.bottomlayout_lower.addWidget(setting.resetbutton)
            self.settings_layout.addWidget(setting)
            setting.hide()
            button = QRadioButton()
            button.setToolTip(setting.buttontooltip)
            button.setText(setting.settingslabel)
            setting.staged_colour.colorChanged.connect(lambda *x, s=setting, b=button: self.starButton(s, b))
            self.buttons_layout.addWidget(button, id // 4, id % 4)
            self.buttons.addButton(button, id)
            setting.tabs.currentChanged.connect(self.updateTabs)

        self.buttons.idClicked.connect(self.setButton)
        currentid: int = max(0, min(self.ShownSetting.setting(), len(self.settings) - 1))
        self.buttons.button(currentid).setChecked(True)
        self.settings[currentid].show()

    def starButton(self, setting: ColourPickerBase, button: QRadioButton):
        if setting.staged_colour.color().name() == setting.current_colour.color().name():
            button.setText(button.text().removeprefix("● "))
        elif "●" not in button.text():
            button.setText("● " + button.text())

    def setButton(self, id: int):
        for setting in self.settings:
            setting.hide()
        self.settings[id].show()
        self.ShownSetting.setting(id)

    def updateTabs(self, id: int):
        for setting in self.settings:
            setting.tabs.setCurrentIndex(id)

    def collapseHook(self, collapsed: bool):
        if not collapsed:
            self.setButton(self.buttons.checkedId())

    collapsehook = collapseHook

    @IgnoreGlobalOverides
    class ShownSetting(Settings):
        settingskey = "ColourSettings_Shown_Setting"
        settingsisUI = False
        settingsdefault = 0
        settingstype = int
        settingChanged = pyqtSignal(int)

    class FeedbackWidgetBarColour(ColourPickerBase, Settings):
        settingslabel = "Fb Bar Colour"
        settingskey = "ColourSettings_Feedback_Widget_Bar_Colour"
        settingsdefault = "#965ec4"
        buttontooltip = "Feedback Widgets Progress Bar Colour"

    class FeedbackWidgetBarTextColour(ColourPickerBase, Settings):
        settingslabel = "Fb Bar Text Colour"
        settingskey = "ColourSettings_Feedback_Widget_Bar_Text_Colour"
        settingsdefault = "#1d1d1d"
        buttontooltip = "Feedback Widgets Progress Bar Text Colour"

    class PeakAsciiTabBarColour(ColourPickerBase, Settings):
        settingslabel = "Peak Tab Bar Colour"
        settingskey = "ColourSettings_Peak_Ascii_Tab_Bar_Colour"
        settingsdefault = "#5f095f"
        buttontooltip = "RasterProcessings Peak Ascii Output-Tabs Bar Colour"

    class PeakAsciiTabBarTextColour(ColourPickerBase, Settings):
        settingslabel = "Peak Tab Bar Text Colour"
        settingskey = "ColourSettings_Peak_Ascii_Tab_Bar_Text_Colour"
        settingsdefault = "#ececec"
        buttontooltip = "RasterProcessings Peak Ascii Output-Tabs Bar Text Colour"

    class TCSAsciiTabBarColour(ColourPickerBase, Settings):
        settingslabel = "TCS Tab Bar Colour"
        settingskey = "ColourSettings_TCS_Ascii_Tab_Bar_Colour"
        settingsdefault = "#5f095f"
        buttontooltip = "TopographicCrossSections Ascii Output-Tabs Bar Colour"

    class TCSAsciiTabBarTextColour(ColourPickerBase, Settings):
        settingslabel = "TCS Tab Bar Text Colour"
        settingskey = "ColourSettings_TCS_Ascii_Tab_Bar_Text_Colour"
        settingsdefault = "#ececec"
        buttontooltip = "TopographicCrossSections Ascii Output-Tabs Bar Text Colour"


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


__all__ = [
    "FROM_SETTINGS",
    "GlobalDefaultValues",
    "PrettyErrorHandling",
    "FeatureProcessingSettings",
    "ColourSettings",
    "GenericProcessingSettings",
    "FeedbackWidgetSettings"
]