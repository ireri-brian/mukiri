import psutil
import time

def take_snapshot(interval=1):

    return {
        "cpu": round(psutil.cpu_percent(interval=interval), 1),
        "ram": round(psutil.virtual_memory().percent, 1),
        "disk": round(psutil.disk_usage("C:\\").percent, 1),
        "processes": len(psutil.pids())
    }

def monitor_system(duration=None, interval=1, callback=None, stop_event=None):

    readings = []

    start = time.time()

    try:
        while True:
            if duration is not None and time.time() - start >= duration:
                break
            if stop_event is not None and stop_event.is_set():
                break

            reading = take_snapshot()

            readings.append(reading)

            if callback is not None:
                callback(reading)
            else:
                print("\nSYSTEM MONITOR")
                print("............................")
                print("CPU:", reading["cpu"], "%")
                print("RAM:", reading["ram"], "%")
                print("Disk:", reading["disk"], "%")
                print("Processes:", reading["processes"])

            if stop_event is not None:
                if stop_event.wait(interval):
                    break
            else:
                time.sleep(interval)
    except KeyboardInterrupt:
        pass

    return readings

