"""
Alert notifier module
Sends alerts via WebSocket
"""
import logging
from typing import Any
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

logger = logging.getLogger(__name__)


class AlertNotifier:
    """Sends alerts to connected clients via WebSocket"""
    
    def __init__(self):
        self.channel_layer = get_channel_layer()
        logger.info("AlertNotifier initialized")
    
    def send_market_delay_alert(self, game_id: str, alert_data: dict[str, Any]):
        """
        Send market delay alert
        
        Args:
            game_id: Game identifier
            alert_data: Alert data dict
        """
        try:
            room_group = f'game_{game_id}'
            
            if self.channel_layer is None:
                logger.error("Channel layer not available")
                return
            
            # Send to game room
            async_to_sync(self.channel_layer.group_send)(
                room_group,
                {
                    'type': 'market_delay',
                    'data': alert_data
                }
            )
            
            # Also send to general alerts room
            async_to_sync(self.channel_layer.group_send)(
                'alerts',
                {
                    'type': 'alert',
                    'data': {
                        **alert_data,
                        'game_id': game_id
                    }
                }
            )
            
            logger.info(f"Market delay alert sent for game {game_id}")
            
        except Exception as e:
            logger.error(f"Failed to send market delay alert: {e}")
    
    def send_score_update(self, game_id: str, score_data: dict[str, Any]):
        """
        Send score update
        
        Args:
            game_id: Game identifier
            score_data: Score data dict
        """
        try:
            room_group = f'game_{game_id}'
            
            if self.channel_layer is None:
                logger.error("Channel layer not available")
                return
            
            async_to_sync(self.channel_layer.group_send)(
                room_group,
                {
                    'type': 'score_update',
                    'data': score_data
                }
            )
            
            logger.debug(f"Score update sent for game {game_id}")
            
        except Exception as e:
            logger.error(f"Failed to send score update: {e}")
    
    def send_analysis_update(self, game_id: str, analysis_data: dict[str, Any]):
        """
        Send analysis update
        
        Args:
            game_id: Game identifier
            analysis_data: Analysis data dict
        """
        try:
            room_group = f'game_{game_id}'
            
            if self.channel_layer is None:
                logger.error("Channel layer not available")
                return
            
            async_to_sync(self.channel_layer.group_send)(
                room_group,
                {
                    'type': 'analysis_update',
                    'data': analysis_data
                }
            )
            
            logger.debug(f"Analysis update sent for game {game_id}")
            
        except Exception as e:
            logger.error(f"Failed to send analysis update: {e}")
    
    def send_game_event(self, game_id: str, event_data: dict[str, Any]):
        """
        Send general game event
        
        Args:
            game_id: Game identifier
            event_data: Event data dict
        """
        try:
            room_group = f'game_{game_id}'
            
            if self.channel_layer is None:
                logger.error("Channel layer not available")
                return
            
            async_to_sync(self.channel_layer.group_send)(
                room_group,
                {
                    'type': 'game_event',
                    'data': event_data
                }
            )
            
            logger.debug(f"Game event sent for game {game_id}")
            
        except Exception as e:
            logger.error(f"Failed to send game event: {e}")


# Singleton instance
_notifier_instance = None


def get_alert_notifier() -> AlertNotifier:
    """Get or create alert notifier instance"""
    global _notifier_instance
    
    if _notifier_instance is None:
        _notifier_instance = AlertNotifier()
    
    return _notifier_instance
