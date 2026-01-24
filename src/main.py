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
    # Social Media Dimensions (Vertical)
    # Note: 720x1280 is a good standard for SD generation that isn't too heavy for VRAM
    WIDTH, HEIGHT = 1024, 1024
    
    processed_scenes = []
    for i, scene in enumerate(scenes):
        print(f"\n--- Generating Scene {i+1}/{len(scenes)} ---")
        
        # Paths
        timestamp = int(time.time())
        image_path = f"assets/image_{timestamp}_{i}.png"
        audio_path = f"assets/audio_{timestamp}_{i}.mp3"

        # Generate Image (with vertical dimensions)
        image_result = generator.generate_image(scene['image_prompt'], image_path, width=WIDTH, height=HEIGHT)
        if image_result:
            scene['image_path'] = image_result
        else:
            print("❌ Failed to generate image, skipping scene.")
            continue

        # Generate Audio (Edge-TTS returns mp3)
        audio_result = generator.generate_audio(scene['text'], audio_path)
        if audio_result:
            scene['audio_path'] = audio_result
        else:
            print("❌ Failed to generate audio, skipping scene.")
            continue
            
        processed_scenes.append(scene)

    if not processed_scenes:
        print("No scenes successfully processed.")
        return

    # 3. Create Video
    bg_music_path = "assets/background_music.wav"
    # Duration doesn't matter too much as it will be trimmed to fit the video
    bg_music_path = generator.generate_background_music(bg_music_path, duration=300)

    editor = VideoEditor()
    output_filename = f"output/story_{int(time.time())}.mp4"
    # Video Output size (Vertical for TikTok/Reels)
    VIDEO_WIDTH, VIDEO_HEIGHT = 720, 1280
    editor.create_video(processed_scenes, output_filename, background_music=bg_music_path, video_size=(VIDEO_WIDTH, VIDEO_HEIGHT))
    
    print(f"\n✅ Video generated successfully: {output_filename}")

if __name__ == "__main__":
    main()
