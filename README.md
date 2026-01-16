# AI Story Video Generator

An application that creates storytelling videos using AI. It generates a script, images (DALL-E 3), and voiceover (OpenAI TTS) based on a user-provided topic, and assembles them into a video with transitions and effects.

## Prerequisites

*   Python 3.8+
*   FFmpeg (Installed automatically by `moviepy` or `imageio-ffmpeg`, but system install recommended)
*   ImageMagick (Required for captions/TextClip)
    *   **Linux:** `sudo apt-get install imagemagick`
    *   **Mac:** `brew install imagemagick`
    *   **Windows:** Download installer. **Important:** Check "Install legacy utilities (e.g. convert)" during installation.
    *   **Policy:** You might need to edit `policy.xml` to allow read/write operations for ImageMagick if you encounter permission errors.

## Installation

1.  Clone the repository.
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

1.  Copy `.env.example` to `.env`:
    ```bash
    cp .env.example .env
    ```
2.  Add your OpenAI API Key to `.env`:
    ```
    OPENAI_API_KEY=sk-...
    ```

## Usage

### Generate a Video (Real API)
This will use your OpenAI quota.
```bash
python src/main.py "The journey of a lonely astronaut finding a new planet"
```

### Test Mode (Mock)
This runs the pipeline without calling APIs, using placeholder images and audio.
```bash
python src/main.py "Test Story" --mock
```

## Structure

*   `src/generator.py`: Handles Script, Image, and Audio generation (OpenAI integration).
*   `src/editor.py`: Handles video assembly, effects (Ken Burns), and transitions using MoviePy.
*   `src/main.py`: CLI entry point.
