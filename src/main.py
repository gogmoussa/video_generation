import argparse
import os
import time
from generator import ContentGenerator
from editor import VideoEditor

def main():
    parser = argparse.ArgumentParser(description="AI Story Video Generator")
    parser.add_argument("topic", help="The topic or short story prompt")
    parser.add_argument("--mock", action="store_true", help="Use mock generation (no API costs)")
    args = parser.parse_args()

    # Ensure output directories exist
    os.makedirs("output", exist_ok=True)
    os.makedirs("assets", exist_ok=True)

    print(f"Starting video generation for topic: {args.topic}")
    
    # 1. Generate Script
    generator = ContentGenerator(mock=args.mock)
    scenes = generator.generate_script(args.topic)
    
    if not scenes:
        print("Failed to generate script.")
        return

    print(f"Generated script with {len(scenes)} scenes.")

    # 2. Generate Assets
    processed_scenes = []
    for i, scene in enumerate(scenes):
        print(f"Generating assets for scene {i+1}...")
        
        # Paths
        timestamp = int(time.time())
        image_path = f"assets/image_{timestamp}_{i}.png"
        audio_path = f"assets/audio_{timestamp}_{i}.wav" 
        # OpenAI TTS returns mp3 by default, but we can save as whatever. 
        # Mock generates wav. Real API generates mp3 content.
        # MoviePy handles both.
        if not args.mock:
             audio_path = f"assets/audio_{timestamp}_{i}.mp3"

        # Generate Image
        if generator.generate_image(scene['image_prompt'], image_path):
            scene['image_path'] = image_path
        else:
            print("Failed to generate image, skipping scene.")
            continue

        # Generate Audio
        if generator.generate_audio(scene['text'], audio_path):
            scene['audio_path'] = audio_path
        else:
            print("Failed to generate audio, skipping scene.")
            continue
            
        processed_scenes.append(scene)

    if not processed_scenes:
        print("No scenes successfully processed.")
        return

    # 3. Create Video
    # Generate background music for the total duration (estimate 5s per scene)
    bg_music_path = "assets/background_music.wav"
    # We don't know the exact duration yet, but we can guess or calculate from processed_scenes
    # For now, let's just generate a 60s track which will be trimmed anyway
    bg_music_path = generator.generate_background_music(bg_music_path, duration=60)

    editor = VideoEditor()
    output_filename = f"output/story_{int(time.time())}.mp4"
    editor.create_video(processed_scenes, output_filename, background_music=bg_music_path)
    
    print(f"Video generated successfully: {output_filename}")

if __name__ == "__main__":
    main()
