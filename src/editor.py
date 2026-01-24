from moviepy import ImageClip, AudioFileClip, concatenate_videoclips, CompositeVideoClip, TextClip, vfx

class VideoEditor:
    def create_video(self, scenes, output_path, background_music=None, video_size=(1080, 1920)):
        """
        scenes: list of dicts with 'image_path', 'audio_path', and 'text' keys.
        output_path: path to save mp4.
        background_music: path to optional audio file for background music.
        video_size: tuple (width, height), defaults to 1080x1920 for Social Media.
        """
        clips = []
        print("Assembling video clips...")

        for i, scene in enumerate(scenes):
            try:
                print(f"Processing scene {i+1}...")
                audio = AudioFileClip(scene['audio_path'])
                duration = audio.duration
                
                # Create ImageClip with duration of audio
                # v2: set_duration -> with_duration
                image = ImageClip(scene['image_path']).with_duration(duration)
                
                # Apply Ken Burns effect
                image = self._apply_ken_burns(image, video_size, duration)
                
                # Add Captions
                try:
                    # Try multiple fonts with fallbacks for cross-platform compatibility
                    fonts_to_try = [
                        'Arial',
                        'arial',
                        'DejaVu-Sans',
                        'Liberation-Sans',
                        'Helvetica',
                        'C:/Windows/Fonts/arial.ttf',  # Windows explicit path
                        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',  # Linux
                    ]
                    txt_clip = None
                    for font in fonts_to_try:
                        try:
                            # Stylish white text with thin black stroke
                            txt_clip = TextClip(text=scene.get('text', ''), font_size=42, color='white', 
                                                font=font, stroke_color='black', stroke_width=0.5,
                                                size=(int(video_size[0]*0.8), None), method='caption')
                            break 
                        except Exception:
                            continue
                    
                    if txt_clip is None:
                        txt_clip = TextClip(text=scene.get('text', ''), font_size=42, color='white',
                                            size=(int(video_size[0]*0.8), None), method='caption')
                    
                    # Create a semi-transparent black box behind the text
                    from moviepy import ColorClip
                    bg_width = int(video_size[0] * 0.9)
                    bg_height = txt_clip.h + 20
                    # ColorClip with opacity (v2 uses with_opacity)
                    text_bg = ColorClip(size=(bg_width, bg_height), color=(0,0,0)).with_opacity(0.6).with_duration(duration)
                    
                    # Center text on the background box
                    styled_text = CompositeVideoClip([text_bg, txt_clip.with_position("center")], size=(bg_width, bg_height))
                    
                    # Position the whole styled block at the bottom
                    styled_text = styled_text.with_position(('center', 0.8), relative=True).with_duration(duration)
                    
                    # Combine with scene
                    final_scene_clip = CompositeVideoClip([image, styled_text], size=video_size).with_duration(duration)
                except Exception as e:
                    print(f"Warning: TextClip failed (ImageMagick might be missing or configured incorrectly): {e}")
                    final_scene_clip = image
                
                # v2: set_audio -> with_audio
                final_scene_clip = final_scene_clip.with_audio(audio)
                
                # Add crossfade effect
                # v2: use with_effects
                # For symmetrical transitions, we add both In and Out
                final_scene_clip = final_scene_clip.with_effects([
                    vfx.CrossFadeIn(1.0),
                    vfx.CrossFadeOut(1.0)
                ])
                
                clips.append(final_scene_clip)
            except Exception as e:
                print(f"Error processing scene {scene}: {e}")
        
        if clips:
            print(f"Rendering video to {output_path}...")
            # padding=-1.0 creates a 1 second overlap for the crossfade
            final_clip = concatenate_videoclips(clips, method="compose", padding=-1.0)
            
            # Add background music
            if background_music:
                try:
                    from moviepy import CompositeAudioClip
                    bg_audio = AudioFileClip(background_music)
                    # Loop or trim background music to match video duration
                    if bg_audio.duration < final_clip.duration:
                        # Simple looping if needed (or just let it end)
                        pass
                    bg_audio = bg_audio.with_duration(final_clip.duration).with_volume_scaled(0.1)
                    
                    final_audio = CompositeAudioClip([final_clip.audio, bg_audio])
                    final_clip = final_clip.with_audio(final_audio)
                    print(f"✓ Background music mixed in")
                except Exception as e:
                    print(f"Warning: Failed to mix background music: {e}")
            
            # Write video file with inline progress bar
            final_clip.write_videofile(
                output_path, 
                fps=24, 
                codec="libx264", 
                audio_codec="aac",
                logger='bar' # Force inline bar output
            )
            return output_path
        else:
            print("No clips to render.")
            return None

    def _apply_ken_burns(self, clip, video_size, duration):
        # 1. Resize clip to fill the container (Center Crop Fill)
        w1, h1 = clip.size
        w2, h2 = video_size
        
        # Calculate scale to cover (fill) the frame
        scale = max(w2/w1, h2/h1)
        new_size = [int(w1 * scale), int(h1 * scale)]
        
        # Initial fill
        clip = clip.resized(new_size)
        
        # 2. Apply Ken Burns (slight zoom-in effect)
        zoom_speed = 0.05 
        def resize_func(t):
            return 1 + (zoom_speed * t)
        
        zoomed_clip = clip.resized(resize_func)
        
        # Center the zoomed clip in the video_size frame
        centered = CompositeVideoClip([zoomed_clip.with_position("center")], size=video_size).with_duration(duration)
        
        # Add Vignette Overlay
        vignette = self._get_vignette(video_size).with_duration(duration)
        return CompositeVideoClip([centered, vignette], size=video_size).with_duration(duration)

    def _get_vignette(self, size):
        """Creates a radial gradient vignette overlay optimized for aspect ratio."""
        from PIL import Image, ImageDraw, ImageFilter
        import numpy as np
        from moviepy import ImageClip
        
        # Create a black image with a transparent hole
        vignette_img = Image.new('RGBA', size, (0, 0, 0, 255))
        draw = ImageDraw.Draw(vignette_img)
        
        # Draw a large oval that fits the aspect ratio
        # margin helps determine how much of the center is clear
        w, h = size
        margin_x = int(w * 0.1)
        margin_y = int(h * 0.1)
        draw.ellipse([margin_x, margin_y, w-margin_x, h-margin_y], fill=(0, 0, 0, 0))
        
        # Blur it heavily to create a soft, cinematic gradient
        # Radius depends on the width
        vignette_img = vignette_img.filter(ImageFilter.GaussianBlur(radius=int(w*0.25)))
        
        # Convert to numpy array for MoviePy
        vignette_np = np.array(vignette_img)
        return ImageClip(vignette_np, is_mask=False, transparent=True)

