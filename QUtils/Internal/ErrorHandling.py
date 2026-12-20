"""
Custom, pretty error handling.\n
Mainly for internal use... don't worry about it.
"""

from qgis.core import QgsProcessingException, Qgis, QgsMessageOutput
from qgis.PyQt.QtCore import QCoreApplication, QTimer, QThread
from qgis import utils
from types import TracebackType
from typing import Callable, TYPE_CHECKING, ParamSpec, TypeVar
import functools, traceback, sys, os, random, time

from QUtils.Settings import PrettyErrorHandling

__author__ = "Roxanne Minerals"
__version__ = 1.1

#========================================================================================================#
#---------------------------------------------Error Handler----------------------------------------------#
#===============================================>      <=================================================#

#I want error messages to look pretty
class PrettyExeceptions:
    def __init__(self, func):
        functools.update_wrapper(self, func)
        self.func = func

    def __get__(self, instance, owner=None):
        if instance is None:
            return self
        return functools.partial(self.__call__, instance)

    def __call__(self, *args, **kwargs):
        try:
            return self.func(*args, **kwargs)
        except Exception as exc:
            exc.prettyexception = "~>.o~"
            if not inMainThread() and PrettyErrorHandling.setting() != PrettyErrorHandling.PrettyLevel.Boring:
                exc_type, exc_value, exc_tb = sys.exc_info()
                message = getMsg() + "\n"
                message += f"{'=♡'*35}=\n\n"
                message += f"{exc_type.__name__}: {str(exc_value)}\n"
                message += f"{'=♡'* int(len(f'{exc_type.__name__}: {str(exc_value)}') // 4)}\n\n"
                message += "Traceback (most recent call last):\n"
                message += "".join(traceback.format_tb(exc_tb.tb_next))
                raise QgsProcessingException(message)
            raise
if TYPE_CHECKING:
    _P = ParamSpec("P")
    _R = TypeVar("R")
    def PrettyExeceptions(func: Callable[_P, _R]) -> Callable[_P, _R]: ...

def getMsg(html = False) -> str:
    with open(os.path.join(os.path.dirname(__file__), "ErrorHandlingMsgs.txt"), "r") as file:
        lefteyeclose, righteyeclose = (">", "<") if not html else ("&gt;", "&lt;")
        day = time.strftime("%A") 
        return random.choice([line.strip() for line in file.readlines()])\
        .format(
            left_close_eye=lefteyeclose,
            right_close_eye=righteyeclose,
            week_day=day
        )

def PrettyExceptionHandler(type, value, tb, msg, pop_error=True):
    try:
        setting = PrettyErrorHandling.setting()
        pretty = getattr(value, "prettyexception", None)
        if (pretty is None or setting == PrettyErrorHandling.PrettyLevel.Boring) and setting != PrettyErrorHandling.PrettyLevel.All:
            QGIS_STACK_DIALOG(type, value, tb, msg, pop_error)
            return None
        EXCEPTION_HANDLER_DIALOG[0](type, value, tb, getMsg(True), pop_error, True)
    except:
        QGIS_STACK_DIALOG(type, value, tb, msg, pop_error)

#pretty much just a modified copy paste of qgis.utils open_stack_dialog
def PrettyExceptionHandler_Dialog(type, value, tb, msg, pop_error=True, skipfirstframe = False):
    if pop_error and utils.iface is not None:
        utils.iface.messageBar().popWidget()
    txt = """<div style="font-size: 14pt;"><font color="red"><b>{msg}</b></font></div>
<div style="font-size: 10pt;">{main_error}</div>
{trace}
<br>
<b>{version_label}</b> {num}
<br>
<b>{qgis_label}</b> {qversion} {qgisrelease}, {devversion}
<br>
<h4>{pypath_label}</h4>
<ul>
{pypath}
</ul>"""

    main_error = "<b>" + f"{'=♡'*35}=" + "</b><br><br>"
    main_error += f"<b>{type.__name__}: {str(value)}</b>"
    main_error += "<b><br>" + f"{'=♡'* int(len(f'{type.__name__}: {str(value)}') // 4)}=" + "</b><br>"
    trace = '<div style="font-size: 10pt;"><b>Traceback (most recent call last):</b></div>'
    trace += "".join([_tb.replace("\n", "<br>") for _tb in traceback.format_tb(tb.tb_next if skipfirstframe else tb)])

    version_label = QCoreApplication.translate("Python", "Python version:")
    qgis_label = QCoreApplication.translate("Python", "QGIS version:")
    pypath_label = QCoreApplication.translate("Python", "Python Path:")
    txt = txt.format(
        msg=msg,
        main_error=main_error,
        trace=trace,
        version_label=version_label,
        num=sys.version,
        qgis_label=qgis_label,
        qversion=Qgis.QGIS_VERSION,
        qgisrelease=Qgis.QGIS_RELEASE_NAME,
        devversion=Qgis.QGIS_DEV_VERSION,
        pypath_label=pypath_label,
        pypath="".join(f"<li>{path}</li>" for path in sys.path),
    )

    txt = txt.replace("  ", "&nbsp; ")
    dlg = QgsMessageOutput.createMessageOutput()
    dlg.setTitle(msg)
    dlg.setMessage(txt, QgsMessageOutput.MessageType.MessageHtml)
    dlg.showMessage()

#also a copy paste from qgis.utils qgis_excepthook
def inMainThread():
    return (
        QCoreApplication.instance() is None
        or QThread.currentThread() == QCoreApplication.instance().thread()
    )

def setPrettyExceptionDialog(dialog: Callable[[type[BaseException], BaseException, TracebackType], None]):
    EXCEPTION_HANDLER_DIALOG[0] = dialog

EXCEPTION_HANDLER_DIALOG = [PrettyExceptionHandler_Dialog]
if utils.open_stack_dialog.__module__ != PrettyExceptionHandler.__module__:
    QGIS_STACK_DIALOG = utils.open_stack_dialog

def ErrorTest():
    @PrettyExeceptions
    def test():
        raise AttributeError("o noo... big bad error... ~&gt;.&lt;~")
    test()     #for in processing algorithms
    QTimer.singleShot(0, test)      #for in console scripts