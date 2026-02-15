"""
API serializers
"""
from typing import Any
from rest_framework import serializers  # type: ignore[import-untyped]
from models.game import Game
from models.event import Event
from models.alert import Alert


class GameSerializer(serializers.ModelSerializer):
    """Game model serializer"""
    
    score_display = serializers.ReadOnlyField()
    game_time_display = serializers.ReadOnlyField()
    
    class Meta:
        model = Game
        fields = [
            'id', 'external_id', 'league',
            'home_team', 'away_team', 'home_team_code', 'away_team_code',
            'home_score', 'away_score', 'score_display',
            'status', 'quarter', 'clock', 'game_time_display',
            'stream_url', 'is_being_analyzed',
            'scheduled_start', 'actual_start', 'finished_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class GameListSerializer(serializers.ModelSerializer):
    """Simplified game serializer for lists"""
    
    score_display = serializers.ReadOnlyField()
    
    class Meta:
        model = Game
        fields = [
            'id', 'external_id', 'league',
            'home_team_code', 'away_team_code',
            'score_display', 'status', 'quarter', 'clock',
            'scheduled_start'
        ]


class EventSerializer(serializers.ModelSerializer):
    """Event model serializer"""
    
    game_info = serializers.SerializerMethodField()
    
    class Meta:
        model = Event
        fields = [
            'id', 'game', 'game_info',
            'event_type', 'team', 'points', 'player',
            'quarter', 'clock', 'home_score', 'away_score',
            'detected_at', 'confidence', 'detection_method',
            'metadata'
        ]
        read_only_fields = ['id', 'detected_at']
    
    def get_game_info(self, obj: Any) -> dict[str, Any]:
        """Get basic game info"""
        return {
            'id': obj.game.id,
            'teams': f"{obj.game.home_team_code} vs {obj.game.away_team_code}"
        }


class AlertSerializer(serializers.ModelSerializer):
    """Alert model serializer"""
    
    severity_icon = serializers.ReadOnlyField()
    game_info = serializers.SerializerMethodField()
    
    class Meta:
        model = Alert
        fields = [
            'id', 'game', 'game_info', 'event',
            'severity', 'severity_icon', 'market_type', 'team',
            'delay_ms', 'confidence', 'status',
            'analysis_data',
            'created_at', 'acknowledged_at', 'expired_at'
        ]
        read_only_fields = ['id', 'created_at']
    
    def get_game_info(self, obj: Any) -> dict[str, Any]:
        """Get basic game info"""
        return {
            'id': obj.game.id,
            'teams': f"{obj.game.home_team_code} vs {obj.game.away_team_code}",
            'quarter': obj.game.quarter,
            'clock': obj.game.clock
        }


class CreateGameSerializer(serializers.Serializer):
    """Serializer for creating a new game"""
    
    external_id = serializers.CharField(max_length=100)
    league = serializers.ChoiceField(choices=['NBA', 'EUROLEAGUE', 'WNBA'])
    home_team = serializers.CharField(max_length=100)
    away_team = serializers.CharField(max_length=100)
    home_team_code = serializers.CharField(max_length=10)
    away_team_code = serializers.CharField(max_length=10)
    scheduled_start = serializers.DateTimeField()
    stream_url = serializers.URLField(required=False)


class StartAnalysisSerializer(serializers.Serializer):
    """Serializer for starting game analysis"""
    
    stream_url = serializers.URLField(required=False)
    scoreboard_region = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        help_text="[x, y, width, height] of scoreboard"
    )


class StopAnalysisSerializer(serializers.Serializer):
    """Serializer for stopping game analysis"""
    
    reason = serializers.CharField(required=False, default="Manual stop")
