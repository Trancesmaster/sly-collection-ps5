"""nid_lookup.py <nid hex> ...: find PS3 export names for NIDs (sha1(name + suffix)[:4], little-endian) among a
candidate list: every identifier in the toolkit's sources/databases plus a few hand-written sysutil names."""
import hashlib, re, struct, sys
from pathlib import Path

SUFFIX = bytes.fromhex('6759659904250490566427499489741A')
want = {int(a, 16) for a in sys.argv[1:]}
names = set()
for root in ['/root/if2/ps3recomp-fork']:
    for p in Path(root).rglob('*'):
        if p.suffix in ('.c', '.h', '.cpp', '.py', '.json', '.txt', '.toml') and p.is_file():
            try:
                names.update(re.findall(r'\b(?:cell|sys|_cell|sce)[A-Za-z0-9_]{3,60}\b', p.read_text(errors='ignore')))
            except Exception:
                pass
extra = '''cellVideoOutGetScreenSize cellVideoOutGetGamma cellVideoOutSetGamma cellVideoOutConvertCursorColor
cellAudioOutGetAvailableDeviceInfo cellAudioOutSetDeviceMode cellAudioInGetAvailableDeviceInfo cellAudioOutGetDeviceInfo2
cellVideoOutSetupDisplay cellVideoOutGetConvertCursorColorInfo cellVideoOutSetXVColor cellVideoOutSetCopyControl
cellAudioOutSetCopyControl cellAudioOutRegisterDevice cellAudioOutUnregisterDevice cellAudioInSetDeviceMode
cellAudioInRegisterDevice cellAudioInUnregisterDevice cellAudioInGetDeviceInfo cellVideoOutGetResolutionAvailability2
cellVideoOutRegisterCallback cellVideoOutUnregisterCallback cellAudioOutRegisterCallback cellAudioOutUnregisterCallback
cellSysutilGetBgmPlaybackStatus2 cellSysutilEnableBgmPlaybackEx cellSysutilDisableBgmPlaybackEx cellSysutilSetBgmPlaybackExtraParam
cellSysutilGetLicenseArea cellSysutilAvatarGetDataPath cellSysutilGameDataAssignVmc cellSysutilGameDataExit cellSysutilGameExit_I
cellSysutilGameReboot_I cellSysutilGamePowerOff_I cellSaveDataEnableOverlay cellSysutilEnableBgmPlayback cellSysutilDisableBgmPlayback
cellSysutilGetBgmPlaybackStatus cellSysutilPacketWrite cellSysutilPacketRead cellSysutilPacketBegin cellSysutilPacketEnd
cellSysCacheMount cellSysCacheClear cellSysutilGetSystemParamInt cellSysutilGetSystemParamString cellSysutilCheckCallback
cellSysutilRegisterCallback cellSysutilUnregisterCallback cellSysutilRegisterCallbackDispatcher cellSysutilUnregisterCallbackDispatcher
cellSysutilSetCallbackParamEx cellSysutilGetRenderingResolution cellVideoOutGetNumberOfDevice cellVideoOutGetDeviceInfo
cellAudioOutGetNumberOfDevice cellAudioOutGetSoundAvailability2 cellAudioOutGetSoundAvailability cellSysutilEnableBgmPlaybackEx
cellSysconfOpen cellSysconfAbort cellSysutilSharedMemoryAlloc cellSysutilSharedMemoryFree cellSysutil_GetSystemParamInt
cellVideoOutGetConfiguration cellVideoOutGetState cellVideoOutConfigure cellVideoOutGetResolution cellAudioOutConfigure
cellAudioOutGetState cellAudioOutGetConfiguration cellAudioOutGetDeviceInfo cellScreenShotEnable cellScreenShotDisable
cellScreenShotSetParameter cellScreenShotSetOverlayImage cellSysutilAvc2InitParam cellSysutilGetSystemParamInt'''
names.update(extra.split())
for n in sorted(names):
    v = struct.unpack('<I', hashlib.sha1(n.encode() + SUFFIX).digest()[:4])[0]
    if v in want:
        print(f'0x{v:08X} {n}')
print(f'({len(names)} candidates)')
