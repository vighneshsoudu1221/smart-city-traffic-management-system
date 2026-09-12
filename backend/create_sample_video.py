import cv2
import numpy as np
import os

def create_dummy_video(filename, width=1280, height=720, fps=30, duration_sec=10):
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(filename, fourcc, fps, (width, height))
    
    num_frames = fps * duration_sec
    for i in range(num_frames):
        # Create a moving background (simple gradient or solid color)
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        frame[:] = (50, 50, 50)
        
        # Add some text
        cv2.putText(frame, "Sample Traffic Video", (50, 100), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
        cv2.putText(frame, f"Frame {i}/{num_frames}", (50, 150), cv2.FONT_HERSHEY_SIMPLEX, 1, (200, 200, 200), 2)
        
        # Draw moving objects to simulate vehicles
        # Object 1 (Car) moving right
        x1 = int((i * 10) % width)
        y1 = 400
        cv2.rectangle(frame, (x1, y1), (x1 + 100, y1 + 50), (200, 50, 50), -1)
        
        # Object 2 (Motorcycle) moving left
        x2 = int(width - ((i * 15) % width))
        y2 = 500
        cv2.rectangle(frame, (x2, y2), (x2 + 40, y2 + 40), (50, 200, 50), -1)
        
        out.write(frame)
        
    out.release()
    print(f"Created sample video: {filename}")

if __name__ == "__main__":
    os.makedirs("../videos", exist_ok=True)
    create_dummy_video("../videos/sample_traffic.mp4")
