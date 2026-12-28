"""
Allows Processing to work in the QGIS python console.\n
Call createContextAndFeedback()
"""

from qgis.core import QgsProcessingContext, QgsProcessingUtils, QgsMapLayer
from qgis.gui import QgisInterface
from qgis.PyQt.QtGui import QFontDatabase
from dataclasses import dataclass
from typing import TYPE_CHECKING
from pathlib import Path
import traceback, sys

from .Widgets import *
from .Settings import ConsoleSettings

__author__ = "Roxanne Minerals"
__version__ = 1.1

#========================================================================================================#
#--------------------------------------------Python Console----------------------------------------------#
#===============================================>      <=================================================#

class Feedback(QgsProcessingFeedback):
    messageLogged = pyqtSignal(str, str)
    finished = pyqtSignal(bool)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.widget: FeedbackWidget = None
        self.isfinished = False

    def _log(self, text, style, printtoconsole = False):
        if printtoconsole:
            print(text, file=sys.stderr)
        self.messageLogged.emit(str(text), style)

    def pushInfo(self, info):
        super().pushInfo(str(info))
        style = "{}"
        self._log(info, style)

    def pushWarning(self, warning):
        super().pushWarning(str(warning))
        style = '<span style="color:#b8860b">{}</span>'
        self._log(warning, style, True)

    def pushCommandInfo(self, info):
        super().pushCommandInfo(str(info))
        style = f'<span style="font-family:\'{QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()}\'; white-space:pre">{{}}</span>'
        self._log(info, style)

    def pushDebugInfo(self, info):
        super().pushDebugInfo(str(info))
        style = '<span style="color:#777">{}</span>'
        self._log(info, style)

    def pushConsoleInfo(self, info):
        super().pushConsoleInfo(str(info))
        style = f'<span style="font-family:\'{QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()}\'; color:#777; white-space:pre">{{}}</span>'
        self._log(info, style, True)

    def reportError(self, error, fatalError=False):
        super().reportError(str(error), fatalError)
        style = '<span style="color:red">{}</span>'
        self._log(error, style, True)

    def complete(self):
        self.isfinished = True
        self.finished.emit(True)
    def exception(self, message):
        self.isfinished = True
        self.finished.emit(False)
        if not self.isCanceled():
            self.reportError(message, True)
        else: print("Canceled")

def loadLayers(context: QgsProcessingContext):
    for layer, detials in context.layersToLoadOnCompletion().items():
        detials.project.addMapLayer(QgsProcessingUtils.mapLayerFromString(layer, context))

def loadLayer(layer: str | QgsMapLayer, name: str = None, context: QgsProcessingContext = None):
    """context is only needed when str"""
    if isinstance(layer, str):
        if not context: return None
        layer = QgsProcessingUtils.mapLayerFromString(layer, context)
    if name: layer.setName(name)
    return QgsProject.instance().addMapLayer(layer)

def createContextAndFeedback(showwidget: bool = FROM_SETTINGS[ConsoleSettings.ShowWidget, default:True], withtabs: bool = FROM_SETTINGS[FeedbackWidgetSettings.WithTabs, default:False]):
    showwidget |= FROM_SETTINGS
    context = QgsProcessingContext()
    context.setProject(QgsProject.instance())
    feedback = Feedback()
    context.setFeedback(feedback)
    feedback.finished.connect(lambda: loadLayers(context))
    if showwidget:
        FeedbackWidget(feedback, withtabs=withtabs)
        updateThread(feedback).start()
        feedback.widget.show()
        QgsApplication.processEvents()
    return context, feedback

class PointerString(str):
    pass

class SelectedLayers(list[QgsMapLayer]):
    def __getitem__(self, index: int) -> PointerString:
        from .Processing import PointerString
        result = super().__getitem__(index)
        if isinstance(index, slice):
            return SelectedLayers(result)
        return PointerString(result.id())
    def __iter__(self):
        from .Processing import PointerString
        for layer in super().__iter__():
            yield PointerString(layer.id())

def currentLayers(asmap: bool = FROM_SETTINGS[ConsoleSettings.AsMap, default:False]) -> SelectedLayers | list[QgsMapLayer]:
    asmap |= FROM_SETTINGS
    if asmap: return iface.layerTreeView().selectedLayers()
    return SelectedLayers(iface.layerTreeView().selectedLayers())
def currentLayer(asmap: bool = FROM_SETTINGS[ConsoleSettings.AsMap, default:False]) -> PointerString | QgsMapLayer:
    return currentLayers(asmap)[0]

def mapLayersByName(name: str, asmap: bool = FROM_SETTINGS[ConsoleSettings.AsMap, default:False]):
    asmap |= FROM_SETTINGS
    layers = QgsProject.instance().layerStore().mapLayersByName(name)
    if not asmap: layers = SelectedLayers(layers)
    if not layers: return None
    if len(layers) == 1: return layers[0]
    return layers

class MapLayersByName(dict[str, QgsMapLayer | PointerString | list[QgsMapLayer | PointerString]]):
    def __init__(self, iterable: Iterable[QgsMapLayer], asmap: bool = FROM_SETTINGS[ConsoleSettings.AsMap, default:False]):
        layers = []
        names = []
        for layer in iterable:
            if layer.name() in names: continue
            layers.append((layer.name(), mapLayersByName(layer.name(), asmap)))
            names.append(layer.name())
        super().__init__(layers)

def mapLayerFromString(string: str, context: QgsProcessingContext):
    return QgsProcessingUtils.mapLayerFromString(string, context)

def consolidateLayers(layers: Iterable[QgsMapLayer | str], asmap: bool = FROM_SETTINGS[ConsoleSettings.AsMap, default:False]):
    asmap |= FROM_SETTINGS
    context = QgsProcessingContext()
    context.setProject(QgsProject.instance())
    for layer in layers:
        if asmap and isinstance(layer, str):
            layer = mapLayerFromString(layer, context)
        if not asmap and isinstance(layer, QgsMapLayer):
            layer = layer.id()
        yield layer

def mapLayers(asmap: bool = FROM_SETTINGS[ConsoleSettings.AsMap, default:False]) -> dict[str, QgsMapLayer | PointerString | list[QgsMapLayer | PointerString]]:
    return MapLayersByName(consolidateLayers(QgsProject.instance().layerStore().mapLayers(), True), asmap)

def layerInProject(path: str) -> QgsMapLayer | None:
    for layer in QgsProject.instance().mapLayers().values():
        if Path(layer.source().split("|")[0]) == Path(path.split("|")[0]):
            return layer

if TYPE_CHECKING:
    @dataclass
    class iface(QgisInterface):
        pass
