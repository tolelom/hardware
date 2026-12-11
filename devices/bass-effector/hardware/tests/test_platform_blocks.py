import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import gen_spice  # noqa: E402
import pinmap  # noqa: E402
import platform_blocks as pb  # noqa: E402
from tests.test_gen_schematic import OPERATE_MIN, buckboost_stop, supervisor_trip, value  # noqa: E402

VSYS_LOAD_WATTS = 4.3
CONVERTER_EFFICIENCY = 0.85
ELECTROLYTIC_LOW = 0.8
K1_RELEASE_MAX = 0.003
RELEASE_MARGIN = 0.003
SENSE_FILTER_SECONDS = 0.0002
EFUSE_LIMIT_KOHM_AMPS = 12.0
EFUSE_LIMIT_SPREAD = 0.945
EFUSE_SLEW_CURRENT_MAX = 5.5e-6
EFUSE_SLEW_GAIN_MAX = 25.5


class PlatformBlocksTest(unittest.TestCase):
    def all_parts(self):
        return [p for b in pb.PLATFORM_BLOCKS for p in b.parts]

    def test_every_block_names_its_board(self) -> None:
        for block in pb.PLATFORM_BLOCKS:
            with self.subTest(block=block.title):
                self.assertTrue(block.title.startswith(("[메인]", "[조작부]")))

    def test_inherits_analog_blocks_unchanged(self) -> None:
        from gen_schematic import BLOCKS
        inherited = {p.ref: p for b in BLOCKS[:6] for p in b.parts if p.ref not in pb.REPLACED}
        platform = {(p.ref, p.unit): p for p in self.all_parts()}
        for part in inherited.values():
            with self.subTest(ref=part.ref):
                moved = platform[(part.ref, part.unit)]
                self.assertEqual(moved.value, part.value)
                self.assertEqual(moved.nets, {pin: pb.SEED_RENAMES.get(net, net) for pin, net in part.nets.items()})

    def test_seed_socket_matches_pinmap(self) -> None:
        socket = next(p for p in self.all_parts() if p.ref == "J4")
        for function, pin in pinmap.PLATFORM.items():
            physical = str(pinmap.SEED3_PINS[pin].physical)
            with self.subTest(function=function):
                self.assertEqual(socket.nets[physical], pinmap.net(function))

    def test_board_link_nets_exist_on_both_boards(self) -> None:
        nets_by_board = {"[메인]": set(), "[조작부]": set()}
        for block in pb.PLATFORM_BLOCKS:
            board = "[메인]" if block.title.startswith("[메인]") else "[조작부]"
            for p in block.parts:
                if p.ref not in ("J20", "J21"):
                    nets_by_board[board] |= set(p.nets.values())
        for net in set(pb.BOARD_LINK) - {"GND"}:
            with self.subTest(net=net):
                self.assertIn(net, nets_by_board["[메인]"])
                self.assertIn(net, nets_by_board["[조작부]"])

    def test_every_seed_signal_reaches_a_part(self) -> None:
        users: dict[str, int] = {}
        for p in self.all_parts():
            if p.ref not in ("J4", "J20", "J21"):
                for net in p.nets.values():
                    users[net] = users.get(net, 0) + 1
        for function in pinmap.PLATFORM:
            with self.subTest(function=function):
                self.assertGreater(users.get(pinmap.net(function), 0), 0)

    def test_encoder_inputs_avoid_output_only_pins(self) -> None:
        for p in self.all_parts():
            if p.name.startswith("MCP23017"):
                with self.subTest(ref=p.ref):
                    self.assertEqual(p.nets["8"], "NC")
                    self.assertEqual(p.nets["28"], "NC")

    def part(self, ref: str):
        return next(p for p in self.all_parts() if p.ref == ref)

    def test_buck_runs_continuous_and_filters_its_input(self) -> None:
        buck = self.part("U10")
        self.assertEqual(buck.value, "TPS562208")
        vin = buck.nets["3"]
        self.assertNotEqual(vin, "VSYS")
        filters = [p for p in self.all_parts() if p.name == "FerriteBead" and set(p.nets.values()) == {"VSYS", vin}]
        self.assertEqual(len(filters), 1)
        bulk = [p for p in self.all_parts() if p.name.startswith("C") and vin in p.nets.values()
                and gen_spice.parse_value(p.value) >= 10e-6 * 0.999]
        self.assertTrue(bulk)

    def test_midi_out_short_does_not_load_seed_rail(self) -> None:
        source = self.part("R42")
        self.assertNotIn("SEED_3V3D", source.nets.values())

    def test_exp_detects_unplugged_for_pedals_up_to_250k(self) -> None:
        series = gen_spice.parse_value(self.part("R50").value)
        for pedal in (10e3, 25e3, 50e3, 100e3, 250e3):
            with self.subTest(pedal=pedal):
                self.assertLess(pedal / (pedal + series), pb.EXP_UNPLUGGED_THRESHOLD - 0.005)

    def input_bulk(self) -> float:
        return sum(gen_spice.parse_value(p.value) for p in self.all_parts()
                   if p.name.startswith("C") and set(p.nets.values()) == {"VIN_PROT", "GND"})

    def input_power(self) -> float:
        return VSYS_LOAD_WATTS / CONVERTER_EFFICIENCY

    def test_bulk_holds_vsys_long_enough_to_release_k1(self) -> None:
        # 어댑터를 뽑으면 감시 IC가 문턱(편차 끝 하한)을 지난 뒤 승강압이 멈추기 전에
        # 입력 필터 + K1 릴리즈 최대 3ms + 여유 3ms가 끝나야 한다. 전해는 -20%, 승강압 입력은 정전력으로 본다.
        # 깨지면: 어댑터가 빠질 때 K1이 풀리기 전에 Seed3가 꺼져 앰프로 팝이 나간다
        trip = supervisor_trip(high=False)
        stop = buckboost_stop(high=True)
        bulk = self.input_bulk() * ELECTROLYTIC_LOW
        seconds = bulk * (trip ** 2 - stop ** 2) / (2 * self.input_power())
        budget = SENSE_FILTER_SECONDS + K1_RELEASE_MAX + RELEASE_MARGIN
        self.assertGreaterEqual(seconds, budget, f"벌크 {bulk * 1e6:.0f}µF, {seconds * 1e3:.1f}ms")

    def test_efuse_limit_covers_inrush_and_converter_load(self) -> None:
        # 승강압은 보호 IC 파워굿 뒤에 켜지므로 벌크 충전 전류와 부하 전류가 겹치지 않는다.
        # 둘 다 따로 전류 제한 아래여야 한다. 벌크는 전해 +20%로 본다.
        # 깨지면: 전원을 꽂을 때마다 보호 IC가 전류 제한·재시도를 반복해 켜지지 않는다
        limit = EFUSE_LIMIT_KOHM_AMPS / (value("R34") / 1e3) * EFUSE_LIMIT_SPREAD
        slew = EFUSE_SLEW_CURRENT_MAX * EFUSE_SLEW_GAIN_MAX / value("C13")
        inrush = self.input_bulk() * (2 - ELECTROLYTIC_LOW) * slew
        load = self.input_power() / OPERATE_MIN
        self.assertGreater(limit, max(inrush, load), f"제한 {limit:.2f}A, 돌입 {inrush:.2f}A, 부하 {load:.2f}A")

    def test_exp_jack_reads_both_tip_and_ring(self) -> None:
        # EXP 잭은 익스프레션 페달과 2버튼 풋스위치(팁–슬리브 1번, 링–슬리브 2번)를 둘 다 받는다.
        # 풋스위치 2번을 읽으려면 링도 ADC 핀에 닿아야 한다
        jack = self.part("J12")
        for pin, function in (("T", "EXP_ADC"), ("R", "EXP_RING_ADC")):
            with self.subTest(pin=pin):
                net = jack.nets[pin]
                path = [p for p in self.all_parts() if p.name == "R" and net in p.nets.values()
                        and pinmap.net(function) in p.nets.values()]
                self.assertTrue(path, f"{net}에서 {pinmap.net(function)}로 가는 직렬 저항이 없다")

    def test_spice_mapping_covers_platform(self) -> None:
        power = gen_spice.opamp_power(pb.PLATFORM_BLOCKS)
        for p in self.all_parts():
            gen_spice.part_lines(p, power)

    def test_platform_spice_files_are_fresh(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            fresh = {path.name: path.read_text(encoding="utf-8")
                     for path in gen_spice.generate(Path(directory), blocks=pb.PLATFORM_BLOCKS, prefix="platform")}
        committed = {path.name: path.read_text(encoding="utf-8") for path in pb.SPICE_DIR.glob("*.cir")}
        self.assertEqual(sorted(committed), sorted(fresh))
        for name, text in fresh.items():
            with self.subTest(name=name):
                self.assertEqual(committed[name], text, "python3 devices/bass-effector/hardware/platform_blocks.py로 다시 생성")


@unittest.skipUnless(os.environ.get("KICAD_SYMBOL_DIR"), "KICAD_SYMBOL_DIR 없음(KiCad 9.0.7 심볼)")
class PlatformSchematicTest(unittest.TestCase):
    def test_every_power_input_net_is_driven(self) -> None:
        import gen_schematic as gs
        library = gs.Library(Path(os.environ["KICAD_SYMBOL_DIR"]))
        driven, inputs = set(), {}
        for block in pb.PLATFORM_BLOCKS:
            for part in block.parts:
                if part.name == "PWR_FLAG":
                    driven.add(part.nets["1"])
                    continue
                for pin in library.pins(part.lib, part.name):
                    net = part.nets.get(pin.number)
                    if pin.unit not in (0, part.unit) or net in (None, "NC"):
                        continue
                    if pin.electrical == "power_out":
                        driven.add(net)
                    elif pin.electrical == "power_in":
                        inputs.setdefault(net, f"{part.ref}.{pin.number}")
        for net, pin in sorted(inputs.items()):
            with self.subTest(net=net, pin=pin):
                self.assertIn(net, driven)

    def test_committed_schematic_matches_regeneration(self) -> None:
        import gen_schematic as gs
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stdout(io.StringIO()):
                pb.render_schematic(gs.Library(Path(os.environ["KICAD_SYMBOL_DIR"])), Path(directory))
            for name in ("platform.kicad_sch", "platform-netlist.md"):
                with self.subTest(name=name):
                    self.assertEqual((Path(directory) / name).read_bytes(), (gs.HERE / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
