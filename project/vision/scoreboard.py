"""
Scoreboard parser module
Parses scoreboard information from frames
"""
import logging
from typing import Any, Optional, cast
import numpy as np
import cv2
from .ocr import get_ocr_engine

logger = logging.getLogger(__name__)


class ScoreboardParser:
    """Parses scoreboard information from video frames"""
    
    def __init__(self):
        self.ocr = get_ocr_engine()
        self.last_valid_state: Optional[dict[str, Any]] = None
        logger.info("ScoreboardParser initialized")
    
    def parse(self, scoreboard_image: np.ndarray) -> Optional[dict[str, Any]]:
        """
        Parse complete scoreboard information
        
        Args:
            scoreboard_image: Cropped scoreboard region
        
        Returns:
            Dict with parsed information or None
        """
        try:
            # Divide scoreboard into sections
            sections = self._divide_scoreboard(scoreboard_image)
            
            # Extract information from each section
            home_score = self._read_score(sections.get('home_score'))
            away_score = self._read_score(sections.get('away_score'))
            clock = self._read_clock(sections.get('clock'))
            quarter = self._read_quarter(sections.get('quarter'))
            home_team = self._read_team(sections.get('home_team'))
            away_team = self._read_team(sections.get('away_team'))
            
            # Build result
            result: dict[str, Any] = {
                'home_score': home_score,
                'away_score': away_score,
                'clock': clock,
                'quarter': quarter,
                'home_team': home_team,
                'away_team': away_team,
                'valid': self._validate_result(home_score, away_score, clock, quarter)
            }
            
            # If valid, update last valid state
            if result['valid']:
                self.last_valid_state = result.copy()
            else:
                # If invalid but we have last state, use it for missing fields
                if self.last_valid_state:
                    for key in ['home_score', 'away_score', 'clock', 'quarter']:
                        if result[key] is None:
                            result[key] = self.last_valid_state.get(key)
            
            return result
            
        except Exception as e:
            logger.error(f"Scoreboard parsing failed: {e}")
            return None
    
    def _divide_scoreboard(self, image: np.ndarray) -> dict[str, np.ndarray]:
        """
        Divide scoreboard image into logical sections
        
        Standard NBA scoreboard layout:
        [Home Team] [Home Score] | [Clock] [Quarter] | [Away Score] [Away Team]
        
        Args:
            image: Scoreboard image
        
        Returns:
            Dict of section name -> image region
        """
        try:
            height, width = image.shape[:2]
            
            # Divide horizontally into regions
            sections = {
                'home_team': image[0:height, 0:int(width*0.15)],
                'home_score': image[0:height, int(width*0.15):int(width*0.35)],
                'clock': image[0:height, int(width*0.35):int(width*0.55)],
                'quarter': image[0:height, int(width*0.55):int(width*0.65)],
                'away_score': image[0:height, int(width*0.65):int(width*0.85)],
                'away_team': image[0:height, int(width*0.85):width],
            }
            
            return sections
            
        except Exception as e:
            logger.error(f"Failed to divide scoreboard: {e}")
            return {}
    
    def _read_score(self, image: Optional[np.ndarray]) -> Optional[int]:
        """Read score from image section"""
        if image is None:
            return None
        
        try:
            # Preprocess for better number recognition
            preprocessed = self.ocr.preprocess_for_numbers(image)
            score = self.ocr.read_numbers(preprocessed)
            
            # Validate score range (0-200)
            if score is not None and 0 <= score <= 200:
                return score
            
            return None
        except Exception as e:
            logger.error(f"Score reading failed: {e}")
            return None
    
    def _read_clock(self, image: Optional[np.ndarray]) -> Optional[str]:
        """Read game clock from image section"""
        if image is None:
            return None
        
        try:
            clock = self.ocr.read_clock(image)
            return clock
        except Exception as e:
            logger.error(f"Clock reading failed: {e}")
            return None
    
    def _read_quarter(self, image: Optional[np.ndarray]) -> Optional[int]:
        """Read quarter from image section"""
        if image is None:
            return None
        
        try:
            quarter = self.ocr.read_quarter(image)
            return quarter
        except Exception as e:
            logger.error(f"Quarter reading failed: {e}")
            return None
    
    def _read_team(self, image: Optional[np.ndarray]) -> Optional[str]:
        """Read team abbreviation from image section"""
        if image is None:
            return None
        
        try:
            team = self.ocr.read_team_name(image)
            return team
        except Exception as e:
            logger.error(f"Team reading failed: {e}")
            return None
    
    def _validate_result(self, home_score: Optional[int], away_score: Optional[int],
                        clock: Optional[str], quarter: Optional[int]) -> bool:
        """
        Validate parsed result
        
        Args:
            home_score: Home team score
            away_score: Away team score
            clock: Game clock
            quarter: Quarter number
        
        Returns:
            True if result appears valid
        """
        # At minimum, we need scores
        if home_score is None or away_score is None:
            return False
        
        # Scores should be reasonable
        if not (0 <= home_score <= 200 and 0 <= away_score <= 200):
            return False
        
        # If we have quarter, it should be valid
        if quarter is not None and not (1 <= quarter <= 4):
            return False
        
        # If we have clock, it should match format
        if clock is not None:
            import re
            if not re.match(r'\d{1,2}:\d{2}', clock):
                return False
        
        return True
    
    def detect_score_change(self, current_state: dict[str, Any], 
                           previous_state: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
        """
        Detect if score changed between two states
        
        Args:
            current_state: Current scoreboard state
            previous_state: Previous scoreboard state
        
        Returns:
            Dict with change info or None
        """
        if not previous_state or not current_state:
            return None
        
        try:
            current_home = cast(Optional[int], current_state.get('home_score'))
            current_away = cast(Optional[int], current_state.get('away_score'))
            prev_home = cast(Optional[int], previous_state.get('home_score'))
            prev_away = cast(Optional[int], previous_state.get('away_score'))
            
            if current_home is None or current_away is None or prev_home is None or prev_away is None:
                return None

            assert current_home is not None
            assert current_away is not None
            assert prev_home is not None
            assert prev_away is not None
            
            # Check home team score change
            if current_home > prev_home:
                points = current_home - prev_home
                return {
                    'team': 'home',
                    'points': points,
                    'new_score': current_home,
                    'old_score': prev_home,
                }
            
            # Check away team score change
            if current_away > prev_away:
                points = current_away - prev_away
                return {
                    'team': 'away',
                    'points': points,
                    'new_score': current_away,
                    'old_score': prev_away,
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Score change detection failed: {e}")
            return None
    
    def save_debug_sections(self, sections: dict[str, Optional[np.ndarray]], output_dir: str):
        """
        Save scoreboard sections for debugging
        
        Args:
            sections: Dict of section images
            output_dir: Output directory
        """
        import os
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            for name, image in sections.items():
                if image is not None:
                    path = os.path.join(output_dir, f"{name}.jpg")
                    cv2.imwrite(path, image)
            
            logger.debug(f"Debug sections saved to {output_dir}")
        except Exception as e:
            logger.error(f"Failed to save debug sections: {e}")


# Singleton instance
_parser_instance = None


def get_scoreboard_parser() -> ScoreboardParser:
    """Get or create scoreboard parser instance"""
    global _parser_instance
    
    if _parser_instance is None:
        _parser_instance = ScoreboardParser()
    
    return _parser_instance
