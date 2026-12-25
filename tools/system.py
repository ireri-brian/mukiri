import platform
import psutil
import socket
from datetime import datetime

def get_system_info():
    memory = psutil.virtual_memory()

    disk = psutil.disk_usage("C:\\")

    return {
        "computer": socket.gethostname(),

        "os": platform.system(),

        "os_version": platform.version(),

        "processor": platform.processor(),

        "cpu_cores": psutil.cpu_count(),

        "cpu_usage": psutil.cpu_percent(interval=1),

        "ram_total_gb": round(memory.total / (1024 ** 3), 2),

        "ram_used_gb": round(memory.used / (1024 ** 3), 2),

        "ram_percent": memory.percent,

        "disk_total_gb": round(disk.total / (1024 ** 3), 2),

        "disk_free_gb": round(disk.free / (1024 ** 3), 2),

        "disk_percent": disk.percent,

        "timestamp": datetime.now().isoformat()

    }

def get_cpu_info():
    return {
        "physical_cores": psutil.cpu_count(logical=False),

        "logical_cores": psutil.cpu_count(logical=True),

        "usage": psutil.cpu_percent(interval=1),

        "frequency": psutil.cpu_freq().current if psutil.cpu_freq() else None 
    }

def get_ram_info():

    ram = psutil.virtual_memory()

    return {
        "total_gb": round(ram.total / 1024**3, 2),
        "available_gb": round(ram.available / 1024**3, 2),
        "used_gb": round(ram.used / 1024**3, 2),
        "used_percent": ram.percent
    }

def get_disk_info():

    results =[]

    for partition in psutil.disk_partitions():

        try: 
            usage = psutil.disk_usage(partition.mountpoint)

            results.append ({
                "drive": partition.device,
                "total_gb": round(usage.total / 1024**3, 2),
                "free_gb": round(usage.free / 1024**3, 2),
                "used_percent": usage.percent 
            })
    
        except PermissionError:
            continue

    return results
