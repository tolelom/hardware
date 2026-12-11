import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ngspice_run  # noqa: E402

SPICE = ngspice_run.SPICE_DIR


@ngspice_run.requires_ngspice
class BenchTest(unittest.TestCase):
    def test_rails(self) -> None:
        r = ngspice_run.run(SPICE / "rails.cir", ["vpos_avg", "vneg_avg", "vneg_pp", "raw_pp", "vout_max", "t_90",
                                                  "c8_avg", "c9_avg", "c6_avg", "c10_avg"])
        self.assertTrue(10.3 < r["vpos_avg"] < 10.5, r["vpos_avg"])
        self.assertTrue(-10.2 < r["vneg_avg"] < -9.8, r["vneg_avg"])
        self.assertLess(r["vneg_pp"], 50e-6)
        self.assertLess(r["raw_pp"], 3e-3)
        # 그림 30: 기동 중 LT1054 VOUT(기판)이 GND 위로 올라가지 않는다
        self.assertLess(r["vout_max"], 0.1)
        self.assertLess(r["t_90"], 0.05)
        for name in ("c8_avg", "c9_avg", "c6_avg", "c10_avg"):
            with self.subTest(capacitor=name):
                self.assertGreater(r[name], 9.0)

    def test_output_stage(self) -> None:
        r = ngspice_run.run(SPICE / "output_stage.cir", ["out_pp", "out_pp_low"])
        self.assertAlmostEqual(r["out_pp"], 18.29, delta=0.1)
        self.assertAlmostEqual(r["out_pp_low"], 18.28, delta=0.1)

    def test_boot(self) -> None:
        r = ngspice_run.run(SPICE / "boot.cir", ["outc_max", "t_60dbu"])
        self.assertAlmostEqual(r["outc_max"], 3.89, delta=0.2)
        self.assertLess(r["t_60dbu"], 1.5)

    def test_input_rf_filter(self) -> None:
        text = "\n".join([
            "* 입력 RF 필터: 버퍼 출력의 잭 대비 응답", ".include opamp_rr.inc",
            ".include generated/block_D.cir", "Vpos vpos 0 10.44", "Vneg vneg 0 -10.01", "Vin in_a 0 DC 0 AC 1", "Rcodec seed_audio_in1 0 5k",
            ".ac dec 50 10 10meg", ".control", "run",
            "meas ac g20k FIND vdb(buf_out) AT=20k", "meas ac g1meg FIND vdb(buf_out) AT=1meg", ".endc", ".end"]) + "\n"
        r = ngspice_run.run_text(text, expect=["g20k", "g1meg"])
        # T3 예산(20Hz~20kHz ±1dB) 안에서 RF 필터 몫은 0.2dB 이하. 20kHz 전체 응답은 C23 몫 -0.5dB가 따로 있다(회로 설계 12절)
        self.assertGreater(r["g20k"], -0.2)
        self.assertLess(r["g1meg"], -15.0)

    @unittest.skipUnless((SPICE / "vendor" / "opa2992.lib").exists(), "TI 모델 없음(spice/README.md)")
    def test_cable_ti(self) -> None:
        r = ngspice_run.run(SPICE / "cable_ti.cir", ["step_final", "step_max", "step47n_final", "step47n_max"])
        for final, peak in (("step_final", "step_max"), ("step47n_final", "step47n_max")):
            with self.subTest(case=final):
                overshoot = (r[peak] - r[final]) / abs(r[final])
                self.assertLess(overshoot, 0.02)


if __name__ == "__main__":
    unittest.main()
