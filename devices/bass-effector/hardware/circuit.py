"""베이스 멀티 이펙터 회로 정의. 부품 값과 결선의 기준이다. 값 근거는 devices/bass-effector/docs/schematic.md.

BLOCKS를 gen_schematic.py가 회로도와 넷리스트로, gen_spice.py가 SPICE 넷리스트로 옮긴다.
Block.board가 부품이 놓이는 기판이다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import pinmap

MAIN = "메인"
CONTROL = "조작부"
# EXP ADC 값이 전체 눈금의 이 비율 이상이면 펌웨어가 페달이 빠졌다고 본다
EXP_UNPLUGGED_THRESHOLD = 0.98
N = pinmap.net


@dataclass
class Part:
    ref: str
    lib: str
    name: str
    value: str
    nets: dict[str, str]          # 핀 번호 -> 넷 이름. "NC"는 미접속
    unit: int = 1
    note: str = ""
    footprint: str = ""


@dataclass
class Block:
    title: str
    parts: list[Part] = field(default_factory=list)
    board: str = MAIN


def _seed_socket() -> Part:
    nets = {str(n): "NC" for n in range(1, 41)}
    nets.update({"16": "SEED_AUDIO_IN1", "18": "SEED_AUDIO_OUT1", "19": "SEED_AUDIO_OUT2",
                 "20": "GND", "21": "SEED_3V3A", "38": "SEED_3V3D", "39": "SEED_VIN", "40": "GND"})
    for function, name in pinmap.PLATFORM.items():
        nets[str(pinmap.SEED3_PINS[name].physical)] = pinmap.net(function)
    return Part("J4", "Connector_Generic", "Conn_01x40", "Daisy Seed3 2x20 소켓", nets,
                note="핀 번호는 Seed3 데이터시트 v2.1.0 표 2 물리 핀. 배정은 pinmap.PLATFORM. "
                     "17 Audio In 2, D9·D29·D30은 비움. 38 3V3D는 MIDI 회로 전원")


# 2×10 헤더 핀 1~20의 넷. 메인 J20과 조작부 J21이 같은 순서로 잇는다
BOARD_LINK = [
    "VSYS", "GND", "3V3_AUX", "GND",
    N("SPI1_SCK"), N("SPI1_MOSI"), N("SPI1_NSS"), N("DISPLAY_DC"), N("DISPLAY_RST"), N("DISPLAY_BL_PWM"),
    N("I2C1_SCL"), N("I2C1_SDA"), N("MCP_INT_A"), N("MCP_INT_B"),
    N("FS1"), N("FS2"), N("FS3"), N("LED1"), N("LED2"), N("LED3"),
]


def _link(ref: str, note: str) -> Part:
    return Part(ref, "Connector_Generic", "Conn_02x10_Odd_Even", "2x10 2.54mm",
                {str(i + 1): net for i, net in enumerate(BOARD_LINK)}, note=note)


def _exp_block() -> Block:
    return Block("N. EXP 입력, 익스프레션 페달과 2버튼 풋스위치 겸용 (설계서 6.5절)", [
        Part("J12", "Connector_Audio", "AudioJack3", "EXP 6.35mm TRS", {"T": "EXP_TIP", "R": "EXP_RING", "S": "GND"},
             note="팁 와이퍼, 링 기준, 슬리브 GND"),
        Part("R50", "Device", "R", "10k", {"1": "SEED_3V3A", "2": "EXP_RING"},
             note="링 기준 직렬. 꽂힌 페달의 최대값을 R/(R+10k)로 낮춰 뺀 상태(전체 눈금)와 구분한다. "
                  "R51과 병렬 9.09k라 10k 페달 52.4%, 100k 91.7%, 250k 96.5%, 250k +20% 97.1%(문턱 98%)"),
        Part("R51", "Device", "R", "100k", {"1": "SEED_3V3A", "2": "EXP_TIP"},
             note="팁 풀업. 뺐을 때 ADC가 전체 눈금 = 꽂힘 감지"),
        Part("R52", "Device", "R", "10k", {"1": "EXP_TIP", "2": N("EXP_ADC")},
             note="ADC 직렬. OUT 케이블(피크 ±9.2V)을 잘못 꽂아도 D18 전류 0.6mA, 음 주입 -0.92mA(핀 한계 -5mA)"),
        Part("D18", "Device", "D", "1N5711", {"1": "SEED_3V3A", "2": N("EXP_ADC")},
             note="양 클램프. STM32 핀은 양 주입 불가, 4.0V 최대. 3V3A 3.4V + VF 최대 0.41V(1mA) = 3.81V"),
        Part("C50", "Device", "C", "100n", {"1": N("EXP_ADC"), "2": "GND"}, note="R52와 160Hz"),
        Part("R59", "Device", "R", "10k", {"1": "EXP_RING", "2": N("EXP_RING_ADC")},
             note="링 감지 ADC 직렬. 2버튼 풋스위치(팁–슬리브 1번, 링–슬리브 2번, Boss FS-6 방식)의 2번을 읽는다. "
                  "링 전압으로 꽂힌 것을 구분: 익스프레션 페달이면 R/(R+10k)로 일정(10k 50%, 250k 96%), "
                  "풋스위치면 떼면 100%·밟으면 0%, 아무것도 없으면 100%"),
        Part("D19", "Device", "D", "1N5711", {"1": "SEED_3V3A", "2": N("EXP_RING_ADC")}, note="양 클램프. D18과 같다"),
        Part("C53", "Device", "C", "100n", {"1": N("EXP_RING_ADC"), "2": "GND"}, note="R59와 160Hz"),
    ])


def _sd_block() -> Block:
    pull = [("R54", "SDMMC1_CMD"), ("R55", "SDMMC1_D0"), ("R56", "SDMMC1_D1"), ("R57", "SDMMC1_D2"), ("R58", "SDMMC1_D3")]
    return Block("O. microSD (설계서 6.5절, SDMMC1 4비트)", [
        Part("J13", "Connector", "Micro_SD_Card", "microSD 푸시푸시 소켓", {
            "1": N("SDMMC1_D2"), "2": N("SDMMC1_D3"), "3": N("SDMMC1_CMD"), "4": "3V3_AUX",
            "5": "SD_CLK", "6": "GND", "7": N("SDMMC1_D0"), "8": N("SDMMC1_D1"), "9": "GND"},
            note="SD 물리 계층 규격: CMD·DAT 풀업 필요, CLK는 풀업 없음"),
        Part("R53", "Device", "R", "33R", {"1": N("SDMMC1_CK"), "2": "SD_CLK"}, note="CLK 직렬. 반사 완화"),
    ] + [Part(ref, "Device", "R", "47k", {"1": "3V3_AUX", "2": N(function)}, note="풀업") for ref, function in pull] + [
        Part("C51", "Device", "C", "100n", {"1": "3V3_AUX", "2": "GND"}, note="소켓 VDD 가까이"),
        Part("C52", "Device", "C", "10u", {"1": "3V3_AUX", "2": "GND"}, note="삽입 순간 돌입 전류"),
    ])


def _stereo_block() -> Block:
    dnp = "DNP(자리만). "
    return Block("P. 출력 잭과 스테레오 출력 자리 (설계서 6.5절). 값은 블록 E와 같다", [
        Part("J2", "Connector_Audio", "AudioJack3", "OUT 6.35mm TRS", {"T": "OUT_TIP", "R": "OUT2_TIP", "S": "GND"},
             note="링 = 스테레오 자리. 모노 TS 플러그는 링을 GND에 붙이므로 R70 100Ω이 단락 전류를 막는다"),
        Part("C70", "Device", "C", "1u 필름", {"1": "SEED_AUDIO_OUT2", "2": "OUT2_IN"}, note=dnp + "C3와 같음"),
        Part("R71", "Device", "R", "100k", {"1": "OUT2_IN", "2": "GND"}, note=dnp + "R6와 같음"),
        Part("U3", "Amplifier_Operational", "TL072", "OPA2992", {"3": "OUT2_IN", "2": "OUT2_FB", "1": "U3A_OUT"},
             unit=1, note=dnp + "U1B와 같음"),
        Part("U3", "Amplifier_Operational", "TL072", "OPA2992", {"5": "GND", "6": "U3B_OUT", "7": "U3B_OUT"},
             unit=2, note=dnp + "안 쓰는 반쪽. 버퍼로 GND에 묶는다"),
        Part("U3", "Amplifier_Operational", "TL072", "OPA2992", {"8": "VPOS", "4": "VNEG"}, unit=3, note=dnp + "전원 ±10V"),
        Part("R72", "Device", "R", "54.9k", {"1": "U3A_OUT", "2": "OUT2_FB"}, note=dnp + "R7과 같음"),
        Part("R73", "Device", "R", "10k", {"1": "OUT2_FB", "2": "GND"}, note=dnp + "R8과 같음"),
        Part("R70", "Device", "R", "100R", {"1": "U3A_OUT", "2": "OUT2_R"}, note=dnp + "R9와 같음"),
        Part("C72", "Device", "C", "10u 50V 무극성", {"1": "OUT2_R", "2": "OUT2_TIP"}, note=dnp + "C5와 같음. 바이패스 때도 링은 K1을 거치지 않는다"),
        Part("R74", "Device", "R", "10k", {"1": "OUT2_TIP", "2": "GND"}, note=dnp + "R10과 같음"),
    ])


def _midi_block() -> Block:
    return Block("M. MIDI IN·OUT, TRS 타입 A 3.5mm (설계서 6.5절, MMA CA-033·RP-054)", [
        Part("J10", "Connector_Audio", "AudioJack3", "MIDI IN 3.5mm TRS",
             {"T": "MIDI_IN_SINK", "R": "MIDI_IN_SRC", "S": "NC"},
             note="RP-054: 팁 = DIN 5(싱크), 링 = DIN 4(소스), 슬리브 = DIN 2(실드). 수신 쪽 실드는 접지하지 않는다"),
        Part("R40", "Device", "R", "220R", {"1": "MIDI_IN_SRC", "2": "OPTO_A"}, note="CA-033 그림 2 RB"),
        Part("D30", "Device", "D", "1N4148", {"1": "OPTO_A", "2": "MIDI_IN_SINK"},
             note="CA-033 그림 2 D1(1N914). LED 역병렬, 역전압 보호"),
        Part("U11", "Isolator", "H11L1", "H11L1", {
            "1": "OPTO_A", "2": "MIDI_IN_SINK", "3": "NC", "4": N("USART1_RX"), "5": "GND", "6": "SEED_3V3D"},
            note="H11L1M 데이터시트: VCC 3~15V, IF(on) 최대 1.6mA. 1 애노드, 2 캐소드, 4 출력(오픈 컬렉터), 5 GND, 6 VCC. "
                 "Daisy Pod Rev5와 같은 계열"),
        Part("R41", "Device", "R", "270R", {"1": "SEED_3V3D", "2": N("USART1_RX")},
             note="출력 풀업. Daisy Pod Rev5 R64와 같은 값"),
        Part("C40", "Device", "C", "100n", {"1": "SEED_3V3D", "2": "GND"}, note="U11 핀 6 가까이"),
        Part("J11", "Connector_Audio", "AudioJack3", "MIDI OUT 3.5mm TRS",
             {"T": "MIDI_OUT_SINK", "R": "MIDI_OUT_SRC", "S": "GND"}, note="RP-054. 송신 쪽 실드는 접지"),
        Part("R42", "Device", "R", "33R 0.5W", {"1": "3V3_AUX", "2": "MIDI_OUT_SRC"},
             note="CA-033 그림 1 RA, 3.3V ±5% 값. TS 플러그가 링을 GND에 붙이면 100mA(0.33W)가 흐르므로 "
                  "Seed3 3V3D가 아니라 2A 보조 레일에서 받는다"),
        Part("R43", "Device", "R", "10R", {"1": N("USART1_TX"), "2": "MIDI_OUT_SINK"},
             note="CA-033 그림 1 RC, 3.3V ±5% 값"),
    ])


def _aux_supply_block() -> Block:
    return Block("L. 보조 3.3V 강압 (설계서 5절·6.5절, TPS562208, 데이터시트 SLVSD91D 7.2절)", [
        Part("FB3", "Device", "FerriteBead", "600R@100MHz 1A", {"1": "VSYS", "2": "BUCK_VIN"},
             note="입력 파이 필터. 강압기 입력 리플과 백라이트 PWM 전류가 VSYS를 타고 메인 기판 아날로그단으로 가지 않게 한다"),
        Part("C36", "Device", "C_Polarized", "47u 25V", {"1": "VSYS", "2": "GND"}, note="파이 필터 J21 쪽"),
        Part("U10", "Regulator_Switching", "TPS562200", "TPS562208", {
            "1": "GND", "2": "BUCK_SW", "3": "BUCK_VIN", "4": "BUCK_FB", "5": "BUCK_EN", "6": "BUCK_BST"},
            note="VIN 4.5~17V, 2A, 580kHz, 강제 연속 모드(FCCM). 경부하에서도 주파수가 오디오 대역으로 내려가지 않는다. "
                 "TPS562201과 핀 호환, 같은 데이터시트(SLVSD91D). 심볼은 핀 배치가 같은 TPS562200"),
        Part("C30", "Device", "C", "10u 25V", {"1": "BUCK_VIN", "2": "GND"}, note="입력. 7.2.2.4절: 10µF 이상, 최대 VIN 이상 정격"),
        Part("C31", "Device", "C", "100n 25V", {"1": "BUCK_VIN", "2": "GND"}, note="U10 핀 3 바로 옆"),
        Part("R80", "Device", "R", "100k", {"1": "BUCK_VIN", "2": "BUCK_EN"}, note="EN을 VIN 쪽으로. EN 절대 최대 19V"),
        Part("C32", "Device", "C", "100n", {"1": "BUCK_BST", "2": "BUCK_SW"}, note="부트스트랩. 7.2.2.5절"),
        Part("L10", "Device", "L", "3.3u", {"1": "BUCK_SW", "2": "3V3_BUCK"}, note="표 7-2: 3.3V 출력 3.3µH(최대 4.7µH). 포화 3A 이상"),
        Part("C33", "Device", "C", "22u 10V", {"1": "3V3_BUCK", "2": "GND"}, note="출력. 표 7-2 20~68µF"),
        Part("C34", "Device", "C", "22u 10V", {"1": "3V3_BUCK", "2": "GND"}, note="출력. C33과 합 44µF"),
        Part("R81", "Device", "R", "33.2k 1%", {"1": "3V3_BUCK", "2": "BUCK_FB"}, note="표 7-2 R1. 0.768 × (1 + 33.2/10) = 3.32V"),
        Part("R82", "Device", "R", "10k 1%", {"1": "BUCK_FB", "2": "GND"}, note="표 7-2 R2"),
        Part("FB2", "Device", "FerriteBead", "600R@100MHz 1A", {"1": "3V3_BUCK", "2": "3V3_AUX"},
             note="스위칭 잡음을 조작부 안에 가둔다. 정격 1A 이상"),
        Part("C35", "Device", "C", "10u 10V", {"1": "3V3_AUX", "2": "GND"}, note="페라이트 뒤"),
        Part("PF7", "power", "PWR_FLAG", "PWR_FLAG", {"1": "3V3_AUX"}),
        Part("PF8", "power", "PWR_FLAG", "PWR_FLAG", {"1": "BUCK_VIN"}),
    ], CONTROL)


def _display_block() -> Block:
    return Block("K. 화면 Orient AFK320480A0-3.5INTH-ANO (설계서 4절, 모듈 데이터시트 V01 2절·도면)", [
        Part("J22", "Connector_Generic", "Conn_01x08", "화면 모듈 신호 헤더 2.54mm 8핀", {
            "1": "GND", "2": "3V3_AUX", "3": N("SPI1_SCK"), "4": N("SPI1_MOSI"), "5": N("DISPLAY_RST"),
            "6": N("DISPLAY_DC"), "7": N("SPI1_NSS"), "8": "DISPLAY_BLK"},
            note="데이터시트 2절: 1 GND, 2 VDD(2.5~3.6V), 3 SCL, 4 SDA, 5 RST, 6 DC, 7 CS, 8 BLK. 4선 SPI 전용. "
                 "도면 V01: 모듈 기판 아래 변 1~8, 2.54mm"),
        Part("J23", "Connector_Generic", "Conn_01x08", "화면 모듈 지지 헤더 2.54mm 8핀",
             {str(n): "NC" for n in range(1, 9)},
             note="모듈 9~16핀(위 변, 모두 NC). 기구 지지용. 장착 구멍 4개는 중심 간격 80.44 × 60.66mm"),
        Part("R60", "Device", "R", "100R", {"1": N("DISPLAY_BL_PWM"), "2": "DISPLAY_BLK"},
             note="BLK 직렬. BLK는 모듈 기판 위 승압 LED 구동기의 제어 입력이다(도면 V01: 헤더 전원은 VDD 3.3V뿐, LED는 "
                  "6직렬 2병렬 17.1~19.8V). 극성·풀업·허용 PWM 주파수는 실물 확인"),
        Part("R61", "Device", "R", "100k", {"1": "DISPLAY_BLK", "2": "GND"}, note="부팅 중 백라이트 꺼짐"),
        Part("C60", "Device", "C", "10u 10V", {"1": "3V3_AUX", "2": "GND"},
             note="백라이트 LED 6직렬 2병렬, VF 19.2V 40mA. 3.3V 쪽 약 0.27A(승압 효율 85% 가정)"),
        Part("C61", "Device", "C", "100n", {"1": "3V3_AUX", "2": "GND"}, note="J22 핀 2 가까이"),
    ], CONTROL)


ENCODERS = ["ENC1", "ENC2", "ENC3", "ENC4", "ENC5", "ENC6", "NAV"]
# (확장기, 첫 GPIO 핀 번호): A, B, 누름이 연속 세 핀. GPA7(28)·GPB7(8)은 출력 전용이라 쓰지 않는다
ENCODER_PINS = [("U20", 21), ("U20", 24), ("U20", 1), ("U20", 4), ("U21", 21), ("U21", 24), ("U21", 1)]


def _expander(ref: str, address_a0: str, interrupt: str, reset_pull: str, decoupling: str) -> list[Part]:
    nets = {str(n): "NC" for n in range(1, 29)}
    nets.update({"9": "3V3_AUX", "10": "GND", "12": N("I2C1_SCL"), "13": N("I2C1_SDA"),
                 "15": address_a0, "16": "GND", "17": "GND", "18": f"{ref}_RESET", "20": interrupt})
    for name, (owner, first) in zip(ENCODERS, ENCODER_PINS):
        if owner == ref:
            nets.update({str(first): f"{name}_A", str(first + 1): f"{name}_B", str(first + 2): f"{name}_SW"})
    address = "0x21" if address_a0 == "3V3_AUX" else "0x20"
    return [
        Part(ref, "Interface_Expansion", "MCP23017_SO", "MCP23017-E/SO", nets,
             note=f"I2C {address}. 데이터시트 DS20001952C 표 2-1 핀. INTA에 두 포트를 묶는다(IOCON.MIRROR). "
                  "누름 입력은 내부 풀업(GPPU)"),
        Part(reset_pull, "Device", "R", "10k", {"1": "3V3_AUX", "2": f"{ref}_RESET"}, note="RESET 풀업"),
        Part(decoupling, "Device", "C", "100n", {"1": "3V3_AUX", "2": "GND"}, note=f"{ref} 핀 9 가까이"),
    ]


def _encoder(index: int, name: str) -> list[Part]:
    resistor = 100 + index * 4
    capacitor = 100 + index * 2
    parts = [Part(f"SW{20 + index}", "Device", "RotaryEncoder_Switch", f"EC11E 누름 {name}", {
        "A": f"{name}_A_RAW", "B": f"{name}_B_RAW", "C": "GND", "S1": f"{name}_SW", "S2": "GND"},
        note="ALPS EC11E: A·C·B 한쪽, 스위치 두 핀 반대쪽. 무한 회전으로 쓴다")]
    for offset, line in enumerate(("A", "B")):
        parts += [
            Part(f"R{resistor + offset * 2}", "Device", "R", "10k", {"1": "3V3_AUX", "2": f"{name}_{line}_RAW"},
                 note="ALPS 권장 필터 풀업"),
            Part(f"R{resistor + offset * 2 + 1}", "Device", "R", "10k", {"1": f"{name}_{line}_RAW", "2": f"{name}_{line}"},
                 note="ALPS 권장 필터 직렬"),
            Part(f"C{capacitor + offset}", "Device", "C", "10n", {"1": f"{name}_{line}", "2": "GND"},
                 note="ALPS 권장 필터 0.01µF. 10k와 16kHz"),
        ]
    return parts


def _controls_block() -> Block:
    parts = _expander("U20", "GND", N("MCP_INT_A"), "R98", "C93")
    parts += _expander("U21", "3V3_AUX", N("MCP_INT_B"), "R99", "C94")
    parts += [
        Part("R96", "Device", "R", "4.7k", {"1": "3V3_AUX", "2": N("I2C1_SCL")}, note="I2C 풀업"),
        Part("R97", "Device", "R", "4.7k", {"1": "3V3_AUX", "2": N("I2C1_SDA")}, note="I2C 풀업"),
    ]
    for index, name in enumerate(ENCODERS):
        parts += _encoder(index, name)
    for index in range(3):
        footswitch, led = N(f"FS{index + 1}"), N(f"LED{index + 1}")
        parts += [
            Part(f"SW{10 + index}", "Switch", "SW_Push", f"풋스위치 {index + 1} 모멘터리", {"1": footswitch, "2": "GND"}),
            Part(f"R{90 + index}", "Device", "R", "10k", {"1": "3V3_AUX", "2": footswitch}, note="풀업"),
            Part(f"C{90 + index}", "Device", "C", "100n", {"1": footswitch, "2": "GND"}, note="디바운스 보조"),
            Part(f"R{93 + index}", "Device", "R", "470R", {"1": led, "2": f"FSLED{index + 1}_A"}, note="약 2.8mA"),
            Part(f"D{20 + index}", "Device", "LED", f"3mm 풋스위치 {index + 1}", {"1": "GND", "2": f"FSLED{index + 1}_A"}),
        ]
    return Block("G. 인코더 7개, 풋스위치 3개, LED 3개 (설계서 4절·6.5절)", parts, CONTROL)


def _flags_block() -> Block:
    return Block("I. ERC용 전원 플래그", [
        Part("PF1", "power", "PWR_FLAG", "PWR_FLAG", {"1": "VIN_RAW"}),
        Part("PF2", "power", "PWR_FLAG", "PWR_FLAG", {"1": "GND"}),
        Part("PF3", "power", "PWR_FLAG", "PWR_FLAG", {"1": "VPOS"}),
        Part("PF5", "power", "PWR_FLAG", "PWR_FLAG", {"1": "VNEG"}),
        Part("PF4", "power", "PWR_FLAG", "PWR_FLAG", {"1": "SEED_3V3A"}),
        Part("PF6", "power", "PWR_FLAG", "PWR_FLAG", {"1": "SEED_3V3D"}),
    ])


def _socket_block() -> Block:
    return Block("H. Daisy Seed3 소켓 (설계서 6.6절, pinmap.PLATFORM)", [_seed_socket()])


# 넷 이름 규칙: SEED_<핀 이름>_<역할>은 Daisy Seed3 핀. J4 핀 번호가 Seed3 물리 핀 번호(데이터시트 표 2)다.
BLOCKS = [
    Block("A. 전원 입력, 보호, 내부 전압 (설계서 2.3절, TPS2660 SLVSDG2G, TPS552872 SLVSHG1)", [
        Part("J3", "Connector", "Barrel_Jack", "DC 9~18V 센터 마이너스", {"1": "GND", "2": "VIN_JACK"},
             note="핀 1 센터 = GND, 핀 2 슬리브 = +V"),
        Part("FB1", "Device", "FerriteBead", "600R@100MHz", {"1": "VIN_JACK", "2": "VIN_RAW"},
             note="어댑터 선으로 들어오는 고주파와 페달 안 스위칭 잡음(승강압, LT1054, 화면)이 밖으로 나가는 것을 막는다"),
        Part("D15", "Device", "D_TVS", "SMBJ33CA", {"1": "VIN_RAW", "2": "GND"},
             note="양방향 TVS. ±30V에서 도통하지 않고(VBR 최소 36.7V) 꽂는 순간 링잉을 53.3V(U4 절대 최대 62V 아래)로 묶는다"),
        Part("C46", "Device", "C", "100n 50V", {"1": "VIN_RAW", "2": "GND"}, note="U4 IN 가까이. 무극성이라 역극성에도 견딘다"),
        Part("U4", "Power_Management", "TPS26600PWP", "TPS26600PWP", {
            "1": "VIN_RAW", "2": "VIN_RAW", "3": "EFUSE_UV", "4": "NC", "5": "EFUSE_OV", "6": "EFUSE_RTN",
            "7": "NC", "8": "EFUSE_RTN", "9": "GND", "10": "NC", "11": "EFUSE_ILIM", "12": "EFUSE_DVDT",
            "13": "NC", "14": "EFUSE_FLT", "15": "VIN_PROT", "16": "VIN_PROT", "17": "EFUSE_RTN"},
            note="역극성 -60V, 과전압·저전압 차단, 전류 제한, 역전류 차단. MODE를 RTN에 붙여 전류 제한 후 자동 재시도. "
                 "SHDN은 내부 풀업으로 켜짐. RTN을 GND에 붙이면 역극성 보호가 꺼진다(데이터시트 9.3.5.5). "
                 "FLT는 기동 중과 고장 때 낮아 파워굿으로 U5를 붙잡는다(9.3.5.3)"),
        Part("R13", "Device", "R", "820k", {"1": "VIN_RAW", "2": "EFUSE_UV"}, note="문턱 사다리 상. 저전압 켜짐 7.4V"),
        Part("R14", "Device", "R", "110k", {"1": "EFUSE_UV", "2": "EFUSE_OV"}, note="문턱 사다리 중"),
        Part("R15", "Device", "R", "47k", {"1": "EFUSE_OV", "2": "EFUSE_RTN"}, note="문턱 사다리 하. 과전압 차단 24.7V, 복귀 22.9V"),
        Part("R34", "Device", "R", "8.2k", {"1": "EFUSE_ILIM", "2": "EFUSE_RTN"}, note="전류 제한 1.46A(12/R[kΩ])"),
        Part("C13", "Device", "C", "1.5u 16V", {"1": "EFUSE_DVDT", "2": "EFUSE_RTN"},
             note="출력 상승 77V/s. 벌크 3000µF 기준 돌입 약 0.24A"),
        Part("C7", "Device", "C_Polarized", "1500u 35V", {"1": "VIN_PROT", "2": "GND"},
             note="벌크. 어댑터가 빠지면 승강압이 이 에너지로 VSYS를 유지한다"),
        Part("C37", "Device", "C_Polarized", "1500u 35V", {"1": "VIN_PROT", "2": "GND"},
             note="C7과 병렬, 합계 3000µF. 부하(VSYS 약 3.7W, 승강압 효율 85%로 입력 약 4.4W)에서 어댑터를 뽑으면 "
                  "U6 문턱(편차 끝 7.2V)부터 승강압이 멈추는 4.4V까지 전해 -20%에서도 약 8.9ms. K1 릴리즈 최대 3ms + 여유 3ms를 넘긴다. "
                  "높이 25mm 이하 품번을 고르고 풋스위치 아래를 피해 놓는다"),
        Part("C38", "Device", "C", "10u 50V", {"1": "VIN_PROT", "2": "GND"}, note="U5 VIN 입력 리플"),
        Part("C39", "Device", "C", "10u 50V", {"1": "VIN_PROT", "2": "GND"}, note="U5 VIN 입력 리플"),
        Part("C41", "Device", "C", "100n 50V", {"1": "VIN_PROT", "2": "GND"}, note="U5 VIN 핀 바로 옆"),
        Part("R37", "Device", "R", "549k", {"1": "VIN_PROT", "2": "BB_EN"}, note="EN/UVLO 상. 켜짐 6.6V, 꺼짐 3.8V(히스테리시스 5µA × R37)"),
        Part("R38", "Device", "R", "127k", {"1": "BB_EN", "2": "GND"}, note="EN/UVLO 하"),
        Part("R47", "Device", "R", "24.9k", {"1": "BB_EN", "2": "BB_EN_PULL"},
             note="U4 FLT가 낮으면 D16을 거쳐 BB_EN을 끌어내린다. 입력 18.9V, 0°C에서 1.08V라 UVLO 하한 1.20V 아래. "
                  "R37이 FLT 풀업을 겸한다"),
        Part("D16", "Device", "D", "1N4148", {"1": "EFUSE_FLT", "2": "BB_EN_PULL"},
             note="캐소드가 FLT. 역극성에서 FLT가 음으로 끌려도 BB_EN으로 넘기지 않는다"),
        Part("C114", "Device", "C", "5.6u 16V", {"1": "BB_EN", "2": "GND"},
             note="어댑터가 빠져 FLT가 낮아져도 BB_EN이 R47·C114로 천천히 내려가 U5가 K1이 풀릴 때까지 돈다. "
                  "기동 때는 FLT가 풀린 뒤 U5 켜짐을 9V 입력에서 약 0.7초 늦춘다"),
        Part("U5", "bass_effector", "TPS552872", "TPS552872", {
            "1": "BB_EN", "2": "BB_VCC", "3": "NC", "4": "NC", "5": "GND", "6": "BB_FSW", "7": "VIN_PROT",
            "8": "BB_SW1", "9": "GND", "10": "BB_SW2", "11": "VSYS", "12": "VSYS", "13": "VSYS", "14": "BB_FB",
            "15": "BB_COMP", "16": "NC", "17": "GND", "18": "BB_VCC", "19": "BB_BOOT2", "20": "BB_BOOT1",
            "21": "BB_VCC"},
            note="승강압. MODE 높음 = 강제 PWM, DITH/SYNC 접지 = 확산 스펙트럼 끔, EXTVCC 높음 = 내부 LDO. "
                 "ISP·ISN을 VOUT에 붙여 출력 전류 제한을 쓰지 않는다"),
        Part("R39", "Device", "R", "49.9k", {"1": "BB_FSW", "2": "GND"}, note="스위칭 395kHz(1000/(0.05R+35) MHz)"),
        Part("C25", "Device", "C", "10u 16V", {"1": "BB_VCC", "2": "GND"}, note="내부 LDO 출력. 4.7µF 이상"),
        Part("C26", "Device", "C", "100n", {"1": "BB_BOOT1", "2": "BB_SW1"}, note="벅 쪽 부트스트랩"),
        Part("C27", "Device", "C", "100n", {"1": "BB_BOOT2", "2": "BB_SW2"}, note="부스트 쪽 부트스트랩"),
        Part("L1", "Device", "L", "4.7u", {"1": "BB_SW1", "2": "BB_SW2"},
             note="차폐형, 포화 3A 이상. 입력 4V 부스트에서 최대 2A"),
        Part("C42", "Device", "C", "22u 25V", {"1": "VSYS", "2": "GND"}, note="출력. 4개 합쳐 바이어스 뒤 약 50µF"),
        Part("C43", "Device", "C", "22u 25V", {"1": "VSYS", "2": "GND"}, note="출력"),
        Part("C44", "Device", "C", "22u 25V", {"1": "VSYS", "2": "GND"}, note="출력"),
        Part("C45", "Device", "C", "22u 25V", {"1": "VSYS", "2": "GND"}, note="출력"),
        Part("R35", "Device", "R", "154k 0.1%", {"1": "VSYS", "2": "BB_FB"}, note="귀환 상. VSYS = 1.2 × (1 + 154/20) = 10.44V"),
        Part("R36", "Device", "R", "20k 0.1%", {"1": "BB_FB", "2": "GND"}, note="귀환 하"),
        Part("R44", "Device", "R", "10k", {"1": "BB_COMP", "2": "BB_RC"}, note="보상. 교차 10kHz(데이터시트 식 24)"),
        Part("C28", "Device", "C", "56n", {"1": "BB_RC", "2": "GND"}, note="보상 영점(식 25)"),
        Part("C29", "Device", "C", "22p", {"1": "BB_COMP", "2": "GND"}, note="보상 고주파 극점(식 26)"),
    ]),
    Block("B. 아날로그 ±전원: VSYS 필터와 LT1054 인버터 (설계서 6.2절, LT1054 SLVS033G 기본 인버터, 그림 30)", [
        Part("R16", "Device", "R", "10R", {"1": "VSYS", "2": "VPOS"}, note="+ 레일 필터. 6mA에서 60mV 강하"),
        Part("C10", "Device", "C_Polarized", "100u 25V", {"1": "VPOS", "2": "GND"}, note="+ 레일 필터. 차단 159Hz"),
        Part("C17", "Device", "C", "100n", {"1": "VPOS", "2": "GND"}, note="U1 핀 8 가까이"),
        Part("U2", "Regulator_SwitchedCapacitor", "LT1054", "LT1054CP",
             {"8": "VSYS", "2": "PUMP_P", "3": "GND", "4": "PUMP_N", "5": "VNEG_RAW", "1": "NC", "6": "NC", "7": "NC"},
             note="기본 인버터. FB/SHDN·VREF·OSC 개방(전기 특성 주 4). VOUT은 기판 기준이라 GND보다 높아지면 안 된다"),
        Part("C16", "Device", "C_Polarized", "10u 25V", {"1": "VSYS", "2": "GND"}, note="LT1054 입력. 핀 8 가까이, 2µF 이상"),
        Part("C8", "Device", "C_Polarized", "10u 25V", {"1": "PUMP_P", "2": "PUMP_N"}, note="펌프. + 쪽이 CAP+(핀 2)"),
        Part("C9", "Device", "C_Polarized", "100u 25V", {"1": "GND", "2": "VNEG_RAW"}, note="인버터 출력. + 쪽이 GND"),
        Part("Q5", "Transistor_BJT", "2N3904", "2N3904", {"1": "VNEG_RAW", "2": "Q5_B", "3": "VNEG_Q"},
             note="그림 30. 부하가 VPOS와 VNEG 사이에 걸려 기동 중 VOUT이 GND 위로 끌려 올라가는 것을 막는다. 에미터가 핀 5"),
        Part("R48", "Device", "R", "10k", {"1": "Q5_B", "2": "GND"}, note="식 11 R1. 베이스 0.93mA로 6mA에서 포화(강제 β 약 7)"),
        Part("R11", "Device", "R", "10R", {"1": "VNEG_Q", "2": "VNEG"}, note="- 레일 필터. 6mA에서 60mV 강하"),
        Part("C6", "Device", "C_Polarized", "100u 25V", {"1": "GND", "2": "VNEG"}, note="- 레일 필터. + 쪽이 GND. 차단 159Hz"),
        Part("C47", "Device", "C", "100n", {"1": "VNEG", "2": "GND"}, note="U1 핀 4 가까이"),
    ]),
    Block("C. Seed3 VIN 필터와 전원 감시 (설계서 2.3절, 6.1절)", [
        Part("R32", "Device", "R", "3.3R", {"1": "VSYS", "2": "SEED_VIN"}, note="VIN 필터. 150mA에서 0.5V 강하"),
        Part("C11", "Device", "C_Polarized", "100u 35V", {"1": "SEED_VIN", "2": "GND"}, note="VIN 필터. 차단 0.5kHz"),
        Part("C12", "Device", "C", "100n", {"1": "SEED_VIN", "2": "GND"}, note="핀 39 가까이"),
        Part("R19", "Device", "R", "100k", {"1": "VIN_PROT", "2": "VMON"}, note="입력 감시 분압 상. 30V에서 2.73V"),
        Part("R20", "Device", "R", "10k", {"1": "VMON", "2": "GND"}, note="감시 분압 하"),
        Part("C14", "Device", "C", "100n", {"1": "VMON", "2": "GND"}, note="시정수 0.9ms"),
        Part("R21", "Device", "R", "1k", {"1": "VMON", "2": N("VMON_ADC")}, note="ADC 핀 직렬"),
    ]),
    Block("D. 입력 네트워크와 버퍼, 패드 (설계서 6.1절)", [
        Part("J1", "Connector_Audio", "AudioJack2", "IN 6.35mm TS", {"T": "IN_TIP", "S": "GND"}),
        Part("R1", "Device", "R", "2.2M", {"1": "IN_A", "2": "GND"}, note="R_pd. K1 NO 접점 쪽"),
        Part("R2", "Device", "R", "10k", {"1": "IN_A", "2": "IN_B"}, note="입력 클램프 전류 제한"),
        Part("C1", "Device", "C", "100n 필름", {"1": "IN_B", "2": "IN_C"}, note="입력 커플링. R3와 0.9Hz"),
        Part("C24", "Device", "C", "100p C0G 50V", {"1": "IN_C", "2": "GND"},
             note="RF 필터. R2 10k와 159kHz. 버퍼 입력 핀 가까이. Seed3 Pedal Dev Kit의 100Ω/100pF와 같은 목적"),
        Part("R3", "Device", "R", "1.8M", {"1": "IN_C", "2": "GND"}, note="R_bias. R1과 병렬 약 1M"),
        Part("U1", "Amplifier_Operational", "TL072", "OPA2992", {"3": "IN_C", "2": "BUF_OUT", "1": "BUF_OUT"},
             unit=1, note="A: 유니티 버퍼"),
        Part("R4", "Device", "R", "3.9k", {"1": "BUF_OUT", "2": "SEED_AUDIO_IN1"}, note="패드 직렬. 버퍼 출력이 0V 중심이라 커플링 C가 없다"),
        Part("R5", "Device", "R", "820R", {"1": "SEED_AUDIO_IN1", "2": "GND"}, note="패드 션트. 코덱 5k 포함 -16.3dB"),
        Part("C23", "Device", "C", "4.7n", {"1": "SEED_AUDIO_IN1", "2": "GND"}, note="종단. 600Ω과 56kHz"),
    ]),
    Block("E. 출력단 (설계서 6.2절)", [
        Part("C3", "Device", "C", "1u 필름", {"1": "SEED_AUDIO_OUT1", "2": "OUT_IN"}, note="R6와 1.6Hz"),
        Part("R6", "Device", "R", "100k", {"1": "OUT_IN", "2": "GND"}, note="출력단 + 입력 바이어스. 모듈 출력 DC 1.65V는 C3가 막는다"),
        Part("U1", "Amplifier_Operational", "TL072", "OPA2992", {"5": "OUT_IN", "6": "FB", "7": "U1B_OUT"},
             unit=2, note="B: 비반전 +16.2dB"),
        Part("U1", "Amplifier_Operational", "TL072", "OPA2992", {"8": "VPOS", "4": "VNEG"},
             unit=3, note="전원 ±10V"),
        Part("R7", "Device", "R", "54.9k", {"1": "U1B_OUT", "2": "FB"}, note="피드백. 게인 1 + 54.9k/10k = 6.49. 꼭대기 9.18V가 최악 스윙 한계 9.42V에서 0.25V 떨어진다"),
        Part("R8", "Device", "R", "10k", {"1": "FB", "2": "GND"}, note="DC 입력이 0V라 귀환 C가 없다. 입력 오프셋 × 6.49는 C5가 막는다"),
        Part("R9", "Device", "R", "100R", {"1": "U1B_OUT", "2": "OUT_R"}, note="케이블 용량 분리"),
        Part("C5", "Device", "C", "10u 50V 무극성", {"1": "OUT_R", "2": "OUT_C"}, note="출력 커플링. 양단 DC가 오프셋 수 mV라 무극성. K1 전환 때 DC 계단이 나가지 않게 둔다(T11)"),
        Part("R10", "Device", "R", "10k", {"1": "OUT_C", "2": "GND"}, note="방전 R. K1 NO 접점 쪽. C5와 0.1s라 부팅 과도가 1초 안에 가라앉는다"),
    ]),
    Block("F. K1 릴레이 바이패스와 구동 (설계서 2.2절, 6.7절)", [
        Part("K1", "Relay", "Relay_DPDT", "TQ2-9V",
             {"A1": "K1_A1", "A2": "K1_COIL", "11": "IN_TIP", "12": "BYPASS", "14": "IN_A",
              "21": "OUT_TIP", "22": "BYPASS", "24": "OUT_C"},
             note="코일 꺼짐 = NC = 트루 바이패스. 11·21 COM, 12·22 NC, 14·24 NO"),
        Part("R33", "Device", "R", "100R", {"1": "VSYS", "2": "K1_A1"}, note="VSYS 10.5V를 코일 정격 9V로. 15.5mA에서 1.5V"),
        Part("D4", "Device", "D", "1N4148", {"1": "K1_A1", "2": "K1_FLY"}, note="플라이백. 캐소드가 코일 위쪽"),
        Part("D17", "Device", "D_Zener", "1N4744A 15V", {"1": "K1_COIL", "2": "K1_FLY"},
             note="D4와 애노드끼리 직렬, 캐소드가 Q4 컬렉터. 끌 때 코일 전압을 15V로 받아 다이오드만 둘 때보다 빨리 풀린다. Q4 컬렉터 최대 약 26V(정격 40V)"),
        Part("Q4", "Transistor_BJT", "2N3904", "2N3904", {"1": "GND", "2": "Q4_B", "3": "K1_COIL"}),
        Part("R17", "Device", "R", "2.2k", {"1": N("K1_DRIVE"), "2": "Q4_B"}, note="베이스 1.2mA"),
        Part("R18", "Device", "R", "10k", {"1": "Q4_B", "2": "GND"}, note="리셋 중 K1 해제"),
        Part("U6", "bass_effector", "TLV6700", "TLV6700DDC",
             {"3": "PFAIL_SENSE", "4": "GND", "5": "VSYS", "2": "GND", "1": "Q4_B", "6": "NC"},
             note="전원 감시. VIN_PROT가 문턱 아래면 OUTA가 Q4 베이스를 끌어내려 펌웨어와 상관없이 K1을 놓는다. "
                  "VDD는 승강압이 붙잡는 VSYS라 어댑터가 빠져도 동작하고, VDD가 꺼지면 OUTA는 낮게 머문다. B 채널 미사용"),
        Part("R45", "Device", "R", "360k", {"1": "VIN_PROT", "2": "PFAIL_SENSE"}, note="감시 분압 상. 하강 7.5V, 복귀 7.6V"),
        Part("R46", "Device", "R", "20k", {"1": "PFAIL_SENSE", "2": "GND"}, note="감시 분압 하. 26V에서 핀 1.4V(입력 정격 6.5V)"),
        Part("C49", "Device", "C", "10n", {"1": "PFAIL_SENSE", "2": "GND"}, note="감시 입력 잡음 필터. 0.19ms"),
        Part("C48", "Device", "C", "100n", {"1": "VSYS", "2": "GND"}, note="U6 VDD 가까이"),
    ]),
    _socket_block(),
    _midi_block(),
    _exp_block(),
    _sd_block(),
    _stereo_block(),
    Block("Q1. 기판 연결 메인 쪽 (설계서 5절)", [_link("J20", "조작부 J21과 1:1. 접지는 이 헤더 한 곳에서만 잇는다")]),
    _flags_block(),
    Block("Q2. 기판 연결 조작부 쪽 (설계서 5절)", [_link("J21", "메인 J20과 1:1")], CONTROL),
    _aux_supply_block(),
    _display_block(),
    _controls_block(),
]
