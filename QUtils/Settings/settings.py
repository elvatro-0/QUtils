"""This will drastically affect fishing season!"""

from qgis.PyQt.QtWidgets import QRadioButton
from qgis.PyQt.QtGui import QColor
from qgis.PyQt.QtCore import Qt, pyqtSignal, QSize

from .BaseSettings import *
from QUtils.Internal.BaseWidgets import PushButton


@ClassSection
class BaseProcessingSettings(BaseCheckBoxSection):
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

    class ForceChaining(BaseCheckBox, Settings):
        settingskey = "Processing/Generic/Force_Chaining"
        settingslabel = "Force Chaining"
        settingsdefault = False
        tooltip = "The default value for run's chain argument"

    class NewFieldsExtendFrom(BaseCheckBox, Settings):
        settingskey = "Processing/Generic/New_Fields_Extend_From"
        settingslabel = "NewFields Extend From"
        settingsdefault = False
        tooltip = "The default value for NewFields's extendfrom argument"

@ClassSection
class VectorProcessingSettings(BaseVGridSection):
    sectionname = "Vector Processing Settings"
    def __init__(self, parent):
        super().__init__(parent)
        self.addType(BaseCheckBox, 4)
        self.addType((BaseIntBox, BaseFloatBox), 4)
        self.addType(BaseComboBox, 4)

    class DissolveSeparateDisjoint(BaseCheckBox, Settings):
        settingskey = "Processing/Vector/Dissolve_Separate_Disjoint"
        settingslabel = "Dissolve Separate Disjoint"
        settingsdefault = False
        tooltip = "The default value for Dissolve's separate_disjoint argument"

    class SmoothIterations(BaseIntBox, Settings):
        settingskey = "Processing/Vector/Smooth_Iterations"
        settingslabel = "Smooth Iterations"
        settingsdefault = 1
        tooltip = "The default value for Smooth's iterations argument"
        maxvalue = 10
        minvalue = 1

    class SmoothOffset(BaseFloatBox, Settings):
        settingskey = "Processing/Vector/Smooth_Offset"
        settingslabel = "Smooth Offset"
        settingsdefault = 0.5
        tooltip = "The default value for Smooth's offset argument"
        maxvalue = 0.5
        minvalue = 0

    class SmoothMaxAngle(BaseFloatBox, Settings):
        settingskey = "Processing/Vector/Smooth_Max_Angle"
        settingslabel = "Smooth Max Angle"
        settingsdefault = 180
        tooltip = "The default value for Smooth's max_angle argument"
        maxvalue = 180
        minvalue = 0

    class RingBufferSegments(BaseIntBox, Settings):
        settingskey = "Processing/Vector/Ring_Buffer_Segments"
        settingslabel = "Ring Buffer Segments"
        settingsdefault = 16
        tooltip = "The default value for RingBuffer's segments argument"
        maxvalue = 999999999
        minvalue = 0

    class FieldCalculatorFieldLength(BaseIntBox, Settings):
        settingskey = "Processing/Vector/Field_Calculator_Field_Length"
        settingslabel = "Field Calculator Length"
        settingsdefault = 0
        tooltip = "The default value for FieldCalculator's field_length argument"
        maxvalue = 999999999
        minvalue = 0

    class FieldCalculatorFieldPrecision(BaseIntBox, Settings):
        settingskey = "Processing/Vector/Field_Calculator_Field_Precision"
        settingslabel = "Field Calculator Precision"
        settingsdefault = 0
        tooltip = "The default value for FieldCalculator's field_precision argument"
        maxvalue = 999999999
        minvalue = 0

    class FixGeometriesMethod(BaseComboBox, Settings):
        settingskey = "Processing/Vector/Fix_Geometries_Methods"
        settingslabel = "FixGeometries method"
        settingsdefault = 1
        tooltip = "The default value for fixGeometries' method argument"
        def __init__(self):
            super().__init__()
            self.addItem("Linework")
            self.addItem("Structure")
        class Method:
            Linework = 0
            Structure = 1

