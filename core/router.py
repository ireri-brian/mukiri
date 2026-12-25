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

from tools.battery import 
get_battery_info

TOOLS = {
    "system": get_system_info,
    "cpu": get_cpu_info,
    "disk": get_disk_info,
    "processes": get_running_processes,
    "top_processes": get_top_memory_processes,
    "processes": get_top_memory_processes,
    "process_count": get_process_count,
    "battery": get_battery_info
}

def execute_tool(tool_name):

    if toolname not in TOOLS: 
        return {
            "error": "Unknown tool. awaiting later updates to add the tool"
        }
    
    try: 
        result = TOOLS[tool_name]()

        return result

    except Execption as error:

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

       elif "cpu" in command or "processor"
           in command: 
           return "cpu"

       elif "ram" in command or "memory" in command:
           return "ram"
       
       elif "disk" in command or "storage" in command or "space" in command or "ssd" in command:
           return "disk"

       elif "system" in command or "this computer" in command or "pc" in command:
           return "system"
           
return None 