import time

import psutil


def format_bytes(num_bytes):
    value = max(0.0, float(num_bytes))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0 or unit == "TB":
            if unit == "B":
                return f"{value:.0f} {unit}"
            return f"{value:.1f} {unit}"
        value /= 1024.0


def format_bytes_per_sec(bytes_per_sec):
    return f"{format_bytes(bytes_per_sec)}/s"


class NetworkMonitor:
    """Computes live download/upload byte rates from psutil network counters."""

    def __init__(self):
        self._last = None  # (timestamp, bytes_recv, bytes_sent)

    def sample(self, now=None):
        if now is None:
            now = time.monotonic()

        counters = psutil.net_io_counters()
        if counters is None:
            return {
                "available": False,
                "down_Bps": 0.0,
                "up_Bps": 0.0,
                "down": "0 B/s",
                "up": "0 B/s"
            }

        recv = counters.bytes_recv
        sent = counters.bytes_sent

        if self._last is None:
            self._last = (now, recv, sent)
            return {
                "available": True,
                "down_Bps": 0.0,
                "up_Bps": 0.0,
                "down": format_bytes_per_sec(0),
                "up": format_bytes_per_sec(0),
                "total_down": format_bytes(recv),
                "total_up": format_bytes(sent),
                "total_down_mb": round(recv / (1024 ** 2), 2),
                "total_up_mb": round(sent / (1024 ** 2), 2)
            }

        last_t, last_recv, last_sent = self._last
        elapsed = now - last_t
        self._last = (now, recv, sent)

        if elapsed <= 0:
            down_bps = 0.0
            up_bps = 0.0
        else:
            down_bps = max(0.0, (recv - last_recv) / elapsed)
            up_bps = max(0.0, (sent - last_sent) / elapsed)

        return {
            "available": True,
            "down_Bps": round(down_bps, 1),
            "up_Bps": round(up_bps, 1),
            "down": format_bytes_per_sec(down_bps),
            "up": format_bytes_per_sec(up_bps),
            "total_down": format_bytes(recv),
            "total_up": format_bytes(sent),
            "total_down_mb": round(recv / (1024 ** 2), 2),
            "total_up_mb": round(sent / (1024 ** 2), 2)
        }


_monitor = NetworkMonitor()


def get_network_info():
    return _monitor.sample()
