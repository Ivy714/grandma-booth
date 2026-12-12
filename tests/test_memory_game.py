"""
遊戲邏輯（整合同學的難度設計）。這些測試同時確認 MemoryGame 符合 core/models.py 的 GameSession 約定。
"""
import unittest
from unittest import mock

from tests._common import PROJECT_DIR  # noqa: F401

from core.models import (
    GameResult, PHASE_FAILED, PHASE_FINISHED, PHASE_INPUT, PHASE_LEVEL_PASS, PHASE_SHOWING,
)
from game import memory_game
from game.memory_game import ENGINE_COLORS, MemoryGame, TIMINGS, get_partners

DT = 0.05


def run(game, until=PHASE_FINISHED, limit=6000):
    for _ in range(limit):
        game.update(DT)
        if game.phase == until:
            return
    raise AssertionError(f"沒有走到 {until}，停在 {game.phase}")


class DifficultyTest(unittest.TestCase):
    """難度以同學的設計為準。"""

    def test_timing_table(self):
        self.assertEqual(len(TIMINGS), 10)
        self.assertEqual(TIMINGS[0], (1.0, 0.5))
        self.assertEqual(TIMINGS[-1], (0.4, 0.3))

    def test_sequence_grows_by_one_per_level_from_5_to_14(self):
        g = MemoryGame(seed=1, autoplay=True)
        g.start()
        lengths, snapshots = [], []
        last = None
        for _ in range(20000):
            g.update(DT)
            if g._engine.phase == "prepare" and g._engine.passed != last:
                last = g._engine.passed
                lengths.append(len(g._engine.sequence))
                snapshots.append(list(g._engine.sequence))
            if g.phase == PHASE_FINISHED:
                break
        self.assertEqual(lengths, list(range(5, 15)))
        for before, after in zip(snapshots, snapshots[1:]):     # 累積式：前面的序列不變
            self.assertEqual(after[:len(before)], before)


class SessionContractTest(unittest.TestCase):
    def test_fails_at_requested_level_with_project_definitions(self):
        g = MemoryGame(seed=2, autoplay=True, fail_at=5)
        g.start()
        run(g)
        r = g.result
        self.assertIsInstance(r, GameResult)
        self.assertFalse(r.passed)
        self.assertEqual(r.fail_level, 5)
        self.assertEqual(r.max_level, 5)               # 專案定義：抵達的關卡（不是「過了幾關」）
        self.assertGreater(r.duration_sec, 0)

    def test_clearing_all_levels(self):
        g = MemoryGame(seed=3, autoplay=True)
        g.start()
        run(g)
        r = g.result
        self.assertTrue(r.passed)
        self.assertIsNone(r.fail_level)
        self.assertEqual(r.max_level, 10)

    def test_failure_has_a_visible_failed_phase_with_a_scolding(self):
        g = MemoryGame(seed=4, autoplay=True, fail_at=2)
        g.start()
        run(g, PHASE_FAILED)
        self.assertTrue(g.message)
        self.assertIsNone(g.result)                     # 還沒結束，阿嬤正在罵
        t = 0.0
        while g.phase == PHASE_FAILED:
            g.update(DT)
            t += DT
        self.assertAlmostEqual(t, memory_game.FAIL_HOLD, delta=0.2)
        self.assertEqual(g.phase, PHASE_FINISHED)

    def test_phases_and_colors_are_valid_names(self):
        g = MemoryGame(seed=5, autoplay=True, fail_at=3)
        g.start()
        phases, colors = set(), set()
        for _ in range(5000):
            g.update(DT)
            phases.add(g.phase)
            if g.flash_color:
                colors.add(g.flash_color)
            if g.phase == PHASE_FINISHED:
                break
        self.assertTrue({PHASE_SHOWING, PHASE_INPUT, PHASE_LEVEL_PASS, PHASE_FAILED, PHASE_FINISHED} <= phases)
        self.assertTrue(colors <= set(ENGINE_COLORS))

    def test_press_by_name_maps_to_the_right_color(self):
        g = MemoryGame(seed=6)
        g.start()
        run(g, PHASE_INPUT)
        first = g._engine.sequence[0]
        g.press(ENGINE_COLORS[first])
        self.assertEqual(g.input_progress[0], 1)
        wrong = ENGINE_COLORS[(g._engine.sequence[1] + 1) % 4]
        g.press(wrong)
        self.assertEqual(g.phase, PHASE_FAILED)

    def test_presses_outside_input_phase_are_ignored(self):
        g = MemoryGame(seed=7)
        g.start()
        g.press("red")                                  # 還在播放題目
        self.assertEqual(g.phase, PHASE_SHOWING)
        g.press("not-a-color")
        self.assertEqual(g.phase, PHASE_SHOWING)

    def test_input_progress_and_level_properties(self):
        g = MemoryGame(seed=8)
        g.start()
        self.assertEqual(g.level, 1)
        self.assertEqual(g.input_progress, (0, 5))


class PartnersAndDialogueTest(unittest.TestCase):
    def test_default_unlock_rules(self):
        with mock.patch.object(memory_game, "_load_json", return_value=None):
            self.assertEqual(get_partners(GameResult(fail_level=2)), ["grandma"])
            self.assertEqual(get_partners(GameResult(fail_level=5)), ["grandma", "lucky", "classic"])
            self.assertEqual(get_partners(GameResult(fail_level=9)), ["grandma", "lucky", "classic"])
            self.assertEqual(
                get_partners(GameResult(passed=True, max_level=10)),
                ["grandma", "lucky", "classic", "idol_v"],
            )

    def test_custom_rules_unknown_ids_dropped_and_grandma_fallback(self):
        rules = {"fail": [{"levels": [1, 10], "partners": ["nobody"]}], "passed": ["idol_v"]}
        with mock.patch.object(memory_game, "_load_json", return_value=rules):
            self.assertEqual(get_partners(GameResult(fail_level=3)), ["grandma"])
            self.assertEqual(get_partners(GameResult(passed=True)), ["idol_v"])

    def test_broken_rules_file_falls_back_to_defaults(self):
        with mock.patch.object(memory_game, "_load_json", return_value=["壞掉的格式"]):
            self.assertEqual(get_partners(GameResult(fail_level=5)), ["grandma", "lucky", "classic"])

    def test_shipped_json_files_are_valid(self):
        self.assertIsInstance(memory_game._load_json("dialogue.json"), dict)
        self.assertIsInstance(memory_game._load_json("unlock_rules.json"), dict)

    def test_dialogue_falls_back_to_defaults_when_file_is_empty(self):
        with mock.patch.object(memory_game, "_load_json", return_value=None):
            d = memory_game.load_dialogue()
        self.assertEqual(d, memory_game.DEFAULT_DIALOGUE)
        self.assertTrue(memory_game.get_intro_line())

    def test_failure_lines_depend_on_level(self):
        d = {"fail": {"early": ["E"], "mid": ["M"], "late": ["L"]}}
        rng = memory_game.random.Random(0)
        self.assertEqual(memory_game.pick_line(d, "fail", rng, level=2), "E")
        self.assertEqual(memory_game.pick_line(d, "fail", rng, level=5), "M")
        self.assertEqual(memory_game.pick_line(d, "fail", rng, level=9), "L")


if __name__ == "__main__":
    unittest.main()
