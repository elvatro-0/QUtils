from qgis.gui import QgsMapLayerComboBox, QgsDoubleSpinBox, QgsRasterBandComboBox, QgsCollapsibleGroupBox, QgisInterface
from qgis.core import Qgis, QgsRasterLayer, QgsSettings, QgsProcessingContext, QgsVectorLayer, QgsMapLayer, QgsProcessingUtils, QgsFeature, QgsTask
from qgis.PyQt.QtWidgets import QAction, QFormLayout, QCheckBox, QTabBar, QComboBox, QFileDialog, QGraphicsBlurEffect
from qgis.PyQt.QtCore import QPropertyAnimation, QEasingCurve
from pathlib import Path
from time import localtime
import json

import QUtils
from QUtils import QUtilsIcon
from QUtils.Widgets import *
from QUtils.Console import Feedback, createContextAndFeedback, layerInProject
from QUtils.Processing import RasterProcessing, VectorProcessing, is_pointerStr

__author__ = "Roxanne Minerals"
__version__ = 1.1

def getTime():
    minute = localtime().tm_min
    if minute < 10: minute = "0" + str(minute)
    return f"{localtime().tm_hour}:{minute}"

def setBarText(text: str, feedback: Feedback):
    if feedback.widget:
        feedback.widget.barpalette.setColor(QPalette.ColorRole.HighlightedText, Color("#1d1d1d"))
        feedback.widget.bar.setPalette(feedback.widget.barpalette)
        feedback.widget.bar.setValue(100)
        feedback.widget.bar.setFormat(text)
def ReportError(message: str, feedback: Feedback):
    feedback.reportError(f"{getTime()}: {message}")
    feedback.finished.emit(False)
def ReportWarning(message: str, feedback: Feedback):
    feedback.pushWarning(f"{getTime()}: {message}")
    setBarText("Warning Raised! Check Error Log!", feedback)


