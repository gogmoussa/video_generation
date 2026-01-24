# AI Story Video Generator 🎬

An application that creates cinematic storytelling videos using AI. It can use Cloud APIs (OpenAI) or run **entirely locally** using your GPU.

## ✨ Features
- **Local Scripting**: Uses Ollama (Gemma 3 or GPT-OSS).
- **Local Images**: Uses `diffusers` (SD-Turbo) with CUDA acceleration (optimized for GTX 1060+).
- **Local Audio**: Uses system TTS (pyttsx3) and generates synthetic ambient background drones.
- **Cinematic Production**: Ken Burns effects, radial vignettes, and sleek "lower-third" captions.

## 🛠️ Prerequisites

*   **Python 3.10 - 3.13**
*   **CUDA Toolkit** (Optional, but highly recommended for local images).
*   **Ollama** (Required for local script generation): [ollama.com](https://ollama.com)
*   **ImageMagick** (Required for captions):
    - **Windows:** Download installer. **Important:** Check "Install legacy utilities (e.g. convert)" during installation.
    - Set the path in your system variables or specify it in your app config if `TextClip` fails.

## 🚀 Installation

1.  Clone the repository.
2.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
    *(Note: If you want local GPU support, ensure you install a CUDA-compatible version of PyTorch).*

## ⚙️ Configuration

1.  Copy `.env.example` to `.env`.
2.  Set your provider:
    - For Local: `AI_PROVIDER=local`
    - For OpenAI: `AI_PROVIDER=openai` (requires `OPENAI_API_KEY`)

## 📖 Usage

### Generate a Video
```bash
python src/main.py "A story about a cat who discovers fire"
```

### Test Mode (Mock)
```bash
python src/main.py "Test" --mock
```

## 📂 Project Structure
- `src/generator.py`: The "Brain". Handles LLMs, Image models, and Audio.
- `src/editor.py`: The "Director". Assembles frames, applies FX, and renders the final MP4.
- `assets/`: Temporary storage for generated image and audio files.
- `output/`: Where your final videos are saved.

---

### 🐢 Why is "frame_index" slow?
Rendering a video is a heavy mathematical process. For every single frame (24 frames per second), the engine is:
1.  **Interpolating** the image size for the Ken Burns zoom.
2.  **Layering** a radial vignette PNG.
3.  **Compositing** a lower-third box and rendering styled text on top.
4.  **Blending** pixels during scene transitions.

Since this happens on the CPU before the video encoder even sees the data, it can take 10-20 minutes for a short video depending on your processor.
