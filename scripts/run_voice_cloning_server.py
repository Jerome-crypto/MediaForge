"""Launch script for standalone MediaForge Voice Cloning server (port 8004)."""
import sys
import subprocess

if __name__ == "__main__":
    print("==================================================")
    print("MediaForge Zero-Shot Voice Cloning Server (Port 8004)")
    print("==================================================")
    cmd = [sys.executable, "-m", "uvicorn", "app.ai.voice.cloning_server:app", "--host", "0.0.0.0", "--port", "8004"]
    subprocess.run(cmd)
