"""
WebSocket consumer for real-time updates
"""
import json
import logging
from typing import Any
from channels.generic.websocket import AsyncWebsocketConsumer

logger = logging.getLogger(__name__)


class GameConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for game updates"""
    
    async def connect(self):
        """Handle WebSocket connection"""
        try:
            # Get game ID from URL
            url_route = self.scope.get('url_route')
            if url_route and 'kwargs' in url_route:
                self.game_id = url_route['kwargs'].get('game_id', 'default')
            else:
                self.game_id = 'default'
            self.room_group_name = f'game_{self.game_id}'
            
            # Join room group
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            
            await self.accept()
            logger.info(f"WebSocket connected: {self.channel_name} to game {self.game_id}")
            
        except Exception as e:
            logger.error(f"WebSocket connection failed: {e}")
            await self.close()
    
    async def disconnect(self, code: int) -> None:
        """Handle WebSocket disconnection"""
        try:
            # Leave room group
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            
            logger.info(f"WebSocket disconnected: {self.channel_name}")
            
        except Exception as e:
            logger.error(f"WebSocket disconnect error: {e}")
    
    async def receive(self, text_data: str | None = None, bytes_data: bytes | None = None) -> None:
        """Handle messages from WebSocket"""
        try:
            if text_data is None:
                return
            data = json.loads(text_data)
            message_type = data.get('type')
            
            logger.debug(f"Received message: {message_type}")
            
            # Handle different message types
            if message_type == 'ping':
                await self.send(text_data=json.dumps({
                    'type': 'pong',
                    'timestamp': data.get('timestamp')
                }))
            
            elif message_type == 'subscribe':
                # Subscribe to specific event types
                await self.handle_subscribe(data)
            
        except Exception as e:
            logger.error(f"WebSocket receive error: {e}")
    
    async def handle_subscribe(self, data: dict[str, Any]) -> None:
        """Handle subscription requests"""
        try:
            event_types = data.get('event_types', [])
            if not isinstance(event_types, list):
                event_types = []
            logger.info(f"Client subscribed to: {event_types}")
            
            # Send confirmation
            await self.send(text_data=json.dumps({
                'type': 'subscription_confirmed',
                'event_types': event_types
            }))
            
        except Exception as e:
            logger.error(f"Subscribe error: {e}")
    
    # Event handlers (called by channel layer)
    
    async def game_event(self, event: dict[str, Any]) -> None:
        """Send game event to WebSocket"""
        try:
            await self.send(text_data=json.dumps(event['data']))
        except Exception as e:
            logger.error(f"Failed to send game event: {e}")
    
    async def score_update(self, event: dict[str, Any]) -> None:
        """Send score update to WebSocket"""
        try:
            await self.send(text_data=json.dumps({
                'type': 'SCORE_UPDATE',
                'data': event['data']
            }))
        except Exception as e:
            logger.error(f"Failed to send score update: {e}")
    
    async def market_delay(self, event: dict[str, Any]) -> None:
        """Send market delay alert to WebSocket"""
        try:
            await self.send(text_data=json.dumps({
                'type': 'MARKET_DELAY',
                'data': event['data']
            }))
        except Exception as e:
            logger.error(f"Failed to send market delay: {e}")
    
    async def analysis_update(self, event: dict[str, Any]) -> None:
        """Send analysis update to WebSocket"""
        try:
            await self.send(text_data=json.dumps({
                'type': 'ANALYSIS_UPDATE',
                'data': event['data']
            }))
        except Exception as e:
            logger.error(f"Failed to send analysis: {e}")


class AlertConsumer(AsyncWebsocketConsumer):
    """WebSocket consumer for alerts"""
    
    async def connect(self):
        """Handle connection"""
        try:
            self.room_group_name = 'alerts'
            
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            
            await self.accept()
            logger.info(f"Alert WebSocket connected: {self.channel_name}")
            
        except Exception as e:
            logger.error(f"Alert connection failed: {e}")
            await self.close()
    
    async def disconnect(self, code: int) -> None:
        """Handle disconnection"""
        try:
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            logger.info(f"Alert WebSocket disconnected: {self.channel_name}")
        except Exception as e:
            logger.error(f"Alert disconnect error: {e}")
    
    async def alert(self, event: dict[str, Any]) -> None:
        """Send alert to WebSocket"""
        try:
            await self.send(text_data=json.dumps(event['data']))
        except Exception as e:
            logger.error(f"Failed to send alert: {e}")
