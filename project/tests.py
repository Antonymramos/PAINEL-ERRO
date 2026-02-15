"""
Example tests for the Basketball Analysis System
"""
import pytest
from django.test import TestCase, Client
from django.utils import timezone
from datetime import datetime, timedelta

from models.game import Game
from models.event import Event
from models.alert import Alert
from vision.scoreboard import ScoreboardParser
from events.detector import EventDetector
from delay.delay_detector import DelayDetector


class GameModelTest(TestCase):
    """Test Game model"""
    
    def setUp(self):
        self.game = Game.objects.create(
            external_id='TEST-001',
            league='NBA',
            home_team='Los Angeles Lakers',
            away_team='Boston Celtics',
            home_team_code='LAL',
            away_team_code='BOS',
            scheduled_start=timezone.now(),
            status='LIVE'
        )
    
    def test_game_creation(self):
        """Test game can be created"""
        self.assertEqual(self.game.home_team_code, 'LAL')
        self.assertEqual(self.game.away_team_code, 'BOS')
        self.assertEqual(self.game.status, 'LIVE')
    
    def test_score_display(self):
        """Test score display property"""
        self.game.home_score = 98
        self.game.away_score = 95
        self.assertEqual(self.game.score_display, '98 - 95')
    
    def test_game_time_display(self):
        """Test game time display"""
        self.game.quarter = 4
        self.game.clock = '05:30'
        self.assertEqual(self.game.game_time_display, 'Q4 05:30')


class EventModelTest(TestCase):
    """Test Event model"""
    
    def setUp(self):
        self.game = Game.objects.create(
            external_id='TEST-002',
            league='NBA',
            home_team='Miami Heat',
            away_team='Chicago Bulls',
            home_team_code='MIA',
            away_team_code='CHI',
            scheduled_start=timezone.now(),
        )
    
    def test_score_event_creation(self):
        """Test score event creation"""
        event = Event.objects.create(
            game=self.game,
            event_type='SCORE',
            team='MIA',
            points=3,
            quarter=2,
            clock='08:45',
            home_score=55,
            away_score=48
        )
        
        self.assertEqual(event.event_type, 'SCORE')
        self.assertEqual(event.points, 3)
        self.assertIn('+3 MIA', str(event))
    
    def test_event_to_dict(self):
        """Test event serialization"""
        event = Event.objects.create(
            game=self.game,
            event_type='SCORE',
            team='CHI',
            points=2,
            quarter=3,
            clock='11:20',
            home_score=70,
            away_score=68
        )
        
        data = event.to_dict()
        self.assertEqual(data['event_type'], 'SCORE')
        self.assertEqual(data['team'], 'CHI')
        self.assertEqual(data['points'], 2)


class ScoreboardParserTest(TestCase):
    """Test scoreboard parsing"""
    
    def setUp(self):
        self.parser = ScoreboardParser()
    
    def test_validate_result(self):
        """Test result validation"""
        valid = self.parser._validate_result(
            home_score=85,
            away_score=78,
            clock='05:30',
            quarter=4
        )
        self.assertTrue(valid)
    
    def test_invalid_score(self):
        """Test invalid score detection"""
        valid = self.parser._validate_result(
            home_score=-5,
            away_score=78,
            clock='05:30',
            quarter=4
        )
        self.assertFalse(valid)
    
    def test_detect_score_change(self):
        """Test score change detection"""
        current = {
            'home_score': 88,
            'away_score': 85,
            'quarter': 4,
            'clock': '03:15'
        }
        
        previous = {
            'home_score': 85,
            'away_score': 85,
            'quarter': 4,
            'clock': '03:20'
        }
        
        change = self.parser.detect_score_change(current, previous)
        
        self.assertIsNotNone(change)
        self.assertEqual(change['team'], 'home')
        self.assertEqual(change['points'], 3)


class EventDetectorTest(TestCase):
    """Test event detection"""
    
    def setUp(self):
        self.detector = EventDetector()
    
    def test_score_detection(self):
        """Test score change detection"""
        previous_state = {
            'home_score': 50,
            'away_score': 48,
            'quarter': 2,
            'clock': '06:00',
            'valid': True
        }
        
        self.detector.previous_state = previous_state
        
        current_state = {
            'home_score': 52,
            'away_score': 48,
            'home_team': 'LAL',
            'away_team': 'BOS',
            'quarter': 2,
            'clock': '05:55',
            'valid': True
        }
        
        events = self.detector.detect_events(current_state)
        
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]['event_type'], 'SCORE')
        self.assertEqual(events[0]['team'], 'LAL')
        self.assertEqual(events[0]['points'], 2)


class DelayDetectorTest(TestCase):
    """Test delay detection"""
    
    def setUp(self):
        self.detector = DelayDetector(threshold_ms=3000)
    
    def test_record_event(self):
        """Test event recording"""
        self.detector.record_event('test_event_1')
        self.assertIn('test_event_1', self.detector.event_timestamps)
    
    def test_delay_detection(self):
        """Test delay detection"""
        # Record event 5 seconds ago
        past_time = datetime.now() - timedelta(seconds=5)
        self.detector.record_event('test_event_2', timestamp=past_time)
        
        # Check delay
        delay_info = self.detector.detect_ongoing_delay('test_event_2')
        
        self.assertIsNotNone(delay_info)
        self.assertGreaterEqual(delay_info['delay_ms'], 5000)
    
    def test_severity_calculation(self):
        """Test severity calculation"""
        severity_normal = self.detector._calculate_severity(2000)
        severity_high = self.detector._calculate_severity(5000)
        severity_critical = self.detector._calculate_severity(8000)
        
        self.assertEqual(severity_normal, 'NORMAL')
        self.assertEqual(severity_high, 'HIGH')
        self.assertEqual(severity_critical, 'CRITICAL')


class APITest(TestCase):
    """Test API endpoints"""
    
    def setUp(self):
        self.client = Client()
        self.game = Game.objects.create(
            external_id='TEST-API-001',
            league='NBA',
            home_team='Test Home',
            away_team='Test Away',
            home_team_code='THM',
            away_team_code='TAW',
            scheduled_start=timezone.now(),
        )
    
    def test_game_list_api(self):
        """Test game list endpoint"""
        response = self.client.get('/api/games/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('results', data)
    
    def test_game_detail_api(self):
        """Test game detail endpoint"""
        response = self.client.get(f'/api/games/{self.game.id}/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['home_team_code'], 'THM')
    
    def test_game_summary_api(self):
        """Test game summary endpoint"""
        response = self.client.get(f'/api/games/{self.game.id}/summary/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn('game', data)
        self.assertIn('recent_events', data)
        self.assertIn('active_alerts', data)


# Run tests with: python manage.py test
