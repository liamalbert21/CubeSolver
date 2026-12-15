from transmit import Transmit

import serial
import sys
from enum import StrEnum

# Entry point metadata
class ProgramArgs:
    COUNT = 2

    class Index:
        COM_TYPE = 1
        PORT = 2

    class ComType(StrEnum):
        AUTO = "AUTO"
        MANUAL = "MANUAL"


def main():
    assert len(sys.argv) >= 1 + ProgramArgs.COUNT, \
        "Must pass port communication specifier (manual/auto) and port identifier (e.g. COM0)"

    target: serial.Serial
    try:
        target = serial.Serial(
            port=sys.argv[ProgramArgs.Index.PORT],
            baudrate=115200,
        )
    except serial.SerialException as e:
        print(f"ERROR: Failed to open port\nInfo: {e}")
        return

    if not target.is_open:
        target.open()

    com_type = sys.argv[ProgramArgs.Index.COM_TYPE].upper()

    match (com_type):
        case ProgramArgs.ComType.MANUAL:
            Transmit.manual(target)
        case ProgramArgs.ComType.AUTO:
            Transmit.auto(target)
        case _:
            raise NotImplementedError("ERROR: Invalid communication specifier (manual/auto)")


if __name__ == "__main__":
    main()