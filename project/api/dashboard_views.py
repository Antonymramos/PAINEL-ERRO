"""
Dashboard Views - Endpoints para análise dual e oportunidades de aposta
"""
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny

from models.game import Game
from models.alert import Alert
from vision.scoreboard import ScoreboardParser
from vision.odds_parser import OddsParser
from analysis.dual_analyzer import DualAnalyzer
from analysis.betting_opportunity_detector import BettingOpportunityDetector
from api.serializers import GameSerializer, AlertSerializer

logger = logging.getLogger(__name__)


class DualAnalysisViewSet(viewsets.ViewSet):
    \"\"\"
    Endpoint para análise dual (live stream + betting odds)
    
    Fluxo:
    1. Cliente envia frames de live stream e betting site
    2. Sistema analisa sincronização
    3. Sistema detecta oportunidades
    4. Retorna resultado com detalhes de timing e edge
    \"\"\"
    
    permission_classes = [AllowAny]
    
    def __init__(self):
        super().__init__()
        self.scoreboard_parser = ScoreboardParser()
        self.odds_parser = OddsParser()
        self.dual_analyzer = None
        self.opportunity_detector = None
    
    @action(detail=False, methods=['post'])
    def analyze(self, request):
        \"\"\"
        POST /api/dual-analysis/analyze/
        
        Request:
        {
            'game_id': 123,
            'live_source': 'BBL',  # ou ESPN, NBA, EUROLEAGUE
            'betting_site': 'BET365',  # ou DRAFTKINGS, FANDUEL, POINTSBET
            'live_frame': <base64 encoded image>,
            'betting_frame': <base64 encoded image>
        }
        
        Response:
        {
            'success': true,
            'analysis': {
                'timestamp': 1707836400,
                'live': {...},
                'betting': {...},
                'sync_status': {...},
                'opportunities': [...]
            },
            'sync_quality_score': 0.87
        }
        \"\"\"
        try:\n            game_id = request.data.get('game_id')\n            live_source = request.data.get('live_source', 'BBL')\n            betting_site = request.data.get('betting_site', 'BET365')\n            live_frame = request.data.get('live_frame')\n            betting_frame = request.data.get('betting_frame')\n            \n            # Validar game\n            try:\n                game = Game.objects.get(id=game_id)\n            except Game.DoesNotExist:\n                return Response(\n                    {'error': f'Game {game_id} not found'},\n                    status=status.HTTP_404_NOT_FOUND\n                )\n            \n            # Inicializar analisadores se necessário\n            if not self.dual_analyzer:\n                self.dual_analyzer = DualAnalyzer(\n                    live_source=live_source,\n                    betting_site=betting_site\n                )\n            \n            if not self.opportunity_detector:\n                self.opportunity_detector = BettingOpportunityDetector()\n            \n            # Executar análise\n            analysis_result = self.dual_analyzer.analyze_frame_pair(\n                live_frame=live_frame,\n                betting_frame=betting_frame\n            )\n            \n            # Detectar oportunidades\n            opportunities = self.opportunity_detector.detect_opportunities(\n                dual_analysis=analysis_result\n            )\n            \n            # Enriquecer resultado\n            analysis_result['opportunities'] = opportunities\n            \n            # Criar alerts para oportunidades de alta confiança\n            for opp in opportunities:\n                if opp.get('confidence', 0) >= 0.85:\n                    Alert.objects.create(\n                        game=game,\n                        alert_type='BETTING_OPPORTUNITY',\n                        severity=Alert.SEVERITY_HIGH,\n                        market_type=opp.get('market', 'UNKNOWN'),\n                        delay_ms=int(opp.get('delay_ms', 0)),\n                        confidence=opp.get('confidence', 0),\n                        analysis_data=opp\n                    )\n            \n            return Response({\n                'success': True,\n                'analysis': analysis_result,\n                'sync_quality_score': analysis_result.get('sync_status', {}).get('confidence', 0),\n                'opportunities_count': len(opportunities)\n            })\n            \n        except Exception as e:\n            logger.error(f\"Analysis failed: {e}\")\n            return Response(\n                {'error': str(e)},\n                status=status.HTTP_400_BAD_REQUEST\n            )\n    \n    @action(detail=False, methods=['get'])\n    def sources(self, request):\n        \"\"\"Retornar fontes disponíveis (streaming e betting sites)\"\"\"\n        return Response({\n            'live_sources': ['BBL', 'ESPN', 'NBA', 'EUROLEAGUE'],\n            'betting_sites': ['BET365', 'DRAFTKINGS', 'FANDUEL', 'POINTSBET']\n        })\n    \n    @action(detail=False, methods=['get'])\n    def opportunities(self, request):\n        \"\"\"GET /api/dual-analysis/opportunities/?limit=5\n        \n        Retornar top oportunidades detectadas\n        \"\"\"\n        if not self.opportunity_detector:\n            self.opportunity_detector = BettingOpportunityDetector()\n        \n        limit = int(request.query_params.get('limit', 5))\n        opportunities = self.opportunity_detector.get_opportunities_summary(limit=limit)\n        \n        return Response({\n            'opportunities': opportunities,\n            'count': len(opportunities)\n        })\n    \n    @action(detail=False, methods=['get'])\n    def opportunity_stats(self, request):\n        \"\"\"GET /api/dual-analysis/opportunity_stats/\n        \n        Retornar estatísticas de oportunidades detectadas\n        \"\"\"\n        if not self.opportunity_detector:\n            self.opportunity_detector = BettingOpportunityDetector()\n        \n        stats = self.opportunity_detector.get_opportunity_stats()\n        \n        return Response(stats)\n\n\nclass GameDashboardViewSet(viewsets.ModelViewSet):\n    \"\"\"Dashboard para cada game com análise dual\"\"\"\n    \n    queryset = Game.objects.all()\n    serializer_class = GameSerializer\n    permission_classes = [AllowAny]\n    \n    @action(detail=True, methods=['get'])\n    def opportunities(self, request, pk=None):\n        \"\"\"GET /api/games/{id}/opportunities/\n        \n        Retornar todas as oportunidades detectadas para um game\n        \"\"\"\n        game = self.get_object()\n        alerts = game.alerts.filter(\n            alert_type='BETTING_OPPORTUNITY'\n        ).order_by('-created_at')\n        \n        serializer = AlertSerializer(alerts, many=True)\n        return Response({\n            'game': GameSerializer(game).data,\n            'opportunities': serializer.data,\n            'count': alerts.count()\n        })\n    \n    @action(detail=True, methods=['get'])\n    def sync_quality(self, request, pk=None):\n        \"\"\"GET /api/games/{id}/sync_quality/\n        \n        Retornar métricas de sincronização do game\n        \"\"\"\n        game = self.get_object()\n        \n        # Buscar dados de sincronização do análise\n        # (seria armazenado em banco ou cache)\n        \n        return Response({\n            'game_id': game.id,\n            'game_name': f\"{game.home_team} vs {game.away_team}\",\n            'status': game.status,\n            'message': 'Sync data would be stored during analysis'\n        })\n\n\nclass OpportunityViewSet(viewsets.ReadOnlyModelViewSet):\n    \"\"\"Visualizar oportunidades detectadas\"\"\"\n    \n    queryset = Alert.objects.filter(alert_type='BETTING_OPPORTUNITY')\n    serializer_class = AlertSerializer\n    permission_classes = [AllowAny]\n    \n    def get_queryset(self):\n        queryset = super().get_queryset()\n        \n        # Filtrar por confiança mínima\n        min_confidence = float(self.request.query_params.get('min_confidence', 0.75))\n        \n        # Filtrar por tipo de mercado\n        market_type = self.request.query_params.get('market_type')\n        if market_type:\n            queryset = queryset.filter(market_type=market_type)\n        \n        # Filtrar por severity\n        severity = self.request.query_params.get('severity')\n        if severity:\n            queryset = queryset.filter(severity=severity)\n        \n        return queryset.order_by('-created_at')\n    \n    @action(detail=False, methods=['get'])\n    def best(self, request):\n        \"\"\"GET /api/opportunities/best/?limit=10\n        \n        Retornar as melhores oportunidades (maior confiança e edge potencial)\n        \"\"\"\n        limit = int(request.query_params.get('limit', 10))\n        \n        # Buscar oportunidades com alta confiança\n        opportunities = self.get_queryset()\n        \n        # Ordenar por confiança e edge\n        best_opps = sorted(\n            opportunities,\n            key=lambda x: (x.confidence * 100 + \n                          x.analysis_data.get('potential_edge', 0) * 100),\n            reverse=True\n        )[:limit]\n        \n        serializer = self.get_serializer(best_opps, many=True)\n        return Response({\n            'opportunities': serializer.data,\n            'count': len(serializer.data)\n        })\n    \n    @action(detail=False, methods=['get'])\n    def by_type(self, request):\n        \"\"\"GET /api/opportunities/by_type/\n        \n        Agrupar oportunidades por tipo\n        \"\"\"\n        queryset = self.get_queryset()\n        \n        by_type = {}\n        for alert in queryset:\n            analysis_data = alert.analysis_data or {}\n            opp_type = analysis_data.get('type', 'UNKNOWN')\n            \n            if opp_type not in by_type:\n                by_type[opp_type] = []\n            \n            by_type[opp_type].append(AlertSerializer(alert).data)\n        \n        return Response(by_type)\n    \n    @action(detail=True, methods=['post'])\n    def mark_executed(self, request, pk=None):\n        \"\"\"POST /api/opportunities/{id}/mark_executed/\n        \n        Marcar uma oportunidade como executada\n        \"\"\"\n        alert = self.get_object()\n        \n        # Atualizar status\n        alert.status = 'CLOSED'\n        alert.analysis_data['execution_time'] = request.data.get('execution_time')\n        alert.analysis_data['result'] = request.data.get('result')  # WIN/LOSS/PENDING\n        alert.save()\n        \n        return Response({\n            'success': True,\n            'alert': AlertSerializer(alert).data\n        })\n