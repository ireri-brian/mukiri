import json 

from agent import MukiriAgent

def main():
    agent = MukiriAgent()

print ("\n============================")
  print("\nHEHA   WAHIOOO")
  print(" HEHA MONITORING SYSTEM")
print ("\nType 'help' for the available commands. ")

while True:
    try 

    command = input("\SEMAJE >")
    if command.strip().lower() == "exit":
        print("\nUmenizima sindio, nita kushow mimi ni nani")

        break
    response = agent.process(command)
         print( json.dumps(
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

        print("\nAgent error":, error)

if __name__ == "__main__":

    main()