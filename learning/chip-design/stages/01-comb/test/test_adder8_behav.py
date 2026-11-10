import cocotb
from adder8_cases import check_adder8


@cocotb.test()
async def test_adder8(dut):
    await check_adder8(dut)
