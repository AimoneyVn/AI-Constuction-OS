import unittest
import importlib

class ExportDependencies(unittest.TestCase):
    def test_required_export_libraries(self):
        for name in ("openpyxl", "docx"):
            with self.subTest(library=name):
                self.assertIsNotNone(importlib.import_module(name))
