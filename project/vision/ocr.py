# pyright: reportMissingTypeStubs=false, reportUnknownMemberType=false, reportUnknownVariableType=false
"""
OCR module using Tesseract
Reads text from images (scoreboard, clock, etc.)
"""
import logging
import re
from typing import Any, Dict, List, Optional, cast
import cv2
import numpy as np
import pytesseract  # type: ignore

logger = logging.getLogger(__name__)


class OCREngine:
    """OCR engine for reading game information from frames"""
    
    def __init__(self, tesseract_cmd: Optional[str] = None):
        """
        Initialize OCR engine
        
        Args:
            tesseract_cmd: Path to tesseract executable (optional)
        """
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        
        self.config = '--oem 3 --psm 6'  # OCR engine mode and page segmentation mode
        logger.info("OCR Engine initialized")
    
    def read_text(self, image: np.ndarray, config: Optional[str] = None) -> str:
        """
        Read text from image
        
        Args:
            image: Input image (numpy array)
            config: Tesseract configuration override
        
        Returns:
            Extracted text
        """
        try:
            cfg = config or self.config
            text = cast(str, pytesseract.image_to_string(image, config=cfg))
            return text.strip()
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return ""
    
    def read_with_confidence(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Read text with confidence scores
        
        Args:
            image: Input image
        
        Returns:
            List of dicts with text, confidence, and bbox
        """
        try:
            data = cast(Dict[str, Any], pytesseract.image_to_data(
                image,
                config=self.config,
                output_type=pytesseract.Output.DICT,
            ))
            
            results = []
            for i in range(len(data['text'])):
                if data['text'][i].strip():
                    results.append({
                        'text': data['text'][i],
                        'confidence': data['conf'][i],
                        'bbox': (data['left'][i], data['top'][i], 
                                data['width'][i], data['height'][i])
                    })
            
            return results
        except Exception as e:
            logger.error(f"OCR with confidence failed: {e}")
            return []
    
    def read_numbers(self, image: np.ndarray) -> Optional[int]:
        """
        Read numeric value from image (optimized for scores)
        
        Args:
            image: Input image
        
        Returns:
            Extracted number or None
        """
        try:
            # Configure for digits only
            config = '--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789'
            text = cast(str, pytesseract.image_to_string(image, config=config))
            
            # Extract first number found
            match = re.search(r'\d+', text)
            if match:
                return int(match.group())
            
            return None
        except Exception as e:
            logger.error(f"Number OCR failed: {e}")
            return None
    
    def read_clock(self, image: np.ndarray) -> Optional[str]:
        """
        Read game clock time (MM:SS format)
        
        Args:
            image: Input image containing clock
        
        Returns:
            Time string in MM:SS format or None
        """
        try:
            # Configure for clock format
            config = '--oem 3 --psm 7 -c tessedit_char_whitelist=0123456789:'
            text = cast(str, pytesseract.image_to_string(image, config=config)).strip()
            
            # Match clock format (MM:SS or M:SS)
            match = re.search(r'(\d{1,2}):(\d{2})', text)
            if match:
                minutes = int(match.group(1))
                seconds = int(match.group(2))
                
                # Validate range
                if 0 <= minutes <= 12 and 0 <= seconds <= 59:
                    return f"{minutes:02d}:{seconds:02d}"
            
            return None
        except Exception as e:
            logger.error(f"Clock OCR failed: {e}")
            return None
    
    def read_quarter(self, image: np.ndarray) -> Optional[int]:
        """
        Read quarter/period number
        
        Args:
            image: Input image containing quarter info
        
        Returns:
            Quarter number (1-4) or None
        """
        try:
            text = self.read_text(image).upper()
            
            # Look for patterns like "Q1", "1ST", "QUARTER 1", etc.
            patterns = [
                r'Q\s*([1-4])',
                r'([1-4])\s*(?:ST|ND|RD|TH)',
                r'QUARTER\s*([1-4])',
                r'PERIOD\s*([1-4])',
                r'([1-4])\s*Q',
            ]
            
            for pattern in patterns:
                match = re.search(pattern, text)
                if match:
                    quarter = int(match.group(1))
                    if 1 <= quarter <= 4:
                        return quarter
            
            # Try to find just a number
            match = re.search(r'([1-4])', text)
            if match:
                return int(match.group(1))
            
            return None
        except Exception as e:
            logger.error(f"Quarter OCR failed: {e}")
            return None
    
    def read_team_name(self, image: np.ndarray) -> Optional[str]:
        """
        Read team name/abbreviation
        
        Args:
            image: Input image containing team name
        
        Returns:
            Team name or None
        """
        try:
            # Configure for letters only
            config = '--oem 3 --psm 7 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ'
            text = cast(str, pytesseract.image_to_string(image, config=config)).strip()
            
            # Team abbreviations are usually 2-3 characters
            if 2 <= len(text) <= 5:
                return text.upper()
            
            return None
        except Exception as e:
            logger.error(f"Team name OCR failed: {e}")
            return None
    
    def preprocess_for_numbers(self, image: np.ndarray) -> np.ndarray:
        """
        Preprocess image specifically for number recognition
        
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
            
            # Resize to improve OCR (numbers work better at specific sizes)
            scale = 3
            height, width = gray.shape
            resized = cv2.resize(gray, (width * scale, height * scale), 
                               interpolation=cv2.INTER_CUBIC)
            
            # Apply threshold
            _, binary = cv2.threshold(resized, 0, 255, 
                                     cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            # Dilate slightly to connect broken digits
            kernel = np.ones((2, 2), np.uint8)
            dilated = cv2.dilate(binary, kernel, iterations=1)
            
            return dilated
        except Exception as e:
            logger.error(f"Number preprocessing failed: {e}")
            return image


# Singleton instance
_ocr_instance = None


def get_ocr_engine() -> OCREngine:
    """Get or create OCR engine instance"""
    global _ocr_instance
    
    if _ocr_instance is None:
        _ocr_instance = OCREngine()
    
    return _ocr_instance
