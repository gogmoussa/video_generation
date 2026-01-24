import os
import json
import random
import requests
import struct
import wave
import torch
from PIL import Image
from dotenv import load_dotenv
from openai import OpenAI
try:
    from diffusers import AutoPipelineForText2Image
except ImportError:
    AutoPipelineForText2Image = None

load_dotenv()

class ContentGenerator:
    def __init__(self, mock=False):
        self.mock = mock
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.ai_provider = os.getenv("AI_PROVIDER", "openai").lower()
        self.ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3")
        self.local_image_model = os.getenv("LOCAL_IMAGE_MODEL", "stabilityai/sd-turbo")
        self.voice = os.getenv("VOICE", "en-US-GuyNeural")
        self.image_pipe = None

        if self.ai_provider == "local" and not self.mock:
            print(f"Using Local AI (Ollama) at {self.ollama_base_url} with model {self.ollama_model}")
            print(f"Local Image Model: {self.local_image_model}")
        
        # Check for OpenAI Key if we might need it (or if provider is openai)
        if not self.mock and self.api_key and self.api_key != "your_key_here":
            try:
                self.client = OpenAI(api_key=self.api_key)
            except:
                print("Failed to initialize OpenAI client.")
                self.client = None
        else:
             self.client = None

        # If provider is OpenAI but no client, switch to mock? 
        # Actually logic is complex. unique "mock" flag vs per-service.
        # For now: if self.client is None, image/audio will fail unless we use mock implementation.

    def generate_script(self, topic):
        """
        Generates a script based on the topic.
        Returns a list of dictionaries: [{"text": "...", "image_prompt": "..."}]
        """
        if self.mock:
            return self._mock_script(topic)
        
        if self.ai_provider == "local":
            return self._generate_script_ollama(topic)
        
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

    def generate_image(self, prompt, output_path, width=720, height=1280):
        """
        Generates an image for the prompt and saves it to output_path.
        """
        if self.mock:
            return self._mock_image(output_path)
        
        # Use Local Diffusers if in local mode
        if self.ai_provider == "local":
            path = self._generate_image_local_diffusers(prompt, output_path, width=width, height=height)
            if path:
                return path
            # Fallback to Pollinations (Pollinations handles dimensions via URL)
            return self._generate_image_pollinations(prompt, output_path)
        
        # OpenAI DALL-E
        if not hasattr(self, 'client') or not self.client:
            return self._mock_image(output_path)
        
        print(f"Generating image with DALL-E for prompt: {prompt}")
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
        
        # Use neural TTS (Edge-TTS) if in local mode
        if self.ai_provider == "local":
            # First try edge-tts (neural), fallback to pyttsx3 (system)
            path = self._generate_audio_edge_tts(text, output_path)
            if path:
                return path
            return self._generate_audio_pyttsx3(text, output_path)
        
        # OpenAI TTS
        if not hasattr(self, 'client') or not self.client:
            return self._mock_audio(output_path)
        
        print(f"Generating audio with OpenAI TTS for text: {text}")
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

    def _generate_script_ollama(self, topic):
        print(f"Generating script with Ollama for topic: {topic}")
        try:
            prompt = f"""
            Create a short story about: {topic}.
            
            You MUST output a JSON object with this EXACT structure:
            {{
              "scenes": [
                {{
                  "text": "Narration for scene 1",
                  "image_prompt": "Visual description for scene 1"
                }},
                ...
              ]
            }}
            
            Make it 4-6 scenes.
            For "image_prompt", include 'cinematic lighting', 'high detail', 'digital art'.
            """
            
            # Using OpenAI-compatible endpoint provided by Ollama
            headers = {"Content-Type": "application/json"}
            payload = {
                "model": self.ollama_model,
                "messages": [
                    {"role": "system", "content": "You are a storyteller. You ONLY output JSON with a 'scenes' array. No preamble."},
                    {"role": "user", "content": prompt}
                ],
                "format": "json",
                "stream": False
            }
            
            # Adjust URL if it ends with /v1
            url = self.ollama_base_url
            if url.endswith("/v1"):
                 url = url.replace("/v1", "/api/chat")
            elif not url.endswith("/api/chat"):
                 # Default to standard ollama chat endpoint if not specified
                 url = f"{url.rstrip('/')}/api/chat"

            # Revert to standard OpenAI compatible chat completion if the user really wants to use the /v1 endpoint
            # But here I'll use the native Ollama API for simplicity with 'format': 'json' feature which is robust.
            # Actually, standardizing on the /v1 chat/completions endpoint is better if Ollama supports it fully with json mode.
            # Let's stick to the Plan: use requests to call Ollama.
            
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            
            result = response.json()
            content = result.get('message', {}).get('content', '')
            
            data = json.loads(content)
            return data.get("scenes", [])
            
        except Exception as e:
            print(f"Error generating script with Ollama: {e}")
            return []

    def _init_local_image_pipeline(self):
        if self.image_pipe is not None:
            return True
        
        if AutoPipelineForText2Image is None:
            print("Error: diffusers library not installed.")
            return False
            
        print(f"Loading local image model: {self.local_image_model}...")
        try:
            device = "cuda" if torch.cuda.is_available() else "cpu"
            print(f"Using device: {device}")
            
            # Use float16 on GPU to save VRAM, float32 on CPU
            dtype = torch.float16 if device == "cuda" else torch.float32
            
            self.image_pipe = AutoPipelineForText2Image.from_pretrained(
                self.local_image_model, 
                torch_dtype=dtype, 
                variant="fp16" if device == "cuda" else None,
                use_safetensors=True
            )
            
            if device == "cuda":
                # MEMORY OPTIMIZATIONS FOR 6GB VRAM
                print("Applying memory optimizations for 6GB VRAM...")
                try:
                    # Offloads parts of the model to CPU when not active (needs 'accelerate')
                    self.image_pipe.enable_model_cpu_offload()
                    # Processes VAE in tiles/slices to prevent OOM on high-res images
                    self.image_pipe.enable_vae_slicing()
                    self.image_pipe.enable_vae_tiling()
                    # For SDXL and high resolutions, this is helpful
                    self.image_pipe.enable_attention_slicing()
                except Exception as opt_e:
                    print(f"Warning: Some optimizations could not be applied: {opt_e}")
                    self.image_pipe.to(device)
            else:
                self.image_pipe.to(device)

            print("✓ Local image model loaded.")
            return True
        except Exception as e:
            print(f"Failed to load local image model: {e}")
            return False

    def _generate_image_local_diffusers(self, prompt, output_path, width=720, height=1280):
        if not self._init_local_image_pipeline():
            return None
            
        print(f"Generating local image ({width}x{height}) with diffusers for: {prompt[:50]}...")
        try:
            # Better quality tuning for SD-Turbo / SDXL-Turbo
            model_id_lower = self.local_image_model.lower()
            is_turbo = "turbo" in model_id_lower
            is_sdxl = "sdxl" in model_id_lower
            
            # Optimization: SDXL-Turbo performs best at 1-4 steps
            if is_sdxl and is_turbo:
                num_inference_steps = 4 
                guidance_scale = 0.0
            elif is_turbo:
                num_inference_steps = 8
                guidance_scale = 0.0
            else:
                num_inference_steps = 30
                guidance_scale = 7.5
            
            # Automatically enhance the prompt for a "Cinematic TikTok" look
            # SDXL handles shorter prompts better but style keywords help
            enhanced_prompt = f"{prompt}, cinematic vertical shot, highly detailed, 8k, professional photography, vivid colors, masterwork"
            negative_prompt = "lowres, text, error, cropped, worst quality, low quality, jpeg artifacts, ugly, duplicate, morbid, mutilated, out of frame, extra fingers, mutated hands, poorly drawn hands, poorly drawn face, mutation, deformed, blurry, dehydrated, bad anatomy, bad proportions, extra limbs, cloned face, disfigured, gross proportions, malformed limbs, missing arms, missing legs, extra arms, extra legs, fused fingers, too many fingers, long neck, username, watermark, signature"
            
            image = self.image_pipe(
                prompt=enhanced_prompt, 
                negative_prompt=negative_prompt,
                num_inference_steps=num_inference_steps, 
                guidance_scale=guidance_scale,
                width=width,
                height=height
            ).images[0]
            
            image.save(output_path)
            return output_path
        except Exception as e:
            print(f"Error in local image generation: {e}")
            return None

    def _generate_image_pollinations(self, prompt, output_path):
        """
        Generates an image using Pollinations.ai (free, no API key needed).
        """
        print(f"Generating image with Pollinations.ai for prompt: {prompt[:50]}...")
        import urllib.parse
        import time
        
        # URL encode the prompt
        encoded_prompt = urllib.parse.quote(prompt)
        # Pollinations.ai endpoint
        url = f"https://image.pollinations.ai/prompt/{encoded_prompt}?width=1024&height=1024&nologo=true"
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                # Download the image
                response = requests.get(url, timeout=60)
                response.raise_for_status()
                
                # Save to file
                with open(output_path, 'wb') as handler:
                    handler.write(response.content)
                
                print(f"✓ Image generated successfully (attempt {attempt + 1})")
                return output_path
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2) # Wait before retry
                else:
                    print("All attempts failed. Falling back to placeholder image...")
                    return self._mock_image(output_path)

    async def _generate_audio_edge_tts_async(self, text, output_path, voice=None):
        import edge_tts
        v = voice or self.voice
        communicate = edge_tts.Communicate(text, v)
        await communicate.save(output_path)
        return output_path

    def _generate_audio_edge_tts(self, text, output_path):
        """
        Generates high-quality neural audio using Microsoft Edge TTS (Free).
        """
        print(f"Generating neural audio with Edge-TTS for: {text[:50]}...")
        import asyncio
        import os
        
        # Default to mp3 as it's the standard for edge-tts
        mp3_path = output_path.replace('.wav', '.mp3') if output_path.endswith('.wav') else output_path
        
        try:
            # edge-tts is async, so we wrap it
            asyncio.run(self._generate_audio_edge_tts_async(text, mp3_path))
            return mp3_path
        except Exception as e:
            print(f"Edge-TTS failed: {e}. Falling back to system TTS...")
            return None

    def _generate_audio_pyttsx3(self, text, output_path):
        """
        Generates audio using pyttsx3 (system TTS).
        """
        print(f"Generating audio with pyttsx3 for text: {text[:50]}...")
        try:
            import pyttsx3
            
            # Initialize TTS engine
            engine = pyttsx3.init()
            
            # Optional: Configure voice properties
            engine.setProperty('rate', 150)    # Speed of speech (words per minute)
            engine.setProperty('volume', 0.9)  # Volume (0.0 to 1.0)
            
            # Save as .wav (pyttsx3 saves as wav)
            wav_path = output_path.replace('.mp3', '.wav') if output_path.endswith('.mp3') else output_path
            
            # Generate and save audio
            engine.save_to_file(text, wav_path)
            engine.runAndWait()
            
            print(f"✓ Audio generated successfully")
            return wav_path
        except Exception as e:
            print(f"Error generating audio with pyttsx3: {e}")
            print("Falling back to mock audio...")
            return self._mock_audio(output_path)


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
        from PIL import ImageDraw
        
        # Create a nice gradient placeholder image
        width, height = 1024, 1024
        img = Image.new('RGB', (width, height))
        
        # Generate a pleasant gradient (pick from a set of nice color schemes)
        color_schemes = [
            ((30, 60, 114), (42, 82, 152)),    # Deep blue
            ((116, 36, 145), (186, 67, 118)),  # Purple/magenta
            ((15, 82, 85), (80, 162, 162)),    # Teal
            ((44, 62, 80), (52, 73, 94)),      # Dark slate
            ((142, 68, 173), (155, 89, 182)),  # Amethyst
        ]
        
        # Pick a random scheme
        idx = hash(output_path) % len(color_schemes)
        color_top, color_bottom = color_schemes[idx]
        
        # Create gradient
        for y in range(height):
            ratio = y / height
            r = int(color_top[0] * (1 - ratio) + color_bottom[0] * ratio)
            g = int(color_top[1] * (1 - ratio) + color_bottom[1] * ratio)
            b = int(color_top[2] * (1 - ratio) + color_bottom[2] * ratio)
            for x in range(width):
                img.putpixel((x, y), (r, g, b))
        
        # Add placeholder text
        draw = ImageDraw.Draw(img)
        text = "Scene Placeholder"
        # Draw text in center (basic approach without custom font)
        text_bbox = draw.textbbox((0, 0), text)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        x = (width - text_width) // 2
        y = (height - text_height) // 2
        # Draw shadow
        draw.text((x+2, y+2), text, fill=(0, 0, 0, 128))
        # Draw text
        draw.text((x, y), text, fill=(255, 255, 255))
        
        img.save(output_path)
        return output_path

    def _mock_audio(self, output_path):
        print(f"[MOCK] Generating audio at {output_path}")
        import math
        
        # Generate clean 3-second audio with a gentle tone
        sample_rate = 22050  # Lower sample rate for smaller files
        duration = 3  # seconds
        frequency = 440  # Hz (A4 note)
        
        # Always save as .wav
        wav_path = output_path.replace('.mp3', '.wav') if output_path.endswith('.mp3') else output_path
        
        try:
            with wave.open(wav_path, 'w') as wav_file:
                wav_file.setnchannels(1)  # Mono
                wav_file.setsampwidth(2)  # 16-bit
                wav_file.setframerate(sample_rate)
                
                # Generate samples
                samples = []
                num_samples = sample_rate * duration
                for i in range(num_samples):
                    t = i / sample_rate
                    # Gentle fade in/out envelope
                    if t < 0.2:
                        amplitude = t / 0.2
                    elif t > duration - 0.2:
                        amplitude = (duration - t) / 0.2
                    else:
                        amplitude = 1.0
                    
                    # Generate a gentle sine wave at low volume (3000 out of 32767 max)
                    sample = int(amplitude * 3000 * math.sin(2 * math.pi * frequency * t))
                    # Clamp to valid range
                    sample = max(-32767, min(32767, sample))
                    samples.append(sample)
                
                # Pack as 16-bit signed integers, little-endian
                for sample in samples:
                    wav_file.writeframes(struct.pack('<h', sample))
            
            return wav_path
        except Exception as e:
            print(f"Failed to create mock audio: {e}")
            # Create silent audio as fallback
            try:
                with wave.open(wav_path, 'w') as wav_file:
                    wav_file.setnchannels(1)
                    wav_file.setsampwidth(2)
                    wav_file.setframerate(sample_rate)
                    # 3 seconds of silence
                    silent_data = b'\x00\x00' * (sample_rate * duration)
                    wav_file.writeframes(silent_data)
                return wav_path
                return output_path
            except:
                return output_path

    def generate_background_music(self, output_path, duration):
        """Generates a soft ambient background music track."""
        print(f"Generating ambient background music ({duration}s)...")
        import numpy as np
        import wave
        import struct
        
        sample_rate = 22050
        num_samples = int(sample_rate * duration)
        t = np.linspace(0, duration, num_samples, False)
        
        # Create a complex drone (multiple low frequencies)
        frequencies = [55, 110, 165, 220] # Low A notes/harmonics
        audio = np.zeros(num_samples)
        
        for freq in frequencies:
            # Add some subtle modulation to each frequency
            modulation = 0.5 * np.sin(2 * np.pi * 0.2 * t)
            audio += np.sin(2 * np.pi * (freq + modulation) * t)
        
        # Normalize and reduce volume (background music should be quiet)
        audio = audio / np.max(np.abs(audio)) * 0.1
        
        # Fade in and out
        fade_len = min(int(sample_rate * 2), num_samples // 2)
        fade_in = np.linspace(0, 1, fade_len)
        fade_out = np.linspace(1, 0, fade_len)
        audio[:fade_len] *= fade_in
        audio[-fade_len:] *= fade_out
        
        # Convert to 16-bit PCM
        audio_int = (audio * 32767).astype(np.int16)
        
        # Save as wav
        try:
            with wave.open(output_path, 'w') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_int.tobytes())
            return output_path
        except Exception as e:
            print(f"Error saving background music: {e}")
            return None
