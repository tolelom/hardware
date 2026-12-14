import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import circuit  # noqa: E402
import gen_spice  # noqa: E402
import pinmap  # noqa: E402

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
VSYS_LOAD_WATTS = 3.7
CONVERTER_EFFICIENCY = 0.85
ELECTROLYTIC_LOW = 0.8
K1_RELEASE_MAX = 0.003
RELEASE_MARGIN = 0.003
SENSE_FILTER_SECONDS = 0.0002
EFUSE_LIMIT_KOHM_AMPS = 12.0
EFUSE_LIMIT_SPREAD = 0.945
EFUSE_SLEW_CURRENT_MAX = 5.5e-6
EFUSE_SLEW_GAIN_MAX = 25.5



def part(ref: str) -> circuit.Part:
    for block in circuit.BLOCKS:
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


def all_parts() -> list[circuit.Part]:
    return [p for block in circuit.BLOCKS for p in block.parts]


def parts_on(net: str) -> list[circuit.Part]:
    return [p for p in all_parts() if net in p.nets.values()]


def input_bulk() -> float:
    return sum(gen_spice.parse_value(p.value) for p in all_parts()
               if p.name.startswith("C") and set(p.nets.values()) == {"VIN_PROT", "GND"})


def input_power() -> float:
    return VSYS_LOAD_WATTS / CONVERTER_EFFICIENCY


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

    def test_efuse_fault_path_blocks_reverse_polarity(self) -> None:
        # 보호 IC FLT는 역극성에서 음으로 끌릴 수 있다. FLT와 승강압 EN 사이 다이오드의 캐소드가 FLT 쪽이라
        # 음전압은 막고, EN에는 GND로 가는 다이오드가 없어 다이오드 누설이 켜짐 문턱을 올리지 않는다.
        # 깨지면: 역극성 어댑터에서 EN이 절대 최소 -0.3V 아래로 끌리거나, 더운 날 9V 어댑터로 승강압이 안 켜진다
        diode = [p for p in parts_on("EFUSE_FLT") if p.name.startswith("D")]
        self.assertEqual(len(diode), 1)
        self.assertEqual(diode[0].nets["1"], "EFUSE_FLT")
        series = [p for p in parts_on(diode[0].nets["2"]) if p is not diode[0]]
        self.assertEqual([set(p.nets.values()) for p in series], [{diode[0].nets["2"], "BB_EN"}])
        self.assertEqual([p.ref for p in parts_on("BB_EN") if p.name.startswith("D")], [])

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


class BoardTest(unittest.TestCase):
    def test_every_block_sits_on_a_board(self) -> None:
        for block in circuit.BLOCKS:
            with self.subTest(block=block.title):
                self.assertIn(block.board, (circuit.MAIN, circuit.CONTROL))

    def test_seed_socket_matches_pinmap(self) -> None:
        socket = next(p for p in all_parts() if p.ref == "J4")
        for function, pin in pinmap.PLATFORM.items():
            physical = str(pinmap.SEED3_PINS[pin].physical)
            with self.subTest(function=function):
                self.assertEqual(socket.nets[physical], pinmap.net(function))

    def test_board_link_nets_exist_on_both_boards(self) -> None:
        nets_by_board = {circuit.MAIN: set(), circuit.CONTROL: set()}
        for block in circuit.BLOCKS:
            for p in block.parts:
                if p.ref not in ("J20", "J21"):
                    nets_by_board[block.board] |= set(p.nets.values())
        for net in set(circuit.BOARD_LINK) - {"GND"}:
            with self.subTest(net=net):
                self.assertIn(net, nets_by_board[circuit.MAIN])
                self.assertIn(net, nets_by_board[circuit.CONTROL])

    def test_every_seed_signal_reaches_a_part(self) -> None:
        users: dict[str, int] = {}
        for p in all_parts():
            if p.ref not in ("J4", "J20", "J21"):
                for net in p.nets.values():
                    users[net] = users.get(net, 0) + 1
        for function in pinmap.PLATFORM:
            with self.subTest(function=function):
                self.assertGreater(users.get(pinmap.net(function), 0), 0)


class ControlsTest(unittest.TestCase):
    def test_encoder_inputs_avoid_output_only_pins(self) -> None:
        for p in all_parts():
            if p.name.startswith("MCP23017"):
                with self.subTest(ref=p.ref):
                    self.assertEqual(p.nets["8"], "NC")
                    self.assertEqual(p.nets["28"], "NC")


class AuxSupplyTest(unittest.TestCase):
    def test_buck_runs_continuous_and_filters_its_input(self) -> None:
        buck = part("U10")
        self.assertEqual(buck.value, "TPS562208")
        vin = buck.nets["3"]
        self.assertNotEqual(vin, "VSYS")
        filters = [p for p in all_parts() if p.name == "FerriteBead" and set(p.nets.values()) == {"VSYS", vin}]
        self.assertEqual(len(filters), 1)
        bulk = [p for p in all_parts() if p.name.startswith("C") and vin in p.nets.values()
                and gen_spice.parse_value(p.value) >= 10e-6 * 0.999]
        self.assertTrue(bulk)


