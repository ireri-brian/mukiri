from core.router import(
    understand_command,
    execute_tool
)

from core.analyzer import analyze_system

from tools.monitor import take_snapshot 

from memory.database import (
    initialize_database,
    save_snapshot,
    save_log,
    get_history
)

class MukiriAgent:
    def __init__(self):
        initialize_database()

        self.name = "MUKIRI"

        print(f"{self.name} NIKO ONLINE SASA")

    def process(self, command):

        command = command.strip().lower()
          
          if not command: 
             return "please give me a command to execute"

          if command in ["help", "commands"]:
            return """ 
            AVAILABLE COMMANDS

                System - computer information
                cpu     - cpu information
                ram     - ram usage information
                disk    -- used/avialble storage information
                processes- Running applications eating in your ram
                top      - other processes taking ram alongside chrome
                battery  - battery information
                health   - battery information
                monitor  - start constant monitoring
                history  - previous system readings
                help     - what you did just now , show commands
                exit     - hibernate mukiri
            """

           elif command == "health":

             data = take_snapshot()

             save_snapshot(data)

             result = analyze_system(data)

             save_log(command, result)

             return result
           
           elif command == "monitor"
                 from tools.monitor import monitor_system

                  readings = monitor_system(
                    duration=30
                    interval=1
                  )

                 for reading in readings: 
                    save_snapshot(reading)

                 return {
                    "message": "Monitoring completed"
                    "readings": len(readings)
                 }
           
           elif command == "history": 
               return get_history(10)
           
           elif command == "top":
               result = execute_tool("top_processes")

           else: 
            tool = understand_command(command)
               
               if tool is None:
                     return "Pia wewe uko na maswali mingi hio sijui joo"

                     result = execute_tool(tool)

           save_log(command, result)

return result

