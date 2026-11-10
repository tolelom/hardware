import cocotb
from cocotb.triggers import Timer

INPUTS = [0x11, 0x22, 0x44, 0x88]

@cocotb.test()
async def test_selects_each_input(dut):
    dut.d0.value = INPUTS[0]
    dut.d1.value = INPUTS[1]
    dut.d2.value = INPUTS[2]
    dut.d3.value = INPUTS[3]

    for sel in range(4):
        dut.sel.value = sel
        await Timer(1, unit="ns")
        assert dut.y.value == INPUTS[sel]
