import contextlib
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import circuit  # noqa: E402
import gen_schematic as gs  # noqa: E402


@unittest.skipUnless(os.environ.get("KICAD_SYMBOL_DIR"), "KICAD_SYMBOL_DIR 없음(KiCad 9.0.7 심볼)")
class SchematicTest(unittest.TestCase):
    def test_every_power_input_net_is_driven(self) -> None:
        library = gs.Library(Path(os.environ["KICAD_SYMBOL_DIR"]))
        driven, inputs = set(), {}
        for block in circuit.BLOCKS:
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

    def test_default_blocks_reproduce_committed_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stdout(io.StringIO()):
                gs.render(gs.Library(Path(os.environ["KICAD_SYMBOL_DIR"])), Path(directory))
            for name in ("effector.kicad_sch", "netlist.md"):
                with self.subTest(name=name):
                    self.assertEqual((Path(directory) / name).read_bytes(), (gs.HERE / name).read_bytes())

    def test_custom_name_and_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with contextlib.redirect_stdout(io.StringIO()):
                gs.render(gs.Library(Path(os.environ["KICAD_SYMBOL_DIR"])), Path(directory),
                          blocks=circuit.BLOCKS[:2], name="part", title="부분")
            self.assertTrue((Path(directory) / "part.kicad_sch").exists())
            self.assertTrue((Path(directory) / "part-netlist.md").exists())


if __name__ == "__main__":
    unittest.main()
