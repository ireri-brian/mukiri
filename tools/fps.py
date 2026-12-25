import ctypes
import shutil
import subprocess
import threading


class DEVMODEW(ctypes.Structure):
    _fields_ = [
        ("dmDeviceName", ctypes.c_wchar * 32),
        ("dmSpecVersion", ctypes.c_ushort),
        ("dmDriverVersion", ctypes.c_ushort),
        ("dmSize", ctypes.c_ushort),
        ("dmDriverExtra", ctypes.c_ushort),
        ("dmFields", ctypes.c_ulong),
        ("dmPositionX", ctypes.c_long),
        ("dmPositionY", ctypes.c_long),
        ("dmDisplayOrientation", ctypes.c_ulong),
        ("dmDisplayFixedOutput", ctypes.c_ulong),
        ("dmColor", ctypes.c_short),
        ("dmDuplex", ctypes.c_short),
        ("dmYResolution", ctypes.c_short),
        ("dmTTOption", ctypes.c_short),
        ("dmCollate", ctypes.c_short),
        ("dmFormName", ctypes.c_wchar * 32),
        ("dmLogPixels", ctypes.c_ushort),
        ("dmBitsPerPel", ctypes.c_ulong),
        ("dmPelsWidth", ctypes.c_ulong),
        ("dmPelsHeight", ctypes.c_ulong),
        ("dmDisplayFlags", ctypes.c_ulong),
        ("dmDisplayFrequency", ctypes.c_ulong),
        ("dmICMMethod", ctypes.c_ulong),
        ("dmICMIntent", ctypes.c_ulong),
        ("dmMediaType", ctypes.c_ulong),
        ("dmDitherType", ctypes.c_ulong),
        ("dmReserved1", ctypes.c_ulong),
        ("dmReserved2", ctypes.c_ulong),
        ("dmPanningWidth", ctypes.c_ulong),
        ("dmPanningHeight", ctypes.c_ulong),
    ]


def get_refresh_rate():
    """Returns the primary display refresh rate in Hz via Win32 EnumDisplaySettingsW."""
    try:
        ENUM_CURRENT_SETTINGS = -1
        mode = DEVMODEW()
        mode.dmSize = ctypes.sizeof(DEVMODEW)
        ok = ctypes.windll.user32.EnumDisplaySettingsW(None, ENUM_CURRENT_SETTINGS, ctypes.byref(mode))
        if ok and mode.dmDisplayFrequency > 0:
            return int(mode.dmDisplayFrequency)
    except Exception:
        pass
    return None


class FPSMonitor:
    """Reports real per-app FPS when PresentMon is installed; otherwise falls back to display Hz."""

    def __init__(self):
        self.presentmon_path = shutil.which("presentmon")
        self._live_fps = None
        self._lock = threading.Lock()
        self._started = False

    def _start_presentmon(self):
        if self._started or not self.presentmon_path:
            return
        self._started = True

        def _reader():
            try:
                proc = subprocess.Popen(
                    [
                        self.presentmon_path,
                        "-output_stdout",
                        "-stop_existing_session",
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                )
                header = None
                ms_idx = None
                for line in proc.stdout:
                    parts = [p.strip() for p in line.split(",")]
                    if header is None:
                        header = parts
                        for col in ("msBetweenPresents", "MsBetweenPresents"):
                            if col in header:
                                ms_idx = header.index(col)
                                break
                        continue
                    if ms_idx is not None and len(parts) > ms_idx:
                        try:
                            ms = float(parts[ms_idx])
                            if ms > 0:
                                with self._lock:
                                    self._live_fps = round(1000.0 / ms)
                        except ValueError:
                            pass
            except Exception:
                pass

        threading.Thread(target=_reader, daemon=True).start()

    def get_info(self):
        hz = get_refresh_rate()
        if self.presentmon_path:
            self._start_presentmon()
            with self._lock:
                fps = self._live_fps
            return {
                "fps": fps,
                "refresh_rate_hz": hz,
                "source": "presentmon",
                "display": f"{fps} FPS" if fps is not None else (f"{hz}Hz" if hz else "--"),
            }
        return {
            "fps": None,
            "refresh_rate_hz": hz,
            "source": "display_hz",
            "display": f"{hz}Hz" if hz else "--",
        }


_fps_monitor = FPSMonitor()


def get_fps_info():
    return _fps_monitor.get_info()
