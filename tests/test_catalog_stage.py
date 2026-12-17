"""Synthetic regression examples only, not a classifier benchmark."""
import unittest
import unicodedata

from src.modules.catalog_stage import predict_stage


class StageTests(unittest.TestCase):
    def test_advisory_order(self):
        titles = [
            "Cung cấp máy bơm", "Phá dỡ tường cũ", "Đào đất móng bằng máy",
            "Gia công lắp dựng ván khuôn cột", "Lắp đặt cốt thép D16",
            "Đi ống điện âm sàn", "Đổ bê tông sàn M250", "Xây tường gạch ống 100",
            "Trát vữa mặt tường", "Chống thấm sân thượng", "Sơn phủ tường nhà",
            "Ốp lát nền gạch", "Lắp hệ thống điện chiếu sáng", "Nghiệm thu bê tông",
        ]
        for rank, title in enumerate(titles, 1):
            with self.subTest(title=title):
                prediction = predict_stage(title)
                self.assertEqual(prediction[0], rank)
                self.assertTrue(0 < prediction[2] <= 1)
                self.assertEqual(prediction, predict_stage(unicodedata.normalize("NFD", title.upper())))
        self.assertEqual(predict_stage("Cung cấp và lắp đặt máy bơm")[0], 13)

    def test_abstention(self):
        for title in ("", "000", "tường", "lắp đặt", "vận chuyển vật tư", "XYZ"):
            self.assertEqual(predict_stage(title)[:2], (0, "Cần phân loại"))
