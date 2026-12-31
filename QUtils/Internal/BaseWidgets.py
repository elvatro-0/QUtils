"""I feel like everything's going in circles..."""

from qgis.PyQt.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QApplication,
    QTabWidget,
    QLabel,
    QPushButton,
    QToolButton,
    QLineEdit,
    QTextEdit,
    QGraphicsDropShadowEffect,
    QStyleOptionTabWidgetFrame,
    QStyle,
    QStylePainter, 
    QLayout,
    QGridLayout,
    QLayoutItem,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QStyledItemDelegate
)
from qgis.PyQt.QtCore import (
    pyqtSignal,
    Qt,
    QSize,
    QPoint,
    QTimer,
    QEvent,
    QRect,
    QRectF,
    QSizeF,
    QPointF,
    QRegularExpression,
    QObject
)
from qgis.PyQt.QtGui import (
    QColor,
    QPalette,
    QIcon,
    QPainter,
    QPen,
    QInputEvent,
    QMouseEvent,
    QWheelEvent,
    QCloseEvent, 
    QFontInfo,
    QPixmap,
    QPainterPath,
    QScreen,
    QRegularExpressionValidator
)
from qgis.gui import (
    QgsColorWidget,
    QgsColorBox,
    QgsColorRampWidget,
    QgsColorWheel,
    QgsColorWidget, 
    QgsColorTextWidget,
    QgsCollapsibleGroupBox,
    QgsRasterFormatSaveOptionsWidget
)
from qgis.core import QgsApplication
from qgis.utils import iface
from typing import Callable
import re

def argMaker(*args):
    return tuple(arg for arg in args if arg is not None)

def kwargMaker(**kwargs):
    return dict(kwarg for kwarg in kwargs.items() if kwarg[1] is not None)

class PushButton(QPushButton):
    mouseOver = pyqtSignal(bool)
    clickedBool = pyqtSignal(bool)
    def __init__(self, size: QSize = None, *args, tooltip = "", **kwargs):
        super().__init__(*args, **kwargs)
        if size is not None:
            self.setFixedSize(size)
        self.setToolTip(tooltip)
        self.clicked.connect(lambda: self.clickedBool.emit(True))
    def enterEvent(self, a0):
        self.mouseOver.emit(True)
        return super().enterEvent(a0)
    def leaveEvent(self, a0):
        self.mouseOver.emit(False)
        return super().leaveEvent(a0)
    
class ToolButton(QToolButton):
    def __init__(self, size: QSize, *args, tooltip = "", icon: QIcon = None, autoraise = True, **kwargs):
        super().__init__(*args, **kwargs)
        self.setFixedSize(size)
        self.setToolTip(tooltip)
        self.setAutoRaise(autoraise)
        if icon is not None:
            self.setIcon(icon)

def globalPos(a0: QInputEvent) -> QPoint:
    if hasattr(a0, "globalPosition"):
        return a0.globalPosition().toPoint()
    return a0.globalPos()

class Label(QLabel):
    clicked = pyqtSignal()
    def __init__(self, text, *args, **kwargs):
        super().__init__(text, *args, **kwargs)
        self.pressed = False

    def mousePressEvent(self, ev):
        self.pressed = True
        return super().mousePressEvent(ev)
    def mouseMoveEvent(self, ev):
        if not self.rect().contains(self.mapFromGlobal(globalPos(ev))):
            self.pressed = False
        return super().mouseMoveEvent(ev)
    def mouseReleaseEvent(self, ev):
        if self.pressed:
            self.clicked.emit()
        self.pressed = False
        return super().mouseReleaseEvent(ev)

