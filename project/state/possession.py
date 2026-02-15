"""
Possession tracking module
"""
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


class PossessionTracker:
    """Tracks ball possession and infers likely next scorer"""
    
    def __init__(self):
        self.current_possession = None
        self.possession_history: list[dict[str, Any]] = []
        self.max_history = 50
        logger.info("PossessionTracker initialized")
    
    def update_on_score(self, scoring_team: str):
        """
        Update possession after a score
        
        In basketball, after a score, the other team gets possession
        
        Args:
            scoring_team: Team that just scored
        """
        try:
            # Other team gets possession
            # Note: This is simplified - should be derived from team IDs
            self.current_possession = self._get_opponent(scoring_team)
            
            self._add_to_history({
                'team': self.current_possession,
                'reason': 'POST_SCORE',
                'previous_scorer': scoring_team
            })
            
            logger.debug(f"Possession updated to {self.current_possession} after {scoring_team} scored")
            
        except Exception as e:
            logger.error(f"Failed to update possession on score: {e}")
    
    def update_on_turnover(self, new_possession: str):
        """Update possession after turnover"""
        try:
            self.current_possession = new_possession
            
            self._add_to_history({
                'team': new_possession,
                'reason': 'TURNOVER'
            })
            
            logger.debug(f"Possession updated to {new_possession} (turnover)")
            
        except Exception as e:
            logger.error(f"Failed to update possession on turnover: {e}")
    
    def get_likely_next_scorer(self) -> Optional[str]:
        """
        Get team most likely to score next
        
        Returns:
            Team with current possession or None
        """
        return self.current_possession
    
    def get_possession_stats(self) -> dict[str, Any]:
        """
        Get possession statistics
        
        Returns:
            Dict with stats
        """
        try:
            if not self.possession_history:
                return {}
            
            # Count possessions per team
            possessions: dict[str, int] = {}
            scores_after_possession: dict[str, int] = {}
            
            for item in self.possession_history:
                team = item.get('team')
                if not isinstance(team, str):
                    continue

                if team:
                    possessions[team] = possessions.get(team, 0) + 1
                    
                    if item.get('reason') == 'POST_SCORE':
                        prev_scorer = item.get('previous_scorer')
                        if not isinstance(prev_scorer, str):
                            continue

                        if prev_scorer:
                            scores_after_possession[prev_scorer] = \
                                scores_after_possession.get(prev_scorer, 0) + 1
            
            return {
                'current': self.current_possession,
                'possessions': possessions,
                'scores': scores_after_possession,
            }
            
        except Exception as e:
            logger.error(f"Failed to get possession stats: {e}")
            return {}
    
    def _get_opponent(self, team: str) -> str:
        """
        Get opponent team
        
        Note: This is simplified - in production, should use actual team IDs
        """
        # This would need to be enhanced to properly identify opponent
        # For now, return generic identifier
        if team:
            return f"OPPONENT_OF_{team}"
        return "UNKNOWN"
    
    def _add_to_history(self, entry: dict[str, Any]):
        """Add entry to possession history"""
        try:
            from datetime import datetime
            entry['timestamp'] = datetime.now()
            
            self.possession_history.append(entry)
            
            # Trim history
            if len(self.possession_history) > self.max_history:
                self.possession_history = self.possession_history[-self.max_history:]
                
        except Exception as e:
            logger.error(f"Failed to add to history: {e}")
    
    def reset(self):
        """Reset possession tracker"""
        self.current_possession = None
        self.possession_history.clear()
        logger.info("PossessionTracker reset")


# Singleton instance
_tracker_instance = None


def get_possession_tracker() -> PossessionTracker:
    """Get or create possession tracker instance"""
    global _tracker_instance
    
    if _tracker_instance is None:
        _tracker_instance = PossessionTracker()
    
    return _tracker_instance
