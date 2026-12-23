"""A tiny notes app with a deliberate persistence bug for the demo."""
from pathlib import Path


class Note:
    def __init__(self, title="Spring"):
        self.title = title
        self.original = title

    def rename(self, title):
        self.title = title

    def save(self, path):
        Path(path).write_text(self.original, encoding="utf-8")

    @classmethod
    def open(cls, path):
        return cls(Path(path).read_text(encoding="utf-8"))
