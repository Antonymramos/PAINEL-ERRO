"""
Shot type prediction module
Predicts if next shot will be 2-point or 3-point
"""
import logging
from typing import Any

logger = logging.getLogger(__name__)


class ShotTypeAnalyzer:
    """Analyzes and predicts next shot type (2PT or 3PT)"""
    
    def __init__(self):
        self.recent_shots: list[dict[str, Any]] = []
        self.max_history = 20
        logger.info("ShotTypeAnalyzer initialized")
    
    def analyze(self, game_state: dict[str, Any]) -> dict[str, Any]:
        """
        Analyze likely next shot type
        
        Args:
            game_state: Current game state
        
        Returns:
            Analysis dict with shot type and confidence
        """
        try:
            # Analyze recent shot patterns
            shot_stats = self._analyze_recent_shots()
            
            # Determine prediction
            predicted_type, confidence = self._predict_shot_type(shot_stats, game_state)
            
            return {
                'market': 'SHOT_TYPE',
                'predicted_type': predicted_type,
                'confidence': confidence,
                'analysis': {
                    'recent_2pt': shot_stats.get('two_point_count', 0),
                    'recent_3pt': shot_stats.get('three_point_count', 0),
                    'two_point_rate': shot_stats.get('two_point_rate', 0.0),
                }
            }
            
        except Exception as e:
            logger.error(f"Shot type analysis failed: {e}")
            return {
                'market': 'SHOT_TYPE',
                'predicted_type': '2PT',
                'confidence': 0.5,
                'error': str(e)
            }
    
    def record_shot(self, points: int):
        """
        Record a shot for analysis
        
        Args:
            points: Points scored (2 or 3)
        """
        try:
            if points not in [2, 3]:
                return
            
            from datetime import datetime
            
            self.recent_shots.append({
                'points': points,
                'timestamp': datetime.now()
            })
            
            # Trim history
            if len(self.recent_shots) > self.max_history:
                self.recent_shots = self.recent_shots[-self.max_history:]
                
        except Exception as e:
            logger.error(f"Failed to record shot: {e}")
    
    def _analyze_recent_shots(self) -> dict[str, Any]:
        """Analyze recent shot history"""
        try:
            if not self.recent_shots:
                return {
                    'two_point_count': 0,
                    'three_point_count': 0,
                    'two_point_rate': 0.67,  # NBA average
                    'three_point_rate': 0.33,
                }
            
            two_point_count = sum(1 for s in self.recent_shots if s['points'] == 2)
            three_point_count = sum(1 for s in self.recent_shots if s['points'] == 3)
            total = len(self.recent_shots)
            
            return {
                'two_point_count': two_point_count,
                'three_point_count': three_point_count,
                'two_point_rate': two_point_count / total if total > 0 else 0.67,
                'three_point_rate': three_point_count / total if total > 0 else 0.33,
            }
            
        except Exception as e:
            logger.error(f"Shot analysis failed: {e}")
            return {}
    
    def _predict_shot_type(self, shot_stats: dict[str, Any], game_state: dict[str, Any]) -> tuple[str, float]:
        """
        Predict next shot type
        
        Returns:
            (shot_type, confidence)
        """
        try:
            two_point_rate = shot_stats.get('two_point_rate', 0.67)
            
            # In general, 2-point shots are more common
            if two_point_rate >= 0.55:
                return '2PT', min(0.75, two_point_rate)
            else:
                return '3PT', min(0.75, 1.0 - two_point_rate)
                
        except Exception as e:
            logger.error(f"Shot type prediction failed: {e}")
            return '2PT', 0.5
    
    def reset(self):
        """Reset shot history"""
        self.recent_shots.clear()
        logger.info("ShotTypeAnalyzer reset")


# Singleton instance
_analyzer_instance = None


def get_shot_type_analyzer() -> ShotTypeAnalyzer:
    """Get or create analyzer instance"""
    global _analyzer_instance
    
    if _analyzer_instance is None:
        _analyzer_instance = ShotTypeAnalyzer()
    
    return _analyzer_instance
