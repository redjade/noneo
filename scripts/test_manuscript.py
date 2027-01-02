"""원고를 직접 편집할 때의 검사. uv run --no-project scripts/test_manuscript.py"""
import tempfile
import unittest
from pathlib import Path

from build import check_text, parse
from readings import preview, reading


class ManuscriptTest(unittest.TestCase):
    def parse_sample(self, body):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "01_學而.md"
            path.write_text("# 1. 학이 學而\n\n## 1.1\n\n> 子曰：「不亦說乎？」\n\n"
                            "*자왈 불역열호?*\n\n**글자** 說 열: 기쁘다\n\n" + body, "utf-8")
            return parse(path)["chs"][0]

    def test_same_length_typo(self):
        c = self.parse_sample("선생님께서 말씀하셨다.")
        self.assertEqual(check_text(c, "子曰不亦說乎"), [])
        c["rd"] = "자왈 불익열호?"
        self.assertIn("4번째 亦", check_text(c, "子曰不亦說乎")[0])

    def test_accepted_text(self):
        c = self.parse_sample("선생님께서 말씀하셨다.")
        self.assertIn("채택문", check_text(c, "子曰不亦悅乎")[0])

    def test_context(self):
        self.assertEqual(reading("1.3", "巧言令色"), "교언영색")
        self.assertEqual(reading("17.17", "巧言令色"), "교언령색")
        self.assertEqual(reading("1.10", "溫、良、恭、儉、讓"), "온량공검양")
        self.assertEqual(preview("1.1", "不亦說乎？人不知"), "불역열호? 인부지")

    def test_duplicate_blocks(self):
        for extra in ("*자왈 불역열호?*", "> 子曰", "[^1.1-1]: 첫째\n[^1.1-1]: 둘째"):
            with self.subTest(extra=extra), self.assertRaisesRegex(ValueError, "중복"):
                self.parse_sample(extra)


if __name__ == "__main__":
    unittest.main()
