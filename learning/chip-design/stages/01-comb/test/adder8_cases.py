import random

from cocotb.triggers import Timer


async def check_one(dut, a: int, b: int, cin: int) -> None:
    dut.a.value = a
    dut.b.value = b
    dut.cin.value = cin
    await Timer(1, unit="ns")
    total = a + b + cin
    assert dut.sum.value == total & 0xFF
    assert dut.cout.value == total >> 8


async def check_adder8(dut) -> None:
    await check_one(dut, 0, 0, 0)
    await check_one(dut, 255, 1, 0)
    await check_one(dut, 255, 255, 1)
    await check_one(dut, 128, 128, 0)

    random.seed(0)
    for _ in range(1000):
        a = random.randint(0, 255)
        b = random.randint(0, 255)
        cin = random.randint(0, 1)
        await check_one(dut, a, b, cin)
