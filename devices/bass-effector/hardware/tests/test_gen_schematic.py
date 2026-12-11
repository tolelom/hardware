import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import gen_schematic as gs  # noqa: E402
import gen_spice  # noqa: E402

OPERATE_MIN = 8.0
OPERATE_MAX = 20.0
INPUT_SURVIVE_MAX = 30.0
EFUSE_REF = (1.17, 1.225)
BUCKBOOST_VREF = (1.188, 1.212)
BUCKBOOST_EN_REF = (1.20, 1.26)
BUCKBOOST_EN_HYSTERESIS = (4.4e-6, 5.6e-6)
BUCKBOOST_EN_MAX = 20.0
BUCKBOOST_DROPOUT_MAX = 4.5
VSYS_DESIGN = 10.5
VSYS_TOLERANCE = 0.02
LT1054_DROP_MAX = 0.55
SCHOTTKY_DROP = 0.3
RAIL_CURRENT = 0.006
OPAMP_HEADROOM = 0.25
PREAMP_BASS_MAX_DBU = 18.3
CODEC_FULL_SCALE_VRMS = 1.0
CODEC_INPUT_OHMS = (4e3, 5e3, 6e3)
K1_COIL_VOLTS = 9.0
K1_COIL_OHMS = 9.0 / 0.0155
SEED_ADC_MAX = 3.3


def part(ref: str) -> gs.Part:
    for block in gs.BLOCKS:
        for candidate in block.parts:
            if candidate.ref == ref:
                return candidate
    raise KeyError(ref)


def value(ref: str) -> float:
    return gen_spice.parse_value(part(ref).value)


def tolerance(ref: str) -> float:
    for token in part(ref).value.split()[1:]:
        if token.endswith("%"):
            return float(token[:-1]) / 100
    return 0.01


def rating(ref: str) -> float:
    for token in part(ref).value.split()[1:]:
        if token.endswith("V"):
            return float(token[:-1])
    raise ValueError(f"{ref}에 정격 전압이 없다")


def parallel(a: float, b: float) -> float:
    return a * b / (a + b)


def dbu(vrms: float) -> float:
    return 20 * math.log10(vrms / 0.7746)


def divider_gain(top_refs: list[str], bottom_refs: list[str], high: bool) -> float:
    sign = 1 if high else -1
    top = sum(value(r) * (1 + sign * tolerance(r)) for r in top_refs)
    bottom = sum(value(r) * (1 - sign * tolerance(r)) for r in bottom_refs)
    return (top + bottom) / bottom


def efuse_overvoltage(high: bool) -> float:
    return EFUSE_REF[high] * divider_gain(["R13", "R14"], ["R15"], high)


def efuse_undervoltage(high: bool) -> float:
    return EFUSE_REF[high] * divider_gain(["R13"], ["R14", "R15"], high)


def vsys(high: bool) -> float:
    return BUCKBOOST_VREF[high] * divider_gain(["R35"], ["R36"], high)


def buckboost_start(high: bool) -> float:
    return BUCKBOOST_EN_REF[high] * divider_gain(["R37"], ["R38"], high)


def buckboost_stop(high: bool) -> float:
    return buckboost_start(high) - BUCKBOOST_EN_HYSTERESIS[not high] * value("R37")


def worst_rail() -> float:
    return 2 * vsys(high=False) - LT1054_DROP_MAX - 2 * SCHOTTKY_DROP - value("R16") * RAIL_CURRENT


def pad_ratio(codec: float) -> float:
    bottom = parallel(value("R5"), codec)
    return bottom / (value("R4") + bottom)


def output_gain() -> float:
    return 1 + value("R7") / value("R8")


def parts_on(net: str) -> list[gs.Part]:
    return [p for block in gs.BLOCKS for p in block.parts if net in p.nets.values()]


class InputProtectionTest(unittest.TestCase):
    def test_efuse_passes_whole_operating_range(self) -> None:
        # 보호 IC가 8~20V 어댑터를 문턱 편차 끝에서도 통과시킨다.
        # 깨지면: 처진 9V 어댑터나 18V 어댑터에서 페달이 안 켜진다
        self.assertLessEqual(efuse_undervoltage(high=True), OPERATE_MIN)
        self.assertGreater(efuse_overvoltage(high=False), OPERATE_MAX)

    def test_efuse_cuts_before_protected_parts_exceed_rating(self) -> None:
        # 과전압 차단 문턱이 편차 끝에서도 VIN_PROT의 모든 커패시터 정격과 승강압 EN 핀 한계 아래다.
        # 깨지면: 24V 어댑터를 꽂으면 벌크나 승강압 IC가 상한다
        cutoff = efuse_overvoltage(high=True)
        for capacitor in [p for p in parts_on("VIN_PROT") if p.name.startswith("C")]:
            with self.subTest(ref=capacitor.ref):
                self.assertLess(cutoff, rating(capacitor.ref))
        en_ratio = value("R38") / (value("R37") + value("R38"))
        en_pin = cutoff * en_ratio + BUCKBOOST_EN_HYSTERESIS[1] * parallel(value("R37"), value("R38"))
        self.assertLess(en_pin, BUCKBOOST_EN_MAX)


