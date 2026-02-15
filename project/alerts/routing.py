"""
WebSocket routing configuration
"""
from django.urls import re_path
from . import websocket

websocket_urlpatterns = [
    re_path(r'ws/game/(?P<game_id>\w+)/$', websocket.GameConsumer.as_asgi()),
    re_path(r'ws/alerts/$', websocket.AlertConsumer.as_asgi()),
]
