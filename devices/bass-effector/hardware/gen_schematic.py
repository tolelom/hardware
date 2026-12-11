"""베이스 컴프레서 페달 회로도 생성기.

KiCad 공식 심볼 라이브러리(9.0.7 태그의 .kicad_sym)에서 심볼 정의를 그대로 끌어와
bass-compressor.kicad_sch(KiCad 8 형식, 9·10에서 열림)와 netlist.md를 만든다.
값과 결선은 이 파일의 PARTS 표가 기준이고, 설계 근거는
devices/bass-effector/docs/schematic.md에 있다.

사용:
    python gen_schematic.py --libs <kicad_sym 폴더> [--out <출력 폴더>]

폴더는 설치된 KiCad 9의 심볼 폴더(Ubuntu: /usr/share/kicad/symbols)이거나, GitLab kicad-symbols
저장소 9.0.7 태그에서 받은 파일들이다.
    https://gitlab.com/api/v4/projects/kicad%2Flibraries%2Fkicad-symbols/repository/files/<이름>.kicad_sym/raw?ref=9.0.7
"""

from __future__ import annotations

import argparse
import io
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL_LIBRARY = "bass_effector"
PROJECT = "bass-compressor"
TITLE = "베이스 컴프레서 페달 1호"
FONT = "(effects (font (size 1.27 1.27)))"
STUB = 2.54


# ---------------------------------------------------------------- s-expression
class Sym(str):
    """따옴표 없는 토큰."""


def parse(text: str) -> list:
    tokens = re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', text)
    stack: list[list] = [[]]
    for token in tokens:
        if token == "(":
            stack.append([])
        elif token == ")":
            node = stack.pop()
            stack[-1].append(node)
        elif token.startswith('"'):
            stack[-1].append(token[1:-1].replace('\\"', '"').replace("\\\\", "\\"))
        else:
            stack[-1].append(Sym(token))
    assert len(stack) == 1, "괄호가 안 맞는다"
    return stack[0]


def dump(node, indent: int = 0) -> str:
    if isinstance(node, Sym):
        return str(node)
    if isinstance(node, str):
        return '"' + node.replace("\\", "\\\\").replace('"', '\\"') + '"'
    pad = "\t" * indent
    if all(not isinstance(child, list) for child in node):
        return pad + "(" + " ".join(dump(child) for child in node) + ")"
    head = [dump(child) for child in node if not isinstance(child, list)]
    body = [dump(child, indent + 1) for child in node if isinstance(child, list)]
    return pad + "(" + " ".join(head) + "\n" + "\n".join(body) + "\n" + pad + ")"


def find_all(node: list, key: str) -> list[list]:
    return [child for child in node if isinstance(child, list) and child and child[0] == key]


def find(node: list, key: str) -> list | None:
    hits = find_all(node, key)
    return hits[0] if hits else None


# ---------------------------------------------------------------- 심볼 라이브러리
@dataclass
class Pin:
    number: str
    name: str
    x: float
    y: float
    angle: int
    unit: int
    electrical: str


