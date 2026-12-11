import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import gen_schematic as gs  # noqa: E402
import gen_spice  # noqa: E402

OPERATE_MIN = 9.0 * 0.95
OPERATE_MAX = 18.0 * 1.05
INPUT_SURVIVE_MAX = 30.0
EFUSE_ABS_MAX = 62.0
EFUSE_UVLO_RISING = (1.175, 1.225)
EFUSE_OVP_RISING = (1.17, 1.225)
EFUSE_OVP_FALLING = (1.085, 1.125)
TVS_BREAKDOWN_MIN = {"SMBJ33CA": 36.7}
TVS_CLAMP_MAX = {"SMBJ33CA": 53.3}
BUCKBOOST_VREF = (1.188, 1.212)
BUCKBOOST_EN_REF = (1.20, 1.26)
BUCKBOOST_EN_HYSTERESIS = (4.4e-6, 5.6e-6)
BUCKBOOST_EN_MAX = 20.0
BUCKBOOST_DROPOUT_MAX = 4.5
VSYS_DESIGN = 10.5
VSYS_TOLERANCE = 0.02
LT1054_LOSS_OHMS_MAX = 0.55 / 0.010
LT1054_INPUT_MAX = 15.0
INVERTER_TRANSISTOR_VCE_SAT = 0.2
RAIL_CURRENT = 0.006
OPAMP_HEADROOM = 0.25
OUTPUT_SWING_MARGIN = 0.2
PREAMP_BASS_MAX_DBU = 18.3
CODEC_FULL_SCALE_VRMS = 1.0
CODEC_INPUT_OHMS = (4e3, 5e3, 6e3)
K1_COIL_VOLTS = 9.0
K1_COIL_OHMS = 9.0 / 0.0155
FLYBACK_ZENER_MAX = 15.0 * 1.05
DIODE_DROP = 0.7
Q4_VCE_MAX = 40.0
SEED_ADC_MAX = 3.3
SUPERVISOR_FALLING = (0.387, 0.400)
SUPERVISOR_RISING = (0.396, 0.404)
SUPERVISOR_VDD_MAX = 18.0
SUPERVISOR_INPUT_MAX = 6.5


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
    return EFUSE_OVP_RISING[high] * divider_gain(["R13", "R14"], ["R15"], high)


def efuse_overvoltage_recovery(high: bool) -> float:
    return EFUSE_OVP_FALLING[high] * divider_gain(["R13", "R14"], ["R15"], high)


def efuse_undervoltage(high: bool) -> float:
    return EFUSE_UVLO_RISING[high] * divider_gain(["R13"], ["R14", "R15"], high)


def supervisor_trip(high: bool) -> float:
    return SUPERVISOR_FALLING[high] * divider_gain(["R45"], ["R46"], high)


def supervisor_rearm(high: bool) -> float:
    return SUPERVISOR_RISING[high] * divider_gain(["R45"], ["R46"], high)


def vsys(high: bool) -> float:
    return BUCKBOOST_VREF[high] * divider_gain(["R35"], ["R36"], high)


def buckboost_start(high: bool) -> float:
    return BUCKBOOST_EN_REF[high] * divider_gain(["R37"], ["R38"], high)


def buckboost_stop(high: bool) -> float:
    return buckboost_start(high) - BUCKBOOST_EN_HYSTERESIS[not high] * value("R37")


def worst_positive_rail() -> float:
    return vsys(high=False) - value("R16") * RAIL_CURRENT


def worst_negative_rail() -> float:
    base_current = (vsys(high=False) - DIODE_DROP) / value("R48")
    inverter_loss = LT1054_LOSS_OHMS_MAX * (RAIL_CURRENT + base_current)
    return vsys(high=False) - inverter_loss - INVERTER_TRANSISTOR_VCE_SAT - value("R11") * RAIL_CURRENT


def worst_swing() -> float:
    return min(worst_positive_rail(), worst_negative_rail()) - OPAMP_HEADROOM


def preamp_peak() -> float:
    return math.sqrt(2) * 0.7746 * 10 ** (PREAMP_BASS_MAX_DBU / 20)


def pad_ratio(codec: float) -> float:
    bottom = parallel(value("R5"), codec)
    return bottom / (value("R4") + bottom)


def output_gain() -> float:
    return 1 + value("R7") / value("R8")


def parts_on(net: str) -> list[gs.Part]:
    return [p for block in gs.BLOCKS for p in block.parts if net in p.nets.values()]


