import os
import json
import random
import requests
import struct
import wave
from PIL import Image
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

class ContentGenerator:
    def __init__(self, mock=False):
        self.mock = mock
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.mock and not self.api_key:
             print("Warning: OPENAI_API_KEY not found. Switching to mock mode.")
             self.mock = True
        
        if not self.mock:
            self.client = OpenAI(api_key=self.api_key)

    def generate_script(self, topic):
        """
        Generates a script based on the topic.
        Returns a list of dictionaries: [{"text": "...", "image_prompt": "..."}]
        """
        if self.mock:
            return self._mock_script(topic)
        
        print(f"Generating real script for topic: {topic}")
        try:
            prompt = f"""
            Create a short story about: {topic}.
            Output a JSON object with a key "scenes" which is a list.
            Each item in "scenes" must have:
            - "text": The narration text for this scene (1-2 sentences).
            - "image_prompt": A detailed description to generate an image for this scene.
            Make it around 3-5 scenes.
            """
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a creative screenwriter helper. You output valid JSON only."},
                    {"role": "user", "content": prompt}
                ],
                response_format={ "type": "json_object" }
            )
            content = response.choices[0].message.content
            data = json.loads(content)
            return data.get("scenes", [])
        except Exception as e:
            print(f"Error generating script: {e}")
            return []

    def generate_image(self, prompt, output_path):
        """
        Generates an image for the prompt and saves it to output_path.
        """
        if self.mock:
            return self._mock_image(output_path)
        
        print(f"Generating real image for prompt: {prompt}")
        try:
            response = self.client.images.generate(
                model="dall-e-3",
                prompt=prompt,
                size="1024x1024",
                quality="standard",
                n=1,
            )
            image_url = response.data[0].url
            img_data = requests.get(image_url).content
            with open(output_path, 'wb') as handler:
                handler.write(img_data)
            return output_path
        except Exception as e:
            print(f"Error generating image: {e}")
            return None

    def generate_audio(self, text, output_path):
        """
        Generates audio for the text and saves it to output_path.
        """
        if self.mock:
            return self._mock_audio(output_path)
        
        print(f"Generating real audio for text: {text}")
        try:
            response = self.client.audio.speech.create(
                model="tts-1",
                voice="alloy",
                input=text
            )
            response.stream_to_file(output_path)
            return output_path
        except Exception as e:
            print(f"Error generating audio: {e}")
            return None

    def _mock_script(self, topic):
        print(f"[MOCK] Generating script for: {topic}")
        return [
            {
                "text": "Once upon a time, in a digital world far away.",
                "image_prompt": "A futuristic digital city with glowing neon lights, cyberpunk style"
            },
            {
                "text": "There lived an AI who loved to tell stories.",
                "image_prompt": "A friendly robot sitting in a library reading a glowing book"
            },
            {
                "text": "And everyone lived happily ever after.",
                "image_prompt": "A sunset over the digital city, peaceful atmosphere"
            }
        ]

    def _mock_image(self, output_path):
        print(f"[MOCK] Generating image at {output_path}")
        # Create a random colored image
        color = (random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
        img = Image.new('RGB', (1024, 1024), color=color)
        img.save(output_path)
        return output_path

    def _mock_audio(self, output_path):
        print(f"[MOCK] Generating audio at {output_path}")
        try:
            with wave.open(output_path, 'w') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(44100)
                # 3 seconds of silence/dummy
                data = struct.pack('<h', 0) * 44100 * 3
                wav_file.writeframes(data)
        except Exception as e:
            print(f"Failed to create mock audio: {e}")
        return output_path
