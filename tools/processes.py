import psutil

def get_running_processes():

    processes = []

    for process in psutil.process_iter( [ "pid", "name", "memory_percent", "cpu_percent"]):

        try: 
            processes.append(process.info)
               except (psutil.NoSuchProcess,psutil.AccessDenied):
                continue
    return processes

def get_top_memory_processes(limit=30):

    processes = get_running_processes()

    processes.sort(
        key=lamda item:
        item.get("memory_percent") or 0,
            reverse=True
    )

    return processes[:limit]

def get_process_count():

    return len(psutil.pids())
    