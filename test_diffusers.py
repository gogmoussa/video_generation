import torch
from diffusers import AutoPipelineForText2Image
import os

model_id = "stabilityai/sd-turbo"
device = "cuda" if torch.cuda.is_available() else "cpu"
dtype = torch.float16 if device == "cuda" else torch.float32
variant = "fp16" if device == "cuda" else None

print(f"Loading {model_id} on {device}...")
try:
    pipe = AutoPipelineForText2Image.from_pretrained(
        model_id, 
        torch_dtype=dtype,
        variant=variant
    )
    pipe.to(device)
    
    prompt = "A simple red apple"
    print(f"Generating image for: {prompt}...")
    image = pipe(prompt, num_inference_steps=1).images[0]
    image.save("test_image.png")
    print("✓ Image saved to test_image.png")
except Exception as e:
    print(f"Error: {e}")
