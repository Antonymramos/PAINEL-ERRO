"""
Game Model
Represents a basketball game being analyzed
"""
from django.db import models


class Game(models.Model):
    """Basketball game model"""
    
    STATUS_CHOICES = [
        ('SCHEDULED', 'Scheduled'),
        ('LIVE', 'Live'),
        ('FINISHED', 'Finished'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    LEAGUE_CHOICES = [
        ('NBA', 'NBA'),
        ('EUROLEAGUE', 'EuroLeague'),
        ('WNBA', 'WNBA'),
    ]
    
    # Game identification
    external_id = models.CharField(max_length=100, unique=True, db_index=True)
    league = models.CharField(max_length=20, choices=LEAGUE_CHOICES)
    
    # Teams
    home_team = models.CharField(max_length=100)
    away_team = models.CharField(max_length=100)
    home_team_code = models.CharField(max_length=10)
    away_team_code = models.CharField(max_length=10)
    
    # Score
    home_score = models.IntegerField(default=0)
    away_score = models.IntegerField(default=0)
    
    # Game state
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SCHEDULED')
    quarter = models.IntegerField(default=1)
    clock = models.CharField(max_length=10, default='12:00')
    
    # Stream information
    stream_url = models.URLField(blank=True, null=True)
    is_being_analyzed = models.BooleanField(default=False)
    
    # Timestamps
    scheduled_start = models.DateTimeField()
    actual_start = models.DateTimeField(blank=True, null=True)
    finished_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'games'
        ordering = ['-scheduled_start']
        indexes = [
            models.Index(fields=['status', 'scheduled_start']),
            models.Index(fields=['league', 'status']),
        ]
    
    def __str__(self):
        return f"{self.home_team_code} vs {self.away_team_code} - {self.status}"
    
    @property
    def score_display(self):
        return f"{self.home_score} - {self.away_score}"
    
    @property
    def game_time_display(self):
        return f"Q{self.quarter} {self.clock}"
