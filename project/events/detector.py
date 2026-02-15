"""
Event detector module
Detects game events from scoreboard changes
"""
import logging
from typing import Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class EventDetector:
    """Detects game events from scoreboard analysis"""
    
    def __init__(self):
        self.previous_state: Optional[dict[str, Any]] = None
        logger.info("EventDetector initialized")
    
    def detect_events(self, current_state: dict[str, Any]) -> list[dict[str, Any]]:
        """
        Detect events by comparing current and previous states
        
        Args:
            current_state: Current scoreboard state
        
        Returns:
            List of detected events
        """
        events: list[dict[str, Any]] = []
        
        try:
            if not current_state or not current_state.get('valid'):
                return events
            
            # Score change detection
            score_event = self._detect_score_change(current_state)
            if score_event:
                events.append(score_event)
            
            # Quarter change detection
            quarter_event = self._detect_quarter_change(current_state)
            if quarter_event:
                events.append(quarter_event)
            
            # Update previous state
            self.previous_state = current_state.copy()
            
            return events
            
        except Exception as e:
            logger.error(f"Event detection failed: {e}")
            return events
    
    def _detect_score_change(self, current_state: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Detect score changes"""
        if not self.previous_state:
            return None
        
        try:
            current_home = current_state.get('home_score')
            current_away = current_state.get('away_score')
            prev_home = self.previous_state.get('home_score')
            prev_away = self.previous_state.get('away_score')
            
            if current_home is None or current_away is None or prev_home is None or prev_away is None:
                return None

            assert current_home is not None
            assert current_away is not None
            assert prev_home is not None
            assert prev_away is not None
            
            # Check home team score
            if current_home > prev_home:
                points = current_home - prev_home
                return self._create_score_event(
                    team=current_state.get('home_team', 'HOME'),
                    points=points,
                    current_state=current_state
                )
            
            # Check away team score
            if current_away > prev_away:
                points = current_away - prev_away
                return self._create_score_event(
                    team=current_state.get('away_team', 'AWAY'),
                    points=points,
                    current_state=current_state
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Score change detection failed: {e}")
            return None
    
    def _detect_quarter_change(self, current_state: dict[str, Any]) -> Optional[dict[str, Any]]:
        """Detect quarter/period changes"""
        if not self.previous_state:
            return None
        
        try:
            current_quarter = current_state.get('quarter')
            prev_quarter = self.previous_state.get('quarter')
            
            if current_quarter and prev_quarter and current_quarter != prev_quarter:
                return {
                    'event_type': 'QUARTER_CHANGE',
                    'from_quarter': prev_quarter,
                    'to_quarter': current_quarter,
                    'timestamp': datetime.now(),
                    'clock': current_state.get('clock', '12:00'),
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Quarter change detection failed: {e}")
            return None
    
    def _create_score_event(self, team: str, points: int, 
                           current_state: dict[str, Any]) -> dict[str, Any]:
        """Create a score event dict"""
        return {
            'event_type': 'SCORE',
            'team': team,
            'points': points,
            'quarter': current_state.get('quarter', 1),
            'clock': current_state.get('clock', '12:00'),
            'home_score': current_state.get('home_score'),
            'away_score': current_state.get('away_score'),
            'timestamp': datetime.now(),
            'confidence': 1.0,
        }
    
    def reset(self):
        """Reset detector state"""
        self.previous_state = None
        logger.info("EventDetector reset")


# Singleton instance
_detector_instance = None


def get_event_detector() -> EventDetector:
    """Get or create event detector instance"""
    global _detector_instance
    
    if _detector_instance is None:
        _detector_instance = EventDetector()
    
    return _detector_instance