class InternalSupplyTest(unittest.TestCase):
    def test_vsys_stays_inside_design_band(self) -> None:
        # 귀환 분압과 기준 전압 편차 끝에서도 VSYS가 설계값 10.5V의 ±2% 안이다.
        # 깨지면: 레일·패드·릴레이 코일 계산이 전부 틀어진다
        for high in (False, True):
            with self.subTest(high=high):
                self.assertLess(abs(vsys(high) / VSYS_DESIGN - 1), VSYS_TOLERANCE, f"{vsys(high):.3f}V")

    def test_buckboost_starts_inside_operating_range(self) -> None:
        # 승강압이 최저 입력 8V보다 낮은 전압에서 켜진다.
        # 깨지면: 8V 어댑터에서 VSYS가 안 나온다
        self.assertLess(buckboost_start(high=True), OPERATE_MIN)

    def test_buckboost_runs_down_far_enough_for_holdup(self) -> None:
        # 어댑터가 빠진 뒤 승강압이 벌크를 4.5V 아래까지 끌어 쓴다. 차단 유지 시간 계산의 바닥이다.
        # 깨지면: 벌크 에너지를 다 못 쓰고 꺼져 K1이 풀리기 전에 Seed3가 죽는다
        self.assertLessEqual(buckboost_stop(high=True), BUCKBOOST_DROPOUT_MAX)


class AnalogRailTest(unittest.TestCase):
    def test_rail_swings_preamp_bass_peak_at_worst_case(self) -> None:
        # 내부 전압 하한과 LT1054 최대 손실에서도 버퍼가 18V 프리앰프 베이스 최대(+18.3dBu)를 안 자른다.
        # 깨지면: 액티브 베이스를 세게 치면 입력 버퍼에서 찌그러진다
        peak = math.sqrt(2) * 0.7746 * 10 ** (PREAMP_BASS_MAX_DBU / 20)
        self.assertGreaterEqual(worst_rail() / 2 - OPAMP_HEADROOM, peak, f"레일 {worst_rail():.2f}V")


class PadTest(unittest.TestCase):
    def test_pad_maps_preamp_bass_max_to_codec_full_scale(self) -> None:
        # 코덱 입력 저항이 4~6k로 흩어져도 패드가 +18.3dBu를 코덱 1Vrms 안에 넣고, 1dB 넘게 낭비하지 않는다.
        # 깨지면: 액티브 베이스가 코덱에서 디지털 클립되거나, 패시브 베이스가 쓸데없이 잡음 바닥에 가까워진다
        for codec in CODEC_INPUT_OHMS:
            with self.subTest(codec=codec):
                full_scale = dbu(CODEC_FULL_SCALE_VRMS / pad_ratio(codec))
                self.assertGreaterEqual(full_scale, PREAMP_BASS_MAX_DBU)
                self.assertLess(full_scale, PREAMP_BASS_MAX_DBU + 1.0)


class OutputStageTest(unittest.TestCase):
    def test_output_stage_restores_bypass_level(self) -> None:
        # 패드에서 깎은 만큼 출력단이 되돌려 이펙트를 켜고 꺼도 음량이 같다.
        # 깨지면: 풋스위치를 밟을 때마다 음량이 튄다
        net = 20 * math.log10(output_gain() * pad_ratio(5e3))
        self.assertLess(abs(net), 0.3, f"{net:+.2f}dB")

    def test_output_stage_fits_rail_at_codec_full_scale(self) -> None:
        # 코덱 출력 최대(1Vrms)를 키운 꼭대기가 최악 레일 안에 든다.
        # 깨지면: 디지털 최대 근처에서 출력단이 아날로그로 찌그러진다
        peak = math.sqrt(2) * CODEC_FULL_SCALE_VRMS * output_gain()
        self.assertLessEqual(peak, worst_rail() / 2 - OPAMP_HEADROOM, f"꼭대기 {peak:.2f}V")


class RelayDriveTest(unittest.TestCase):
    def test_k1_coil_sees_rated_voltage(self) -> None:
        # VSYS 편차 끝에서도 K1 코일 전압이 정격 9V의 ±5%(데이터시트 권장) 안이다.
        # 깨지면: 코일이 과열되거나 접점이 확실히 붙지 않는다
        for high in (False, True):
            with self.subTest(high=high):
                coil = vsys(high) * K1_COIL_OHMS / (K1_COIL_OHMS + value("R33"))
                self.assertLess(abs(coil / K1_COIL_VOLTS - 1), 0.05, f"{coil:.2f}V")


class SupplyMonitorTest(unittest.TestCase):
    def test_vmon_stays_inside_adc_range_up_to_survive_max(self) -> None:
        # 입력이 견딤 상한 30V까지 올라가도 VMON이 Seed3 ADC 범위(3.3V)를 넘지 않는다.
        # 깨지면: 24V 어댑터를 꽂으면 Seed3 ADC 핀이 상한다
        ratio = value("R20") / (value("R19") + value("R20"))
        self.assertLessEqual(INPUT_SURVIVE_MAX * ratio, SEED_ADC_MAX)


if __name__ == "__main__":
    unittest.main()
