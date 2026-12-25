from tools.system import (
    get_system_info,
    get_cpu_info,
    get_ram_info,
    get_disk_info
)

from tools.processes import (
    get_running_processes,
    get_top_memory_processes,
    get_process_count
)

from tools.battery import get_battery_info
from tools.fps import get_fps_info
from tools.network import get_network_info

TOOLS = {
    "system": get_system_info,
    "cpu": get_cpu_info,
    "ram": get_ram_info,
    "disk": get_disk_info,
    "processes": get_running_processes,
    "top_processes": get_top_memory_processes,
    "process_count": get_process_count,
    "battery": get_battery_info,
    "network": get_network_info,
    "fps": get_fps_info
}

def execute_tool(tool_name):

    if tool_name not in TOOLS: 
        return {
            "error": "Unknown tool. awaiting later updates to add the tool"
        }
    
    try: 
        result = TOOLS[tool_name]()

        return result

    except Exception as error:

        return {
            "error": str(error)
        }

def understand_command(command):

    command = command.lower()
    if "battery" in command:
        return "battery"

    elif "process" in command or "application" in command: 
        if "top" in command or "memory" in command:
            return "top_processes"
        return "processes"

    elif "cpu" in command or "processor" in command: 
        return "cpu"

    elif "ram" in command or "memory" in command:
        return "ram"
    
    elif "disk" in command or "storage" in command or "space" in command or "ssd" in command:
        return "disk"

    elif "system" in command or "this computer" in command or "pc" in command:
        return "system"

    elif "network" in command or "net" in command or "wifi" in command or "internet" in command:
        return "network"

    elif "fps" in command or "refresh" in command or "hz" in command:
        return "fps"

    return None 