import unittest
from src.generator import ContentGenerator

class TestContentGenerator(unittest.TestCase):
    def test_mock_script(self):
        gen = ContentGenerator(mock=True)
        script = gen.generate_script('test')
        self.assertTrue(len(script) > 0)
        self.assertIn('text', script[0])

if __name__ == '__main__':
    unittest.main()
