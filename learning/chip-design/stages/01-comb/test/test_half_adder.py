import itertools
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_truth_table(dut):
    for a, b in itertools.product((0, 1), repeat=2):
        dut.a.value = a
        dut.b.value = b
        await Timer(1, unit="ns")

        assert dut.sum.value == (a + b) % 2
        assert dut.carry.value == (a + b) // 2

