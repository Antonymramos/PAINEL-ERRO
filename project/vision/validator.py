"""
Validator module
Validates detected events and scoreboard readings
"""
import logging
from typing import Any, Dict, List, Tuple
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class EventValidator:
    """Validates game events and scoreboard readings"""
    
    def __init__(self):
        self.event_history: List[Dict[str, Any]] = []
        self.max_history = 100
        logger.info("EventValidator initialized")
    
    def validate_score_event(self, event: Dict[str, Any], game_state: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validate a score event
        
        Args:
            event: Score event dict
            game_state: Current game state
        
        Returns:
            (is_valid, reason)
        """
        try:
            # Check required fields
            required = ['team', 'points', 'quarter', 'clock']
            for field in required:
                if field not in event:
                    return False, f"Missing field: {field}"
            
            # Validate points (must be 1, 2, or 3)
            points = event['points']
            if points not in [1, 2, 3]:
                return False, f"Invalid points value: {points}"
            
            # Validate quarter (1-4)
            quarter = event['quarter']
            if not isinstance(quarter, int) or not (1 <= quarter <= 4):
                return False, f"Invalid quarter: {quarter}"
            
            # Validate clock format
            clock = event['clock']
            if not self._is_valid_clock(clock):
                return False, f"Invalid clock format: {clock}"
            
            # Check for duplicate events (within 2 seconds)
            if self._is_duplicate(event):
                return False, "Duplicate event detected"
            
            # Check if score makes sense in context
            if not self._is_reasonable_score(event, game_state):
                return False, "Score change unreasonable in context"
            
            return True, "Valid"
            
        except Exception as e:
            logger.error(f"Score validation failed: {e}")
            return False, f"Validation error: {str(e)}"
    
    def validate_scoreboard_state(self, state: Dict[str, Any]) -> Tuple[bool, str]:
        """
        Validate complete scoreboard state
        
        Args:
            state: Scoreboard state dict
        
        Returns:
            (is_valid, reason)
        """
        try:
            # Check required fields
            if 'home_score' not in state or 'away_score' not in state:
                return False, "Missing score fields"
            
            home_score = state['home_score']
            away_score = state['away_score']
            
            # Scores must be non-negative
            if home_score < 0 or away_score < 0:
                return False, "Negative score detected"
            
            # Scores must be reasonable (< 200 in regulation)
            if home_score > 200 or away_score > 200:
                return False, "Score too high"
            
            # Validate clock if present
            if 'clock' in state and state['clock']:
                if not self._is_valid_clock(state['clock']):
                    return False, f"Invalid clock: {state['clock']}"
            
            # Validate quarter if present
            if 'quarter' in state and state['quarter']:
                if not (1 <= state['quarter'] <= 4):
                    return False, f"Invalid quarter: {state['quarter']}"
            
            return True, "Valid"
            
        except Exception as e:
            logger.error(f"State validation failed: {e}")
            return False, f"Validation error: {str(e)}"
    
    def _is_valid_clock(self, clock: Any) -> bool:
        """Check if clock format is valid (MM:SS)"""
        import re
        
        if not isinstance(clock, str):
            return False
        
        match = re.match(r'^(\d{1,2}):(\d{2})$', clock)
        if not match:
            return False
        
        minutes = int(match.group(1))
        seconds = int(match.group(2))
        
        # Valid range: 0:00 to 12:00
        if not (0 <= minutes <= 12 and 0 <= seconds <= 59):
            return False
        
        return True
    
    def _is_duplicate(self, event: Dict[str, Any], tolerance_seconds: int = 2) -> bool:
        """
        Check if event is a duplicate of recent event
        
        Args:
            event: Event to check
            tolerance_seconds: Time window for duplicate detection
        
        Returns:
            True if duplicate detected
        """
        try:
            current_time = datetime.now()
            
            for past_event in self.event_history:
                # Check if same type and team
                if (past_event.get('team') == event.get('team') and
                    past_event.get('points') == event.get('points') and
                    past_event.get('quarter') == event.get('quarter')):
                    
                    # Check time difference
                    time_diff = current_time - past_event.get('timestamp', datetime.min)
                    if time_diff.total_seconds() < tolerance_seconds:
                        return True
            
            return False
            
        except Exception as e:
            logger.error(f"Duplicate check failed: {e}")
            return False
    
    def _is_reasonable_score(self, event: Dict[str, Any], game_state: Dict[str, Any]) -> bool:
        """
        Check if score change is reasonable in context
        
        Args:
            event: Score event
            game_state: Current game state
        
        Returns:
            True if reasonable
        """
        try:
            # For now, accept all valid point values
            # Could be enhanced with more sophisticated checks:
            # - Free throw vs field goal patterns
            # - Score progression analysis
            # - Possession tracking
            
            points = event['points']
            
            # Basic check: points must be 1, 2, or 3
            if points not in [1, 2, 3]:
                return False
            
            # Could add: check if score progression makes sense
            # e.g., multiple 1-pointers suggest free throws
            
            return True
            
        except Exception as e:
            logger.error(f"Reasonableness check failed: {e}")
            return True  # Default to accepting
    
    def add_to_history(self, event: Dict[str, Any]):
        """
        Add validated event to history
        
        Args:
            event: Event to add
        """
        try:
            # Add timestamp if not present
            if 'timestamp' not in event:
                event['timestamp'] = datetime.now()
            
            self.event_history.append(event.copy())
            
            # Trim history if too long
            if len(self.event_history) > self.max_history:
                self.event_history = self.event_history[-self.max_history:]
                
        except Exception as e:
            logger.error(f"Failed to add to history: {e}")
    
    def get_recent_events(self, seconds: int = 30) -> List[Dict[str, Any]]:
        """
        Get events from the last N seconds
        
        Args:
            seconds: Time window
        
        Returns:
            List of recent events
        """
        try:
            cutoff = datetime.now() - timedelta(seconds=seconds)
            recent = [e for e in self.event_history 
                     if e.get('timestamp', datetime.min) > cutoff]
            return recent
        except Exception as e:
            logger.error(f"Failed to get recent events: {e}")
            return []
    
    def clear_history(self):
        """Clear event history"""
        self.event_history.clear()
        logger.info("Event history cleared")


# Singleton instance
_validator_instance = None


def get_validator() -> EventValidator:
    """Get or create validator instance"""
    global _validator_instance
    
    if _validator_instance is None:
        _validator_instance = EventValidator()
    
    return _validator_instance
