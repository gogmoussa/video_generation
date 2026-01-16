import unittest
import os
from src.editor import VideoEditor

class TestVideoEditor(unittest.TestCase):
    def test_editor_init(self):
        editor = VideoEditor()
        self.assertIsInstance(editor, VideoEditor)

if __name__ == '__main__':
    unittest.main()
