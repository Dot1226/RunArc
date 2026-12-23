import tempfile
import unittest
from pathlib import Path
from notes import Note


class Notes(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "title.txt"

    def test_rename(self):
        note = Note()
        note.rename("Summer")
        self.assertEqual(note.title, "Summer")

    def test_save(self):
        Note().save(self.file)
        self.assertTrue(self.file.exists())

    def test_reopen(self):
        Note("Spring").save(self.file)
        self.assertEqual(Note.open(self.file).title, "Spring")

    def test_round_trip(self):
        note = Note("Spring")
        note.rename("Summer")
        note.save(self.file)
        self.assertEqual(Note.open(self.file).title, "Summer")
