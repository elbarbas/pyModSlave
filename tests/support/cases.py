"""FC contract table."""

import modbus_tk.defines as defines
from modbus_tk.modbus import Slave

SUPPORTED_FCS = [1, 2, 3, 4, 5, 6, 7, 15, 16, 22, 23]
UNSUPPORTED_FCS = [8, 17, 20, 43]


def assert_contract():
    s = Slave(1)
    assert set(s._fn_code_map.keys()) == set(SUPPORTED_FCS)
    assert set(SUPPORTED_FCS) == {defines.READ_COILS, defines.READ_DISCRETE_INPUTS,
        defines.READ_HOLDING_REGISTERS, defines.READ_INPUT_REGISTERS,
        defines.WRITE_SINGLE_COIL, defines.WRITE_SINGLE_REGISTER,
        defines.READ_EXCEPTION_STATUS, defines.WRITE_MULTIPLE_COILS,
        defines.WRITE_MULTIPLE_REGISTERS, defines.MASK_WRITE_REGISTER,
        defines.READ_WRITE_MULTIPLE_REGISTERS}
