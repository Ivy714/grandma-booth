"""替身遊戲要符合 core/models.py 的 GameSession 約定；B 的真實遊戲也可以拿這份測試來對照。"""
import unittest

from tests._common import PROJECT_DIR  # noqa: F401

from core.models import PHASE_FINISHED, GameResult
from stubs.fake_game import FakeGame, fake_partners, fake_top_scores


def run_to_end(game, limit=5000, dt=0.1):
    game.start()
    for _ in range(limit):
        game.update(dt)
        if game.phase == PHASE_FINISHED:
            return game.result
    raise AssertionError("遊戲沒有結束")


class FakeGameTest(unittest.TestCase):
    def test_fails_at_requested_level(self):
        r = run_to_end(FakeGame(autoplay=True, fail_at=5, seed=1))
        self.assertIsInstance(r, GameResult)
        self.assertFalse(r.passed)
        self.assertEqual(r.fail_level, 5)
        self.assertEqual(r.max_level, 5)

    def test_clears_all_levels(self):
        r = run_to_end(FakeGame(autoplay=True, fail_at=None, seed=2))
        self.assertTrue(r.passed)
        self.assertIsNone(r.fail_level)
        self.assertEqual(r.max_level, 10)

    def test_wrong_key_fails(self):
        g = FakeGame(seed=3)
        g.start()
        for _ in range(200):                      # 等到輪到玩家
            g.update(0.1)
            if g.phase == "input":
                break
        wrong = next(c for c in ("red", "yellow", "blue", "green") if c != g._seq[0])
        g.press(wrong)
        self.assertEqual(g.phase, "failed")

    def test_partners_unlock_with_progress(self):
        self.assertEqual(fake_partners(GameResult(fail_level=2)), ["grandma"])
        self.assertIn("idol_a", fake_partners(GameResult(fail_level=5)))
        self.assertEqual(len(fake_partners(GameResult(passed=True))), 3)

    def test_scores_shape(self):
        for row in fake_top_scores(3):
            self.assertTrue({"nickname", "max_level", "passed", "duration_sec"} <= set(row))


if __name__ == "__main__":
    unittest.main()