@ClassSection
class RasterProcessingSettings(BaseVGridSection):
    sectionname = "Raster Processing Settings"
    def __init__(self, parent):
        super().__init__(parent)
        self.addType(BaseCheckBox, 4)
        self.addType(BaseFloatBox, 4)
        self.addType(BaseRasterCreationOptions, 1)
        

    class PeakShowTable(BaseCheckBox, Settings):
        settingskey = "Processing/Raster/Peak_Show_Table"
        settingslabel = "Peak shows table"
        settingsdefault = False
        tooltip = "The default value for Peak's showtable argument"

    class NoData(BaseFloatBox, Settings):
        settingskey = "Processing/Raster/No_Data"
        settingslabel = "No Data Value"
        settingsdefault = -999
        tooltip = "The default no data value for all RasterProcessing methods"
        maxvalue = 999999999
        minvalue = -999999999

    class CreationOptions(BaseRasterCreationOptions, Settings):
        settingskey = "Processing/Raster/Creation_Options"
        settingslabel = "Creation Options"
        settingsdefault = ""

@ClassSection
class FeatureProcessingSettings(BaseCheckBoxSection):
    sectionname = "Feature Processing Settings"

    class FeatureIdReturn(BaseCheckBox, Settings):
        settingskey = "Feature_Processing/Feature_Id_Return"
        settingslabel = "Feature Id Return"
        settingsdefault = False
        tooltip = "The default value for all FeatureProcessing container-construction's featureIdReturn flag"

    class ConnectFeatures(BaseCheckBox, Settings):
        settingskey = "Feature_Processing/Connected_Features"
        settingslabel = "Connected Features"
        settingsdefault = False
        tooltip = "The default value for all FeatureProcessings (cursor and container construction) connectfeatures flag"

    class MaintainContainer(BaseCheckBox, Settings):
        settingskey = "Feature_Processing/Maintain_Container"
        settingslabel = "Maintain Container"
        settingsdefault = False
        tooltip = "The default maintaincontainer argument when creating a FeatureProcessing through VectorProcessing.Features()"

    class BulkBufferUpdate(BaseCheckBox, Settings):
        settingskey =  "Feature_Processing/Bulk_Buffer_update"
        settingslabel = "Bulk Buffer Updating"
        settingsdefault = False
        tooltip = "The default value for all FeatureProcessings (cursor and container construction) BulkBufferUpdate flag"

    class MaintainFid(BaseCheckBox, Settings):
        settingskey = "Feature_Processing/Maintain_Fid"
        settingslabel = "AddFeatures Maintain Fid"
        settingsdefault = False
        tooltip = "The default value for addFeatures' maintainfid argument"

@ClassSection
class ConsoleSettings(BaseCheckBoxSection):
    sectionname = "Console Scripting Settings"

    class ShowWidget(BaseCheckBox, Settings):
        settingskey = "Console_Settings/Show_Widget"
        settingslabel = "Show Feedback Widget"
        settingsdefault = True
        tooltip = "The default value for createContextAndFeedback's showwidget argument"

    class AsMap(BaseCheckBox, Settings):
        settingskey = "Console_Settings/As_Map"
        settingslabel = "As Map Layers"
        settingsdefault = False
        tooltip = "Get map layers from the project as QgsMapLayer objects"

@ClassSection
class FeedbackWidgetSettings(BaseVGridSection):
    sectionname = "Feedback Widget Settings"
    def __init__(self, parent):
        super().__init__(parent)
        self.addType(BaseCheckBox, 4)
        self.addType(BaseLineEdit, 2)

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

    class ElapsedTime(BaseCheckBox, Settings):
        settingskey = "Feedback_Widget_Settings/Elapsed_Time"
        settingslabel = "Elapsed Time"
        settingsdefault = True
        tooltip = "If FeedbackWidget should create and push to an Elapsed Time gutter widget"

    class LineNumbers(BaseCheckBox, Settings):
        settingskey = "Feedback_Widget_Settings/Line_Number"
        settingslabel = "Line Numbers"
        settingsdefault = True
        tooltip = "If FeedbackWidget should create and push to a Line Numbers gutter widget"

    class LogName(BaseLineEdit, Settings):
        settingskey = "Feedback_Widget_Settings/log_Name"
        settingslabel = "Processing Log Name"
        settingsdefault = "Log"
        tooltip = "FeedbackWidgets Processing Log's tab name"

