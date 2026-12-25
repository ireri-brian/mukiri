from config import(
    RAM_WARNING,
    CPU_WARNING,
    DISK_WARNING
)

def analyze_system(data):

    warnings = []

    if data ["cpu"] >= CPU_WARNING:

        warnings.append(
            "EEIII CPU USAGE VERY HIGH KIJANA"
        )

    if data ["ram"] >= RAM_WARNING:

        warnings.append(
            "EEIII RAM USAGE VERY HIGH KIJANA NUNUA RAM INGINE BOIS"
        )

    if data ["disk"] >= DISK_WARNING:

        warnings.append(
            "NUNUA 1 GB SSD BRO IT AINT THAT EXPENSIVE"
        )
     
    if not warnings:

        return {
            "status": "IKO BANGO BIE ",
            "warnings": [],
            "message": "kitu ina feel fine thankyou ,,,,eeee"
        }

    return {
        "status": "WARNING",
        "warning": warnings,
        "message": "tebu punguza matumizi ya lapi boys"
    }

