"""
Dual Analyzer Module
Analisa transmissão de basquete + site de apostas simultaneamente
"""
import logging
from typing import Any, Optional, Dict, Tuple
from datetime import datetime, timedelta
from django.utils import timezone

from vision.scoreboard import ScoreboardParser
from vision.odds_parser import OddsParser

logger = logging.getLogger(__name__)


class DualAnalyzer:
    """Analisa transmissão ao vivo e odds de apostas sincronizadamente"""
    
    def __init__(self, live_source: str = 'BBL', betting_site: str = 'BET365'):
        """
        Inicializar analisador dual
        
        Args:
            live_source: Fonte de transmissão (BBL, ESPN, NBA, EUROLEAGUE)
            betting_site: Site de apostas (BET365, DRAFTKINGS, FANDUEL)
        """
        self.live_source = live_source
        self.betting_site = betting_site
        self.scoreboard_parser = ScoreboardParser()
        self.odds_parser = OddsParser()
        
        # Histórico para sincronização
        self.last_live_state: Optional[Dict[str, Any]] = None
        self.last_odds_state: Optional[Dict[str, Any]] = None
        self.sync_history: list[Dict[str, Any]] = []
        
        logger.info(f"DualAnalyzer initialized: {live_source} + {betting_site}")
    
    def analyze_frame_pair(self, live_frame, betting_frame) -> Dict[str, Any]:
        """
        Analisar par de frames (live + betting)
        
        Args:
            live_frame: Frame da transmissão ao vivo
            betting_frame: Frame do site de apostas
        
        Returns:
        {
            'timestamp': 1707836400.123,
            'live': {
                'home_score': 85,
                'away_score': 78,
                'quarter': 3,
                'clock': '08:45'
            },
            'betting': {
                'site': 'BET365',
                'markets': {
                    'moneyline': {...},
                    'next_field_goal': {...}
                }
            },
            'sync_status': {
                'delay_ms': 4200,
                'confidence': 0.92,
                'synchronized': True,
                'opportunities': [...]
            }
        }
        """
        try:
            timestamp = timezone.now()
            
            # Analisar transmissão
            live_data = self.scoreboard_parser.parse(live_frame)
            
            # Analisar apostas
            betting_data = self.odds_parser.parse(betting_frame, self.betting_site)
            
            # Sincronizar e detectar oportunidades
            sync_status = self._analyze_synchronization(live_data, betting_data)
            
            result = {
                'timestamp': timestamp.timestamp(),
                'live': live_data,
                'betting': betting_data,
                'sync_status': sync_status,
                'source': {
                    'live': self.live_source,
                    'betting': self.betting_site
                }
            }
            
            # Armazenar no histórico
            self.last_live_state = live_data
            self.last_odds_state = betting_data
            self.sync_history.append(result)
            
            # Manter histórico com limite
            if len(self.sync_history) > 100:
                self.sync_history = self.sync_history[-100:]
            
            return result
            
        except Exception as e:
            logger.error(f"Dual frame analysis failed: {e}")
            return {
                'timestamp': timezone.now().timestamp(),
                'error': str(e),
                'live': None,
                'betting': None,
                'sync_status': {'synchronized': False}
            }
    
    def _analyze_synchronization(self, live_data: Optional[Dict[str, Any]], 
                                 betting_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analisar sincronização entre transmissão e odds
        
        Detecta:
        - Se as informações estão alinhadas
        - Delay entre detecção e atualização de odds
        - Oportunidades de aposta
        """
        
        sync_status = {
            'synchronized': False,
            'delay_ms': 0,
            'confidence': 0.0,
            'stale_odds': False,
            'opportunities': []
        }
        
        try:
            if not live_data or not betting_data:
                return sync_status
            
            if not live_data.get('valid') or not betting_data.get('valid'):
                sync_status['synchronized'] = False
                return sync_status
            
            # Calcular possível delay
            delay = self._calculate_delay(live_data, betting_data)
            sync_status['delay_ms'] = delay
            
            # Verificar se odds estão desatualizadas
            stale = self._detect_stale_odds(live_data, betting_data)
            sync_status['stale_odds'] = stale
            
            # Calcular confiança de sincronização
            confidence = self._calculate_sync_confidence(live_data, betting_data, delay)
            sync_status['confidence'] = confidence
            
            # Considerar sincronizado se confiança > 70%
            sync_status['synchronized'] = confidence > 0.70
            
            # Detectar oportunidades de aposta
            if sync_status['synchronized']:
                opportunities = self._detect_betting_opportunities(live_data, betting_data)
                sync_status['opportunities'] = opportunities
            
            return sync_status
            
        except Exception as e:
            logger.error(f"Sync analysis failed: {e}")
            return sync_status
    
    def _calculate_delay(self, live_data: Dict[str, Any], 
                        betting_data: Dict[str, Any]) -> int:
        """
        Estimar delay entre detecção de evento e atualização de odds
        
        Returns:
            Delay em milisegundos (aproximado)
        """
        try:
            # Se último estado foi diferente, houve um evento
            if self.last_live_state:
                if (self.last_live_state.get('home_score') != live_data.get('home_score') or
                    self.last_live_state.get('away_score') != live_data.get('away_score')):
                    
                    # Evento detectado
                    # Verificar se odds foram atualizadas
                    if self.last_odds_state:
                        # Comparar estrutura de odds
                        odds_changed = (
                            self.last_odds_state.get('markets') != 
                            betting_data.get('markets')
                        )
                        
                        # Se odds não mudaram mas score mudou, há delay
                        if not odds_changed:
                            # Estimativa conservadora: 3-5 segundos
                            return 4000
                        else:
                            # Odds foram atualizadas, estimar delay menor
                            return 1000
            
            # Sem histórico anterior, retornar 0
            return 0
            
        except Exception as e:
            logger.error(f"Delay calculation failed: {e}")
            return 0
    
    def _detect_stale_odds(self, live_data: Dict[str, Any], 
                          betting_data: Dict[str, Any]) -> bool:
        """
        Detectar se odds parecem desatualizadas
        
        Pistas de odds stale:
        - Score mudou mas odds não atualizaram
        - Clock mudou significativamente mas odds iguais
        """
        try:
            if not self.last_odds_state:
                return False
            
            # Verificar se score mudou
            score_changed = (
                self.last_live_state and (
                    self.last_live_state.get('home_score') != live_data.get('home_score') or
                    self.last_live_state.get('away_score') != live_data.get('away_score')
                )
            )
            
            # Verificar se odds mudaram
            odds_changed = (
                self.last_odds_state.get('markets') != 
                betting_data.get('markets')
            )
            
            # Se score mudou mas odds não, provavelmente stale
            return score_changed and not odds_changed
            
        except Exception as e:
            logger.error(f"Stale odds detection failed: {e}")
            return False
    
    def _calculate_sync_confidence(self, live_data: Dict[str, Any], 
                                   betting_data: Dict[str, Any],
                                   delay_ms: int) -> float:
        """
        Calcular confiança de que os dados estão sincronizados
        
        Fatores:
        - Ambos os dados são válidos (30%)
        - Delay aceitável (30%)
        - Odds não estão stale (40%)
        
        Returns:
            Confiança entre 0.0 e 1.0
        """
        try:
            confidence = 0.0
            
            # Fator 1: Validade dos dados (30%)
            if live_data.get('valid') and betting_data.get('valid'):
                confidence += 0.30
            
            # Fator 2: Delay aceitável (30%)
            if delay_ms < 5000:  # Menos de 5 segundos
                confidence += 0.30 * (1 - (delay_ms / 5000))
            
            # Fator 3: Odds não stale (40%)
            if not self._detect_stale_odds(live_data, betting_data):
                confidence += 0.40
            
            return min(confidence, 1.0)
            
        except Exception as e:
            logger.error(f"Confidence calculation failed: {e}")
            return 0.0
    
    def _detect_betting_opportunities(self, live_data: Dict[str, Any], 
                                     betting_data: Dict[str, Any]) -> list[Dict[str, Any]]:
        """
        Detectar oportunidades de aposta baseado em sincronização
        
        Tipos de oportunidades:
        1. NEXT_FIELD_GOAL_DELAY - NFG odds desatualizadas
        2. NEXT_SCORE_DELAY - Óbvio qual time marca próximo
        3. QUARTER_ODDS_MISMATCH - Odds não refletem quarter atual
        4. SPREAD_ADVANTAGE - Spread não reflete score
        """
        opportunities = []
        
        try:
            clock_str = live_data.get('clock', '')
            quarter = live_data.get('quarter', 1)
            home_score = live_data.get('home_score', 0)
            away_score = live_data.get('away_score', 0)
            
            markets = betting_data.get('markets', {})
            
            # Oportunidade 1: NFG Delay
            if 'next_field_goal' in markets:
                nfg_odds = markets['next_field_goal']
                
                # Se clock está no fim do quarter, é hora de score
                if self._is_scoring_time(clock_str):
                    opportunities.append({
                        'type': 'NEXT_FIELD_GOAL_DELAY',
                        'market': 'next_field_goal',
                        'description': 'NFG odds podem não refletir momento crítico',
                        'odds': nfg_odds,
                        'confidence': 0.85
                    })
            
            # Oportunidade 2: Next Score quando um time tem momentum
            if 'next_score' in markets:
                # Detectar padrão de scores recentes
                last_scorer = self._detect_last_scorer(live_data)
                if last_scorer:
                    opportunities.append({
                        'type': 'NEXT_SCORE_PATTERN',
                        'market': 'next_score',
                        'description': f'{last_scorer} tem momentum para próximo score',
                        'last_scorer': last_scorer,
                        'confidence': 0.75
                    })
            
            # Oportunidade 3: Spread mismatch
            if 'spread' in markets:
                spread = markets['spread']
                score_diff = abs(home_score - away_score)
                
                # Se diferença de score é significante, spread pode estar desatualizado
                if score_diff > 5:
                    opportunities.append({
                        'type': 'SPREAD_MISMATCH',
                        'market': 'spread',
                        'description': f'Spread pode não refletir diferença de {score_diff} pts',
                        'score_diff': score_diff,
                        'spread': spread,
                        'confidence': 0.80
                    })
            
            return opportunities
            
        except Exception as e:
            logger.error(f"Opportunity detection failed: {e}")
            return []
    
    def _is_scoring_time(self, clock_str: str) -> bool:
        """Determinar se o momento é propício para score"""
        try:
            # Formato: "08:45"
            parts = clock_str.split(':')
            if len(parts) != 2:
                return False
            
            minutes = int(parts[0])
            
            # Momentos propícios: inícios de quarter ou final de posição
            # (últimos 2 minutos de posse)
            return minutes > 10 or minutes < 2
            
        except:
            return False
    
    def _detect_last_scorer(self, live_data: Dict[str, Any]) -> Optional[str]:
        """Detectar qual time marcou por último"""
        # Seria implementado com histórico de eventos
        # Por enquanto retorna None
        return None
    
    def get_sync_history(self, limit: int = 10) -> list[Dict[str, Any]]:
        """Retornar últimos N análises sincronizadas"""
        return self.sync_history[-limit:]
    
    def get_avg_delay(self, window_size: int = 10) -> float:
        """Calcular delay médio dos últimos N análises"""
        try:
            recent = self.sync_history[-window_size:]
            if not recent:
                return 0.0
            
            delays = [s['sync_status'].get('delay_ms', 0) for s in recent]
            return sum(delays) / len(delays)
            
        except:
            return 0.0
    
    def get_sync_quality(self) -> Dict[str, Any]:
        """Retornar métricas gerais de sincronização"""
        try:
            if not self.sync_history:
                return {
                    'total_analyses': 0,
                    'avg_confidence': 0.0,
                    'avg_delay_ms': 0,
                    'sync_rate': 0.0
                }
            
            confidences = [s['sync_status'].get('confidence', 0) for s in self.sync_history]
            delays = [s['sync_status'].get('delay_ms', 0) for s in self.sync_history]
            synced = [s['sync_status'].get('synchronized', False) for s in self.sync_history]
            
            return {
                'total_analyses': len(self.sync_history),
                'avg_confidence': sum(confidences) / len(confidences),
                'avg_delay_ms': sum(delays) / len(delays),
                'sync_rate': sum(synced) / len(synced),
                'sources': {
                    'live': self.live_source,
                    'betting': self.betting_site
                }
            }
            
        except Exception as e:
            logger.error(f"Quality metrics calculation failed: {e}")
            return {}
