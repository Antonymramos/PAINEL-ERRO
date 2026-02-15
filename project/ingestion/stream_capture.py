"""
Stream capture module using FFmpeg
Captures frames from video stream
"""
import logging
import subprocess
import os
from pathlib import Path
from typing import Optional
import tempfile

logger = logging.getLogger(__name__)


class StreamCapture:
    """Captures frames from video stream using FFmpeg"""
    
    def __init__(self, fps: int = 2, output_dir: Optional[str] = None):
        """
        Initialize stream capture
        
        Args:
            fps: Frames per second to capture (default: 2)
            output_dir: Directory to save frames (default: temp directory)
        """
        self.fps = fps
        self.output_dir = output_dir or tempfile.mkdtemp(prefix='basketball_frames_')
        self.process: Optional[subprocess.Popen[str]] = None
        self._is_capturing = False
        
        # Create output directory if it doesn't exist
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        
        logger.info(f"StreamCapture initialized: fps={fps}, output_dir={self.output_dir}")
    
    def start_capture(self, video_url: str, game_id: str) -> bool:
        """
        Start capturing frames from video stream
        
        Args:
            video_url: Direct video stream URL or file path
            game_id: Unique game identifier for frame naming
        
        Returns:
            True if capture started successfully
        """
        try:
            if self._is_capturing:
                logger.warning("Capture already running")
                return False
            
            # Output pattern for frames
            output_pattern = os.path.join(
                self.output_dir,
                f"game_{game_id}_frame_%05d.jpg"
            )
            
            # FFmpeg command to capture frames
            cmd = [
                'ffmpeg',
                '-i', video_url,
                '-vf', f'fps={self.fps}',  # Filter: frames per second
                '-q:v', '2',  # Quality (2 is high quality)
                '-f', 'image2',  # Output format
                output_pattern
            ]
            
            # Start FFmpeg process
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            self._is_capturing = True
            logger.info(f"Frame capture started for game {game_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start frame capture: {e}")
            self._is_capturing = False
            return False
    
    def start_screen_capture(self, game_id: str, x: int = 0, y: int = 0, 
                            width: int = 1920, height: int = 1080) -> bool:
        """
        Start capturing frames from screen (alternative method)
        
        Args:
            game_id: Unique game identifier
            x, y: Screen coordinates to start capture
            width, height: Capture dimensions
        
        Returns:
            True if capture started successfully
        """
        try:
            if self._is_capturing:
                logger.warning("Capture already running")
                return False
            
            output_pattern = os.path.join(
                self.output_dir,
                f"game_{game_id}_frame_%05d.jpg"
            )
            
            # FFmpeg command for screen capture (Windows)
            cmd = [
                'ffmpeg',
                '-f', 'gdigrab',  # Windows screen capture
                '-framerate', str(self.fps),
                '-offset_x', str(x),
                '-offset_y', str(y),
                '-video_size', f'{width}x{height}',
                '-i', 'desktop',
                '-q:v', '2',
                output_pattern
            ]
            
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            self._is_capturing = True
            logger.info(f"Screen capture started for game {game_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start screen capture: {e}")
            self._is_capturing = False
            return False
    
    def stop_capture(self):
        """Stop frame capture"""
        try:
            if not self._is_capturing or not self.process:
                return
            
            # Send quit signal to FFmpeg
            self.process.terminate()
            
            # Wait for process to finish
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            
            self._is_capturing = False
            logger.info("Frame capture stopped")
            
        except Exception as e:
            logger.error(f"Error stopping capture: {e}")
    
    def get_latest_frame(self, game_id: str) -> Optional[str]:
        """
        Get path to the most recently captured frame
        
        Args:
            game_id: Game identifier
        
        Returns:
            Path to latest frame or None
        """
        try:
            pattern = f"game_{game_id}_frame_*.jpg"
            frames = sorted(Path(self.output_dir).glob(pattern))
            
            if frames:
                return str(frames[-1])
            
            return None
            
        except Exception as e:
            logger.error(f"Error getting latest frame: {e}")
            return None
    
    def cleanup_old_frames(self, game_id: str, keep_last: int = 10):
        """
        Remove old frames, keeping only the most recent
        
        Args:
            game_id: Game identifier
            keep_last: Number of frames to keep
        """
        try:
            pattern = f"game_{game_id}_frame_*.jpg"
            frames = sorted(Path(self.output_dir).glob(pattern))
            
            # Remove old frames
            for frame in frames[:-keep_last]:
                frame.unlink()
            
            logger.debug(f"Cleaned up old frames, kept {keep_last} latest")
            
        except Exception as e:
            logger.error(f"Error cleaning up frames: {e}")
    
    @property
    def is_capturing(self) -> bool:
        """Check if currently capturing"""
        return self._is_capturing
    
    def __del__(self):
        """Cleanup on deletion"""
        self.stop_capture()


# Global capture instance manager
_capture_instances: dict[str, StreamCapture] = {}


def get_capture(game_id: str, fps: int = 2) -> StreamCapture:
    """
    Get or create capture instance for a game
    
    Args:
        game_id: Game identifier
        fps: Frames per second
    
    Returns:
        StreamCapture instance
    """
    if game_id not in _capture_instances:
        _capture_instances[game_id] = StreamCapture(fps=fps)
    
    return _capture_instances[game_id]


def cleanup_capture(game_id: str):
    """
    Stop and remove capture instance
    
    Args:
        game_id: Game identifier
    """
    if game_id in _capture_instances:
        _capture_instances[game_id].stop_capture()
        del _capture_instances[game_id]
