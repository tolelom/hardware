"""전원 순서 동작 모델. 보호 IC(U4) FLT가 기동 중에는 승강압(U5)을 붙잡고, 어댑터가 빠지면 K1이 풀릴 때까지
U5가 VSYS를 붙잡는지 본다. U4·U5는 SPICE 모델이 없어 U4는 FET 스위치와 FLT 오픈 드레인 스위치로,
U5는 EN 비교기(히스테리시스 전류 포함)와 VIN_PROT 정전력 부하로 둔다. 결과는 회로 설계 15절.

    python3 devices/bass-effector/hardware/spice/power_sequence.py
"""
from __future__ import annotations

import itertools
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import gen_spice  # noqa: E402
import ngspice_run  # noqa: E402
from circuit import BLOCKS  # noqa: E402

OPERATING_VIN = (9.0 * 0.95, 18.0 * 1.05)
TEMPERATURES = (0.0, 70.0)
EN_UVLO = (1.20, 1.26)
EN_UVLO_HYSTERESIS = 0.01
EN_HYSTERESIS_CURRENT = 5e-6
BUCKBOOST_VIN_MIN = 3.0
VSYS_LOAD_WATTS = (3.3, 3.7)
CONVERTER_EFFICIENCY = 0.85
ELECTROLYTIC_TOLERANCE = 0.20
CERAMIC_TOLERANCE = 0.20
FLT_ON_OHMS = 85.0
EFUSE_ON_OHMS = 0.15
SUPERVISOR_FALLING_MIN = 0.387
K1_RELEASE_BUDGET = 0.0002 + 0.003 + 0.003
BULK_REFS = ("C7", "C37")
EN_CAPACITOR_REF = "C114"
UNPLUG_AT = 0.001
UNPLUG_WINDOW = 0.5
BOOT_WINDOW = 3.0
FLOATING_NODES = ("bb_vcc", "bb_boot1", "bb_boot2", "bb_sw1", "bb_sw2", "bb_comp", "bb_rc", "efuse_dvdt")


@dataclass(frozen=True)
class Corner:
    vin: float
    bulk_scale: float
    en_capacitor_scale: float
    input_watts: float
    en_threshold: float
    temperature: float


def unplug_corners() -> list[Corner]:
    bulk = (1 - ELECTROLYTIC_TOLERANCE, 1 + ELECTROLYTIC_TOLERANCE)
    en_capacitor = (1 - CERAMIC_TOLERANCE, 1 + CERAMIC_TOLERANCE)
    watts = tuple(w / CONVERTER_EFFICIENCY for w in VSYS_LOAD_WATTS)
    return [Corner(*values) for values in itertools.product(OPERATING_VIN, bulk, en_capacitor, watts, EN_UVLO,
                                                             TEMPERATURES)]


def supervisor_trip() -> float:
    top = _value("R45") * 0.99
    bottom = _value("R46") * 1.01
    return SUPERVISOR_FALLING_MIN * (top + bottom) / bottom


def startup_en(vin: float, temperature: float) -> float:
    lines = [f"Vprot vin_prot 0 {vin}", "Vfltc fltc 0 1", ".op", ".control", "run",
             "let en = v(bb_en)", "print en", ".endc"]
    return _run(lines, {}, temperature, min(EN_UVLO), ["en"])["en"]


def boot_delay(vin: float, en_threshold: float, en_capacitor_scale: float) -> float:
    lines = [f"Vprot vin_prot 0 {vin}", f"Vfltc fltc 0 PWL(0 1 {UNPLUG_AT} 1 {UNPLUG_AT + 1e-6} 0)",
             *_buckboost_lines(watts=0.0), f".tran 100u {BOOT_WINDOW}", ".control", "run",
             "meas tran t_on WHEN v(en_on)=0.5 RISE=1", ".endc"]
    result = _run(lines, {EN_CAPACITOR_REF: en_capacitor_scale}, max(TEMPERATURES), en_threshold, ["t_on"])
    return result["t_on"] - UNPLUG_AT


def unplug_margin(corner: Corner) -> float:
    lines = [f"Vadapter vin_jack 0 {corner.vin}", "Sfet vin_raw vin_prot fetc 0 swfet",
             f".model swfet sw vt=0.5 vh=0.1 ron={EFUSE_ON_OHMS} roff=1e9",
             f"Vfetc fetc 0 PWL(0 1 {UNPLUG_AT} 1 {UNPLUG_AT + 1e-6} 0)",
             f"Vfltc fltc 0 PWL(0 0 {UNPLUG_AT} 0 {UNPLUG_AT + 1e-6} 1)",
             *_buckboost_lines(corner.input_watts), f".tran 20u {UNPLUG_WINDOW}", ".control", "run",
             "wrdata trace.txt v(vin_prot) v(en_on)", ".endc"]
    scales = {ref: corner.bulk_scale for ref in BULK_REFS} | {EN_CAPACITOR_REF: corner.en_capacitor_scale}
    trace = _trace(lines, scales, corner.temperature, corner.en_threshold)
    return run_margin(trace, supervisor_trip())


