"""베이스 컴프레서 페달(1590C 클론, 노브 5개, 미터 LED 8칸). 이펙터 설계서 5절.

면 좌표는 면 중심 기준 mm, x는 바깥에서 볼 때 오른쪽, y는 위(윗면은 뒷면 쪽)다.
"""
from __future__ import annotations

from enclosure import DRAFT_DEFAULTS, Box, Case, Design, Dimension, PartSpec, Placement


def _d(value: float | None, source: str) -> Dimension:
    return Dimension(value, source)


UNMEASURED = "미측정"
CASE = Case(_d(95, "페달파츠 표기"), _d(120, "페달파츠 표기"), _d(56, "페달파츠 표기"),
            _d(None, UNMEASURED), _d(None, UNMEASURED))
PARTS = {
    "knob": PartSpec("노브·포트", _d(7.5, "설계서 5.2절"), _d(18.9, "설계서 5.2절"), _d(16, "설계서 5.2절"),
                     _d(16, "설계서 5.2절"), _d(12, "페달파츠 표기, 패널 안쪽에서 기판까지")),
    "footswitch": PartSpec("풋스위치", _d(12, "설계서 5.2절"), _d(None, UNMEASURED), _d(None, UNMEASURED),
                           _d(None, UNMEASURED), _d(25, "판매처 표기, 패널 아래 약 25mm")),
    "led": PartSpec("LED 3mm", _d(3, "설계서 5.2절"), _d(3, "설계서 5.2절"), _d(3, "설계서 5.2절"),
                    _d(3, "설계서 5.2절"), _d(None, UNMEASURED)),
    "jack": PartSpec("박스형 1/4 잭", _d(9.5, "설계서 5.2절"), _d(None, UNMEASURED), _d(16, "설계서 5.2절"),
                     _d(16, "설계서 5.2절"), _d(None, UNMEASURED)),
    "dc": PartSpec("DC 잭", _d(12, "설계서 5.2절"), _d(None, UNMEASURED), _d(None, UNMEASURED),
                   _d(None, UNMEASURED), _d(None, UNMEASURED)),
    "usb": PartSpec("패널 USB-C", _d(None, UNMEASURED), _d(None, UNMEASURED), _d(None, UNMEASURED),
                    _d(None, UNMEASURED), _d(None, UNMEASURED)),
}
PLACEMENTS = [
    Placement("Input", "knob", "top", -25, 35), Placement("Ratio", "knob", "top", 0, 35),
    Placement("Att/Rel", "knob", "top", 25, 35), Placement("Blend", "knob", "top", -25, 10),
    Placement("Output", "knob", "top", 0, 10),
    *[Placement(f"미터 {i + 1}", "led", "top", -14 + i * 4, -12) for i in range(8)],
    Placement("온 LED", "led", "top", 25, -12),
    Placement("풋스위치", "footswitch", "top", 0, -35),
    Placement("IN", "jack", "in", 15, 5), Placement("OUT", "jack", "out", -15, 5),
    Placement("DC", "dc", "back", 15, 5), Placement("USB", "usb", "back", -15, 5),
]


INTERNAL_SPECS = {"seed3": ("Seed3 소켓 스택", _d(None, UNMEASURED), _d(51, "설계서 5.3절, Seed3 길이"),
                            _d(20, "설계서 5.3절, 스택 약 20mm"))}
INTERNAL_POSITION = {"seed3": (-25.0, -25.0)}


def internal(values: dict[str, float]) -> list[Box]:
    boxes = []
    for key, (label, width, length, height) in INTERNAL_SPECS.items():
        w = width.value if width.value is not None else values.get(f"{key}.width", DRAFT_DEFAULTS["body_w"])
        x, y = INTERNAL_POSITION[key]
        floor = values["case.wall"]
        boxes.append(Box(label, x - w / 2, x + w / 2, y - length.value / 2, y + length.value / 2, floor, floor + height.value))
    return boxes


def missing_extra() -> list[str]:
    return [f"{label} 폭" for label, width, _, _ in INTERNAL_SPECS.values() if width.value is None]


def board_top(values: dict[str, float]) -> float:
    return values["case.wall"] + INTERNAL_SPECS["seed3"][3].value


DESIGN = Design("compressor_1590c", CASE, PARTS, PLACEMENTS, internal, missing_extra, board_top)
