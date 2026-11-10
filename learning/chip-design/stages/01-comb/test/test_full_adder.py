import itertools
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_truth_table(dut):
    for a, b, cin in itertools.product((0, 1), repeat=3):
        dut.a.value = a
        dut.b.value = b
        dut.cin.value = cin
        await Timer(1, unit="ns")

        assert dut.sum.value == (a + b + cin) % 2
        assert dut.cout.value == (a + b + cin) // 2

