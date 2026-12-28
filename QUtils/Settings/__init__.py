"""Oh, you want to customise?"""

from .settings import *

#silly circular imports.. ~⪖ ‸⪕~
def getSettingsWidget():
    from .ui import getSettingsWidget as SUI
    return SUI()