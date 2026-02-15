# pyright: reportUnknownMemberType=false
"""
Event Model
Represents game events detected by the system
"""
from typing import Any
from django.db import models
from .game import Game


class Event(models.Model):
    """Game event model"""
    
    EVENT_TYPE_CHOICES = [
        ('SCORE', 'Score'),
        ('TIMEOUT', 'Timeout'),
        ('FOUL', 'Foul'),
        ('SUBSTITUTION', 'Substitution'),
        ('QUARTER_END', 'Quarter End'),
        ('QUARTER_START', 'Quarter Start'),
        ('GAME_START', 'Game Start'),
        ('GAME_END', 'Game End'),
    ]
    
    # Relationships
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='events')
    
    # Event details
    event_type = models.CharField(max_length=20, choices=EVENT_TYPE_CHOICES)
    team = models.CharField(max_length=10, blank=True, null=True)
    points = models.IntegerField(blank=True, null=True)  # 2 or 3
    player = models.CharField(max_length=100, blank=True, null=True)
    
    # Game state at event time
    quarter = models.IntegerField()
    clock = models.CharField(max_length=10)
    home_score = models.IntegerField()
    away_score = models.IntegerField()
    
    # Detection metadata
    detected_at = models.DateTimeField(auto_now_add=True)
    confidence = models.FloatField(default=1.0)
    detection_method = models.CharField(max_length=50, default='OCR')
    
    # Event data (JSON for flexibility)
    metadata: Any = models.JSONField(default=dict, blank=True)  # type: ignore
    
    class Meta:
        db_table = 'events'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['game', 'detected_at']),
            models.Index(fields=['event_type', 'detected_at']),
            models.Index(fields=['game', 'event_type']),
        ]
    
    def __str__(self):
        if self.event_type == 'SCORE':
            return f"+{self.points} {self.team} | {self.clock}"
        return f"{self.event_type} | {self.clock}"
    
    def to_dict(self) -> dict[str, Any]:
        """Convert event to dictionary for WebSocket transmission"""
        return {
            'event_type': self.event_type,
            'team': self.team,
            'points': self.points,
            'quarter': self.quarter,
            'clock': self.clock,
            'timestamp': int(self.detected_at.timestamp()),
            'confidence': self.confidence,
        }
