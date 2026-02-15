"""
Next field goal prediction module
"""
import logging
from typing import Any, Optional
from state.possession import get_possession_tracker

logger = logging.getLogger(__name__)


class NextFieldGoalAnalyzer:
    """Analyzes and predicts next field goal"""
    
    def __init__(self):
        self.possession_tracker = get_possession_tracker()
        logger.info("NextFieldGoalAnalyzer initialized")
    
    def analyze(self, game_state: dict[str, Any]) -> dict[str, Any]:
        """
        Analyze who is likely to score next field goal
        
        Args:
            game_state: Current game state
        
        Returns:
            Analysis dict with team and confidence
        """
        try:
            # Get team with possession
            likely_team = self.possession_tracker.get_likely_next_scorer()
            
            if not likely_team:
                # If no possession data, use simple heuristic
                likely_team = self._fallback_prediction(game_state)
            
            # Calculate confidence
            if likely_team is None:
                confidence = 0.0
            else:
                confidence = self._calculate_confidence(game_state, likely_team)
            
            return {
                'market': 'NEXT_FIELD_GOAL',
                'team': likely_team,
                'confidence': confidence,
                'analysis': {
                    'possession': likely_team,
                    'method': 'possession_tracking'
                }
            }
            
        except Exception as e:
            logger.error(f"Next FG analysis failed: {e}")
            return {
                'market': 'NEXT_FIELD_GOAL',
                'team': None,
                'confidence': 0.0,
                'error': str(e)
            }
    
    def _fallback_prediction(self, game_state: dict[str, Any]) -> Optional[str]:
        """
        Fallback prediction when possession is unknown
        
        Simple heuristic: alternate possessions
        """
        try:
            # Could use: team that scored last gives up possession
            # For now, return None to indicate uncertainty
            return None
        except Exception as e:
            logger.error(f"Fallback prediction failed: {e}")
            return None
    
    def _calculate_confidence(self, game_state: dict[str, Any], team: str) -> float:
        """
        Calculate confidence in prediction
        
        Args:
            game_state: Current game state
            team: Predicted team
        
        Returns:
            Confidence value 0.0 to 1.0
        """
        try:
            if not team:
                return 0.0
            
            # Base confidence
            confidence = 0.7
            
            # Increase confidence if we have good possession data
            possession_stats = self.possession_tracker.get_possession_stats()
            if possession_stats.get('current') == team:
                confidence += 0.15
            
            # Cap at 0.95 (never 100% certain)
            confidence = min(confidence, 0.95)
            
            return confidence
            
        except Exception as e:
            logger.error(f"Confidence calculation failed: {e}")
            return 0.5


# Singleton instance
_analyzer_instance = None


def get_next_field_goal_analyzer() -> NextFieldGoalAnalyzer:
    """Get or create analyzer instance"""
    global _analyzer_instance
    
    if _analyzer_instance is None:
        _analyzer_instance = NextFieldGoalAnalyzer()
    
    return _analyzer_instance
