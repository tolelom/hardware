"""베이스 멀티 이펙터 회로도 생성기.

KiCad 공식 심볼 라이브러리(9.0.7 태그의 .kicad_sym)에서 심볼 정의를 그대로 끌어와
effector.kicad_sch(KiCad 8 형식, 9·10에서 열림)와 netlist.md를 만든다.
값과 결선은 circuit.py의 BLOCKS가 기준이고, 설계 근거는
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
from dataclasses import dataclass
from pathlib import Path

from circuit import BLOCKS, Block, Part

HERE = Path(__file__).resolve().parent
LOCAL_LIBRARY = "bass_effector"
PROJECT = "effector"
TITLE = "베이스 멀티 이펙터"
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
           name: str = PROJECT, title: str = TITLE) -> None:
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
        body.append(f'(text "[{block.board}] {block.title}" (exclude_from_sim no) (at {fmt(x0)} {fmt(y0 - 5.08)} 0) '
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
    write_netlist(out / netlist_name, net_rows, netlist, title)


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


def write_netlist(path: Path, rows: list[str], netlist: dict[str, list[tuple[str, str, str]]], title: str) -> None:
    lines = [f"# {title} 넷리스트 (자동 생성)", "",
             "gen_schematic.py가 만든다. 손으로 고치지 않는다. 값의 근거는",
             "[schematic.md](../docs/schematic.md).", "",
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
