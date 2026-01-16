from moviepy import ImageClip, AudioFileClip, concatenate_videoclips, CompositeVideoClip, TextClip, vfx

class VideoEditor:
    def create_video(self, scenes, output_path):
        """
        scenes: list of dicts with 'image_path', 'audio_path', and 'text' keys.
        output_path: path to save mp4.
        """
        clips = []
        print("Assembling video clips...")
        
        # Default resolution (DALL-E 3 square)
        video_size = (1024, 1024)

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
                    # v2: TextClip arguments check
                    # Assuming basic compatibility but updating method names on the object
                    txt_clip = TextClip(text=scene.get('text', ''), font_size=40, color='white', 
                                        font='Arial', stroke_color='black', stroke_width=2,
                                        size=(video_size[0]*0.9, None), method='caption')
                    
                    # v2: set_position -> with_position
                    txt_clip = txt_clip.with_position(('center', 0.8), relative=True).with_duration(duration)
                    
                    # Combine
                    # v2: set_duration -> with_duration
                    final_scene_clip = CompositeVideoClip([image, txt_clip], size=video_size).with_duration(duration)
                except Exception as e:
                    print(f"Warning: TextClip failed (ImageMagick might be missing or configured incorrectly): {e}")
                    final_scene_clip = image
                
                # v2: set_audio -> with_audio
                final_scene_clip = final_scene_clip.with_audio(audio)
                
                # Add crossfade effect
                # v2: use with_effects
                final_scene_clip = final_scene_clip.with_effects([vfx.CrossFadeIn(1.0)])
                
                clips.append(final_scene_clip)
            except Exception as e:
                print(f"Error processing scene {scene}: {e}")
        
        if clips:
            print(f"Rendering video to {output_path}...")
            # padding=-1.0 creates a 1 second overlap for the crossfade
            final_clip = concatenate_videoclips(clips, method="compose", padding=-1.0)
            
            final_clip.write_videofile(output_path, fps=24, codec="libx264", audio_codec="aac")
            return output_path
        else:
            print("No clips to render.")
            return None

    def _apply_ken_burns(self, clip, video_size, duration):
        # Rate of zoom
        zoom_speed = 0.05 # 5% per second
        
        # Function for resize
        def resize_func(t):
            return 1 + (zoom_speed * t)
        
        # Apply resize
        # v2: resize -> resized
        zoomed_clip = clip.resized(resize_func)
        
        # Composite to keep fixed size (cropping the excess)
        # v2: set_position -> with_position, set_duration -> with_duration
        return CompositeVideoClip([zoomed_clip.with_position("center")], size=video_size).with_duration(duration)
