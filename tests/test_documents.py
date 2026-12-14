import unittest
from src.modules.documents import Document, missing_documents

class DocumentTests(unittest.TestCase):
    def test_scope_isolation(self):
        docs = [Document("p","s","diary","demo"), Document("other","s","test","demo"), Document("p","other","test","demo")]
        self.assertEqual(missing_documents("p","s",["diary","test"],docs),["test"])

    def test_blank_reference_and_duplicates(self):
        docs = [Document("p","s","test"," "),Document("p","s","diary","demo")]
        self.assertEqual(missing_documents("p","s",["test","test","diary"],docs),["test"])

    def test_empty_scope(self):
        with self.assertRaises(ValueError):
            missing_documents("p","",[],[])