class InputProtectionTest(unittest.TestCase):
    def test_efuse_passes_whole_operating_range(self) -> None:
        # 보호 IC가 9V(-5%)~18V(+5%) 어댑터를 문턱 편차 끝에서도 통과시킨다.
        # 깨지면: 처진 9V 어댑터나 18V 어댑터에서 페달이 안 켜진다
        self.assertLess(efuse_undervoltage(high=True), OPERATE_MIN)
        self.assertGreater(efuse_overvoltage(high=False), OPERATE_MAX)

    def test_overvoltage_cutoff_releases_inside_operating_range(self) -> None:
        # 꽂는 순간 링잉으로 과전압 차단이 걸려도, 복귀 문턱이 동작 상한보다 높아 어댑터 전압에서 다시 켜진다.
        # 깨지면: 18V 어댑터를 꽂을 때 한 번 걸리면 뽑을 때까지 꺼진 채로 남는다
        self.assertGreater(efuse_overvoltage_recovery(high=False), OPERATE_MAX)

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

    def test_tvs_stays_off_at_survive_limit_and_clamps_below_efuse_rating(self) -> None:
        # 입력 TVS가 ±30V에서는 도통하지 않고, 서지에서는 보호 IC 절대 최대 62V 아래로 묶는다.
        # 깨지면: 24V 어댑터에서 TVS가 타거나, 꽂는 순간 링잉이 보호 IC를 넘는다
        tvs = part("D15").value
        self.assertGreater(TVS_BREAKDOWN_MIN[tvs], INPUT_SURVIVE_MAX)
        self.assertLess(TVS_CLAMP_MAX[tvs], EFUSE_ABS_MAX)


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

    def test_efuse_power_good_holds_buckboost_off(self) -> None:
        # 보호 IC FLT가 낮은 동안(기동 중·고장) 과전압 차단 직전 입력에서도 승강압 EN이 UVLO 문턱 아래다.
        # 깨지면: 보호 IC가 출력을 올리는 중에 승강압이 부하를 끌어 보호 IC가 기동 발열로 꺼진다
        bottom = parallel(value("R38"), value("R47"))
        en_pin = efuse_overvoltage(high=True) * bottom / (value("R37") + bottom)
        self.assertLess(en_pin, BUCKBOOST_EN_REF[0])

    def test_buckboost_runs_down_far_enough_for_holdup(self) -> None:
        # 어댑터가 빠진 뒤 승강압이 벌크를 4.5V 아래까지 끌어 쓴다. 차단 유지 시간 계산의 바닥이다.
        # 깨지면: 벌크 에너지를 다 못 쓰고 꺼져 K1이 풀리기 전에 Seed3가 죽는다
        self.assertLessEqual(buckboost_stop(high=True), BUCKBOOST_DROPOUT_MAX)


class AnalogRailTest(unittest.TestCase):
    def test_both_rails_swing_preamp_bass_peak_at_worst_case(self) -> None:
        # 내부 전압 하한, LT1054 최대 손실, 그림 30 트랜지스터 포화 전압에서도 ± 레일이
        # 18V 프리앰프 베이스 최대(+18.3dBu)를 안 자른다.
        # 깨지면: 액티브 베이스를 세게 치면 입력 버퍼에서 찌그러진다
        self.assertGreaterEqual(worst_swing(), preamp_peak(),
                                f"+{worst_positive_rail():.2f}V / -{worst_negative_rail():.2f}V")

    def test_inverter_input_stays_in_recommended_range(self) -> None:
        # VSYS 편차 끝이 LT1054 권장 입력 15V 아래다.
        # 깨지면: 음전원 IC가 정격 밖에서 돈다
        self.assertLess(vsys(high=True), LT1054_INPUT_MAX)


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
        # 코덱 출력 최대(1Vrms)를 키운 꼭대기가 최악 레일의 스윙 한계에서 0.2V 넘게 떨어져 있다.
        # 깨지면: 디지털 최대 근처에서 출력단이 아날로그로 찌그러진다
        peak = math.sqrt(2) * CODEC_FULL_SCALE_VRMS * output_gain()
        self.assertLessEqual(peak + OUTPUT_SWING_MARGIN, worst_swing(), f"꼭대기 {peak:.2f}V")

    def test_output_stage_reaches_preamp_bass_max(self) -> None:
        # 코덱 출력 최대에서 출력 잭이 입력 상한(+18.3dBu)까지 나온다.
        # 깨지면: 액티브 베이스를 세게 칠 때 드라이 신호가 입력보다 작게 나가거나 디지털에서 잘린다
        self.assertGreaterEqual(dbu(CODEC_FULL_SCALE_VRMS * output_gain()), PREAMP_BASS_MAX_DBU)


