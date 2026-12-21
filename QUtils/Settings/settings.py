"""This will drastically affect fishing season!"""

from qgis.core import QgsSettings
from qgis.PyQt import sip
from qgis.PyQt.QtWidgets import QSlider, QVBoxLayout, QLabel, QHBoxLayout, QCheckBox
from qgis.PyQt.QtGui import QPalette, QColor
from qgis.PyQt.QtCore import Qt, pyqtSignal, pyqtBoundSignal, QTimer
from typing import Any, Callable

from QUtils.Internal.BaseWidgets import ColourWidget

def _Set(setting: str, value):
    QgsSettings().setValue(f"QUtils/Settings/{setting}", value)
def _Get(setting: str, default, type):
    return QgsSettings().value(f"QUtils/Settings/{setting}", default, type)

def ClassSection(outer):
    outer.settings = []
    for value in vars(outer).values():
        if isinstance(value, type) and issubclass(value, Settings):
            value.settingssection = outer
            outer.settings.append(value)
    return outer

ignoreGlobalOverides = []
def IgnoreGlobalOverides(cls):
    ignoreGlobalOverides.append(cls)
    return cls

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

    @classmethod
    def setting(cls, value = None):
        if value is None:
            if _Get(GlobalDefaultValues.settingskey, GlobalDefaultValues.settingsdefault, GlobalDefaultValues.settingstype) and cls not in ignoreGlobalOverides:
                return cls.settingsdefault
            return _Get(cls.settingskey, cls.settingsdefault, cls.settingstype)
        if value == cls.setting(): return None
        _Set(cls.settingskey, value)
        cls._sync(value)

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

    @classmethod
    def stage(cls, value):
        if value == cls.setting():
            settingsStaging.pop(cls, None)
        else:
            settingsStaging[cls] = value
        if cls.instanceValid():
            cls.instance.settingStaged.emit(value)

    @staticmethod
    def applyStage():
        for cls, value in settingsStaging.items():
            cls.setting(value)
        settingsStaging.clear()

    @staticmethod
    def cancelStage():
        clss = list(settingsStaging.keys())
        for cls in clss:
            cls._sync(cls.setting())
            if cls.instanceValid() and cls.CancelHook is not None:
                cls.instance.CancelHook()
        settingsStaging.clear()

    @staticmethod
    def getSettingsStaging():
        return settingsStaging
    
    def bind(self, setter: Callable[[Any], None], changesignal: pyqtBoundSignal):
        type(self).instance = self
        setter(self.setting())
        changesignal.connect(self.stage)
        self.settingChanged.connect(setter)

settingsStaging: dict[type[Settings], Any] = {}

@IgnoreGlobalOverides
class GlobalDefaultValues(Settings):
    settingskey = "Use_Global_Default_Values"
    settingslabel = ""
    settingsdefault = False
    settingstype = bool
    settingChanged = pyqtSignal(bool)
    settingsisUI = False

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

@ClassSection
class FeatureProcessingSettings(QHBoxLayout):
    sectionname = "Feature Processing"
    def __init__(self, parent):
        super().__init__(parent)
        self.settings = [setting() for setting in self.settings]
        for setting in self.settings:
            self.addWidget(setting, 1)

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

    class PrettyLevel:
        Boring = 0
        Selective = 1
        All = 2

class ColourPickerBase(ColourWidget):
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
        self.colourramp.colorChanged.emit(colour)
        self.applyColour()

    def cancelHook(self):
        self.setColor(QColor(self.setting()))
        self.applyColour()

    CancelHook = cancelHook



__all__ = [
    "GlobalDefaultValues",
    "PrettyErrorHandling",
    "FeatureProcessingSettings"
]