class SpinBox(QgsDoubleSpinBox):
    def __init__(self, value: float = None, minimum: float = None, maximum: float = None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if minimum is not None:
            self.setMinimum(minimum)
        if maximum is not None:
            self.setMaximum(maximum)
        if value is not None:
            self.setValue(value)
        self.setDecimals(3)

class ToMinMax(QVBoxLayout):
    def __init__(self, buttonsize: QSize, tomin: Callable[[], Any], tomax: Callable[[], Any], disable = False, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.tomin = ToolButton(buttonsize, tooltip="To Min", autoraise=False)
        self.tomin.setArrowType(Qt.ArrowType.DownArrow)
        self.tomin.setDisabled(disable)
        self.tomin.clicked.connect(tomin)
        self.tomax = ToolButton(buttonsize, tooltip="To Max", autoraise=False)
        self.tomax.setArrowType(Qt.ArrowType.UpArrow)
        self.tomax.setDisabled(disable)
        self.tomax.clicked.connect(tomax)
        self.addWidget(self.tomax)
        self.addWidget(self.tomin)

class ParameterWidget:
    pass

class AddToProjectButton(PushButton):
    addedToProject = pyqtSignal(list)

    def __init__(self, layers: list[tuple[str | list[str, Any], Callable[[Any], Any]]], widget: ParameterWidget, context: QgsProcessingContext, *args, **kwargs):
        if widget.feedback.widget:
            self.asciiwidget = widget.feedback.widget
        else: self.asciiwidget = False
        size = self.asciiwidget.savelog.size() if self.asciiwidget else QSize(16, 16)
        super().__init__(size, *args, icon=QgsApplication.getThemeIcon("/mActionProjectProperties.svg"), **kwargs)
        self.layers = layers
        self.context = context
        self.widget = widget
        self.clicked.connect(self._addToProject)
        widgetname = self.asciiwidget.asciipicker.itemText(self.asciiwidget.asciiwidgets.index(self.widget)) if self.asciiwidget else ""
        tooltip = f"<b>{widgetname}</b><br>" + "Add To Project:<br>" + "<br>".join([Path(layerpath[0]).stem if isinstance(layerpath, list) else Path(layerpath).stem for layerpath, _ in self.layers])
        self.setToolTip(tooltip)

    def _addToProject(self):
        self.addedToProject.emit(self._runLayers(self.layers))
        QTimer.singleShot(250, lambda: (self.close(), self.deleteLater()) if not sip.isdeleted(self) else None)
        QTimer.singleShot(250, self._checkOthers)
        if self.asciiwidget:
            self.asciiwidget.asciipicker.setCurrentIndex(self.asciiwidget.asciiwidgets.index(self.widget))

    def _runLayers(self, layers: list[tuple[str | list[str, Any], Callable[[Any], Any]]]):
        _layers: list[str] = []
        for layer, call in layers:
            if isinstance(layer, list):
                layerinproject = layerInProject(layer[0])
                args = layer[1:] if len(layer) > 2 else [layer[1]]
                arg = [QgsProject.instance().addMapLayer(QgsProcessingUtils.mapLayerFromString(layer[0], self.context)).source()] if layerinproject is None else [layerinproject.source()]
                arg.extend(args)
            else:
                layerinproject = layerInProject(layer)
                arg = QgsProject.instance().addMapLayer(QgsProcessingUtils.mapLayerFromString(layer, self.context)).source() if layerinproject is None else layerinproject.source()
            call(arg)
            _layers.append(layer[0] if isinstance(layer, list) else layer)
        setBarText(f"{Path(layer[0]).stem if isinstance(layer, list) else Path(layer).stem} Successfully Loaded!", self.widget.feedback)
        return _layers

    def _checkOthers(self):
        if not self.asciiwidget:
            return None
        self.asciiwidget: AsciiWidget
        for button in [child for child in [self.asciiwidget._bottom.itemAt(index).widget() for index in range(self.asciiwidget._bottom.count())] if isinstance(child, AddToProjectButton) and child is not self]:
            inproject = []
            for layer, call in button.layers:
                if isinstance(layer, list):
                    layer = layer[0]
                inproject.append(layerInProject(layer))
            button.setToolTip("<br>".join([string for string in button.toolTip().rsplit("<br>") if string not in [Path(_layer.source().split("|")[0]).stem for _layer in inproject if _layer is not None]]))
            if all([bool(_layer is not None) for _layer in inproject]):
                button.addedToProject.emit(self._runLayers(button.layers))
                button.close()
                button.deleteLater()

    def addLayers(self, layers: tuple[str | list[str, Any], Callable[[Any], Any]] | list[tuple[str | list[str, Any], Callable[[Any], Any]]]):
        if not isinstance(layers, list): layers = [layers]
        self.layers.extend(layers)

class ParameterWidget(QWidget):
    def __init__(self, layername: str, tabname: str, feedback: Feedback, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.feedback = feedback
        self.box = QFormLayout(self)
        self.box.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self.layer = QgsMapLayerComboBox()
        self.layer.setExcludedProviders(["wms"])
        self.box.addRow(layername, self.layer)
        self.tabname = SimpleLineEdit()
        self.tabname.setPlaceholderText(tabname)
        self.collapsebox = QgsCollapsibleGroupBox("Error Log")
        self.collapsebox.setCollapsed(True)
        self.logbox = QVBoxLayout(self.collapsebox)
        self.log = SimpleTextEdit(readOnly=True)
        self.logbox.addWidget(self.log)
        self.addtoproject_button = None
        self.clearing = False
        QgsProject.instance().removeAll.connect(lambda: setattr(self, "clearing", True))
        QgsProject.instance().cleared.connect(lambda: setattr(self, "clearing", False))

    def load(self, parameters: dict, context: QgsProcessingContext):
        setters = self.loadSetters()
        parambox_, param_ = "", ""
        addtoproject = []
        raised = False
        try:
            for parambox, param in parameters.items():
                parambox_, param_ = parambox, param
                if param is None:
                    ReportWarning(f"no {parambox} was saved.", self.feedback)
                    raised = True
                    continue
                elif parambox.startswith("layer"):
                    layer = param
                    if isinstance(param, list):
                        layer = param[0]
                    if layer is None:
                        ReportWarning(f"no {parambox} was saved.", self.feedback)
                        raised = True
                        continue
                    elif not Path(layer.split("|")[0]).exists():
                        ReportWarning(f"file {layer} does not exist.", self.feedback)
                        raised = True
                        continue
                    elif not is_pointerStr(layer, context):
                        ReportWarning(f"file {layer} is not a valid pointer string in this project instance.", self.feedback)
                        raised = True
                        continue
                    elif layerInProject(layer) is None:
                        ReportWarning(f"file {layer} is not in project.\n↓Click Add Layers To Project to load layer.↓", self.feedback)
                        addtoproject.append((param, setters[parambox]))
                        raised = True
                        continue
                setters[parambox](param)
        except (KeyError, TypeError, ValueError) as exc:
            ReportError(f"Error Parsing json:\n{parambox_}: {param_}\n{exc}", self.feedback)
            raised = True
        if addtoproject and self.feedback.widget:
            if self.addtoproject_button is not None and not sip.isdeleted(self.addtoproject_button):
                self.addtoproject_button.close()
                self.addtoproject_button.deleteLater()
            self.addtoproject_button = AddToProjectButton(addtoproject, self, context)
            self.feedback.widget._bottom.insertWidget(3, self.addtoproject_button)
            self.addtoproject_button.show()
        return raised, addtoproject

    def loadSetters(self) -> dict[str, Callable[[Any], Any]]:
        raise NotImplementedError(f"{type(self).__name__} must implement loadSetters")

class rasterParmeterWidget(ParameterWidget):
    def __init__(self, tabname, synclayer: Callable[[], Any], *args, **kwargs):
        super().__init__("Raster Layer", tabname, *args, **kwargs)
        self.synclayer = synclayer
        self.layer.setFilters(Qgis.LayerFilter.RasterLayer)
        self.band = QgsRasterBandComboBox()
        self.band.setLayer(self.layer.currentLayer())
        self.band.setBand(1)
        self._layersAdded = lambda *x: QTimer.singleShot(0, self._sync)
        self._layersRemoved = lambda *x: QTimer.singleShot(0, self._sync)
        QgsProject.instance().layersAdded.connect(self._layersAdded)
        QgsProject.instance().layersRemoved.connect(self._layersRemoved)

    def _sync(self):
        self.band.setLayer(self.layer.currentLayer())
        self.synclayer()

    def saveRaster(self, context: QgsProcessingContext):
        if self.layer.currentLayer().isTemporary():
            path, _ = QFileDialog.getSaveFileName(self, "Save Raster Layer", QgsProject.instance().homePath(), "GeoTIFF (*.tif *.tiff)",)
            if not path: return None
            RasterProcessing(self.layer.currentLayer().id(), context, self.feedback).save(path, Path(path).stem).source()
            self.layer.setLayer(layerInProject(path))
        return self.layer.currentLayer().source()

    def closeEvent(self, a0):
        try: QgsProject.instance().layersAdded.disconnect(self._layersAdded)
        except (TypeError, AttributeError): "nothing to disconnect... ~o.o~"
        try: QgsProject.instance().layersRemoved.disconnect(self._layersRemoved)
        except (TypeError, AttributeError): "nothing to disconnect... ~o.o~"
        return super().closeEvent(a0)


class PeakWidget(rasterParmeterWidget):
    def __init__(self, *args, **kwargs):
        super().__init__("Histogram", self._syncLayer, *args, **kwargs)
        self._setLayerMinMax()
        self.band.bandChanged.connect(lambda band: self._setLayerMinMax())
        self.layer.layerChanged.connect(self.band.setLayer)
        self.layer.layerChanged.connect(self._layerChanged)
        self.bins = SpinBox(200, 1, 9999)
        self.bins.setDecimals(0)
        self.y_truncpercent = SpinBox(100, 0, 999)
        self.minmax = QHBoxLayout()
        self.minimum = SpinBox(0, 0)
        disable = self.layer.currentLayer() is None
        smallbutton = QSize(int(self.size().width() * 0.04), int(self.size().height() * 0.02))
        self.min_tominmax = ToMinMax(smallbutton, lambda: self._min_tominmax(0), lambda: self._min_tominmax(1), disable)
        self.minimum.textChanged.connect(lambda text: self._check_minmaxbuttons())
        self.maximum = SpinBox(100, maximum=100)
        self.max_tominmax = ToMinMax(smallbutton, lambda: self._max_tominmax(0), lambda: self._max_tominmax(1), disable)
        self.maximum.textChanged.connect(lambda text: self._check_minmaxbuttons())
        self.minmax.addWidget(self.minimum)
        self.minmax.addLayout(self.min_tominmax)
        self.minmax.addWidget(self.maximum)
        self.minmax.addLayout(self.max_tominmax)
        self.minimum.setMaximum(self.maximum.value())
        self.minimum.valueChanged.connect(self.maximum.setMinimum)
        self.maximum.setMinimum(self.minimum.value())
        self.maximum.valueChanged.connect(self.minimum.setMaximum)
        self.showtable = QCheckBox()
        self.showtable.setFixedSize(int(self.size().height() * 0.03), int(self.size().height() * 0.03))
        self.showtable.setChecked(True)
        self.showtable.setStyleSheet(f"QCheckBox {{ background-color: {self.palette().color(QPalette.ColorRole.Window).name()}; }}")
        self.box.addRow("Band", self.band)
        self.box.addRow("Number of Bins", self.bins)
        self.box.addRow("X-Axis Min and Max", self.minmax)
        self.box.addRow("Y-Axis Truncate (%)", self.y_truncpercent)
        self.box.addRow("Tab Name", self.tabname)
        self.box.addRow("Show Table", self.showtable)
        self.box.addRow(self.collapsebox)
        self.savekey = "histogram"
        self.savecall = None
        self._minsave = None
        self._maxsave = None

    def _check_minmaxbuttons(self):
        if not self.layer.currentLayer():
            return None
        def check(spinboxtext: str, _min: str, _max: str, tominmax: ToMinMax):
            if spinboxtext == _min:
                tominmax.tomin.setDisabled(True)
            else: tominmax.tomin.setDisabled(False)
            if spinboxtext == _max:
                tominmax.tomax.setDisabled(True)
            else: tominmax.tomax.setDisabled(False)

        _min = str(round(self.layermin, 3))
        _max = str(round(self.maximum.value(), 3))
        spinboxtext = str(round(self.minimum.value(), 3))
        check(spinboxtext, _min, _max, self.min_tominmax)

        _min = str(round(self.minimum.value(), 3))
        _max = str(round(self.layermax, 3))
        spinboxtext = str(round(self.maximum.value(), 3))
        check(spinboxtext, _min, _max, self.max_tominmax)

    def _min_tominmax(self, to: Literal[0, 1]):
        if to == 0:
            self.minimum.setValue(self.layermin)
        elif to == 1:
            self.minimum.setValue(self.maximum.value())
    def _max_tominmax(self, to: Literal[0, 1]):
        if to == 0:
            self.maximum.setValue(self.minimum.value())
        elif to == 1:
            self.maximum.setValue(self.layermax)

    def _layerChanged(self, layer: QgsRasterLayer):
        if layer is None:
            return None
        self._setLayerMinMax()
        self._check_minmaxbuttons()
        self.maximum.setMaximum(self.layermax)
        self.minimum.setMinimum(self.layermin)

    def _syncLayer(self):
        layer = self.layer.currentLayer()
        self._layerChanged(layer)

    def _setLayerMinMax(self):
        if self.layer.currentLayer() is None:
            return None
        stats = self.layer.currentLayer().dataProvider().bandStatistics(self.band.currentBand())
        self.layermin = stats.minimumValue
        self.layermax = stats.maximumValue

    def run(self, context):
        if self.layer.currentLayer() is None:
            return ReportError("No Raster Layer Selected", self.feedback)
        layer = self.layer.currentLayer()
        bins = int(self.bins.value())
        y_truncpercent = self.y_truncpercent.value()
        minValue = self.minimum.value()
        maxValue = self.maximum.value()
        if minValue == maxValue:
            return ReportError("Min and Max value are the same.", self.feedback)
        band = self.band.currentBand()
        showTable = self.showtable.isChecked()
        tabname = self.tabname.text()
        if not tabname: tabname = "Histogram"
        RasterProcessing(layer.id(), context, self.feedback).peak(bins, y_truncpercent, minValue, maxValue, band, showTable, tabname)

    def save(self, context: QgsProcessingContext, save: Callable[[dict], Any]):
        self.savecall = save
        layer = self.layer.currentLayer()
        layerpath = None
        if layer is not None:
            layerpath = layer.source()
            if layer.isTemporary():
                self._checkSave(context)
                return None
        self._checkedSave(layerpath)
                
    def _checkSave(self, context):
        widget = AYSWidget(self, f"{self.layer.currentLayer().name()} is a temporary layer", "To save as a parameter, it needs a file path.\nwould you like to save it?")
        widget.yesbutton.clicked.connect(lambda: self._saveRaster(context))
        widget.nobutton.clicked.connect(lambda: self._checkedSave(None))
        widget.show()
        widget.activateWindow()

    def _saveRaster(self, context):
        path = self.saveRaster(context)
        if not path:
            return None
        self._checkedSave(path)

    def _checkedSave(self, raster: str):
        parameters = {
            "layer": raster,
            "band": self.band.currentBand(),
            "bins": self.bins.value(),
            "maximum": self.maximum.value(),
            "minimum": self.minimum.value(),
            "y_truncpercent": self.y_truncpercent.value(),
            "tab_name": self.tabname.text(),
            "show_table": self.showtable.isChecked()
        }
        self.savecall(parameters)

    def loadSetters(self):
        return {
            "layer": lambda path: self.layer.setLayer(layerInProject(path)),
            "band": self.band.setBand,
            "bins": self.bins.setValue,
            "maximum": lambda value: (self._setMaxValue(value), setattr(self, "_maxsave", value)),
            "minimum": lambda value: (self._setMinvalue(value), setattr(self, "_minsave", value)),
            "y_truncpercent": self.y_truncpercent.setValue,
            "tab_name": self.tabname.setText,
            "show_table": self.showtable.setChecked
        }
    def _setMaxValue(self, value):
        self.maximum.setMinimum(self.minimum.minimum())
        self.maximum.setValue(value)
        self.maximum.setMinimum(self.minimum.value())
    def _setMinvalue(self, value):
        self.minimum.setMaximum(self.maximum.maximum())
        self.minimum.setValue(value)
        self.minimum.setMaximum(self.maximum.value())
    def _addToProject(self, *layers):
        self._layerChanged(self.layer.currentLayer())
        if self._maxsave is not None:
            self._setMaxValue(self._maxsave)
        if self._minsave is not None:
            self._setMinvalue(self._minsave)
    def load(self, parameters, context):
        raised, addtoproject = super().load(parameters, context)
        if addtoproject:
            try: self.addtoproject_button.addedToProject.disconnect(self._addToProject)
            except (TypeError, AttributeError): "nothing to disconnect... ~o.o~"
            self.addtoproject_button.addedToProject.connect(self._addToProject)
        return raised, addtoproject

class CrossSectionWidget(rasterParmeterWidget):
    def __init__(self, *args, **kwargs):
        super().__init__("Cross Section", self._syncLayer, *args, **kwargs)
        self.layer.layerChanged.connect(lambda layer: (self.band.setLayer(layer), self._syncLayer()))
        self.transect = QgsMapLayerComboBox()
        self.transect.setExcludedProviders(["wms"])
        self.transect.setFilters(Qgis.LayerFilter.LineLayer)
        self.transect.setToolTip("Takes first feature")
        self.transect.setMinimumHeight(int(self.size().width() * 0.038))
        self.transect.layerChanged.connect(lambda *x: (self._selectionChanged(nochange=True), self._syncLayer()))
        self.transectcheckbox = QCheckBox()
        self.transectcheckbox.setFixedSize(int(self.size().height() * 0.03), int(self.size().height() * 0.03))
        self.transectcheckbox.setStyleSheet(f"QCheckBox {{ background-color: {self.palette().color(QPalette.ColorRole.Window).name()}; }}")
        self.transectcheckbox.stateChanged.connect(self._transectCheckBox)
        self.transectcheckbox_label = Label("Take Selected Feature")
        self.transectcheckbox_label.clicked.connect(lambda: self.transectcheckbox.setChecked(not self.transectcheckbox.isChecked()))
        self.transectcheckbox_box = QHBoxLayout()
        self.transectcheckbox_box.addWidget(self.transectcheckbox)
        self.transectcheckbox_box.addWidget(self.transectcheckbox_label)
        self.transectcheckbox_box.addStretch(1)
        self.transectbox = QFormLayout()
        self.transectbox.addRow(self.transectcheckbox_box)
        self.transectbox.addRow(self.transect)
        self.autoformat = QHBoxLayout()
        buttonsize = QSize(int(self.size().width() * 0.035), int(self.size().width() * 0.035))
        self.autoformat_button = PushButton(buttonsize, icon=QgsApplication.getThemeIcon("/mActionElevationProfile.svg"), tooltip="Auto Scale (set 1:1)")
        self.autoformat_button.clicked.connect(self._autoFormat)
        self.resolution = SpinBox(2, 1, 999999)
        self.resolution.setDecimals(0)
        self.resolution.setToolTip("Size of each Step (map units)")
        self.autoformat.addWidget(self.resolution)
        self.autoformat.addWidget(self.autoformat_button)
        self.graphheight = SpinBox(29, 1, 999999)
        self.graphheight.setDecimals(0)
        self.minybox = QHBoxLayout()
        self.miny = SpinBox(0, -999999, 999999)
        self.miny.setToolTip("Minimum Elevation")
        self.miny.textChanged.connect(self._disableMinYButtons)
        smallbuttonsize = QSize(int(self.size().width() * 0.04), int(self.size().height() * 0.02))
        disable = self.layer.currentLayer() is None
        self.miny_button = ToMinMax(smallbuttonsize, lambda: (self.miny.setValue(0), self._disableMinYButtons()), self._autoMin, disable)
        self.miny_button.tomax.setToolTip("To Layer Min")
        self.miny_button.tomin.setToolTip("To Zero")
        self.minybox.addWidget(self.miny)
        self.minybox.addLayout(self.miny_button)
        self.box.addRow("Band", self.band)
        self.box.addRow("Transect", self.transectbox)
        self.box.addRow("Resolution", self.autoformat)
        self.box.addRow("Graph Height", self.graphheight)
        self.box.addRow("Minimum Elevation", self.minybox)
        self.box.addRow("Tab Name", self.tabname)
        self.box.addRow(self.collapsebox)
        self.layermin = 0
        self.transects = []
        self.selectedfeature = None
        self.runthread_gen = 0
        self.runthread_debouncer = Timer(self)
        self.runFinished.connect(self._runAutoMin)
        self._syncLayer(False)
        self.savekey = "cross-section"
        self.savecall = None

    def _transectCheckBox(self, checked):
        self.transect.setToolTip("Takes first selected feature") if checked else self.transect.setToolTip("Takes first feature")
        if self.transect.currentLayer() is not None and self.transect.currentLayer().selectedFeatureIds():
            self._selectionChanged(True)

    def _connectTransect(self):
        self.automin_set = False
        layer: QgsVectorLayer = self.transect.currentLayer()
        if layer is None:
            return None
        if layer.id() not in self.transects:
            layer.featureAdded.connect(self._featureChanged)
            layer.featureDeleted.connect(self._featureChanged)
            layer.geometryChanged.connect(self._geomChange)
            layer.selectionChanged.connect(self._selectionChanged)
            self.transects.append(layer.id())
    def _geomChange(self):
        self._selectionChanged(True)

    def _syncLayer(self, noset = True):
        if self.clearing:
            return None
        self._connectTransect()
        self.automin = self.layermin
        if self.layer.currentLayer() is not None:
            self.layermin: float = self.layer.currentLayer().dataProvider().bandStatistics(self.band.currentBand()).minimumValue
            self._autoMin(noset)

    def _disableMinYButtons(self):
        if self.layer.currentLayer() is None:
            self.miny_button.tomin.setDisabled(True)
            self.miny_button.tomax.setDisabled(True)
            return None
        self.miny_button.tomin.setDisabled(self.miny.value() == 0)
        self.miny_button.tomax.setDisabled(self.miny.value() == round(self.automin, 3))

    def _featureChanged(self, change = False):
        if self.transect.currentLayer().featureCount() <= 1 or change:
            self.automin_set = False
            if self.layer.currentLayer() is not None:
                self._autoMin(True)

    def _selectionChanged(self, forcecheck = False, nochange = False):
        self.selectedfeature = None
        if self.transect.currentLayer() is None:
            return None
        selectedfeatures = self.transect.currentLayer().selectedFeatures()
        if selectedfeatures:
            self.selectedfeature: QgsFeature = selectedfeatures[0]
        if self.transectcheckbox.isChecked() or forcecheck and not nochange:
            self._featureChanged(True)

    def _autoMin(self, noset = False):
        if self.automin_set:
            if not noset: self.miny.setValue(self.automin)
            self._disableMinYButtons()
            return None
        if not noset: self.miny.setValue(0)
        self.automin = self.layermin
        if self.transect.currentLayer() is None:
            if not noset: self.miny.setValue(self.layermin)
            self._disableMinYButtons()
            return None
        elif not self.transect.currentLayer().featureCount():
            if not noset: self.miny.setValue(self.layermin)
            self._disableMinYButtons()
            return None
        context = QgsProcessingContext()
        context.setProject(QgsProject.instance())
        self.runthread_debouncer.addTime(250)
        self.runthread_debouncer.singleShot(250, lambda: self.run(context, True, 1, noset, True))

    def _runAutoMin(self, topodict: dict, noset = False):
        if topodict is None:
            return None
        _min: float = min(topodict.values())
        if not noset: self.miny.setValue(_min)
        self.automin = _min
        self.automin_set = True
        self._disableMinYButtons()

    def _autoFormat(self):
        context = QgsProcessingContext()
        context.setProject(QgsProject.instance())
        topodict = self.run(context, True, 1)
        if topodict is None:
            return None
        maxsum = max(topodict.values())
        size = (maxsum - self.miny.value()) / self.resolution.value()
        self.graphheight.setValue(size)

    def startRunInThread(self, feedback, transect, resolution, band, graphheight, miny, autoformat, tabname, noset):
        if self.clearing: return None
        self.runthread_gen += 1
        layer = self.layer.currentLayer().clone()
        context = QgsProcessingContext()
        context.temporaryLayerStore().addMapLayer(layer)
        gen = self.runthread_gen
        rasterprocessing = RasterProcessing(layer.id(), context, feedback).Clone(False)
        self.task = QgsTask.fromFunction("CrossSection", lambda *x: self.runInThread(rasterprocessing, transect, resolution, band, graphheight, miny, autoformat, tabname, noset, gen), on_finished = self._taskFinished, flags = QgsTask.Flag.Hidden)
        QgsApplication.taskManager().addTask(self.task)
    def _taskFinished(self, exception, *x):
        if exception:
            ReportError(str(exception), self.feedback)

    runFinished = pyqtSignal(dict, bool)
    def runInThread(self, rasterprocessing: RasterProcessing, transect, resolution, band, graphheight, miny, autoformat, tabname, noset, gen):
        _return = rasterprocessing.topographicCrossSection(transect, resolution, band, graphheight, miny, autoformat, tabname)
        if isinstance(_return, dict) and not gen < self.runthread_gen:
            self.runFinished.emit(_return, noset)

    def run(self, context, autoformat = False, resolution = None, noset = False, thread = False):
        if self.clearing: return None
        if self.layer.currentLayer() is None:
            return ReportError("No Raster Layer Selected", self.feedback)
        if self.transect.currentLayer() is None:
            return ReportError("No Transect Layer Selected", self.feedback)
        layer = self.layer.currentLayer()
        transectfeature = self.selectedfeature
        if transectfeature is None or not self.transectcheckbox.isChecked():
            transectfeature = VectorProcessing(self.transect.currentLayer().id(), context, self.feedback).Feature()
        if transectfeature is None:
            return ReportError("Transect is empty", self.feedback)
        geom = transectfeature.geometry()
        geom.convertToSingleType()
        transect = geom.asPolyline()
        if resolution is None:
            resolution = self.resolution.value()
        band = self.band.currentBand()
        graphheight = int(self.graphheight.value())
        miny = self.miny.value()
        tabname = self.tabname.text()
        if not tabname: tabname = "Cross Section"
        feedback = self.feedback
        if autoformat:
            feedback = QgsProcessingFeedback()
        if thread:
            return self.startRunInThread(feedback, transect, resolution, band, graphheight, miny, autoformat, tabname, noset)
        return RasterProcessing(layer.id(), context, feedback).topographicCrossSection(transect, resolution, band, graphheight, miny, autoformat, tabname)

    def save(self, context: QgsProcessingContext, save: Callable[[dict], Any]):
        self.savecall = save
        memorylayers: list[QgsMapLayer] = []

        def getPath(layer: QgsMapLayer, savetype: str):
            layerpath = None
            if layer is not None:
                layerpath = layer.source()
                if layer.isTemporary():
                    layer.savetype = savetype
                    memorylayers.append(layer)
            return layerpath

        layerpath = getPath(self.layer.currentLayer(), "raster")
        transectpath = getPath(self.transect.currentLayer(), "transect")

        if len(memorylayers) > 1: self.doubleCheckSaveWidget(context)
        elif memorylayers: self.checkSaveWidget(memorylayers[0], context)
        else: self._checkedSave(layerpath, transectpath)


    def _checkedSave(self, layerpath: str, transectpath: str):
        selectedfeature = None
        if self.selectedfeature:
            selectedfeature = self.selectedfeature.id()
        parameters = {
            "layer": layerpath,
            "band": self.band.currentBand(),
            "transect_checked": self.transectcheckbox.isChecked(),
            "layer_transect": (transectpath, selectedfeature),
            "resolution": self.resolution.value(),
            "graph_height": self.graphheight.value(),
            "minimum_elevation": self.miny.value(),
            "tab_name": self.tabname.text()
            }
        self.savecall(parameters)

    def saveTransect(self, context):
        if self.transect.currentLayer().isTemporary():
            path, _ = QFileDialog.getSaveFileName(self, "Save Transect Layer", QgsProject.instance().homePath(), "GeoPackage (*.gpkg)")
            if not path: return None
            VectorProcessing(self.transect.currentLayer().id(), context, self.feedback).save(path, Path(path).stem).source()
            self.transect.setLayer(layerInProject(path))
        return self.transect.currentLayer().source()

    def checkSaveWidget(self, layer: QgsMapLayer, context: QgsProcessingContext):
        widget = AYSWidget(self, f"{layer.name()} is a temporary layer", "To save as a parameter, it needs a file path.\nwould you like to save it?")
        widget.yesbutton.clicked.connect(lambda: self._save_yesbutton(context, layer.savetype))
        widget.nobutton.clicked.connect(lambda: self._save_nobutton(layer.savetype))
        widget.show()
        widget.activateWindow()

    def doubleCheckSaveWidget(self, context: QgsProcessingContext):
        widget = AYSWidget(self, "Raster and Transect are temporary layers", "To save as parameters, they need a file path.\nwould you like to save them?", True)
        colour = self.palette().color(QPalette.ColorRole.Window).name()
        rastercheck = QCheckBox()
        rastercheck.setChecked(True)
        rastercheck.setStyleSheet(f"QCheckBox {{ background-color: {colour}; }}")
        transectcheck = QCheckBox()
        transectcheck.setChecked(True)
        transectcheck.setStyleSheet(f"QCheckBox {{ background-color: {colour}; }}")
        rastercheck_box = QVBoxLayout()
        rastercheck_box.addWidget(rastercheck, alignment=Qt.AlignmentFlag.AlignCenter)
        rastercheck_box.addWidget(QLabel("Save Raster"), alignment=Qt.AlignmentFlag.AlignCenter)
        transectcheck_box = QVBoxLayout()
        transectcheck_box.addWidget(transectcheck, alignment=Qt.AlignmentFlag.AlignCenter)
        transectcheck_box.addWidget(QLabel("Save Transect"), alignment=Qt.AlignmentFlag.AlignCenter)
        widget.checkboxarea.addLayout(rastercheck_box)
        widget.checkboxarea.addLayout(transectcheck_box)
        widget.yesbutton.clicked.connect(lambda: self._doubleSave(rastercheck, transectcheck, context))
        widget.nobutton.clicked.connect(lambda: self._save_nobutton("both"))
        widget.show()
        widget.activateWindow()
    def _doubleSave(self, rastercheck: QCheckBox, transectcheck: QCheckBox, context: QgsProcessingContext):
        if rastercheck.isChecked() and transectcheck.isChecked():
            self._doubleSave_yesbutton(context, "both")
        elif rastercheck.isChecked():
            self._doubleSave_yesbutton(context, "raster")
        elif transectcheck.isChecked():
            self._doubleSave_yesbutton(context, "transect")
        else: self._save_nobutton("both")
    def _doubleSave_yesbutton(self, context: QgsProcessingContext, savetype: str):
        raster, transect = None, None
        if savetype == "both":
            raster = self.saveRaster(context)
            if not raster: return None
            transect = self.saveTransect(context)
            if not transect: return None
        elif savetype == "raster":
            raster = self.saveRaster(context)
            if not raster: return None
            transect = None
        elif savetype == "transect":
            transect = self.saveTransect(context)
            if not transect: return None
            raster = None
        self._checkedSave(raster, transect)

    def _save_yesbutton(self, context: QgsProcessingContext, savetype: str):
        raster = self.layer.currentLayer()
        transect = self.transect.currentLayer()
        if raster: raster = raster.source()
        if transect: transect = transect.source()
        if savetype == "raster":
            raster = self.saveRaster(context)
            if not raster: return None
        else:
            transect = self.saveTransect(context)
            if not transect: return None
        self._checkedSave(raster, transect)
    def _save_nobutton(self, savetype: str):
        if savetype == "both":
            self._checkedSave(None, None)
            return None
        raster = self.layer.currentLayer()
        transect = self.transect.currentLayer()
        if raster: raster = raster.source()
        if transect: transect = transect.source()
        if savetype == "raster":
            raster = None
        else: transect = None
        self._checkedSave(raster, transect)

    def loadSetters(self):
        return {
            "layer": lambda path: self.layer.setLayer(layerInProject(path)),
            "band": lambda band: self.band.setBand(band),
            "transect_checked": self.transectcheckbox.setChecked,
            "layer_transect": self._setTransect,
            "resolution": self.resolution.setValue,
            "graph_height": self.graphheight.setValue,
            "minimum_elevation": self.miny.setValue,
            "tab_name": self.tabname.setText
        }
    def _setTransect(self, pathandfeature: list[str, int]):
        layer: QgsVectorLayer = layerInProject(pathandfeature[0])
        self.transect.setLayer(layer)
        if pathandfeature[1] is not None:
            layer.deselect(layer.allFeatureIds())
            layer.select(pathandfeature[1])
            QTimer.singleShot(500, self._selectionChanged)

    def closeEvent(self, a0):
        if self.feedback.widget:
            context = self.feedback.widget.context
            for layerid in self.transects:
                layer: QgsVectorLayer = QgsProcessingUtils.mapLayerFromString(layerid, context)
                try: layer.featureAdded.disconnect(self._featureChanged)
                except (TypeError, AttributeError): "nothing to disconnect... ~o.o~"
                try: layer.featureDeleted.disconnect(self._featureChanged)
                except (TypeError, AttributeError): "nothing to disconnect... ~o.o~"
                try: layer.geometryChanged.disconnect(self._geomChange)
                except (TypeError, AttributeError): "nothing to disconnect... ~o.o~"
                try: layer.selectionChanged.disconnect(self._selectionChanged)
                except (TypeError, AttributeError): "nothing to disconnect... ~o.o~"
        return super().closeEvent(a0)


class AsciiWidget(FeedbackWidget):
    closed = pyqtSignal()

    def __init__(self, iface):
        self.context, self.feedback = createContextAndFeedback(False)
        super().__init__(self.feedback, withtabs=True, tabname="Parmeters")
        self.setWindowTitle("QUtils Ascii Viewer")
        self.setWindowIcon(QUtilsIcon)
        self.iface = iface
        self.log.hide()
        self.elapsedappendbutton.hide()
        self.linenumberappendbutton.hide()
        self.savelog.hide()
        self.copytext.hide()
        self.clearlog.hide()
        self.keybinds.hide()
        self.wrapbutton.hide()
        self.runbutton = PushButton(QSize(int(self.size().width() * 0.07), int(self.size().height() * 0.04)), "Run")
        self.runbutton.clicked.connect(self.run)
        self.uparrows_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Up), self, lambda: self._changeCurrentParameter(-1))
        self.downarrow_shortcut = QShortcut(QKeySequence(Qt.Key.Key_Down), self, lambda: self._changeCurrentParameter(1))

        self.peakwidget = PeakWidget(self.feedback)
        self.crosssectionwidget = CrossSectionWidget(self.feedback)
        self.asciiwidgets: list[ParameterWidget] = [self.crosssectionwidget, self.peakwidget]
        self.currentasciiwidget = self.crosssectionwidget
        self.log = self.crosssectionwidget.log
        self.log.show()
        self.logpage.addWidget(self.peakwidget)
        self.peakwidget.hide()
        self.logpage.addWidget(self.crosssectionwidget)

        self.asciipicker = QComboBox()
        self.asciipicker.addItems(["Cross Section", "Histogram"])
        self.asciipicker.currentIndexChanged.connect(self._switchAscii)
        self.rendering = QLabel("Rendering...")
        self.rendering.hide()
        self.savebutton = PushButton(QSize(int(self.size().height() * 0.04), int(self.size().height() * 0.04)), icon=QgsApplication.getThemeIcon("/mActionFileSave.svg"), tooltip="Save Parameters")
        self.loadbutton = PushButton(QSize(int(self.size().height() * 0.04), int(self.size().height() * 0.04)), icon=QgsApplication.getThemeIcon("/mActionFileOpen.svg"), tooltip="Load Parameters")
        self._bottom.insertWidget(0, self.loadbutton)
        self._bottom.insertWidget(0, self.savebutton)
        self._bottom.addWidget(self.rendering)
        self._bottom.addWidget(self.asciipicker)
        self._bottom.addWidget(self.runbutton)

        for widgetcall, name, icon, args in _parameter_widgets:
            if not isinstance(args, tuple): args = (args,)
            widget = widgetcall(*(arg() if callable(arg) else arg for arg in args))
            self.addParameterWidget(widget, name, icon)
        
        self.setObjectName("QUtilsAsciiWidget")
        self.tabs.setTabsClosable(True)
        tabbar = self.tabs.tabBar()
        tabbar.setTabButton(0, QTabBar.ButtonPosition.RightSide, None)
        tabbar.setTabButton(0, QTabBar.ButtonPosition.LeftSide, None)
        self.tabs.tabCloseRequested.connect(self.tabs.removeTab)
        self.tostartbuffer = SimpleInfoWidget(self, flags=Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.tostartbuffer.setWindowOpacity(0)
        self.toendbuffer = paintedSimpleInfoWidget(self, flags=Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.toendbuffer.setWindowOpacity(0)

        self.savebutton.clicked.connect(self.save)
        self.loadbutton.clicked.connect(self.clickLoad)
        self.cancelButton.clicked.connect(lambda: QTimer.singleShot(0, self._cancel))
        self.feedback.finished.connect(lambda success: QTimer.singleShot(0, lambda: self.newFeedback() if not success else None))
        sys.excepthook = self.sysexcepthook
        self.running = False
        self.do_autotabupdate = True

        self.setAcceptDrops(True)
        self.dropeffect = QGraphicsBlurEffect(self)
        self.dropeffect.setBlurHints(QGraphicsBlurEffect.BlurHint.AnimationHint)
        self.dropeffect.setBlurRadius(0)
        self.dropanimation = QPropertyAnimation(self.dropeffect, b"blurRadius", self)
        self.dropanimation.setDuration(200)
        self.dropanimation.setStartValue(0)
        self.dropanimation.setEndValue(2)
        self.dropanimation.setEasingCurve(QEasingCurve.Type.Linear)
        self.dropanimation.valueChanged.connect(lambda value: self.repaint())
        self.setGraphicsEffect(self.dropeffect)
        for child in self.findChildren(QWidget):
            child.setAcceptDrops(False)
        self.dropicon = QLabel(flags=Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.dropicon.setPixmap(dropIcon().pixmap(192, 192))
        self.dropicon.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.dropicon.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.dropicon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.dropiconanimation = QPropertyAnimation(self.dropicon, b"windowOpacity", self)
        self.dropiconanimation.setDuration(200)
        self.dropiconanimation.setStartValue(0)
        self.dropiconanimation.setEndValue(1)
        self.dropiconanimation.setEasingCurve(QEasingCurve.Type.Linear)
        self.dropicon.show()
        self.dropicon.setWindowOpacity(0)
        self.droprect = Border(parent=self, flags=Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.droprect.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.droprectanimation = QPropertyAnimation(self.droprect, b"windowOpacity", self)
        self.droprectanimation.setDuration(200)
        self.droprectanimation.setStartValue(0)
        self.droprectanimation.setEndValue(1)
        self.droprectanimation.setEasingCurve(QEasingCurve.Type.Linear)
        self.droprect.setWindowOpacity(0)
        self.droprect.show()
        self._moveDropIcon()

        _ascii_widget = self

        self.testbutton = PushButton(QSize(int(self.size().height() * 0.04), int(self.size().height() * 0.04)))
        self.testbutton.hide()
        self._bottom.insertWidget(0, self.testbutton)
        self.testbutton.clicked.connect(lambda: "")

    def addParameterWidget(self, parameterwidget: QWidget, name: str, icon: QIcon = None):
        """
        Requirements:
        - .run(context: QgsProcessingContext) return Any
        - .save(context: QgsProcessingContext, Callable: ((dict) -> Any)\n
            NOTE: the Callable must be called somewhere after .save() is called,
            passing a dictionary of the parameters. This dict will be saved as a json.
            Callable(parameters: dict)
        - .load(parameters: dict, context: QgsProcessingContext) return list[if raised: bool, *Any]
        - .savekey = str
        - .feedback = Feedback\n
            NOTE: Set to the AsciiWidgets feedback on construction, and will be reset to a fresh Feedback object on cancel or error.
            Allows access to AsciiWidgets addTab() through feedback.widget.
            You don't necessarily have to explicitly set feedback as an attribute, as it will be ducktyped anyway.  
        - .log = QTextEdit
        """
        self.asciiwidgets.append(parameterwidget)
        args = [name]
        if icon: args.insert(0, icon)
        self.asciipicker.addItem(*args)
        self.logpage.addWidget(parameterwidget)
        parameterwidget.hide()
        parameterwidget.feedback = self.feedback

    def _changeCurrentParameter(self, updown: Literal[1, -1]):
        if self.asciipicker.currentIndex() == 0 and updown == -1:
            self.asciipicker.setCurrentIndex(self.asciipicker.count() - 1)
        elif self.asciipicker.currentIndex() == self.asciipicker.count() - 1 and updown == 1:
            self.asciipicker.setCurrentIndex(0)
        else:
            self.asciipicker.setCurrentIndex(self.asciipicker.currentIndex() + updown)

    def _cancel(self):
        self.newFeedback()
        if not self.running:
            return None
        self._setProgress(100, True, True)
        print("Canceled")
        self.feedback.reportError("Canceled", True)
        self.bar.setFormat(f"Canceled")
        self.rendering.hide()
        self.running = False

    def newFeedback(self):
        from QUtils.Console import Feedback
        self.feedback = Feedback()
        self.feedback.widget = self
        self.context.setFeedback(self.feedback)
        for widget in self.asciiwidgets:
            widget.feedback = self.feedback
        self.feedback.messageLogged.connect(self.appendMessage)
        self.feedback.progressChanged.connect(self._setProgress)
        self.feedback.finished.connect(lambda complete: self._setProgress(100, True, not complete))
        self.feedback.finished.connect(lambda success: QTimer.singleShot(0, lambda: self.newFeedback() if not success else None))
        self.cancelButton.clicked.connect(self.feedback.cancel)

    def _switchAscii(self, index: int):
        for asciiwidget in self.asciiwidgets: asciiwidget.hide()
        self.asciiwidgets[index].show()
        self.currentasciiwidget = self.asciiwidgets[index]
        self.log.hide()
        self.log = self.currentasciiwidget.log

    def run(self):
        self.running = True
        self.rendering.show()
        self.currentasciiwidget.run(self.context)
        self.rendering.hide()
        self.running = False

    def save(self):
        self.currentasciiwidget.save(self.context, self._save)

    def _save(self, parameters: dict):
        if not parameters: return None
        path, _ = QFileDialog.getSaveFileName(self, "Save Parameters", QgsProject.instance().homePath(), "JSON (*.json)")
        if not path: return None
        paramsave = {self.currentasciiwidget.savekey: parameters}
        with open(path, "w") as file:
            json.dump(paramsave, file, indent=1)
        setBarText(f"{Path(path).stem} Saved!", self.feedback)

    def clickLoad(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load Parameters", QgsProject.instance().homePath(), "JSON (*.json)")
        if not path: return None
        self.load(path)

    def load(self, path: str):
        with open(path, "r") as file:
            try:
                paramsave: dict = json.load(file)
                for i, asciiwidget in enumerate(self.asciiwidgets):
                    if asciiwidget.savekey in paramsave.keys():
                        self.asciipicker.setCurrentIndex(i)
                        break
                else: raise ValueError()
                parameters: dict = paramsave[self.currentasciiwidget.savekey]
            except (KeyError, TypeError, ValueError, json.decoder.JSONDecodeError) as exc:
                return ReportError(f"Error Parsing json:\n{exc.__class__.__name__}: {exc}", self.feedback)
            if not self.currentasciiwidget.load(parameters, self.context)[0]:
                setBarText(f"{self.asciipicker.currentText()} successfully loaded {Path(path).stem}!", self.feedback)

    def _moveDropIcon(self):
        self.droprect.raise_()
        self.dropicon.raise_()
        self.droprect.resize(self.width() - 17, self.height() - 24)
        self.droprect.move(self.x() + 8, self.y() + (self.geometry().top() - self.frameGeometry().top()) + 12)
        self.dropicon.move(self.droprect.x() + self.droprect.width() // 2 - self.dropicon.width() // 2, self.droprect.y() + self.droprect.height() // 2 - self.dropicon.height() // 2)

    def _dropAnimation(self, reverse = False):
        self._moveDropIcon()
        end = 0 if reverse else 2
        self.dropanimation.stop()
        self.dropiconanimation.stop()
        self.droprectanimation.stop()
        self.dropanimation.setStartValue(self.dropanimation.currentValue())
        self.dropiconanimation.setStartValue(self.dropiconanimation.currentValue())
        self.droprectanimation.setStartValue(self.droprectanimation.currentValue())
        self.dropanimation.setEndValue(end)
        self.dropiconanimation.setEndValue(end * 0.5)
        self.droprectanimation.setEndValue(end * 0.5)
        self.dropanimation.start()
        self.dropiconanimation.start()
        self.droprectanimation.start()

    def dragEnterEvent(self, a0):
        urls = a0.mimeData().urls()
        if a0.mimeData().hasUrls() and len(urls) == 1 and urls[0].toLocalFile().lower().endswith(".json"):
            try:
                with open(urls[0].toLocalFile(), "r") as file:
                    paramsave: dict = json.load(file)
                if not any(widget.savekey in paramsave.keys() for widget in self.asciiwidgets):
                    return None
            except (OSError, ValueError, TypeError):
                return None
            self._dropAnimation()
            a0.acceptProposedAction()

    def dropEvent(self, a0):
        self.dropeffect.setEnabled(False)
        self.dropicon.hide()
        self.droprect.hide()
        self.dropicon.setWindowOpacity(0)
        self.droprect.setWindowOpacity(0)
        self._dropAnimation(True)
        QTimer.singleShot(400, lambda: (self.dropeffect.setEnabled(True), self.dropicon.show(), self.droprect.show()))
        self.tabs.setCurrentIndex(self.tabs.indexOf(self.tabwidget))
        self.load(a0.mimeData().urls()[0].toLocalFile())
        self.activateWindow()

    def dragLeaveEvent(self, a0):
        self._dropAnimation(True)
        return super().dragLeaveEvent(a0)

    def addTab(self, tab, name = None):
        super().addTab(tab, name)
        tab.setAcceptDrops(False)
        for child in tab.findChildren(QWidget):
            child.setAcceptDrops(False)
        colour = self.palette().color(QPalette.ColorRole.Text).name()
        buttonsize = int(self.tabs.tabBar().height() * 0.5)
        closebutton = ToolButton(QSize(buttonsize, buttonsize), icon=closeIcon(colour))
        self.tabs.tabBar().setTabButton(self.tabs.indexOf(tab), QTabBar.ButtonPosition.RightSide, closebutton)
        closebutton.clicked.connect(lambda: self._closeTab(tab))
        QTimer.singleShot(0, lambda: self.tabs.setCurrentIndex(self.tabs.indexOf(tab)))
        if isinstance(tab, QUtils.Widgets.FeedbackWidget): #genuinley no clue why just isinstance(tab, FeedbackWidget) doesnt pass... ~> .<~
            tab.clearlog.hide()
            tab.cancelButton.hide()
            tab.zoomin_button = ToolButton(QSize(tab.wrapbutton.height(), tab.wrapbutton.height()), autoraise=False, tooltip="Zoom In")
            tab.zoomin_button.setArrowType(Qt.ArrowType.UpArrow)
            tab.zoomin_button.clicked.connect(lambda: (tab.log.zoomTo(8), self._checkZoomInOut(tab)))
            tab.zoomout_button = ToolButton(QSize(tab.wrapbutton.height(), tab.wrapbutton.height()), autoraise=False, tooltip="Zoom Out")
            tab.zoomout_button.setArrowType(Qt.ArrowType.DownArrow)
            tab.zoomout_button.clicked.connect(lambda: (tab.log.zoomTo(1), self._checkZoomInOut(tab)))
            tab.log.zoom.connect(lambda *x: self._checkZoomInOut(tab))
            tab.bottom.addWidget(tab.zoomin_button)
            tab.bottom.addWidget(tab.zoomout_button)
            self._checkZoomInOut(tab)

    def _checkZoomInOut(self, tab: FeedbackWidget):
        tab.zoomout_button.setDisabled(bool(tab.log.zoomValue() <= 1))
        tab.zoomin_button.setDisabled(bool(tab.log.zoomValue() >= 8))

    def _closeTab(self, tab: QWidget):
        iscurrent = bool(getattr(self, "findwidget", None) is not None and self.tabi == self.tabs.indexOf(tab))
        self.do_autotabupdate = False
        self.tabs.removeTab(self.tabs.indexOf(tab))
        self.do_autotabupdate = True
        if iscurrent:
            self._updatetabs(tab)
        tab.forceclose = True
        tab.close()

    def _saveLog(self):
        if self.tabi == self.tabs.indexOf(self.tabwidget):
            return self.save()
        return super()._saveLog()
    def _updatetabs(self, settab = None):
        if not self.do_autotabupdate: return None
        super()._updatetabs(settab)
        self.uparrows_shortcut.setEnabled(False)
        self.downarrow_shortcut.setEnabled(False)
        if self.tabi == self.tabs.indexOf(self.tabwidget):
            self.uparrows_shortcut.setEnabled(True)
            self.downarrow_shortcut.setEnabled(True)
            self._closefind()
    def _appendTextToggle(self, appendobj):
        if self.tabi == self.tabs.indexOf(self.tabwidget):
            return None
        super()._appendTextToggle(appendobj)
    def closeEvent(self, a0):
        for widget in self.asciiwidgets:
            widget.close()
        _ascii_widget = None
        self.dropicon.close()
        self.droprect.close()
        self.feedback.complete()
        self.closed.emit()
        super().closeEvent(a0)

_parameter_widgets: list[tuple[Callable[..., QWidget], str, QIcon | None, tuple[Callable[[], Any] | Any]] | None] = []

def RegisterParameterWidget(widget: Callable[..., QWidget], name: str, icon: QIcon = None, args: tuple[Callable[[], Any] | Any] = None):
    """
    :param widget: Callable that returns a QWidget (be it a function or cls).\n
        Widget Requirements:
        - .run(context: QgsProcessingContext) return Any
        - .save(context: QgsProcessingContext, Callable: ((dict) -> Any)\n
            NOTE: the Callable must be called somewhere after .save() is called,
            passing a dictionary of the parameters. This dict will be saved as a json.
            Callable(parameters: dict)
        - .load(parameters: dict, context: QgsProcessingContext) return list[if raised: bool, *Any]
        - .savekey = str
        - .feedback = Feedback\n
            NOTE: Set to the AsciiWidgets feedback on construction, and will be reset to a fresh Feedback object on cancel or error.
            Allows access to AsciiWidgets addTab() through feedback.widget.
            You don't necessarily have to explicitly set feedback as an attribute, as it will be ducktyped anyway.  
        - .log = QTextEdit
    :param name: The display name of the parameter widget that will show in the Combo Box.
    :param icon: optional icon for Combo Box.\n
    :param args: The arguments that will be passed to the widget callable. Any argument in the tuple can be a Callable, and the return item will be passed in place.
    """
    if args is None: args = ()
    _parameter_widgets.append((widget, name, icon, args))

_ascii_widget: AsciiWidget = None

def getAsciiWidget() -> AsciiWidget | None:
    """Gets current Ascii Viewer Widget"""
    return _ascii_widget

class AsciiWidgetButton(QAction):
    def __init__(self, iface: QgisInterface):
        super().__init__(QUtilsIcon, "<b>QUtils Ascii Viewer</b>")
        self.iface = iface
        self.widget = None
        self.triggered.connect(self.hideShowWidget)
        self.action = QAction("QUtils Ascii Viewer")
        self.action.setCheckable(True)
        self.action.toggled.connect(self.toggle)
        self.action.setChecked(QgsSettings().value("QUtils/Ascii_Viewer_Toggle", True, bool))
        self.hidden = True
    
    def hideShowWidget(self):
        if self.widget is not None and self.widget.isMinimized():
            self.widget.showNormal()
        elif self.hidden:
            if self.widget is None:
                self.widget = AsciiWidget(self.iface)
                self.widget.closed.connect(lambda: (setattr(self, "widget", None), setattr(self, "hidden", True)))
                self._setpeakminmax()
            self.widget.show()
            self.hidden = False
            self.widget.raise_()
            self.widget.activateWindow()
        else:
            self.widget.hide()
            self.hidden = True

    def _setpeakminmax(self):
        if self.widget.peakwidget.layer.currentLayer() is None:
            return None
        self.widget.peakwidget._layerChanged(self.widget.peakwidget.layer.currentLayer())
        QTimer.singleShot(0, lambda: self.widget.peakwidget.maximum.setValue(self.widget.peakwidget.layer.currentLayer().dataProvider().bandStatistics(self.widget.peakwidget.band.currentBand()).maximumValue))
        QTimer.singleShot(0, lambda: self.widget.peakwidget.minimum.setValue(self.widget.peakwidget.layer.currentLayer().dataProvider().bandStatistics(self.widget.peakwidget.band.currentBand()).minimumValue))

    def toggle(self, toggled: bool):
        if toggled:
            self.iface.addToolBarIcon(self)
            QgsSettings().setValue("QUtils/Ascii_Viewer_Toggle", True)
        else:
            self.iface.removeToolBarIcon(self)
            if self.widget is not None:
                self.widget.hide()
                self.hidden = True
            QgsSettings().setValue("QUtils/Ascii_Viewer_Toggle", False)

    def unload(self):
        if self.widget is not None:
            self.widget.close()
        self.iface.removeToolBarIcon(self)
        self.widget = None