"""
Admin configuration for models
"""
from django.contrib import admin
from .game import Game
from .event import Event
from .alert import Alert


@admin.register(Game)
class GameAdmin(admin.ModelAdmin[Game]):
    list_display = ['external_id', 'home_team_code', 'away_team_code', 'score_display', 'status', 'quarter', 'clock']
    list_filter = ['status', 'league', 'scheduled_start']
    search_fields = ['home_team', 'away_team', 'external_id']
    readonly_fields = ['created_at', 'updated_at']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin[Event]):
    list_display = ['game', 'event_type', 'team', 'points', 'quarter', 'clock', 'detected_at', 'confidence']
    list_filter = ['event_type', 'detected_at']
    search_fields = ['game__home_team', 'game__away_team', 'team']
    readonly_fields = ['detected_at']


@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin[Alert]):
    list_display = ['severity_icon', 'game', 'market_type', 'team', 'delay_ms', 'confidence', 'status', 'created_at']
    list_filter = ['severity', 'market_type', 'status', 'created_at']
    search_fields = ['game__home_team', 'game__away_team']
    readonly_fields = ['created_at', 'acknowledged_at', 'expired_at']
