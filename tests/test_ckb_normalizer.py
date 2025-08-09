import unittest

from nlp.ckb_normalizer import normalize_ckb


class TestCkbNormalizer(unittest.TestCase):
    def test_letter_normalization(self):
        self.assertEqual(normalize_ckb("كوردستان"), "کوردستان")
        self.assertEqual(normalize_ckb("ي"), "ی")

    def test_digit_normalization(self):
        self.assertEqual(normalize_ckb("٢٠٢٥"), "2025")
        self.assertEqual(normalize_ckb("۱۲۳"), "123")

    def test_remove_tatweel_and_diacritics(self):
        # include tatweel and a common diacritic
        self.assertEqual(normalize_ckb("ـسَلامـ"), "سلام")

    def test_whitespace_collapse(self):
        self.assertEqual(normalize_ckb("  هاو   رێ  "), "هاو رێ")

    def test_empty_input(self):
        self.assertEqual(normalize_ckb(""), "")


if __name__ == "__main__":
    unittest.main()


