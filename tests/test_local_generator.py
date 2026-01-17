import unittest
from unittest.mock import patch, MagicMock
from src.generator import ContentGenerator
import os

class TestLocalGenerator(unittest.TestCase):
    def setUp(self):
        self.env_patcher = patch.dict(os.environ, {
            "AI_PROVIDER": "local", 
            "OLLAMA_BASE_URL": "http://localhost:11434/v1",
            "OLLAMA_MODEL": "test-model"
        })
        self.env_patcher.start()

    def tearDown(self):
        self.env_patcher.stop()

    @patch('requests.post')
    def test_ollama_script_generation(self, mock_post):
        # Mock response from Ollama
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "message": {
                "content": '{"scenes": [{"text": "Scene 1", "image_prompt": "Prompt 1"}]}'
            }
        }
        mock_post.return_value = mock_response

        gen = ContentGenerator(mock=False)
        script = gen.generate_script("test topic")

        self.assertEqual(len(script), 1)
        self.assertEqual(script[0]['text'], "Scene 1")
        
        # Verify call arguments
        args, kwargs = mock_post.call_args
        self.assertIn("api/chat", args[0])
        self.assertEqual(kwargs['json']['model'], "test-model")
        self.assertEqual(kwargs['json']['format'], "json")

if __name__ == '__main__':
    unittest.main()