class MidiTest(unittest.TestCase):
    def test_midi_out_short_does_not_load_seed_rail(self) -> None:
        source = part("R42")
        self.assertNotIn("SEED_3V3D", source.nets.values())


class ExpInputTest(unittest.TestCase):
    def test_exp_detects_unplugged_for_pedals_up_to_250k(self) -> None:
        ring = gen_spice.parse_value(part("R50").value)
        tip = gen_spice.parse_value(part("R51").value)
        source = ring * tip / (ring + tip)
        for pedal in (10e3, 25e3, 50e3, 100e3, 250e3):
            with self.subTest(pedal=pedal):
                worst = pedal * 1.2
                self.assertLess(worst / (worst + source), circuit.EXP_UNPLUGGED_THRESHOLD - 0.005)

    def test_output_cable_in_exp_jack_keeps_adc_pins_in_rating(self) -> None:
        output_peak = 0.7746 * 10 ** (18.5 / 20) * math.sqrt(2)
        rail_max = 3.4
        clamp_forward_max = 0.45
        clamp_rated_current = 1e-3
        pin_max = 4.0
        negative_injection_max = 5e-3
        for jack_net, function in (("EXP_TIP", "EXP_ADC"), ("EXP_RING", "EXP_RING_ADC")):
            adc_net = pinmap.net(function)
            with self.subTest(adc=adc_net):
                series = [p for p in parts_on(adc_net) if p.name == "R" and jack_net in p.nets.values()]
                clamps = [p for p in parts_on(adc_net) if p.name == "D"
                          and p.nets == {"1": "SEED_3V3A", "2": adc_net}]
                self.assertEqual(len(series), 1)
                self.assertEqual(len(clamps), 1)
                resistance = gen_spice.parse_value(series[0].value)
                self.assertLessEqual((output_peak - rail_max) / resistance, clamp_rated_current)
                self.assertLess(rail_max + clamp_forward_max, pin_max)
                self.assertLessEqual(output_peak / resistance, negative_injection_max)

    def test_exp_jack_reads_both_tip_and_ring(self) -> None:
        # EXP 잭은 익스프레션 페달과 2버튼 풋스위치(팁–슬리브 1번, 링–슬리브 2번)를 둘 다 받는다.
        # 풋스위치 2번을 읽으려면 링도 ADC 핀에 닿아야 한다
        jack = part("J12")
        for pin, function in (("T", "EXP_ADC"), ("R", "EXP_RING_ADC")):
            with self.subTest(pin=pin):
                net = jack.nets[pin]
                path = [p for p in all_parts() if p.name == "R" and net in p.nets.values()
                        and pinmap.net(function) in p.nets.values()]
                self.assertTrue(path, f"{net}에서 {pinmap.net(function)}로 가는 직렬 저항이 없다")


class HoldupTest(unittest.TestCase):
    def test_bulk_holds_vsys_long_enough_to_release_k1(self) -> None:
        # 어댑터를 뽑으면 감시 IC가 문턱(편차 끝 하한)을 지난 뒤 승강압이 멈추기 전에
        # 입력 필터 + K1 릴리즈 최대 3ms + 여유 3ms가 끝나야 한다. 전해는 -20%, 승강압 입력은 정전력으로 본다.
        # 깨지면: 어댑터가 빠질 때 K1이 풀리기 전에 Seed3가 꺼져 앰프로 팝이 나간다
        trip = supervisor_trip(high=False)
        stop = buckboost_stop(high=True)
        bulk = input_bulk() * ELECTROLYTIC_LOW
        seconds = bulk * (trip ** 2 - stop ** 2) / (2 * input_power())
        budget = SENSE_FILTER_SECONDS + K1_RELEASE_MAX + RELEASE_MARGIN
        self.assertGreaterEqual(seconds, budget, f"벌크 {bulk * 1e6:.0f}µF, {seconds * 1e3:.1f}ms")

    def test_efuse_limit_covers_inrush_and_converter_load(self) -> None:
        # 승강압은 보호 IC 파워굿 뒤에 켜지므로 벌크 충전 전류와 부하 전류가 겹치지 않는다.
        # 둘 다 따로 전류 제한 아래여야 한다. 벌크는 전해 +20%로 본다.
        # 깨지면: 전원을 꽂을 때마다 보호 IC가 전류 제한·재시도를 반복해 켜지지 않는다
        limit = EFUSE_LIMIT_KOHM_AMPS / (value("R34") / 1e3) * EFUSE_LIMIT_SPREAD
        slew = EFUSE_SLEW_CURRENT_MAX * EFUSE_SLEW_GAIN_MAX / value("C13")
        inrush = input_bulk() * (2 - ELECTROLYTIC_LOW) * slew
        load = input_power() / OPERATE_MIN
        self.assertGreater(limit, max(inrush, load), f"제한 {limit:.2f}A, 돌입 {inrush:.2f}A, 부하 {load:.2f}A")


if __name__ == "__main__":
    unittest.main()