class Library:
    def __init__(self, folder: Path):
        self.folder = folder
        self.cache: dict[str, dict[str, list]] = {}

    def raw(self, lib: str, name: str) -> list:
        if lib not in self.cache:
            folder = HERE if lib == LOCAL_LIBRARY else self.folder
            text = io.open(folder / f"{lib}.kicad_sym", encoding="utf-8").read()
            tree = parse(text)[0]
            self.cache[lib] = {s[1]: s for s in find_all(tree, "symbol")}
        return self.cache[lib][name]

    def flattened(self, lib: str, name: str) -> list:
        """extends를 풀고 이름을 lib:name으로 바꾼 심볼 트리."""
        child = self.raw(lib, name)
        parent_name = find(child, "extends")
        if parent_name is None:
            tree = _clone(child)
            base = name
        else:
            tree = _clone(self.raw(lib, parent_name[1]))
            base = parent_name[1]
            child_props = {p[1]: p for p in find_all(child, "property")}
            # 자식이 정의한 속성은 값만이 아니라 위치·글꼴까지 통째로 자식 것을 쓴다(KiCad와 같은 결과)
            is_property = lambda n: isinstance(n, list) and n and n[0] == "property"
            for index, node in enumerate(tree):
                if is_property(node) and node[1] in child_props:
                    tree[index] = _clone(child_props[node[1]])
            last_property = max(i for i, n in enumerate(tree) if is_property(n))
            for prop_name, prop in child_props.items():
                if not any(is_property(n) and n[1] == prop_name for n in tree):
                    last_property += 1
                    tree.insert(last_property, _clone(prop))
        tree[1] = f"{lib}:{name}"
        for sub in find_all(tree, "symbol"):
            sub[1] = name + sub[1][len(base):]
        tree[:] = [c for c in tree if not (isinstance(c, list) and c and c[0] in ("embedded_fonts", "extends"))]
        return tree

    def pins(self, lib: str, name: str) -> list[Pin]:
        tree = self.flattened(lib, name)
        pins = []
        for sub in find_all(tree, "symbol"):
            unit = int(sub[1].rsplit("_", 2)[1])
            for pin in find_all(sub, "pin"):
                at = find(pin, "at")
                pins.append(Pin(find(pin, "number")[1], find(pin, "name")[1],
                                float(at[1]), float(at[2]), int(float(at[3])), unit, str(pin[1])))
        return pins


def _clone(node):
    return [_clone(c) for c in node] if isinstance(node, list) else node


# ---------------------------------------------------------------- 부품 표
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


