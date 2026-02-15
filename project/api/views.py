"""
API views
"""
import logging
from typing import Any
from rest_framework import viewsets, status  # type: ignore[import-untyped]
from rest_framework.decorators import action  # type: ignore[import-untyped]
from rest_framework.response import Response  # type: ignore[import-untyped]
from rest_framework.permissions import AllowAny  # type: ignore[import-untyped]
from rest_framework.request import Request  # type: ignore[import-untyped]
from django.utils import timezone
from django.db.models import QuerySet

from models.game import Game
from models.event import Event
from models.alert import Alert
from .serializers import (
    GameSerializer, GameListSerializer, EventSerializer, AlertSerializer,
    StartAnalysisSerializer, StopAnalysisSerializer
)

logger = logging.getLogger(__name__)


class GameViewSet(viewsets.ModelViewSet):
    """API endpoints for games"""
    
    request: Request  # type: ignore[assignment]
    queryset = Game.objects.all()
    permission_classes = [AllowAny]
    
    def get_serializer_class(self) -> type[GameListSerializer] | type[GameSerializer]:  # type: ignore[override]
        if self.action == 'list':  # type: ignore[has-type]
            return GameListSerializer
        return GameSerializer
    
    def get_queryset(self) -> QuerySet[Game]:  # type: ignore[override]
        queryset = Game.objects.all()
        
        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by league
        league = self.request.query_params.get('league')
        if league:
            queryset = queryset.filter(league=league)
        
        # Filter live games
        if self.request.query_params.get('live') == 'true':
            queryset = queryset.filter(status='LIVE')
        
        return queryset.order_by('-scheduled_start')
    
    @action(detail=True, methods=['post'])
    def start_analysis(self, request: Any, pk: int | None = None) -> Response:  # type: ignore[valid-type]
        """Start analyzing a game"""
        try:
            game = self.get_object()
            serializer = StartAnalysisSerializer(data=request.data)
            
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            # Update game status
            game.is_being_analyzed = True
            game.status = 'LIVE'
            if not game.actual_start:
                game.actual_start = timezone.now()
            
            # Update stream URL if provided
            stream_url = serializer.validated_data.get('stream_url')
            if stream_url:
                game.stream_url = stream_url
            
            game.save()
            
            # TODO: Start actual analysis process (Celery task)
            # from tasks import start_game_analysis
            # start_game_analysis.delay(game.id, serializer.validated_data)
            
            logger.info(f"Analysis started for game {game.id}")
            
            return Response({
                'message': 'Analysis started',
                'game': GameSerializer(game).data
            })
            
        except Exception as e:
            logger.error(f"Failed to start analysis: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def stop_analysis(self, request: Request, pk: int | None = None) -> Response:  # type: ignore[valid-type]
        """Stop analyzing a game"""
        try:
            game = self.get_object()
            serializer = StopAnalysisSerializer(data=request.data)
            
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            game.is_being_analyzed = False
            game.save()
            
            # TODO: Stop analysis process
            # from tasks import stop_game_analysis
            # stop_game_analysis.delay(game.id)
            
            logger.info(f"Analysis stopped for game {game.id}")
            
            return Response({
                'message': 'Analysis stopped',
                'game': GameSerializer(game).data
            })
            
        except Exception as e:
            logger.error(f"Failed to stop analysis: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['get'])
    def summary(self, request: Request, pk: int | None = None) -> Response:  # type: ignore[valid-type]
        """Get game summary with events and alerts"""
        try:
            game = self.get_object()
            
            # Get recent events
            recent_events = game.events.order_by('-detected_at')[:20]
            
            # Get active alerts
            active_alerts = game.alerts.filter(status='ACTIVE').order_by('-created_at')
            
            return Response({
                'game': GameSerializer(game).data,
                'recent_events': EventSerializer(recent_events, many=True).data,
                'active_alerts': AlertSerializer(active_alerts, many=True).data,
            })
            
        except Exception as e:
            logger.error(f"Failed to get summary: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class EventViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoints for events"""
    
    request: Request  # type: ignore[assignment]
    queryset = Event.objects.all()
    serializer_class = EventSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self) -> QuerySet[Event]:  # type: ignore[override]
        queryset = Event.objects.all()
        
        # Filter by game
        game_id = self.request.query_params.get('game')
        if game_id:
            queryset = queryset.filter(game_id=game_id)
        
        # Filter by event type
        event_type = self.request.query_params.get('type')
        if event_type:
            queryset = queryset.filter(event_type=event_type)
        
        # Filter by team
        team = self.request.query_params.get('team')
        if team:
            queryset = queryset.filter(team=team)
        
        return queryset.order_by('-detected_at')


class AlertViewSet(viewsets.ModelViewSet):
    """API endpoints for alerts"""
    
    request: Request  # type: ignore[assignment]
    queryset = Alert.objects.all()
    serializer_class = AlertSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self) -> QuerySet[Alert]:  # type: ignore[override]
        queryset = Alert.objects.all()
        
        # Filter by game
        game_id = self.request.query_params.get('game')
        if game_id:
            queryset = queryset.filter(game_id=game_id)
        
        # Filter by severity
        severity = self.request.query_params.get('severity')
        if severity:
            queryset = queryset.filter(severity=severity)
        
        # Filter by status
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter active only
        if self.request.query_params.get('active') == 'true':
            queryset = queryset.filter(status='ACTIVE')
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'])
    def acknowledge(self, request: Request, pk: int | None = None) -> Response:  # type: ignore[valid-type]
        """Acknowledge an alert"""
        try:
            alert = self.get_object()
            alert.status = 'ACKNOWLEDGED'
            alert.acknowledged_at = timezone.now()
            alert.save()
            
            return Response({
                'message': 'Alert acknowledged',
                'alert': AlertSerializer(alert).data
            })
            
        except Exception as e:
            logger.error(f"Failed to acknowledge alert: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def dismiss(self, request: Request, pk: int | None = None) -> Response:  # type: ignore[valid-type]
        """Dismiss an alert"""
        try:
            alert = self.get_object()
            alert.status = 'DISMISSED'
            alert.save()
            
            return Response({
                'message': 'Alert dismissed',
                'alert': AlertSerializer(alert).data
            })
            
        except Exception as e:
            logger.error(f"Failed to dismiss alert: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