class Border(QWidget):
    def __init__(self, colour = "#47bbff", width: float = 3, roundness = (10, 10), *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.colour = colour
        self._width = width
        self.roundness = roundness

    def paintEvent(self, a0):
        painter = QPainter(self)
        pen = QPen(QColor(self.colour), self._width)
        painter.setPen(pen)
        h = pen.width() / 2
        painter.drawRoundedRect(self.rect().adjusted(int(h), int(h), -int(h), -int(h)), self.roundness[0], self.roundness[1])

    def setColour(self, colour: str):
        self.colour = colour
        self.repaint()
    def setWidth(self, width: float):
        self._width = width
        self.repaint()

class DragableWidget(QWidget):
    movedPosition = pyqtSignal(QPoint)
    mousereleased = pyqtSignal()
    crossedSnapArea = pyqtSignal()

    def __init__(self, *args, snappoint: Callable[[], QPoint] | QPoint = None, snaparea: int = 10, showpreview = True, dragable = True, **kwargs):
        super().__init__(*args, **kwargs)
        self.snappoint = snappoint
        self.snaparea = snaparea
        self.showpreview = showpreview
        self.dragable = dragable
        self.dragpos = None
        self.snappos = None
        self.movedPosition.connect(self._snap)
        self.mousereleased.connect(self._mouserelease)
        self.crossedSnapArea.connect(lambda: (setattr(self, "dopreview", True), setattr(self, "stop_oprange", True)))
        self.insnap = True
        self.preview = None
        self.previewopacity = 0
        self.dopreview = True
        self.stop_oprange = False
        self.previewvisible = False

    def mousePressEvent(self, a0: QMouseEvent):
        if a0.button() == Qt.MouseButton.LeftButton and self.dragable:
            self.dragpos = globalPos(a0) - self.frameGeometry().topLeft()
            self.previewvisible = True
            if self.preview is not None:
                self._preview()
                self.preview.show()
                self.raise_()
        return super().mousePressEvent(a0)
    def mouseMoveEvent(self, a0):
        if self.dragpos is not None and a0.buttons() & Qt.MouseButton.LeftButton and self.dragable:
            self.move(globalPos(a0) - self.dragpos)
            self.movedPosition.emit(self.mapToGlobal(QPoint(0, 0)))
        return super().mouseMoveEvent(a0)
    def mouseReleaseEvent(self, a0):
        self.dragpos = None
        self.mousereleased.emit()
        return super().mouseReleaseEvent(a0)

    def _snap(self, point: QPoint):
        if self.snappoint is None:
            return None
        self.snappos = None
        snappoint = self.snappoint() if callable(self.snappoint) else self.snappoint
        tl = QPoint(snappoint.x() - self.snaparea - self.width(), snappoint.y() - self.snaparea - self.height())
        lr = QPoint(snappoint.x() + self.snaparea + self.width(), snappoint.y() + self.snaparea + self.height())
        if point.x() > tl.x() and point.y() > tl.y() and point.x() < lr.x() and point.y() < lr.y():
            if not self.insnap:
                self.crossedSnapArea.emit()
            self.insnap = True
            self.snappos = snappoint
            self.previewvisible = True
            self._preview()
            return None
        if self.insnap:
            self.crossedSnapArea.emit()
        self.insnap = False
        self.previewvisible = False
        self._preview()

    def _preview(self):
        if self.snappoint is None or not self.showpreview:
            return None
        snappoint = self.snappoint() if callable(self.snappoint) else self.snappoint
        if self.preview is None:
            roundness = self.roundness if hasattr(self, "roundness") else (0, 0)
            self.preview = paintedSimpleInfoWidget(parent=self.parent(), colour="#6b6b6b", roundness=roundness, flags=Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.preview.setFixedSize(self.size())
        self.preview.move(snappoint)
        QTimer.singleShot(0, lambda: self._previewShow(self.previewvisible))
        self.raise_()

    def _previewShow(self, visible):
        if not self.dopreview:
            return None
        self.dopreview = False
        self.stop_oprange = False
        maxop = 35
        slowness = 3000
        _range = range(self.previewopacity * slowness, maxop * slowness + 1) if visible else range(-self.previewopacity * slowness, 1)
        if visible:
            self.preview.setVisible(self.previewvisible)
        for op in _range:
            if self.stop_oprange:
                break
            opacity = abs(op) // slowness
            self.preview.setWindowOpacity(opacity / 100)
            self.previewopacity = opacity
            QApplication.processEvents()
        self.stop_oprange = False
        if not visible:
            self.preview.setVisible(self.previewvisible)

    def _mouserelease(self):
        if self.snappos is not None:
            self.move(self.snappos)
            self.snappos = None
        if self.insnap and self.preview is not None:
            self.preview.hide()

    def closeEvent(self, a0):
        if self.preview is not None:
            self.preview.close()
        return super().closeEvent(a0)

class simpleVLabelLayout(QVBoxLayout):
    def __init__(self, label: str, parent: QWidget = None):
        super().__init__(*argMaker(parent))
        self.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.label = QLabel(label)
        self.label.adjustSize()
        self.addWidget(self.label)

class simpleGridLayout(QGridLayout):
    def __init__(self, parent: QWidget = None, columns = 4):
        super().__init__(*argMaker(parent))
        self.columns = columns
        for column in range(self.columns):
            self.setColumnStretch(column, 1)

    def _add(self, item, index):
        return item, index // self.columns, index % self.columns

    def addWidget(self, widget: QWidget, index: int, rowSpan: int = None, columnSpan: int = None, alignment: Qt.AlignmentFlag = None):
        return super().addWidget(*self._add(widget, index), **kwargMaker(rowSpan=rowSpan, columnSpan=columnSpan, alignment=alignment))
    
    def addItem(self, item: QLayoutItem, index: int, rowSpan: int = None, columnSpan: int = None, alignment: Qt.AlignmentFlag = None):
        return super().addItem(*self._add(item, index), **kwargMaker(rowSpan=rowSpan, columnSpan=columnSpan, alignment=alignment))

    def addLayout(self, layout: QLayout, index: int, rowSpan: int = None, columnSpan: int = None, alignment: Qt.AlignmentFlag = None):
        return super().addLayout(*self._add(layout, index), **kwargMaker(rowSpan=rowSpan, columnSpan=columnSpan, alignment=alignment))

class SimpleInfoWidget(DragableWidget):
    activeChange = pyqtSignal(bool)
    mouseOver = pyqtSignal(bool)
    clickedOn = pyqtSignal()
    scrollWheel = pyqtSignal(int)

    def __init__(self, parent = None, flags = Qt.WindowType(0), dragable = False, **kwargs):
        super().__init__(parent, flags, dragable=dragable, **kwargs)
        if parent:
            self.resize(parent.size() * 0.6)
        else: self.resize(iface.mainWindow().size() * 0.6)
        self.hovered = False

    def changeEvent(self, a0):
        if a0.type() == QEvent.Type.ActivationChange:
            self.activeChange.emit(self.isActiveWindow())
        return super().changeEvent(a0)
    def enterEvent(self, a0):
        self.hovered = True
        self.mouseOver.emit(True)
        return super().enterEvent(a0)
    def leaveEvent(self, a0):
        self.hovered = False
        self.mouseOver.emit(False)
        return super().leaveEvent(a0)
    def mousePressEvent(self, a0):
        self.clickedOn.emit()
        return super().mousePressEvent(a0)
    def wheelEvent(self, a0):
        if a0.angleDelta().y() > 0:
            self.scrollWheel.emit(-1)
        elif a0.angleDelta().y() < 0:
            self.scrollWheel.emit(1)
        return super().wheelEvent(a0)

class paintedMixin:

    def setColor(self, colour: QColor):
        self.colour = colour
        self.repaint()

    def color(self):
        return self.colour

    def paintEvent(self, a0):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(self.colour)
        rect = QRectF(self.rect())
        if self.border is None:
            painter.setPen(Qt.PenStyle.NoPen)
        else:
            painter.setPen(QPen(QColor(self.border), 1))
            rect.adjust(0.5, 0.5, -0.5, -0.5)
        painter.drawPath(self.drawRect(rect))
        painter.end()

    def drawRect(self, rect):
        path = QPainterPath()
        path.addRoundedRect(rect, *self.roundness)
        return path

    def mix(self, colour: str, roundness: tuple[int, int], raised = False, border: str = None):
        self.roundness = roundness
        self.border = border
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        colour = self.palette().color(QPalette.ColorRole.Window).name() if colour is None else colour
        self.colour = QColor(colour)
        self.setObjectName("PSIW")
        self.setStyleSheet(f"#PSIW {{ background-color: {colour};}}")
        if raised:
            shadow = QGraphicsDropShadowEffect(self)
            shadow.setBlurRadius(12)
            shadow.setOffset(0, 2)
            shadow.setColor(QColor(0, 0, 0, 80))
            self.setGraphicsEffect(shadow)

class paintedSimpleInfoWidget(SimpleInfoWidget, paintedMixin):
    colorChanged = pyqtSignal(QColor)
    def __init__(self, *args, colour: str = None, roundness: tuple[int, int] = (0, 0), raised = False, border: str = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.mix(colour, roundness, raised, border)

    def setColor(self, colour):
        super().setColor(colour)
        self.colorChanged.emit(colour)

class TopMessageWidget(paintedSimpleInfoWidget):
    def __init__(self, *args, message: str = "", colour: str = None, textcolour: str = None, roundness: tuple[int, int] = (0, 0), stretch = 0, raised=False, border: str = None, **kwargs):
        super().__init__(*args, colour=colour, roundness=roundness, raised=raised, border=border, **kwargs)
        self.stretch = stretch
        self.textcolour = self.palette().color(QPalette.ColorRole.Text).name() if textcolour is None else textcolour
        self.label = QLabel(f'<div style="font-size: 10pt;"><font color="{self.textcolour}"><b>{message}</b></font></div>', self)
        self.label.setFixedHeight(17)
        self.page = QHBoxLayout(self)
        self.page.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)
        self.page.addWidget(self.label, alignment=Qt.AlignmentFlag.AlignLeft)
        self.setMaximumHeight(self.label.height())

    def setMessage(self, message: str):
        self.label.setText(f'<div style="font-size: 10pt;"><font color="{self.textcolour}"><b>{message}</b></font></div>')

    def _stretch(self):
        return self.roundness[1] + 1 + self.stretch

    def drawRect(self, rect: QRectF) -> QPainterPath:
        return super().drawRect(rect.adjusted(0, -self._stretch(), 0, 0))
    
class BottomMessageWidget(TopMessageWidget):
    def drawRect(self, rect: QRectF) -> QPainterPath:
        return paintedMixin.drawRect(self, rect.adjusted(0, 0, 0, self._stretch()))

class paintedTabWidget(QTabWidget, paintedMixin):
    def __init__(self, *args, roundness = (0, 0), **kwargs):
        super().__init__(*args, **kwargs)
        self.mix(self.paneColour().name(), roundness, True, self.paneColour(0).name())

    def paneColour(self, x = 50, y = 50) -> QColor:
        option = QStyleOptionTabWidgetFrame()
        self.initStyleOption(option)
        option.rect = QRect(0, 0, 100, 100)
        pixmap = QPixmap(100, 100)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QStylePainter(pixmap, self)
        painter.drawPrimitive(QStyle.PrimitiveElement.PE_FrameTabWidget, option)
        painter.end()
        return pixmap.toImage().pixelColor(x, y)

    def drawRect(self, rect: QRectF) -> QPainterPath:
        path = super().drawRect(rect)
        corner = QPainterPath()
        corner.addRect(QRectF(rect.topLeft(), QSizeF(*self.roundness)))
        return path.united(corner)

    def rect(self):
        option = QStyleOptionTabWidgetFrame()
        self.initStyleOption(option)
        return self.style().subElementRect(QStyle.SubElement.SE_TabWidgetTabPane, option, self)

class BaseColourType(QWidget):
    colorChanged = pyqtSignal(QColor)
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.colourwidgets: list[QgsColorWidget] = []

    def bindcolours(self, *widgets: QgsColorWidget):
        for i, widget in enumerate(widgets):
            for _i, wid in enumerate(widgets):
                if i == _i: continue
                widget.colorChanged.connect(wid.setColor)
            widget.colorChanged.connect(self.colorChanged.emit)
            self.colourwidgets.append(widget)

    def setColor(self, colour: QColor):
        for widget in self.colourwidgets:
            widget.setColor(colour)

    def color(self):
        for widget in self.colourwidgets:
            return widget.color()

class ColourRamp(BaseColourType):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.page = QHBoxLayout(self)
        self.colourbox = QgsColorBox()
        self.page.addWidget(self.colourbox)
        self.colourramp = QgsColorRampWidget(component=QgsColorRampWidget.ColorComponent.Value, orientation=QgsColorRampWidget.Orientation.Vertical)
        self.page.addWidget(self.colourramp)

        self.bindcolours(self.colourbox, self.colourramp)

class ColourWheel(BaseColourType):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.page = QHBoxLayout(self)
        self.colourwheel = QgsColorWheel()
        self.page.addWidget(self.colourwheel)

        self.bindcolours(self.colourwheel)

class ColourBox(paintedSimpleInfoWidget):
    colorChanged = pyqtSignal(QColor)

    def setColor(self, colour):
        if colour.name() == self.color().name():
            return None
        super().setColor(colour)

    def applyColor(self):
        self.colorChanged.emit(self.color())

class ColourSamplerOverlay(QWidget):
    hovered = pyqtSignal(QColor)
    apply = pyqtSignal()
    cancel = pyqtSignal()

    def __init__(self, screen: QScreen, colourbox: ColourBox):
        super().__init__(flags=Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.image = screen.grabWindow(0).toImage()
        self.setGeometry(screen.geometry())
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)
        self.colourbox = colourbox
        self.border = Border(parent=self, roundness=(0, 0), flags=Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus)
        self.border.setGeometry(self.geometry())
        self.border.move(self.border.x() - int(self.border._width / 2), self.border.y() - int(self.border._width / 2))
        self.border.show()

    def paintEvent(self, a0):
        painter = QPainter(self)
        painter.drawImage(self.rect(), self.image)
        offset = self.mapFromGlobal(self.colourbox.mapToGlobal(QPoint(0, 0)))
        self.colourbox.render(painter, offset, flags=QWidget.RenderFlag.DrawChildren)

    def sample(self, pos: QPoint):
        ratio = self.image.devicePixelRatio()
        x = min(max(int(pos.x() * ratio), 0), self.image.width() - 1)
        y = min(max(int(pos.y() * ratio), 0), self.image.height() - 1)
        self.hovered.emit(self.image.pixelColor(x, y))

    def mousePressEvent(self, a0):
        if a0.button() == Qt.MouseButton.RightButton:
            self.cancel.emit()

    def mouseMoveEvent(self, a0):
        self.sample(self.mapFromGlobal(globalPos(a0)))

    def mouseReleaseEvent(self, a0):
        if a0.button() != Qt.MouseButton.LeftButton:
            return None
        self.sample(self.mapFromGlobal(globalPos(a0)))
        self.apply.emit()

    def keyPressEvent(self, a0):
        if a0.key() == Qt.Key.Key_Space:
            self.apply.emit()
        elif a0.key() == Qt.Key.Key_Escape:
            self.cancel.emit()

class ColourEyeDropper(BaseColourType):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.page = QVBoxLayout(self)
        self.colourbox = ColourBox(colour="#ff0000", roundness=(6, 6))
        parent = self.parent() if self.parent() else self
        self.button = QPushButton()
        self.button.setLayoutDirection(Qt.LayoutDirection.LayoutDirectionAuto)
        self.button.setText("Sample Colour")
        self.button.setFixedHeight(int(parent.height() * 0.05))
        self.page.addWidget(self.button)
        self.page.addWidget(self.colourbox)

        self.bindcolours(self.colourbox)

        self.savecolour = self.colourbox.color()
        self.button.clicked.connect(self.startSampling)
        self.overlays = []

    def startSampling(self):
        self.savecolour = self.colourbox.color()
        self.overlays = [ColourSamplerOverlay(screen, self.colourbox) for screen in QApplication.screens()]
        for overlay in self.overlays:
            overlay.hovered.connect(self.previewSample)
            overlay.apply.connect(self.applySample)
            overlay.cancel.connect(self.cancelSample)
            overlay.showFullScreen()
        self.overlays[0].activateWindow()

    def previewSample(self, colour: QColor):
        self.colourbox.setColor(colour)
        for overlay in self.overlays:
            overlay.update()

    def applySample(self):
        self.colourbox.applyColor()
        self.endSampling()

    def cancelSample(self):
        self.colourbox.setColor(self.savecolour)
        self.endSampling()

    def endSampling(self):
        self.savecolour = self.colourbox.color()
        for overlay in self.overlays:
            overlay.close()
            overlay.deleteLater()
        self.overlays = []

class ColourWidget(paintedSimpleInfoWidget):
    colorChanged = pyqtSignal(QColor)
    def __init__(self, *args, colour = None, roundness = (0, 0), **kwargs):
        super().__init__(*args, colour=colour, roundness=roundness, **kwargs)
        screen = QApplication.primaryScreen().size()
        self.setMinimumSize(int(screen.width() * 0.2), int(screen.height() * 0.25))
        self.resize(self.minimumSize())

        self.tabs = paintedTabWidget(roundness=(5, 5))
        self.colourramp = ColourRamp()
        self.colourwheel = ColourWheel()
        self.coloreyedropper = ColourEyeDropper()
        self.addTab(self.colourramp, QgsApplication.getThemeIcon("/mIconColorBox.svg"))
        self.addTab(self.colourwheel, QgsApplication.getThemeIcon("/mIconColorWheel.svg"))
        self.addTab(self.coloreyedropper, QgsApplication.getThemeIcon("/mIconColorPicker.svg"))

        self.bottomlayout_upper = QHBoxLayout()
        self.colourlabel = QLabel("<b>Current Colour</b>")
        self.bottomlayout_upper.addWidget(self.colourlabel, 1)

        self.bottom = paintedSimpleInfoWidget(colour=iface.mainWindow().palette().color(QPalette.ColorRole.Base).name(), roundness=(5, 5), raised=True)
        self.bottomlayout_lower = QHBoxLayout(self.bottom)
        coloursize = QSize(int(self.minimumWidth() * 0.075), int(self.minimumHeight() * 0.07))
        self.staged_colour = paintedSimpleInfoWidget(colour="#ff0000", roundness=(5, 5), border=self.tabs.paneColour(0).name())
        self.staged_colour.setMinimumSize(coloursize)
        self.staged_colour.setToolTip("Pending Colour")
        self.current_colour = paintedSimpleInfoWidget(colour="#ff0000", roundness=(5, 5), border=self.tabs.paneColour(0).name())
        self.current_colour.setMinimumSize(coloursize)
        self.current_colour.setToolTip("Current Colour")
        self.colourtext = QgsColorTextWidget()
        self.colourtext.setAllowOpacity(False)
        self.colourtext.setMinimumWidth(int(self.minimumWidth() * 0.18))
        self.colourramp.bindcolours(self.colourtext)
        self.bottomlayout_lower.addWidget(self.current_colour, 1)
        self.bottomlayout_lower.addWidget(self.staged_colour, 1)
        self.bottomlayout_lower.addWidget(self.colourtext, 1)

        buttonsize = QSize(int(self.minimumWidth() * 0.13), int(self.minimumHeight() * 0.08))
        self.applybutton = PushButton(buttonsize, "Apply")
        self.cancelbutton = PushButton(buttonsize, "Cancel")
        self.bottomlayout_lower.addStretch(1)
        self.bottomlayout_lower.addWidget(self.applybutton)
        self.bottomlayout_lower.addWidget(self.cancelbutton)

        self.applybutton.clicked.connect(self.applyColour)
        self.cancelbutton.clicked.connect(self.cancelColour)

        self.page = QVBoxLayout(self)
        self.page.addWidget(self.tabs)
        self.page.addLayout(self.bottomlayout_upper)
        self.page.addWidget(self.bottom)

    def addTab(self, tab: BaseColourType, icon: QIcon, label = ""):
        self.tabs.addTab(tab, icon, label)
        tab.colorChanged.connect(self.setColor)

    def setColor(self, colour: QColor):
        for tab_i in range(self.tabs.count()):
            tab = self.tabs.widget(tab_i)
            tab.setColor(colour)
        self.staged_colour.setColor(colour)
        self.colourtext.setColor(colour)

    def applyColour(self):
        if self.color().name() == self.current_colour.color().name():
            return None
        self.current_colour.setColor(self.color())
        self.colorChanged.emit(self.color())

    def cancelColour(self):
        self.setColor(self.current_colour.color())

    def color(self):
        return self.staged_colour.color()

class SimpleLineEdit(QLineEdit):
    activeChange = pyqtSignal(bool)
    clickedOn = pyqtSignal()
    scrollWheel = pyqtSignal(bool)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def setText(self, text):
        if text == self.text(): return None
        return super().setText(text)

    def changeEvent(self, a0):
        if a0.type() == QEvent.Type.ActivationChange:
            self.activeChange.emit(self.isActiveWindow())
        return super().changeEvent(a0)
    def mousePressEvent(self, a0):
        if a0.button() == Qt.MouseButton.LeftButton:
            self.clickedOn.emit()
        return super().mousePressEvent(a0)
    def wheelEvent(self, a0):
        if a0.angleDelta().y() > 0:
            self.scrollWheel.emit(True)
        elif a0.angleDelta().y() < 0:
            self.scrollWheel.emit(False)
        return super().wheelEvent(a0)

class SimpleTextEdit(QTextEdit):
    scrollWheel = pyqtSignal(bool)
    scrollEvent = pyqtSignal(QWheelEvent)
    resizeWidget = pyqtSignal()
    closeWidget = pyqtSignal(QCloseEvent)
    anyEvent = pyqtSignal()
    clicked = pyqtSignal()
    appendedText = pyqtSignal(str)
    zoom = pyqtSignal(int)

    def __init__(self, *args, passive = False, **kwargs):
        super().__init__(*args, **kwargs)
        self.passive = passive

    def zoomTo(self, value):
        style = re.sub(r"QTextEdit\s*\{\s*font-size:[^}]*\}", "", self.styleSheet())
        self.setStyleSheet(style + f"QTextEdit {{ font-size: {value}pt; }}")

    def zoomValue(self):
        return QFontInfo(self.font()).pointSizeF()

    def wheelEvent(self, e):
        if self.underMouse():
            self.scrollEvent.emit(e)
            if e.angleDelta().y() > 0:
                self.scrollWheel.emit(True)
                if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    self.zoomTo(self.zoomValue() + 1)
                    self.zoom.emit(1)
            elif e.angleDelta().y() < 0:
                self.scrollWheel.emit(False)
                if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    if self.zoomValue() > 1:
                        self.zoomTo(self.zoomValue() - 1)
                    self.zoom.emit(-1)
        if self.passive:
            e.accept()
            return
        super().wheelEvent(e)
    def resizeEvent(self, a0):
        self.resizeWidget.emit()
        return super().resizeEvent(a0)
    def closeEvent(self, a0):
        self.closeWidget.emit(a0)
        return super().closeEvent(a0)
    def event(self, e):
        self.anyEvent.emit()
        return super().event(e)
    def mousePressEvent(self, e):
        self.clicked.emit()
        return super().mousePressEvent(e)

    def append(self, text):
        super().append(text)
        self.appendedText.emit(text)

class simpleCollapsibleGroupBox(QgsCollapsibleGroupBox):
    def __init__(self, title: str, parent = None, settings = None):
        super().__init__(".", **kwargMaker(parent=parent, settings=settings))
        self.titlelabel = Label(title, self)
        self.titlelabel.setAutoFillBackground(True)
        self.titlelabel.adjustSize()
        titlerect = self.titleRect()
        self.titlelabel.move(titlerect.x() + 20, titlerect.y())
        self.collapsedStateChanged.connect(lambda: (self.titlelabel.show(), self.titlelabel.raise_()))
        self.titlelabel.clicked.connect(lambda: self.setCollapsed(not self.isCollapsed()))

    def showEvent(self, event):
        super().showEvent(event)
        self.titlelabel.show()
        self.titlelabel.raise_()

    def setTitle(self, title: str):
        self.titlelabel.setText(title)
        self.titlelabel.adjustSize()

    def title(self):
        return self.titlelabel.text()

class GDALTableDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        regex = QRegularExpression(r"[^=|]*")
        editor.setValidator(QRegularExpressionValidator(regex, editor))
        return editor

class GDALCreationOptionsStringValidator(QRegularExpressionValidator):
    def __init__(self, parent: QObject = None):
        pair = r"(?:[^=|]+=[^=|]*|=[^=|]+)"
        regex = QRegularExpression(rf"{pair}(?:\|{pair})*")
        super().__init__(regex, parent)

class simpleRasterCreationOptionsWidget(QWidget):
    optionsChanged = pyqtSignal(str)
    def __init__(self, parent: QWidget = None):
        super().__init__(parent)
        self.saveoptions_widget = QgsRasterFormatSaveOptionsWidget(type=QgsRasterFormatSaveOptionsWidget.Type.Default)
        self.optionsaddbutton = self.saveoptions_widget.findChild(QPushButton, "mOptionsAddButton")
        self.optionsdeletebutton = self.saveoptions_widget.findChild(QPushButton, "mOptionsDeleteButton")
        self.table = self.saveoptions_widget.findChild(QTableWidget, "mOptionsTable")
        self.table.setItemDelegate(GDALTableDelegate(self.table))

        self.table.itemChanged.connect(lambda: self.setProfile(self.profilebox.currentIndex(), self.getTable()))
        self.optionsdeletebutton.clicked.connect(lambda: self.setProfile(self.profilebox.currentIndex(), self.getTable()))
        self.optionsaddbutton.setDisabled(True)
        self.optionsaddbutton.setToolTip("Add Row")
        self.optionsdeletebutton.setDisabled(True)
        self.optionsdeletebutton.setToolTip("Delete Row")

        self.page = QVBoxLayout(self)
        self.page.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)

        self.addprofilebutton = PushButton(tooltip="New Profile")
        self.addprofilebutton.setIcon(self.optionsaddbutton.icon())
        self.addprofilebutton.clicked.connect(lambda: self._addProfileDialog())
        self.deleteprofilebutton = PushButton(tooltip="Delete Profile")
        self.deleteprofilebutton.setIcon(self.optionsdeletebutton.icon())
        self.deleteprofilebutton.clicked.connect(lambda: self.deleteProfile(self.profilebox.itemText(self.profilebox.currentIndex())))

        from QUtils.Widgets import closeIcon, downAddArrow, rotateIcon
        self._mouseOverCloseDialog = False
        self.addProfileDialog = SimpleLineEdit()
        self.addProfileDialog.setPlaceholderText("Profile name")
        self.addProfileDialog.editingFinished.connect(self.addDialogFinished)
        self.addProfileDialog_close = PushButton(tooltip="Cancel")
        self.addProfileDialog_close.setIcon(closeIcon(self.palette().color(QPalette.ColorRole.Text).name()))
        self.addProfileDialog_close.clicked.connect(lambda: self._addProfileDialog(True))
        self.addProfileDialog_close.mouseOver.connect(lambda over: setattr(self, "_mouseOverCloseDialog", over))
        self.addProfileDialog_close.hide()
        self.addProfileDialog.hide()

        self.top = QHBoxLayout()
        self.profilelabel = QLabel('<div style="font-size: 10pt;"><b>Profiles</b></div>')
        self.profilelabel.adjustSize()
        self.top.addWidget(self.profilelabel)
        self.top.addWidget(self.addprofilebutton)
        self.top.addWidget(self.deleteprofilebutton)
        self.top.addWidget(self.addProfileDialog_close)
        self.top.addStretch(1)

        self.profilebox = QComboBox()
        self.profilebox.currentIndexChanged.connect(lambda i: self.setTable(self.getProfile(i)))

        self.validatebutton = QPushButton("Validate")
        self.validatebutton.clicked.connect(self.validate)
        self.validatebutton.setDisabled(True)

        self.addAsStringDialog = SimpleLineEdit()
        self.addAsStringDialog.setValidator(GDALCreationOptionsStringValidator(self.addAsStringDialog))
        self.addAsStringDialog.setPlaceholderText("GDAL Creation Options String")
        self.addAsStringDialog.setMinimumWidth(165)
        self.addAsStringDialog.textChanged.connect(self.updateAsStringButtons)
        self.addAsString_ToCurrentButton = PushButton(tooltip="Add to current profile")
        self.addAsString_ToCurrentButton.setIcon(rotateIcon(downAddArrow(), 180, 64))
        self.addAsString_ToCurrentButton.clicked.connect(self.addAsStringToCurrent)
        self.addAsString_ToNewButton = PushButton(tooltip="Add to new Profile")
        self.addAsString_ToNewButton.setIcon(self.optionsaddbutton.icon())
        self.addAsString_ToNewButton.clicked.connect(self.addAsStringToNew)

        self.bottom = QHBoxLayout()
        self.bottom.addWidget(self.optionsaddbutton)
        self.bottom.addWidget(self.optionsdeletebutton)
        self.bottom.addWidget(self.validatebutton)
        self.bottom.addWidget(self.saveoptions_widget.findChild(QPushButton, "mOptionsHelpButton"))
        self.bottom.addWidget(self.addAsStringDialog)
        self.bottom.addWidget(self.addAsString_ToCurrentButton)
        self.bottom.addWidget(self.addAsString_ToNewButton)

        self.messagebar = BottomMessageWidget(raised=True, parent=self, roundness=(6, 6), colour="#263850", textcolour="#e7e7e7", border="#252C36")
        self.messagebar.hide()
        self.messagetimer = QTimer(self)
        self.messagetimer.timeout.connect(self.messagebar.hide)
        
        self.page.addLayout(self.top)
        self.page.addWidget(self.profilebox)
        self.page.addWidget(self.addProfileDialog)
        self.page.addWidget(self.table)
        self.page.addWidget(self.messagebar)
        self.page.addSpacing(5)
        self.page.addLayout(self.bottom)

        self._blocksetprofile = False
        self._addasstringnew = False

        self.profiles: dict[str, str] = {}
        self.updateAsStringButtons()

        #self.addProfile("Default", "THIS=THIS|THAT=THAT") #for testing
        self.testbutton = PushButton()
        self.testbutton.hide()
        self.testbutton.clicked.connect(lambda: print(self.profiles))
        self.bottom.addWidget(self.testbutton)

    def validate(self):
        validate = self.saveoptions_widget.validateOptions(False, True)
        if validate: 
            return self.pushMessage("Invalid creation options", 5000)
        for row in range(self.table.rowCount()):
            if self.table.item(row, 0) is None or not self.table.item(row, 0).text() or self.table.item(row, 1) is None or not self.table.item(row, 1).text():
                return self.pushMessage("Invalid creation options", 5000)
        return self.pushMessage("Valid", 3000)

    def pushMessage(self, message: str, msec: int):
        self.messagetimer.stop()
        self.messagebar.setMessage(message)
        self.messagebar.show()
        self.messagetimer.start(msec)

    def updateAsStringButtons(self):
        self.addAsString_ToNewButton.setDisabled(not self.addAsStringDialog.hasAcceptableInput())
        self.updateButtons()

    def addAsStringToNew(self):
        if not self.addAsStringDialog.hasAcceptableInput():
            self.pushMessage("Invalid creation options", 5000)
            return None
        self._addasstringnew = True
        self.pushMessage("Set Profile Name", 2500)
        self._addProfileDialog()

    def addAsStringToCurrent(self):
        dialog = self.addAsStringDialog.text()
        if not dialog: return None
        if not self.addAsStringDialog.hasAcceptableInput():
            self.pushMessage("Invalid creation options", 5000)
            return None
        table = self.getTable()
        if table: table += "|"
        table += dialog
        self.setTable(table)
        self.addAsStringDialog.clear()
        self.pushMessage(f"Successfully added to {self.getProfileName(self.profilebox.currentIndex())}", 2500)

    def addProfile(self, name: str, table: str = ""):
        if name in self.profiles.keys():
            self.pushMessage("Profile Already Exists", 3000)
            return self.profilebox.setCurrentIndex(list(self.profiles.keys()).index(name))
        self.profiles[name] = table
        self.profilebox.addItem(name)
        self.profilebox.setCurrentIndex(self.profilebox.count() - 1)
        self.updateButtons()
        self.pushMessage(f"Profile {self.profilebox.currentText()} Successfully Added", 3000)

    def deleteProfile(self, name: str):
        if name not in self.profiles.keys(): return None
        index = list(self.profiles.keys()).index(name)
        self.profiles.pop(name)
        self.profilebox.removeItem(index)
        self.updateButtons()

    def addDialogFinished(self):
        table = self.addAsStringDialog.text() if self._addasstringnew else ""
        if not self._mouseOverCloseDialog and self.addProfileDialog.text().strip():
            if self._addasstringnew and self.addProfileDialog.text() not in self.profiles.keys():
                self.addAsStringDialog.clear()
            self.addProfile(self.addProfileDialog.text(), table)
        self._addProfileDialog(True)
        self._mouseOverCloseDialog = False
        self._addasstringnew = False

    def updateButtons(self):
        self.optionsaddbutton.setDisabled(not self.profiles)
        self.optionsdeletebutton.setDisabled(not self.profiles)
        self.validatebutton.setDisabled(not self.profiles)
        self.addAsString_ToCurrentButton.setDisabled(not self.profiles or not self.addAsStringDialog.hasAcceptableInput())

    def _addProfileDialog(self, close = False):
        self.addProfileDialog.clear()
        self.profilebox.setVisible(close)
        self.deleteprofilebutton.setVisible(close)
        self.addProfileDialog.setVisible(not close)
        self.addProfileDialog_close.setVisible(not close)
        if not close:
            self.addProfileDialog.setFocus()

    def whipeTable(self):
        for row in range(self.table.rowCount()):
            self.table.removeRow(0)

    def setTable(self, table: str):
        if table == self.getTable(): return None
        self.whipeTable()
        if not table:
            self.optionsChanged.emit("")
            return None
        rows = table.split("|")
        self.table.setRowCount(len(rows))
        self._blocksetprofile = True
        for row, rowtext in enumerate(rows):
            left, right = tuple(rowtext.split("="))
            self.table.setItem(row, 0, QTableWidgetItem(left))
            self.table.setItem(row, 1, QTableWidgetItem(right))
        self._blocksetprofile = False
        self.setProfile(self.profilebox.currentIndex(), table)

    def setProfile(self, index: int, table: str):
        if self._blocksetprofile: return None
        profilename = self.getProfileName(index)
        if profilename is None: return None
        self.profiles[profilename] = table
        self.optionsChanged.emit(table)

    def getTable(self):
        table = "|".join([
            f"{self.table.item(row, 0).text() if self.table.item(row, 0) else ""}="
            f"{self.table.item(row, 1).text() if self.table.item(row, 1) else ""}"
            for row in range(self.table.rowCount())])
        return "" if table == "=" else table

    def getProfile(self, index: int):
        if len(self.profiles) - 1 < index or index < 0: return None
        return list(self.profiles.values())[index]

    def getProfileName(self, index: int):
        if len(self.profiles) - 1 < index or index < 0: return None
        return list(self.profiles.keys())[index]


class TestWidget(QWidget):
    def __init__(self):
        super().__init__(iface.mainWindow(), Qt.WindowType.Window)
        self.page = QVBoxLayout(self)
        self.page.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)