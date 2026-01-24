import sys
import os

try:
    print("Testing basic transformers import...")
    import transformers
    print(f"Transformers version: {transformers.__version__}")
    
    # Try the problematic import directly
    print("Importing AutoImageProcessor...")
    from transformers import AutoImageProcessor
    print("Success!")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
