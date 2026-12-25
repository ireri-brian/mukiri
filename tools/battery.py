import time
from datetime import datetime, timedelta

import psutil


class BatteryGradientEstimator:
    """Estimates remaining battery time from the discharge gradient over the last 5%."""

    def __init__(self, target_drop=5.0):
        self.target_drop = float(target_drop)
        self.samples = []  # list of (timestamp, percent)

    def update(self, percent, plugged_in, now=None):
        if now is None:
            now = time.time()

        if plugged_in:
            self.samples.clear()
            return None

        if self.samples and percent > self.samples[-1][1]:
            # Battery went up (was charged), reset tracking
            self.samples.clear()

        if not self.samples or percent != self.samples[-1][1]:
            self.samples.append((now, float(percent)))

        # Trim samples older than the last 5% window, keeping one anchor >= target_drop higher
        while len(self.samples) >= 2 and (self.samples[1][1] - percent) >= self.target_drop:
            self.samples.pop(0)

        oldest_t, oldest_p = self.samples[0]
        drop = oldest_p - percent
        elapsed = now - oldest_t

        if drop < self.target_drop or elapsed <= 0:
            return None

        rate_per_sec = drop / elapsed
        if rate_per_sec <= 0:
            return None

        return percent / rate_per_sec


_gradient_estimator = BatteryGradientEstimator(target_drop=5.0)


def format_shutdown_time(seconds_remaining):
    if seconds_remaining is None or seconds_remaining < 0:
        return "--:--"
    eta = datetime.now() + timedelta(seconds=int(seconds_remaining))
    return eta.strftime("%H:%M")


def get_battery_info():
    battery = psutil.sensors_battery()

    if battery is None :
        return {
            "available": False,
            "message": "buda buy betta uwache mchezo , dont change the message please"
        }

    gradient_secs = _gradient_estimator.update(battery.percent, battery.power_plugged)

    return {
        "available": True,
        "percentage": battery.percent,
        "plugged_in": battery.power_plugged,
        "seconds_remaining": battery.secsleft,
        "gradient_seconds_remaining": round(gradient_secs) if gradient_secs is not None else None,
        "predicted_shutdown": None if battery.power_plugged else format_shutdown_time(battery.secsleft),
        "gradient_shutdown": None if battery.power_plugged else format_shutdown_time(gradient_secs)
    }
