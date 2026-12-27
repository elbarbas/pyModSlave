"""Application-shaped slave/block fixture helper."""

from modbus_tk.modbus import Slave, Databank
from modbus_tk import defines


def make_slave(slave_id=1, size=100):
    s = Slave(slave_id)
    # application block mapping: 0 coils, 1 discrete inputs, 3 input regs, 4 holding regs
    s.add_block("coils", defines.COILS, 0, size)
    s.add_block("discrete", defines.DISCRETE_INPUTS, 100, size)
    s.add_block("input", defines.ANALOG_INPUTS, 200, size)
    s.add_block("holding", defines.HOLDING_REGISTERS, 300, size)
    return s


def make_databank(slave_ids=(1,), size=100):
    db = Databank()
    for sid in slave_ids:
        slave = db.add_slave(sid)
        slave.add_block("coils", defines.COILS, 0, size)
        slave.add_block("discrete", defines.DISCRETE_INPUTS, 100, size)
        slave.add_block("input", defines.ANALOG_INPUTS, 200, size)
        slave.add_block("holding", defines.HOLDING_REGISTERS, 300, size)
    return db