def run_margin(trace: list[tuple[float, float, float]], trip: float) -> float:
    stop = next((t for t, _, en in trace if en < 0.5), trace[-1][0])
    tripped = [t for t, vin_prot, _ in trace if vin_prot <= trip and t <= stop]
    if not tripped:
        return -1.0
    return stop - tripped[0]


def _value(ref: str) -> float:
    return gen_spice.parse_value(next(p for b in BLOCKS for p in b.parts if p.ref == ref).value)


def _buckboost_lines(watts: float) -> list[str]:
    return ["Vone one 0 1", "Sen one en_on bb_en 0 swen", "Ren en_on 0 1k",
            f"Bhys 0 bb_en I={EN_HYSTERESIS_CURRENT}*v(en_on)",
            f"Bload vin_prot 0 I=(v(vin_prot) > {BUCKBOOST_VIN_MIN} ? {watts}/max(v(vin_prot), 1) : 0)*v(en_on)"]


def _bench(lines: list[str], temperature: float, en_threshold: float) -> str:
    return "\n".join([
        "* 전원 순서 동작 모델", ".include models.inc", ".include generated/block_A.cir",
        f".options temp={temperature}", "Vrtn efuse_rtn 0 0",
        *[f"Rdc_{name} {name} 0 1g" for name in FLOATING_NODES],
        "Sflt efuse_flt 0 fltc 0 swflt", f".model swflt sw vt=0.5 vh=0.1 ron={FLT_ON_OHMS} roff=1e12",
        f".model swen sw vt={en_threshold - EN_UVLO_HYSTERESIS / 2} vh={EN_UVLO_HYSTERESIS / 2} ron=1 roff=1e9",
        *lines, ".end"]) + "\n"


def _prepare(workdir: Path, scales: dict[str, float]) -> None:
    gen_spice.generate(workdir / "generated", scales)
    shutil.copy(HERE / "models.inc", workdir / "models.inc")


def _run(lines: list[str], scales: dict[str, float], temperature: float, en_threshold: float,
         expect: list[str]) -> dict[str, float]:
    with tempfile.TemporaryDirectory(dir=HERE) as directory:
        workdir = Path(directory)
        _prepare(workdir, scales)
        return ngspice_run.run_text(_bench(lines, temperature, en_threshold), workdir, expect)


def _trace(lines: list[str], scales: dict[str, float], temperature: float,
           en_threshold: float) -> list[tuple[float, float, float]]:
    with tempfile.TemporaryDirectory(dir=HERE) as directory:
        workdir = Path(directory)
        _prepare(workdir, scales)
        ngspice_run.run_text(_bench(lines, temperature, en_threshold), workdir)
        rows = (line.split() for line in (workdir / "trace.txt").read_text().splitlines() if line.strip())
        return [(float(row[0]), float(row[1]), float(row[3])) for row in rows]


def main() -> None:
    margins = [(unplug_margin(c), c) for c in unplug_corners()]
    worst, corner = min(margins, key=lambda item: item[0])
    print(f"감시 IC 문턱 하한 {supervisor_trip():.2f}V, K1 예산 {K1_RELEASE_BUDGET * 1e3:.1f}ms")
    print(f"뽑을 때 문턱 뒤 승강압 유지: 최소 {worst * 1e3:.1f}ms ({len(margins)}개 조합, 최악 {corner})")
    for vin in OPERATING_VIN:
        print(f"기동 중 EN, 입력 {vin:.2f}V 0°C: {startup_en(vin, min(TEMPERATURES)):.3f}V (문턱 하한 {min(EN_UVLO)}V)")
    for vin in OPERATING_VIN:
        delay = boot_delay(vin, max(EN_UVLO), 1 + CERAMIC_TOLERANCE)
        nominal = boot_delay(vin, 1.23, 1.0)
        print(f"FLT가 풀린 뒤 승강압 켜짐, 입력 {vin:.2f}V: 공칭 {nominal:.2f}s, 공차 끝 {delay:.2f}s")


if __name__ == "__main__":
    main()
