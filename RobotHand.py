from enum import IntEnum

from pymodbus.client import ModbusSerialClient
from pymodbus.exceptions import ModbusException

class HandError(RuntimeError):
    pass

class Register(IntEnum):
    THUMB_PITCH  = 0x0
    THUMB_YAW    = 0x1
    INDEX_PITCH  = 0x2
    MIDDLE_PITCH = 0x3
    RING_PITCH   = 0x4
    LITTLE_PITCH = 0x5
    THUMB_ROLL   = 0x6

class RobotHand07:
    
    def __init__(self,
                port,
                device_id):
        self.device_id = device_id

        l7_baudrate = 115200
        l7_timeout = .3

        self.client = client = ModbusSerialClient(
            port=port,
            baudrate=l7_baudrate,
            bytesize=8,
            parity="N",
            stopbits=1,
            timeout=l7_timeout,
        )

    def _write_reg(self, register: Register, value: int) -> None:
        try:
            wr = self.client.write_registers(address=int(register), values=[int(value)], device_id=self.device_id)
            if wr.isError():
                raise HandError(f"write_registers failed at 0x{int(register):X}: {wr}")
            return
        except (ModbusException, OSError, HandError) as e:
            last_exc = e
            print("write attempt failed (register=0x%X, val=%s): %s", int(register), value, e)

    def _read_reg(self, register: Register) -> int:
        try:
            rr = self.client.read_holding_registers(address=int(register), count=1, device_id=self.device_id)
            if rr.isError():
                raise HandError(f"read_holding_registers failed at 0x{int(register):X}: {rr}")
            return int(rr.registers[0])
        except (ModbusException, OSError, HandError, IndexError) as e:
            last_exc = e
            print("read attempt failed (register=0x%X): %s", int(register), e)
    
    def write_register(self, register: Register, value: int) -> None:
        """Set a single joint/axis by register enum or name string."""
        self._write_reg(register, value)

    def read_register(self, register: Register) -> int:
        """Set a single joint/axis by register enum or name string."""
        return self._read_reg(register)