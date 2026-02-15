"""
Betting Opportunity Detector
Detecta oportunidades de aposta baseado em análise dual
"""
import logging
from typing import Any, Dict, List, Optional
from enum import Enum

logger = logging.getLogger(__name__)


class OpportunityType(Enum):
    """Tipos de oportunidades de apostas"""
    NEXT_FIELD_GOAL_DELAY = "NFG_DELAY"
    NEXT_SCORE_DELAY = "NEXT_SCORE_DELAY"
    SPREAD_ADVANTAGE = "SPREAD_ADV"
    MONEYLINE_EDGE = "ML_EDGE"
    QUARTERS_ODDS_LAG = "Q_LAG"
    INJURY_IMPACT = "INJURY"
    MOMENTUM_PLAY = "MOMENTUM"


class BettingOpportunityDetector:
    
    def __init__(self):
        self.min_confidence = 0.75  # Mínimo 75% confiança
        self.max_delay_ms = 5000    # Máximo 5 segundos de delay
        self.opportunities_history: List[Dict[str, Any]] = []
        
        logger.info("BettingOpportunityDetector initialized")
    
    def detect_opportunities(self, dual_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
                
        try:
            timestamp = dual_analysis.get('timestamp')
            sync_status = dual_analysis.get('sync_status', {})
            live_data = dual_analysis.get('live', {})
            betting_data = dual_analysis.get('betting', {})
            
            # Verificar se está sincronizado
            if not sync_status.get('synchronized', False):
                return []
            
            # Verificar delay aceitável
            delay_ms = sync_status.get('delay_ms', 0)
            if delay_ms > self.max_delay_ms:
                logger.warning(f\"Delay too high ({delay_ms}ms), skipping opportunities\")
                return []
            
            # Detectar diferentes tipos
            opportunities: List[Dict[str, Any]] = []

            opp_nfg = self._detect_nfg_delay(live_data, betting_data, delay_ms, timestamp)
            if opp_nfg:
                opportunities.extend(opp_nfg)
            
            opp_ns = self._detect_next_score(live_data, betting_data, timestamp)
            if opp_ns:
                opportunities.extend(opp_ns)
            
            opp_spread = self._detect_spread_advantage(live_data, betting_data, timestamp)
            if opp_spread:
                opportunities.extend(opp_spread)
            
            opp_moneyline = self._detect_moneyline_edge(live_data, betting_data, timestamp)
            if opp_moneyline:
                opportunities.extend(opp_moneyline)
            
            # Filtrar por confiança mínima
            opportunities = [o for o in opportunities 
                           if o.get('confidence', 0) >= self.min_confidence]
            
            # Armazenar no histórico
            self.opportunities_history.extend(opportunities)
            if len(self.opportunities_history) > 500:
                self.opportunities_history = self.opportunities_history[-500:]
            
            return sorted(opportunities, key=lambda x: x.get('confidence', 0), reverse=True)
            
        except Exception as e:\n            logger.error(f\"Opportunity detection failed: {e}\")\n            return []\n    \n    def _detect_nfg_delay(self, live_data: Dict[str, Any], \n                         betting_data: Dict[str, Any],\n                         delay_ms: int,\n                         timestamp: float) -> Optional[List[Dict[str, Any]]]:\n        \"\"\"Detectar delay em Next Field Goal odds\"\"\"\n        opportunities = []\n        \n        try:\n            # Verificar se tem dados\n            if not live_data or not betting_data:\n                return None\n            \n            nfg_market = betting_data.get('markets', {}).get('next_field_goal')\n            if not nfg_market:\n                return None\n            \n            home_team = live_data.get('home_team', 'HOME')\n            away_team = live_data.get('away_team', 'AWAY')\n            home_code = live_data.get('home_team_code', 'H')\n            away_code = live_data.get('away_team_code', 'A')\n            quarter = live_data.get('quarter', 1)\n            clock = live_data.get('clock', '12:00')\n            \n            # Se há delay significativo (>3 segundos), NFG está desatualizado\n            if delay_ms > 3000:\n                # Determinar qual time provavelmente vai marcar\n                # (baseado em padrão anterior ou posso adicionar ML aqui)\n                \n                # Por agora, criar oportunidade genérica\n                opp = {\n                    'id': f\"OPP_NFG_{int(timestamp)}\",\n                    'type': OpportunityType.NEXT_FIELD_GOAL_DELAY.value,\n                    'confidence': min(0.75 + (delay_ms / 10000), 0.95),\n                    'description': f'NFG odds desatualizadas por {delay_ms}ms',\n                    'market': 'next_field_goal',\n                    'teams': {\n                        'home': f'{home_code} ({home_team})',\n                        'away': f'{away_code} ({away_team})'\n                    },\n                    'clock': f'{clock}Q{quarter}',\n                    'delay_ms': delay_ms,\n                    'odds': nfg_market,\n                    'recommended_action': 'Verificar odds de ambas equipes para determinar edge',\n                    'potential_edge': 0.10 + (delay_ms / 50000),  # Maior delay, maior edge\n                    'timestamp': timestamp\n                }\n                opportunities.append(opp)\n            \n            return opportunities if opportunities else None\n            \n        except Exception as e:\n            logger.error(f\"NFG delay detection failed: {e}\")\n            return None\n    \n    def _detect_next_score(self, live_data: Dict[str, Any],\n                          betting_data: Dict[str, Any],\n                          timestamp: float) -> Optional[List[Dict[str, Any]]]:\n        \"\"\"Detectar oportunidades em Next Score market\"\"\"\n        opportunities = []\n        \n        try:\n            ns_market = betting_data.get('markets', {}).get('next_score')\n            if not ns_market:\n                return None\n            \n            # Analisar momentum (qual time marcou por último)\n            home_code = live_data.get('home_team_code', 'H')\n            away_code = live_data.get('away_team_code', 'A')\n            \n            # Se o mesmo time marcou 2 vezes seguidas, pode haver momentum\n            # (seria implementado com histórico de eventos da BD)\n            \n            opp = {\n                'id': f\"OPP_NS_{int(timestamp)}\",\n                'type': OpportunityType.NEXT_SCORE_DELAY.value,\n                'confidence': 0.78,\n                'description': 'Next Score odds podem não refletir momentum atual',\n                'market': 'next_score',\n                'teams': {'home': home_code, 'away': away_code},\n                'odds': ns_market,\n                'recommended_action': 'Analisar últimos 3 scores para detectar padrão',\n                'potential_edge': 0.08,\n                'timestamp': timestamp\n            }\n            opportunities.append(opp)\n            \n            return opportunities if opportunities else None\n            \n        except Exception as e:\n            logger.error(f\"Next score detection failed: {e}\")\n            return None\n    \n    def _detect_spread_advantage(self, live_data: Dict[str, Any],\n                                betting_data: Dict[str, Any],\n                                timestamp: float) -> Optional[List[Dict[str, Any]]]:\n        \"\"\"Detectar quando spread não reflete score atual\"\"\"\n        opportunities = []\n        \n        try:\n            spread_market = betting_data.get('markets', {}).get('spread')\n            if not spread_market:\n                return None\n            \n            home_score = live_data.get('home_score', 0)\n            away_score = live_data.get('away_score', 0)\n            actual_spread = home_score - away_score\n            \n            home_spread = spread_market.get('home', {}).get('spread', 0)\n            \n            # Se o spread de apostas não reflete o score\n            spread_diff = abs(actual_spread - home_spread)\n            \n            if spread_diff > 2:  # Diferença significativa\n                opp = {\n                    'id': f\"OPP_SPREAD_{int(timestamp)}\",\n                    'type': OpportunityType.SPREAD_ADVANTAGE.value,\n                    'confidence': 0.82,\n                    'description': f'Spread de apostas differs {spread_diff}pts do score',\n                    'market': 'spread',\n                    'actual_spread': actual_spread,\n                    'betting_spread': home_spread,\n                    'difference': spread_diff,\n                    'odds': spread_market,\n                    'recommended_action': f'Considerar opção {\"HOME\" if actual_spread > home_spread else \"AWAY\"}',\n                    'potential_edge': 0.12 + (spread_diff * 0.02),\n                    'timestamp': timestamp\n                }\n                opportunities.append(opp)\n            \n            return opportunities if opportunities else None\n            \n        except Exception as e:\n            logger.error(f\"Spread advantage detection failed: {e}\")\n            return None\n    \n    def _detect_moneyline_edge(self, live_data: Dict[str, Any],\n                              betting_data: Dict[str, Any],\n                              timestamp: float) -> Optional[List[Dict[str, Any]]]:\n        \"\"\"Detectar edge em moneyline baseado em score\"\"\"\n        opportunities = []\n        \n        try:\n            ml_market = betting_data.get('markets', {}).get('moneyline')\n            if not ml_market:\n                return None\n            \n            home_score = live_data.get('home_score', 0)\n            away_score = live_data.get('away_score', 0)\n            quarter = live_data.get('quarter', 1)\n            \n            # Em Q4, um time que está ganhando tem viés de moneyline favorável\n            if quarter == 4:\n                score_diff = home_score - away_score\n                \n                if score_diff > 10:\n                    opp = {\n                        'id': f\"OPP_ML_{int(timestamp)}\",\n                        'type': OpportunityType.MONEYLINE_EDGE.value,\n                        'confidence': 0.79,\n                        'description': f'Home team vencendo {score_diff}pts em Q4, ML pode estar favorável',\n                        'market': 'moneyline',\n                        'score_diff': score_diff,\n                        'odds': ml_market,\n                        'recommended_action': 'Verificar se moneyline HOME está com base saudável',\n                        'potential_edge': 0.10,\n                        'timestamp': timestamp\n                    }\n                    opportunities.append(opp)\n            \n            return opportunities if opportunities else None\n            \n        except Exception as e:\n            logger.error(f\"Moneyline edge detection failed: {e}\")\n            return None\n    \n    def get_opportunities_summary(self, limit: int = 5) -> List[Dict[str, Any]]:\n        \"\"\"Retornar TOP N oportunidades mais confiantes\"\"\"\n        sorted_opps = sorted(\n            self.opportunities_history,\n            key=lambda x: x.get('confidence', 0),\n            reverse=True\n        )\n        return sorted_opps[:limit]\n    \n    def get_opportunity_stats(self) -> Dict[str, Any]:\n        \"\"\"Retornar estatísticas de oportunidades\"\"\"\n        if not self.opportunities_history:\n            return {\n                'total': 0,\n                'by_type': {},\n                'avg_confidence': 0.0,\n                'high_confidence_count': 0\n            }\n        \n        by_type = {}\n        for opp in self.opportunities_history:\n            opp_type = opp.get('type', 'UNKNOWN')\n            by_type[opp_type] = by_type.get(opp_type, 0) + 1\n        \n        confidences = [o.get('confidence', 0) for o in self.opportunities_history]\n        \n        return {\n            'total': len(self.opportunities_history),\n            'by_type': by_type,\n            'avg_confidence': sum(confidences) / len(confidences) if confidences else 0,\n            'high_confidence_count': sum(1 for o in self.opportunities_history \n                                        if o.get('confidence', 0) >= 0.85)\n        }\n