# 넷 이름 규칙: SEED_<핀 이름>_<역할>은 Daisy Seed3 핀. J4 핀 번호가 Seed3 물리 핀 번호(데이터시트 표 2)다.
BLOCKS = [
    Block("A. 전원 입력, 보호, 내부 전압 (설계서 3.5절, TPS2660 SLVSDG2G, TPS552872 SLVSHG1)", [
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
        Part("C38", "Device", "C", "10u 50V", {"1": "VIN_PROT", "2": "GND"}, note="U5 VIN 입력 리플"),
        Part("C39", "Device", "C", "10u 50V", {"1": "VIN_PROT", "2": "GND"}, note="U5 VIN 입력 리플"),
        Part("C41", "Device", "C", "100n 50V", {"1": "VIN_PROT", "2": "GND"}, note="U5 VIN 핀 바로 옆"),
        Part("R37", "Device", "R", "549k", {"1": "VIN_PROT", "2": "BB_EN"}, note="EN/UVLO 상. 켜짐 6.6V, 꺼짐 3.8V(히스테리시스 5µA × R37)"),
        Part("R38", "Device", "R", "127k", {"1": "BB_EN", "2": "GND"}, note="EN/UVLO 하"),
        Part("R47", "Device", "R", "10k", {"1": "EFUSE_FLT", "2": "BB_EN"},
             note="U4 FLT가 낮으면 BB_EN이 26V 입력에서도 0.43V라 UVLO 1.20V 아래로 U5가 스위칭하지 않는다. R37이 FLT 풀업을 겸한다"),
        Part("D16", "Device", "D_Schottky", "1N5819", {"1": "BB_EN", "2": "GND"},
             note="역극성 때 FLT가 음으로 내려가도 BB_EN을 GND 아래 약 0.3V에서 묶는다(EN 절대 최소 -0.3V)"),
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
    Block("B. 아날로그 ±전원: VSYS 필터와 LT1054 인버터 (설계서 4.2절, LT1054 SLVS033G 기본 인버터, 그림 30)", [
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
    Block("C. Seed3 VIN 필터와 전원 감시 (설계서 3.5절, 4.1절)", [
        Part("R32", "Device", "R", "3.3R", {"1": "VSYS", "2": "SEED_VIN"}, note="VIN 필터. 150mA에서 0.5V 강하"),
        Part("C11", "Device", "C_Polarized", "100u 35V", {"1": "SEED_VIN", "2": "GND"}, note="VIN 필터. 차단 0.5kHz"),
        Part("C12", "Device", "C", "100n", {"1": "SEED_VIN", "2": "GND"}, note="핀 39 가까이"),
        Part("R19", "Device", "R", "100k", {"1": "VIN_PROT", "2": "VMON"}, note="입력 감시 분압 상. 30V에서 2.73V"),
        Part("R20", "Device", "R", "10k", {"1": "VMON", "2": "GND"}, note="감시 분압 하"),
        Part("C14", "Device", "C", "100n", {"1": "VMON", "2": "GND"}, note="시정수 0.9ms"),
        Part("R21", "Device", "R", "1k", {"1": "VMON", "2": "SEED_A5_VMON"}, note="ADC 핀 직렬"),
    ]),
    Block("D. 입력 네트워크와 버퍼, 패드 (설계서 4.1절)", [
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
    Block("E. 출력단 (설계서 4.2절)", [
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
        Part("J2", "Connector_Audio", "AudioJack2", "OUT 6.35mm TS", {"T": "OUT_TIP", "S": "GND"}),
    ]),
    Block("F. K1 릴레이 바이패스와 구동 (설계서 3.4절, 5.4절)", [
        Part("K1", "Relay", "Relay_DPDT", "TQ2-9V",
             {"A1": "K1_A1", "A2": "K1_COIL", "11": "IN_TIP", "12": "BYPASS", "14": "IN_A",
              "21": "OUT_TIP", "22": "BYPASS", "24": "OUT_C"},
             note="코일 꺼짐 = NC = 트루 바이패스. 11·21 COM, 12·22 NC, 14·24 NO"),
        Part("R33", "Device", "R", "100R", {"1": "VSYS", "2": "K1_A1"}, note="VSYS 10.5V를 코일 정격 9V로. 15.5mA에서 1.5V"),
        Part("D4", "Device", "D", "1N4148", {"1": "K1_A1", "2": "K1_FLY"}, note="플라이백. 캐소드가 코일 위쪽"),
        Part("D17", "Device", "D_Zener", "1N4744A 15V", {"1": "K1_COIL", "2": "K1_FLY"},
             note="D4와 애노드끼리 직렬, 캐소드가 Q4 컬렉터. 끌 때 코일 전압을 15V로 받아 다이오드만 둘 때보다 빨리 풀린다. Q4 컬렉터 최대 약 26V(정격 40V)"),
        Part("Q4", "Transistor_BJT", "2N3904", "2N3904", {"1": "GND", "2": "Q4_B", "3": "K1_COIL"}),
        Part("R17", "Device", "R", "2.2k", {"1": "SEED_D0_K1DRV", "2": "Q4_B"}, note="베이스 1.2mA"),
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
    Block("G. 컨트롤: 노브, 풋스위치, LED (설계서 3.2절, 3.3절, 4.3절)", [
        Part("RV1", "Device", "R_Potentiometer", "B10K Input", {"1": "SEED_3V3A", "2": "SEED_A0_INPUT", "3": "GND"}),
        Part("RV2", "Device", "R_Potentiometer", "B10K Ratio", {"1": "SEED_3V3A", "2": "SEED_A1_RATIO", "3": "GND"}),
        Part("RV3", "Device", "R_Potentiometer", "B10K Att/Rel", {"1": "SEED_3V3A", "2": "SEED_A2_ATTREL", "3": "GND"}),
        Part("RV4", "Device", "R_Potentiometer", "B10K Blend", {"1": "SEED_3V3A", "2": "SEED_A3_BLEND", "3": "GND"}),
        Part("RV5", "Device", "R_Potentiometer", "B10K Output", {"1": "SEED_3V3A", "2": "SEED_A4_OUTPUT", "3": "GND"}),
        Part("C18", "Device", "C", "100n", {"1": "SEED_A0_INPUT", "2": "GND"}),
        Part("C19", "Device", "C", "100n", {"1": "SEED_A1_RATIO", "2": "GND"}),
        Part("C20", "Device", "C", "100n", {"1": "SEED_A2_ATTREL", "2": "GND"}),
        Part("C21", "Device", "C", "100n", {"1": "SEED_A3_BLEND", "2": "GND"}),
        Part("C22", "Device", "C", "100n", {"1": "SEED_A4_OUTPUT", "2": "GND"}),
        Part("SW1", "Switch", "SW_Push", "풋스위치 모멘터리", {"1": "SEED_D1_FSW", "2": "GND"}),
        Part("R22", "Device", "R", "10k", {"1": "SEED_3V3D", "2": "SEED_D1_FSW"}, note="풀업"),
        Part("C15", "Device", "C", "100n", {"1": "SEED_D1_FSW", "2": "GND"}, note="디바운스 보조"),
    ] + [
        item for i in range(8) for item in (
            Part(f"R{23 + i}", "Device", "R", "470R", {"1": f"SEED_D{2 + i}_METER{i + 1}", "2": f"LED{i + 1}_A"}),
            Part(f"D{5 + i}", "Device", "LED", f"3mm 미터 {i + 1}", {"1": "GND", "2": f"LED{i + 1}_A"}),
        )
    ] + [
        Part("R31", "Device", "R", "470R", {"1": "SEED_D10_LEDON", "2": "LED9_A"}),
        Part("D13", "Device", "LED", "3mm 온", {"1": "GND", "2": "LED9_A"}),
    ]),
    Block("H. Daisy Seed3 소켓 (설계서 4.3절). 핀 번호는 Seed3 데이터시트 표 2와 같다", [
        Part("J4", "Connector_Generic", "Conn_01x40", "Daisy Seed3 2x20 소켓", {
            "1": "SEED_D0_K1DRV", "2": "SEED_D1_FSW",
            "3": "SEED_D2_METER1", "4": "SEED_D3_METER2", "5": "SEED_D4_METER3", "6": "SEED_D5_METER4",
            "7": "SEED_D6_METER5", "8": "SEED_D7_METER6", "9": "SEED_D8_METER7", "10": "SEED_D9_METER8",
            "11": "SEED_D10_LEDON", "12": "NC", "13": "NC", "14": "NC", "15": "NC",
            "16": "SEED_AUDIO_IN1", "17": "NC", "18": "SEED_AUDIO_OUT1", "19": "NC",
            "20": "GND", "21": "SEED_3V3A",
            "22": "SEED_A0_INPUT", "23": "SEED_A1_RATIO", "24": "SEED_A2_ATTREL", "25": "SEED_A3_BLEND",
            "26": "SEED_A4_OUTPUT", "27": "SEED_A5_VMON",
            "28": "NC", "29": "NC", "30": "NC", "31": "NC", "32": "NC", "33": "NC", "34": "NC", "35": "NC",
            "36": "NC", "37": "NC", "38": "SEED_3V3D", "39": "SEED_VIN", "40": "GND"},
            note="16 Audio In 1, 18 Audio Out 1, 20 AGND, 21 3V3A, 38 3V3D, 39 VIN, 40 DGND. 12~15(D11~D14)는 비움"),
    ]),
    Block("I. ERC용 전원 플래그", [
        Part("PF1", "power", "PWR_FLAG", "PWR_FLAG", {"1": "VIN_RAW"}),
        Part("PF2", "power", "PWR_FLAG", "PWR_FLAG", {"1": "GND"}),
        Part("PF3", "power", "PWR_FLAG", "PWR_FLAG", {"1": "VPOS"}),
        Part("PF5", "power", "PWR_FLAG", "PWR_FLAG", {"1": "VNEG"}),
        Part("PF4", "power", "PWR_FLAG", "PWR_FLAG", {"1": "SEED_3V3A"}),
        Part("PF6", "power", "PWR_FLAG", "PWR_FLAG", {"1": "SEED_3V3D"}),
    ]),
]


# ---------------------------------------------------------------- 배치와 출력
def root_uuid(project: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "tolelom/hardware/" + project))


def uid(project: str, *keys: object) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, project + "/" + "/".join(map(str, keys))))


def fmt(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".") if abs(v - round(v)) > 1e-9 else str(int(round(v)))


OUTWARD = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}
LABEL_ANGLE = {0: 180, 180: 0, 90: 270, 270: 90}
LABEL_JUSTIFY = {0: "right", 180: "left", 90: "right", 270: "left"}


def render(library: Library, out: Path, blocks: list[Block] | None = None,
           name: str = PROJECT, title: str = TITLE, doc: str = "schematic.md") -> None:
    blocks = BLOCKS if blocks is None else blocks
    root = root_uuid(name)
    lib_symbols: dict[str, list] = {}
    body: list[str] = []
    netlist: dict[str, list[tuple[str, str, str]]] = {}
    net_rows: list[str] = []
    cell = 40.64
    x_limit = 1150.0
    y0 = 25.4
    for block in blocks:
        x0 = 25.4
        body.append(f'(text "{block.title}" (exclude_from_sim no) (at {fmt(x0)} {fmt(y0 - 5.08)} 0) '
                    f'{FONT[:-1]} (justify left bottom)) (uuid "{uid(name, "text", block.title)}"))')
        column = 0
        row_height = cell
        for part in block.parts:
            key = f"{part.lib}:{part.name}"
            if key not in lib_symbols:
                lib_symbols[key] = library.flattened(part.lib, part.name)
            pins = [p for p in library.pins(part.lib, part.name) if p.unit in (0, part.unit)]
            span = max(1, int((max(abs(p.y) for p in pins) * 2 + 15.24) // cell) + 1) if pins else 1
            height = span * cell
            if x0 + (column + 1) * cell > x_limit:
                column = 0
                y0 += row_height
                row_height = cell
            wide = 2 if pins and max(abs(p.x) for p in pins) > 5.08 else 1
            row_height = max(row_height, height)
            cx = x0 + column * cell + wide * cell / 2
            cy = y0 + height / 2
            column += wide
            body.append(symbol_instance(part, cx, cy, name, root))
            for pin in pins:
                px, py = cx + pin.x, cy - pin.y
                net = part.nets.get(pin.number)
                if net is None:
                    raise SystemExit(f"{part.ref} 핀 {pin.number}({pin.name})의 넷이 없다")
                if net == "NC":
                    body.append(f'(no_connect (at {fmt(px)} {fmt(py)}) (uuid "{uid(name, part.ref, pin.number, "nc")}"))')
                    continue
                dx, dy = OUTWARD[pin.angle]
                ex, ey = px + dx * STUB, py + dy * STUB
                body.append(f'(wire (pts (xy {fmt(px)} {fmt(py)}) (xy {fmt(ex)} {fmt(ey)})) '
                            f'(stroke (width 0) (type default)) (uuid "{uid(name, part.ref, pin.number, "w")}"))')
                body.append(global_label(net, ex, ey, pin.angle, name, part.ref, pin.number))
                netlist.setdefault(net, []).append((part.ref, pin.number, pin.name))
            shown_ref = part.ref if part.name != "TL072" else part.ref + {1: "A", 2: "B", 3: " 전원"}[part.unit]
            net_rows.append(f"| {shown_ref} | {part.value} | " +
                            ", ".join(f"{n}={part.nets[n]}" for n in part.nets) + f" | {part.note} |")
        y0 += row_height + 15.24

    check(netlist, blocks)
    symbols_text = "\n".join(dump(tree, 1) for tree in lib_symbols.values())
    sch = (
        f'(kicad_sch (version 20231120) (generator "gen_schematic.py") (generator_version "8.0")\n'
        f'\t(uuid "{root}")\n\t(paper "A0")\n'
        f'\t(title_block (title "{title}") (date "2026-09-14") (rev "0.1") '
        f'(comment 1 "설계서 devices/bass-effector/docs/design.md, 값 근거 devices/bass-effector/docs/schematic.md"))\n'
        f'\t(lib_symbols\n{symbols_text}\n\t)\n'
        + "\n".join("\t" + line for line in body) + "\n"
        f'\t(sheet_instances (path "/" (page "1")))\n)\n'
    )
    out.mkdir(parents=True, exist_ok=True)
    io.open(out / f"{name}.kicad_sch", "w", encoding="utf-8", newline="\n").write(sch)
    io.open(out / f"{name}.kicad_pro", "w", encoding="utf-8", newline="\n").write(
        '{\n  "meta": {\n    "filename": "%s.kicad_pro",\n    "version": 1\n  },\n'
        '  "sheets": [\n    [\n      "%s",\n      ""\n    ]\n  ]\n}\n' % (name, root))
    netlist_name = "netlist.md" if name == PROJECT else f"{name}-netlist.md"
    write_netlist(out / netlist_name, net_rows, netlist, title, doc)


def symbol_instance(part: Part, x: float, y: float, project: str, root: str) -> str:
    key = f"{part.lib}:{part.name}"
    props = [
        ("Reference", part.ref, x + 5.08, y - 3.81, ""),
        ("Value", part.value, x + 5.08, y - 1.27, ""),
        ("Footprint", part.footprint, x, y, " (hide yes)"),
        ("Datasheet", "~", x, y, " (hide yes)"),
        ("Description", part.note, x, y, " (hide yes)"),
    ]
    prop_text = "\n".join(
        f'\t(property "{k}" "{v}" (at {fmt(px)} {fmt(py)} 0) (effects (font (size 1.27 1.27)) (justify left){h}))'
        for k, v, px, py, h in props)
    pin_text = "\n".join(f'\t(pin "{n}" (uuid "{uid(project, part.ref, part.unit, n, "pin")}"))' for n in part.nets)
    return (
        f'(symbol (lib_id "{key}") (at {fmt(x)} {fmt(y)} 0) (unit {part.unit}) (exclude_from_sim no) '
        f'(in_bom yes) (on_board yes) (dnp no)\n'
        f'\t(uuid "{uid(project, part.ref, part.unit, "sym")}")\n{prop_text}\n{pin_text}\n'
        f'\t(instances (project "{project}" (path "/{root}" (reference "{part.ref}") (unit {part.unit}))))\n)'
    )


def global_label(net: str, x: float, y: float, pin_angle: int, project: str, ref: str, number: str) -> str:
    angle = LABEL_ANGLE[pin_angle]
    justify = LABEL_JUSTIFY[pin_angle]
    return (
        f'(global_label "{net}" (shape passive) (at {fmt(x)} {fmt(y)} {angle}) (fields_autoplaced yes) '
        f'(effects (font (size 1.27 1.27)) (justify {justify})) (uuid "{uid(project, ref, number, "lbl")}")\n'
        f'\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {fmt(x)} {fmt(y)} 0) '
        f'(effects (font (size 1.27 1.27)) (hide yes))))'
    )


def check(netlist: dict[str, list[tuple[str, str, str]]], blocks: list[Block]) -> None:
    problems = []
    for net, pins in sorted(netlist.items()):
        if len(pins) < 2:
            problems.append(f"넷 {net}에 핀이 하나뿐: {pins}")
    refs = [p.ref for b in blocks for p in b.parts]
    seen: dict[str, int] = {}
    for b in blocks:
        for p in b.parts:
            seen[(p.ref, p.unit)] = seen.get((p.ref, p.unit), 0) + 1
    duplicates = [k for k, v in seen.items() if v > 1]
    if duplicates:
        problems.append(f"지정자·유닛 중복: {duplicates}")
    if problems:
        raise SystemExit("\n".join(problems))
    print(f"부품 {len(set(refs))}개, 넷 {len(netlist)}개, 핀 접속 {sum(len(v) for v in netlist.values())}개. 검사 통과")


def write_netlist(path: Path, rows: list[str], netlist: dict[str, list[tuple[str, str, str]]], title: str,
                  doc: str) -> None:
    heading = "# 베이스 컴프레서 넷리스트 (자동 생성)" if title == TITLE else f"# {title} 넷리스트 (자동 생성)"
    lines = [heading, "",
             "gen_schematic.py가 만든다. 손으로 고치지 않는다. 값의 근거는",
             f"[{doc}](../docs/{doc}).", "",
             "## 부품별 접속", "", "| 지정자 | 값 | 핀=넷 | 비고 |", "|---|---|---|---|"] + rows + [
             "", "## 넷별 핀", "", "| 넷 | 핀 |", "|---|---|"]
    for net, pins in sorted(netlist.items()):
        lines.append(f"| {net} | " + ", ".join(f"{r}.{n}" for r, n, _ in pins) + " |")
    io.open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--libs", required=True, help="KiCad .kicad_sym 폴더")
    parser.add_argument("--out", default=str(HERE), help="출력 폴더")
    args = parser.parse_args()
    render(Library(Path(args.libs)), Path(args.out))


if __name__ == "__main__":
    main()
