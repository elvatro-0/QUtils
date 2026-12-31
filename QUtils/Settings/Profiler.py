"""Step 1: Processing, Step 2: Settings, Step 3: ...Profit- I mean Profile!"""

from qgis.core import QgsSettings

from typing import Protocol, overload, Any

#========================================================================================================#
#-----------------------------------------------Framework------------------------------------------------#
#===============================================>      <=================================================#

def _SetProfile(profile: str, value):
    QgsSettings().setValue(f"QUtils/Profiles/{profile}", value)
def _GetProfile(profile: str, default, type: type):
    return QgsSettings().value(f"QUtils/Profiles/{profile}", default, type)

#   #-------------------------------------------------------#
#   #>>>>>>>>>>>>>>>>>>>>>  Decorators  <<<<<<<<<<<<<<<<<<<<#
#   #-------------------------------------------------------#

def orderedDict(cls):
    cls.profiletype = list
    cls.profiledefault = [[k, v] for k, v in cls.profiledefault.items()] #tuples become invalid when QGIS loads
    cls.original_profile = cls.profile
    @classmethod
    def profile(cls, value: dict = None):
        return dict(cls.original_profile()) if value is None else cls.original_profile([[k, v] for k, v in value.items()])
    cls.profile = profile
    return cls

#   #-------------------------------------------------------#
#   #>>>>>>>>>>>>>>>>>>>>>  Profiler!  <<<<<<<<<<<<<<<<<<<<<#
#   #-------------------------------------------------------#


class ProfileType[P](Protocol):
    profiletype: type[P]

class Profiler:
    profilekey: str
    profiledefault: Any = None
    profiletype: type[object]

    @overload
    @classmethod
    def profile[P](cls: type[ProfileType[P]]) -> P: ...
    @overload
    @classmethod
    def profile[P](cls: type[ProfileType[P]], value: P) -> None: ...

    @classmethod
    def profile(cls, value = None):
        if value is None:
            default = cls.profiledefault if cls.profiledefault is not None else cls.profiletype()
            return _GetProfile(cls.profilekey, default, cls.profiletype)
        _SetProfile(cls.profilekey, value)

#   #-------------------------------------------------------#
#   #>>>>>>>>>>>>>>>>>>>  Base Profiles  <<<<<<<<<<<<<<<<<<<#
#   #-------------------------------------------------------#

class DictProfileType[K, V](Protocol):
    profiletype: type[dict[K, V]]

class metaDictProfile(type):
    def __setitem__[K, V](cls: type[DictProfileType[K, V]], key: K, value: V) -> None:
        cls.addItem(key, value)
    def __getitem__[K, V](cls: type[DictProfileType[K, V]], key: K) -> V:
        return cls.profile()[key]

    @classmethod
    def addItem(cls: type[Profiler], key, value) -> None:
        raise NotImplementedError(f"{cls.__name__} must implement addItem")

class BaseDictProfile(metaclass=metaDictProfile):
    profiletype = dict[Any, Any]

    @classmethod
    def addItem[K, V](cls: type[DictProfileType[K, V]], key: K, value: V) -> None:
        profile: dict = cls.profile()
        profile[key] = value
        cls.profile(profile)

#   #-------------------------------------------------------#
#   #>>>>>>>>>>>>>>>>>>>>>>  Profiles  <<<<<<<<<<<<<<<<<<<<<#
#   #-------------------------------------------------------#

@orderedDict
class RasterCreationOptionsProfiler(BaseDictProfile, Profiler):
    profilekey = "Raster_Creation_Options_Profiler"
    profiletype = dict[str, str]
    profiledefault = {
        "Default": "",
        "No Compression": "COMPRESS=NONE|BIGTIFF=IF_NEEDED",
        "Low Compression": "COMPRESS=PACKBITS",
        "High Compression": "COMPRESS=DEFLATE|PREDICTOR=2|ZLEVEL=9",
        "JPEG Compression": "COMPRESS=JPEG|JPEG_QUALITY=75"
    }


__all__ = [
    "RasterCreationOptionsProfiler"
]