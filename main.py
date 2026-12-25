import json 
import sys

from agent import MukiriAgent

def main():
    if "--cli" not in sys.argv:
        from terminal_ui import launch_crt
        position = "top" if "--top" in sys.argv else "bottom"
        launch_crt(position=position)
        return

    agent = MukiriAgent()

    print("\n============================")
    print("   MUKIRI LOCAL")
    print("   OFFLINE SYSTEM AGENT")

    print("\n============================")
    print("\nType 'help' for available commands")

    while True:
        try:
            command = input("\nSEMAJE >")
            if command.strip().lower() == "exit":
                print("\nUmenizima sindio, nita kushow mimi ni nani")
                break
            response = agent.process(command)
            print(
                json.dumps(
                    response,
                    indent=4,
                    default=str
                )
                if isinstance(response, (dict, list, tuple))
                else response
            )
        except KeyboardInterrupt:
            print("\nGODI BYE AM GOING ")
            break
        except Exception as error:
            print("\nAgent error:", error)

if __name__ == "__main__":

    main()