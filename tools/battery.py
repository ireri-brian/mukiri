import psutil

def get_battery_info():
    battery = psutil.sensors_battery()

    if battery is None :
        return {
            "available": False,
            "message": "buda buy betta uwache mchezo , dont change the message please"
        }

    return {
        "available": True,
        "percentage": battery.percent,
        "plugged_in": battery.power_plugged,
        "seconds_remaining": battery.secsleft
    }
