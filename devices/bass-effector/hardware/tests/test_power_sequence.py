import sys
import unittest
from pathlib import Path

HARDWARE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HARDWARE))
sys.path.insert(0, str(HARDWARE / "spice"))

import ngspice_run  # noqa: E402
import power_sequence as ps  # noqa: E402

BOOT_DELAY_MAX = 1.0


class CornerTest(unittest.TestCase):
    def test_unplug_corners_span_every_tolerance(self) -> None:
        corners = ps.unplug_corners()
        self.assertEqual({c.vin for c in corners}, set(ps.OPERATING_VIN))
        self.assertEqual({c.bulk_scale for c in corners}, {1 - ps.ELECTROLYTIC_TOLERANCE, 1 + ps.ELECTROLYTIC_TOLERANCE})
        self.assertEqual({c.en_threshold for c in corners}, set(ps.EN_UVLO))
        self.assertEqual({c.temperature for c in corners}, set(ps.TEMPERATURES))
        self.assertEqual(len(corners), 2 ** 6)


class StopTimeTest(unittest.TestCase):
    def test_margin_counts_from_trip_to_stop(self) -> None:
        trace = [(0.0, 12.0, 1.0), (0.010, 7.3, 1.0), (0.011, 7.1, 1.0), (0.020, 6.0, 1.0), (0.021, 5.9, 0.0)]
        self.assertAlmostEqual(ps.run_margin(trace, trip=7.2), 0.010)

    def test_stop_before_trip_is_negative(self) -> None:
        # 승강압이 감시 문턱 전에 멈추면 K1이 켜진 채 레일이 무너진다
        trace = [(0.0, 18.0, 1.0), (0.050, 12.0, 0.0), (0.200, 7.0, 0.0)]
        self.assertLess(ps.run_margin(trace, trip=7.2), 0)


@ngspice_run.requires_ngspice
class PowerSequenceTest(unittest.TestCase):
    def test_efuse_fault_holds_buckboost_off_at_top_of_input_range(self) -> None:
        # 보호 IC가 출력을 올리는 동안(FLT 낮음) 최고 입력, 다이오드가 가장 큰 0°C에서도 승강압 EN이 UVLO 문턱 아래다.
        # 깨지면: 보호 IC가 출력을 올리는 중에 승강압이 부하를 끌어 보호 IC가 기동 발열로 꺼진다
        en = ps.startup_en(max(ps.OPERATING_VIN), min(ps.TEMPERATURES))
        self.assertLess(en, min(ps.EN_UVLO))

    def test_unplug_keeps_buckboost_running_until_k1_releases(self) -> None:
        # 어댑터를 뽑으면(잭이든 콘센트든 FLT는 바로 낮아진다) 감시 IC 문턱을 지난 뒤
        # 입력 필터 + K1 릴리즈 최대 3ms + 여유 3ms 동안 승강압이 VSYS를 붙잡는다. 공차 끝 조합 전부.
        # 깨지면: 어댑터가 빠질 때 K1이 풀리기 전에 레일이 무너져 앰프로 팝이 나간다
        for corner in ps.unplug_corners():
            with self.subTest(corner=corner):
                self.assertGreaterEqual(ps.unplug_margin(corner), ps.K1_RELEASE_BUDGET)

    def test_boot_waits_less_than_a_second_at_low_input(self) -> None:
        # 최저 입력, C 공차 위 끝, EN 문턱 위 끝에서도 보호 IC 기동이 끝난 뒤 1초 안에 승강압이 켜진다.
        # 깨지면: 어댑터를 꽂고 소리가 나기까지 체감될 만큼 늦어진다
        delay = ps.boot_delay(min(ps.OPERATING_VIN), max(ps.EN_UVLO), 1 + ps.CERAMIC_TOLERANCE)
        self.assertLess(delay, BOOT_DELAY_MAX)


if __name__ == "__main__":
    unittest.main()
