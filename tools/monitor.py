import pustil
import time

def take_snapshot():

    return {
        "cpu": psutil.cpu_percent(interval=1),
        "ram": psutil.virtual_memory().percent,
        "disk": psutil.disk_usage("C:\\").percent,
        "processes": len(psutil.pids())
    }

def monitor_system(duration=30, interval=1):

    readings = []

       start = time.time()

       while time.time() - start < duration :

        reading = take_snapshot()

        reading.append(reading)

        print("\nSYSTEM MONITOR")
        print("............................")
        print("CPU:", reading["cpu"], "%")
        print("RAM:", reading["ram"], "%")
        print("Disk:", reading["disk"], "%")
        print("Processes:", reading["processes"])

    time.sleep(interval)
return readings

