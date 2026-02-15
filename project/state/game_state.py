"""
Game state management using Redis
"""
import logging
import json
from typing import Any, Optional
import redis
from django.conf import settings

logger = logging.getLogger(__name__)


class GameState:
    """Manages game state in Redis"""
    
    def __init__(self, game_id: str):
        """
        Initialize game state manager
        
        Args:
            game_id: Unique game identifier
        """
        self.game_id = game_id
        self.redis_key = f"game_state:{game_id}"
        self.redis_client: Any = redis.Redis(
            host=settings.REDIS_HOST,
            port=int(settings.REDIS_PORT),
            decode_responses=True
        )
        logger.info(f"GameState initialized for game {game_id}")
    
    def update(self, state: dict[str, Any]) -> bool:
        """
        Update game state
        
        Args:
            state: State dict to store
        
        Returns:
            True if successful
        """
        try:
            state_json = json.dumps(state)
            self.redis_client.set(self.redis_key, state_json)
            
            # Set expiration (24 hours)
            self.redis_client.expire(self.redis_key, 86400)
            
            logger.debug(f"State updated for game {self.game_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to update state: {e}")
            return False
    
    def get(self) -> Optional[dict[str, Any]]:
        """
        Get current game state
        
        Returns:
            State dict or None
        """
        try:
            state_json = self.redis_client.get(self.redis_key)
            
            if state_json:
                return json.loads(state_json)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get state: {e}")
            return None
    
    def update_score(self, home_score: int, away_score: int) -> bool:
        """Update scores in state"""
        try:
            state: dict[str, Any] = self.get() or {}
            state['home_score'] = home_score
            state['away_score'] = away_score
            return self.update(state)
        except Exception as e:
            logger.error(f"Failed to update score: {e}")
            return False
    
    def update_clock(self, clock: str, quarter: int) -> bool:
        """Update clock and quarter"""
        try:
            state: dict[str, Any] = self.get() or {}
            state['clock'] = clock
            state['quarter'] = quarter
            return self.update(state)
        except Exception as e:
            logger.error(f"Failed to update clock: {e}")
            return False
    
    def get_possession(self) -> Optional[str]:
        """Get current possession team"""
        try:
            state = self.get()
            if state:
                return state.get('possession')
            return None
        except Exception as e:
            logger.error(f"Failed to get possession: {e}")
            return None
    
    def set_possession(self, team: str) -> bool:
        """Set possession team"""
        try:
            state: dict[str, Any] = self.get() or {}
            state['possession'] = team
            return self.update(state)
        except Exception as e:
            logger.error(f"Failed to set possession: {e}")
            return False
    
    def clear(self) -> bool:
        """Clear game state"""
        try:
            self.redis_client.delete(self.redis_key)
            logger.info(f"State cleared for game {self.game_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to clear state: {e}")
            return False
    
    def exists(self) -> bool:
        """Check if state exists"""
        try:
            return bool(self.redis_client.exists(self.redis_key))
        except Exception as e:
            logger.error(f"Failed to check existence: {e}")
            return False


def get_game_state(game_id: str) -> GameState:
    """
    Get game state manager for a game
    
    Args:
        game_id: Game identifier
    
    Returns:
        GameState instance
    """
    return GameState(game_id)