class PrettyErrorHandling(BaseSlider, Settings):
    settingskey = "Pretty_Error_Handling"
    settingslabel = "Pretty Error Handling"
    settingsdefault = 1
    def __init__(self):
        super().__init__(Qt.Orientation.Horizontal)
        self.addOption("Boring", "No pretty errors at all. After all that effort for you... ~⪖ ‸⪕~")
        self.addOption("Selective", "Only pretty for errors in functions that are decorated")
        self.addOption("All Pretty!!", "Every error is pretty! As it should be!")

    class PrettyLevel:
        Boring = 0
        Selective = 1
        All = 2

@ClassSection
class ColourSettings(BaseRadioSection):
    sectionname = "Colour Settings"
    setcollapsed = True
    shownsettingkey = "Colour_Settings/Shown_Setting"
    def __init__(self, parent):
        super().__init__(parent)
        buttonsize = QSize(int(self.settings[0].minimumWidth() * 0.13), int(self.settings[0].minimumHeight() * 0.08))
        for id, setting in enumerate(self.settings):
            setting.resetbutton = PushButton(buttonsize, "Reset")
            setting.resetbutton.setToolTip("Reset To Default Colour")
            setting.resetbutton.clicked.connect(lambda: self.settings[self.buttons.checkedId()].setColor(QColor(self.settings[self.buttons.checkedId()].settingsdefault)))
            setting.bottomlayout_lower.addWidget(setting.resetbutton)
            button = self.buttons.button(id)
            setting.staged_colour.colorChanged.connect(lambda *x, s=setting, b=button: self.Right_starButton(s, b))
            setting.tabs.currentChanged.connect(self.updateTabs)

    def Right_starButton(self, setting: ColourPickerBase, button: QRadioButton):
        if setting.staged_colour.color().name() == setting.current_colour.color().name():
            button.setText(button.text().removesuffix(" ●"))
        elif "●" not in button.text():
            button.setText(button.text() + " ●")

    def updateTabs(self, id: int):
        for setting in self.settings:
            setting.tabs.setCurrentIndex(id)

    class FeedbackWidgetBarColour(ColourPickerBase, Settings):
        settingslabel = "Fb Bar Colour"
        settingskey = "Colour_Settings/Feedback_Widget_Progress_Bar/Bar_Colour"
        settingsdefault = "#965ec4"
        buttontooltip = "Feedback Widgets Progress Bar Colour"

    class FeedbackWidgetBarTextColour(ColourPickerBase, Settings):
        settingslabel = "Fb Bar Text Colour"
        settingskey = "Colour_Settings/Feedback_Widget_Progress_Bar/Text_Colour"
        settingsdefault = "#1d1d1d"
        buttontooltip = "Feedback Widgets Progress Bar Text Colour"

    class PeakAsciiTabBarColour(ColourPickerBase, Settings):
        settingslabel = "Peak Tab Bar Colour"
        settingskey = "Colour_Settings/Peak_Ascii_Tab_Bar/Colour"
        settingsdefault = "#5f095f"
        buttontooltip = "RasterProcessings Peak Ascii Output-Tabs Bar Colour"

    class PeakAsciiTabBarTextColour(ColourPickerBase, Settings):
        settingslabel = "Peak Tab Bar Text Colour"
        settingskey = "Colour_Settings/Peak_Ascii_Tab_Bar/Text_Colour"
        settingsdefault = "#ececec"
        buttontooltip = "RasterProcessings Peak Ascii Output-Tabs Bar Text Colour"

    class TCSAsciiTabBarColour(ColourPickerBase, Settings):
        settingslabel = "TCS Tab Bar Colour"
        settingskey = "Colour_Settings/TCS_Ascii_Tab_Bar/Colour"
        settingsdefault = "#5f095f"
        buttontooltip = "TopographicCrossSections Ascii Output-Tabs Bar Colour"

    class TCSAsciiTabBarTextColour(ColourPickerBase, Settings):
        settingslabel = "TCS Tab Bar Text Colour"
        settingskey = "Colour_Settings/TCS_Ascii_Tab_Bar/Text_Colour"
        settingsdefault = "#ececec"
        buttontooltip = "TopographicCrossSections Ascii Output-Tabs Bar Text Colour"


__all__ = [
    "FROM_SETTINGS",
    "default",
    "GlobalDefaultValues",
    "PrettyErrorHandling",
    "FeatureProcessingSettings",
    "ColourSettings",
    "BaseProcessingSettings",
    "FeedbackWidgetSettings",
    "RasterProcessingSettings",
    "ConsoleSettings",
    "VectorProcessingSettings"
]