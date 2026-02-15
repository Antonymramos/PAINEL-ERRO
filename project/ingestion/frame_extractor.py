# pyright: reportUnnecessaryComparison=false
"""
Frame extractor module
Extracts and processes frames from streams
"""
import logging
from typing import Optional, Tuple
import numpy as np
import cv2

logger = logging.getLogger(__name__)


class FrameExtractor:
    """Extracts and processes frames for analysis"""
    
    def __init__(self, scoreboard_region: Optional[Tuple[int, int, int, int]] = None):
        """
        Initialize frame extractor
        
        Args:
            scoreboard_region: (x, y, width, height) of scoreboard area
                              If None, will attempt auto-detection
        """
        self.scoreboard_region = scoreboard_region
        logger.info("FrameExtractor initialized")
    
    def extract_from_file(self, frame_path: str) -> Optional[np.ndarray]:
        """
        Extract frame from file
        
        Args:
            frame_path: Path to frame image file
        
        Returns:
            Frame as numpy array or None
        """
        try:
            frame: Optional[np.ndarray] = cv2.imread(frame_path)
            
            if frame is None:
                logger.error(f"Failed to read frame: {frame_path}")
                return None
            
            return frame
            
        except Exception as e:
            logger.error(f"Error extracting frame: {e}")
            return None
    
    def extract_scoreboard(self, frame: np.ndarray, 
                          region: Optional[Tuple[int, int, int, int]] = None) -> Optional[np.ndarray]:
        """
        Extract scoreboard region from frame
        
        Args:
            frame: Full frame image
            region: (x, y, width, height) override for scoreboard region
        
        Returns:
            Scoreboard region as numpy array or None
        """
        try:
            if region is None:
                region = self.scoreboard_region
            
            if region is None:
                # Auto-detect scoreboard (top center of frame)
                height, width = frame.shape[:2]
                region = (
                    int(width * 0.25),  # x: 25% from left
                    0,  # y: top
                    int(width * 0.5),   # width: 50% of frame
                    int(height * 0.15)  # height: 15% of frame
                )
            
            x, y, w, h = region
            scoreboard = frame[y:y+h, x:x+w]
            
            return scoreboard
            
        except Exception as e:
            logger.error(f"Error extracting scoreboard: {e}")
            return None
    
    def preprocess_for_ocr(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess image for better OCR results
        
        Args:
            image: Input image
        
        Returns:
            Preprocessed image
        """
        try:
            # Convert to grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            # Apply denoising
            denoised = cv2.fastNlMeansDenoising(gray)
            
            # Increase contrast
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            contrast = clahe.apply(denoised)
            
            # Threshold to binary
            _, binary = cv2.threshold(contrast, 0, 255, 
                                     cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            return binary
            
        except Exception as e:
            logger.error(f"Error preprocessing image: {e}")
            return image
    
    def detect_scoreboard_region(self, frame: np.ndarray) -> Optional[Tuple[int, int, int, int]]:
        """
        Auto-detect scoreboard region using template matching or heuristics
        
        Args:
            frame: Full frame image
        
        Returns:
            (x, y, width, height) of detected scoreboard or None
        """
        try:
            # Simple heuristic: scoreboard is usually in top center
            height, width = frame.shape[:2]
            
            # Look for high-contrast horizontal region in top 20% of frame
            top_region = frame[0:int(height * 0.2), :]
            
            # Convert to grayscale
            if len(top_region.shape) == 3:
                gray = cv2.cvtColor(top_region, cv2.COLOR_BGR2GRAY)
            else:
                gray = top_region
            
            # Find edges
            edges = cv2.Canny(gray, 50, 150)
            
            # Find horizontal lines (scoreboards usually have them)
            horizontal_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (40, 1))
            detect_horizontal = cv2.morphologyEx(edges, cv2.MORPH_OPEN, horizontal_kernel)
            
            # Find contours
            contours, _ = cv2.findContours(detect_horizontal, cv2.RETR_EXTERNAL, 
                                          cv2.CHAIN_APPROX_SIMPLE)
            
            if contours:
                # Get largest contour
                largest = max(contours, key=cv2.contourArea)
                x, y, w, h = cv2.boundingRect(largest)
                
                # Expand region slightly
                padding = 10
                x = max(0, x - padding)
                y = max(0, y - padding)
                w = min(width - x, w + 2 * padding)
                h = min(int(height * 0.2) - y, h + 2 * padding)
                
                return (x, y, w, h)
            
            # Fallback to default region
            return (
                int(width * 0.25),
                0,
                int(width * 0.5),
                int(height * 0.15)
            )
            
        except Exception as e:
            logger.error(f"Error detecting scoreboard: {e}")
            return None
    
    def save_debug_image(self, image: np.ndarray, path: str):
        """
        Save image for debugging purposes
        
        Args:
            image: Image to save
            path: Output path
        """
        try:
            cv2.imwrite(path, image)
            logger.debug(f"Debug image saved: {path}")
        except Exception as e:
            logger.error(f"Error saving debug image: {e}")
    
    def annotate_scoreboard(self, frame: np.ndarray, 
                           region: Tuple[int, int, int, int]) -> np.ndarray:
        """
        Draw rectangle around scoreboard region (for debugging)
        
        Args:
            frame: Full frame
            region: (x, y, width, height) of scoreboard
        
        Returns:
            Annotated frame
        """
        try:
            annotated = frame.copy()
            x, y, w, h = region
            cv2.rectangle(annotated, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(annotated, "SCOREBOARD", (x, y - 10),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            return annotated
        except Exception as e:
            logger.error(f"Error annotating frame: {e}")
            return frame