class RelayDriveTest(unittest.TestCase):
    def test_k1_coil_sees_rated_voltage(self) -> None:
        # VSYS 편차 끝에서도 K1 코일 전압이 정격 9V의 ±5%(데이터시트 권장) 안이다.
        # 깨지면: 코일이 과열되거나 접점이 확실히 붙지 않는다
        for high in (False, True):
            with self.subTest(high=high):
                coil = vsys(high) * K1_COIL_OHMS / (K1_COIL_OHMS + value("R33"))
                self.assertLess(abs(coil / K1_COIL_VOLTS - 1), 0.05, f"{coil:.2f}V")

    def test_fast_release_clamp_stays_under_q4_rating(self) -> None:
        # K1을 빨리 놓으려고 플라이백에 제너를 직렬로 넣어도, 끄는 순간 Q4 컬렉터가 정격 40V 아래다.
        # 깨지면: 릴레이를 끌 때마다 구동 트랜지스터가 항복한다
        collector = vsys(high=True) + FLYBACK_ZENER_MAX + DIODE_DROP
        self.assertLess(collector, Q4_VCE_MAX)

    def test_flyback_zener_faces_flyback_diode(self) -> None:
        # 제너는 플라이백 다이오드와 애노드끼리 마주 보고 캐소드가 Q4 컬렉터에 있어, 끌 때 역방향 15V로 코일 전압을 받는다.
        # 깨지면: 제너가 순방향으로만 도통해 K1이 다이오드만 둘 때처럼 늦게 풀리고, 어댑터를 뽑을 때 앰프로 팝이 나간다
        self.assertEqual(part("D17").nets["2"], part("D4").nets["2"])
        self.assertEqual(part("D17").nets["1"], part("Q4").nets["3"])


class PowerFailSupervisorTest(unittest.TestCase):
    def test_supervisor_rearms_inside_operating_range(self) -> None:
        # 감시 문턱의 복귀 쪽이 편차 끝에서도 처진 9V 어댑터보다 낮다.
        # 깨지면: 9V 어댑터에서 K1이 아예 안 붙어 이펙트를 켤 수 없다
        self.assertLess(supervisor_rearm(high=True), OPERATE_MIN)

    def test_supervisor_trips_before_buckboost_stops(self) -> None:
        # 감시 문턱이 편차 끝에서도 승강압이 멈추는 전압보다 위다.
        # 깨지면: 어댑터가 빠질 때 VSYS가 먼저 무너지고 감시가 늦게 K1을 놓는다
        self.assertGreater(supervisor_trip(high=False), buckboost_stop(high=True))

    def test_supervisor_pins_stay_in_rating(self) -> None:
        # 감시 IC VDD(VSYS)가 18V 아래이고, 입력 핀이 견딤 상한 30V에서도 6.5V 아래다.
        # 깨지면: 감시 IC가 상해 K1 해제가 펌웨어에만 남는다
        self.assertLess(vsys(high=True), SUPERVISOR_VDD_MAX)
        sense = INPUT_SURVIVE_MAX * value("R46") / (value("R45") + value("R46"))
        self.assertLess(sense, SUPERVISOR_INPUT_MAX)

    def test_supervisor_drives_k1_base(self) -> None:
        # 감시 IC 출력이 K1 구동 트랜지스터 베이스에 붙어 있다.
        # 깨지면: 전원 감시가 K1을 놓지 못한다
        self.assertEqual(part("U6").nets["1"], part("Q4").nets["2"])


class SupplyMonitorTest(unittest.TestCase):
    def test_vmon_stays_inside_adc_range_up_to_survive_max(self) -> None:
        # 입력이 견딤 상한 30V까지 올라가도 VMON이 Seed3 ADC 범위(3.3V)를 넘지 않는다.
        # 깨지면: 24V 어댑터를 꽂으면 Seed3 ADC 핀이 상한다
        ratio = value("R20") / (value("R19") + value("R20"))
        self.assertLessEqual(INPUT_SURVIVE_MAX * ratio, SEED_ADC_MAX)


if __name__ == "__main__":
    unittest.main()
