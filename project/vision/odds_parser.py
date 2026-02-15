"""
Odds Parser Module
Extrai informações de apostas de screenshots da Bet365, DraftKings, etc
"""
import logging
from typing import Any, Optional, Dict, List
import re
import numpy as np
import cv2
from .ocr import get_ocr_engine

logger = logging.getLogger(__name__)


class OddsParser:
    """Extrai linhas de aposta de screenshots de sites de betting"""
    
    BETTING_SITES = {
        'BET365': 'bet365',
        'DRAFTKINGS': 'draftkings',
        'FANDUEL': 'fanduel',
        'POINTSBET': 'pointsbet',
    }
    
    MARKET_TYPES = {
        'MONEYLINE': 'moneyline',
        'POINT_SPREAD': 'point_spread',
        'OVER_UNDER': 'over_under',
        'NEXT_FIELD_GOAL': 'next_field_goal',
        'NEXT_SCORE': 'next_score',
        'TEAM_TOTAL': 'team_total',
    }
    
    def __init__(self):
        self.ocr = get_ocr_engine()
        self.last_valid_odds: Optional[Dict[str, Any]] = None
        logger.info("OddsParser initialized")
    
    def parse(self, odds_image: np.ndarray, site: str = 'BET365') -> Optional[Dict[str, Any]]:
        """
        Parse complete odds information from betting site screenshot
        
        Args:
            odds_image: Screenshot da página de apostas
            site: Site de apostas (BET365, DRAFTKINGS, etc)
        
        Returns:
            Dict com informações de odds ou None
            
        Exemplo:
        {
            'site': 'BET365',
            'timestamp': 1707836400,
            'markets': {
                'moneyline': {
                    'home': {'odds': -250, 'implied_prob': 0.714},
                    'away': {'odds': +200, 'implied_prob': 0.333}
                },
                'point_spread': {
                    'home': {'spread': -4.5, 'odds': -110},
                    'away': {'spread': +4.5, 'odds': -110}
                },
                'next_field_goal': {
                    'home': {'odds': -110, 'last_update': '03:45'},
                    'away': {'odds': -110, 'last_update': '03:45'}
                }
            },
            'valid': True
        }
        """
        try:
            site_lower = site.upper()
            
            # Selecionar parser específico do site
            if site_lower == 'BET365':
                parsed = self._parse_bet365(odds_image)
            elif site_lower == 'DRAFTKINGS':
                parsed = self._parse_draftkings(odds_image)
            elif site_lower == 'FANDUEL':
                parsed = self._parse_fanduel(odds_image)
            else:
                parsed = self._parse_generic(odds_image)
            
            if parsed and parsed.get('valid'):
                self.last_valid_odds = parsed.copy()
            
            return parsed
            
        except Exception as e:
            logger.error(f"Odds parsing failed: {e}")
            # Retornar último estado válido se disponível
            if self.last_valid_odds:
                logger.warning("Using cached odds due to parse error")
                return self.last_valid_odds
            return None
    
    def _parse_bet365(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """Parse Bet365 specific layout"""
        try:
            # Bet365 típicamente tem layout:
            # [Team Name] [Odds] | [Market Name] | [Odds]
            
            height, width = image.shape[:2]
            
            # Dividir imagem em seções
            sections = {
                'moneyline': image[0:height, 0:int(width*0.35)],
                'spread': image[0:height, int(width*0.35):int(width*0.65)],
                'totals': image[0:height, int(width*0.65):width],
            }
            
            markets: Dict[str, Any] = {}
            result: Dict[str, Any] = {
                'site': 'BET365',
                'markets': markets,
                'valid': True
            }
            
            # Extrair moneyline
            ml = self._extract_moneyline(sections['moneyline'])
            if ml:
                result['markets']['moneyline'] = ml
            
            # Extrair spread
            sp = self._extract_spread(sections['spread'])
            if sp:
                result['markets']['spread'] = sp
            
            # Extrair totals
            tot = self._extract_totals(sections['totals'])
            if tot:
                result['markets']['totals'] = tot
            
            return result if result['markets'] else None
            
        except Exception as e:
            logger.error(f"Bet365 parsing failed: {e}")
            return None
    
    def _parse_draftkings(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """Parse DraftKings specific layout"""
        # Similar ao Bet365 mas com layout ligeiramente diferente
        return self._parse_generic(image)
    
    def _parse_fanduel(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """Parse FanDuel specific layout"""
        # FanDuel tem layout em cards
        return self._parse_generic(image)
    
    def _parse_generic(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """Parse generic betting site layout"""
        try:
            markets: Dict[str, Any] = {}
            result: Dict[str, Any] = {
                'site': 'GENERIC',
                'markets': markets,
                'valid': False
            }
            
            # Usar OCR para extrair números
            preprocessed = self._preprocess_image(image)
            text = self.ocr.read_text(preprocessed)
            
            # Procurar padrões de odds
            odds_pattern = r'([+-]\d+)'  # +200, -110, etc
            matches = re.findall(odds_pattern, text)
            
            if matches:
                result['valid'] = True
                result['markets']['extracted_odds'] = [int(m) for m in matches]
            
            return result if result['valid'] else None
            
        except Exception as e:
            logger.error(f"Generic parsing failed: {e}")
            return None
    
    def _extract_moneyline(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """Extrair odds de moneyline"""
        try:
            height = image.shape[0]
            
            # Dividir em home e away
            home_region = image[0:int(height*0.5), :]
            away_region = image[int(height*0.5):height, :]
            
            home_odds = self._read_odds_value(home_region)
            away_odds = self._read_odds_value(away_region)
            
            if home_odds and away_odds:
                return {
                    'home': {
                        'odds': home_odds,
                        'implied_prob': self._calculate_implied_probability(home_odds)
                    },
                    'away': {
                        'odds': away_odds,
                        'implied_prob': self._calculate_implied_probability(away_odds)
                    }
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Moneyline extraction failed: {e}")
            return None
    
    def _extract_spread(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """Extrair odds de point spread"""
        try:
            height = image.shape[0]
            
            home_region = image[0:int(height*0.5), :]
            away_region = image[int(height*0.5):height, :]
            
            home_data = self._read_spread_value(home_region)
            away_data = self._read_spread_value(away_region)
            
            if home_data and away_data:
                return {
                    'home': home_data,
                    'away': away_data
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Spread extraction failed: {e}")
            return None
    
    def _extract_totals(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """Extrair odds de over/under"""
        try:
            height = image.shape[0]
            
            over_region = image[0:int(height*0.5), :]
            under_region = image[int(height*0.5):height, :]
            
            over_data = self._read_total_value(over_region)
            under_data = self._read_total_value(under_region)
            
            if over_data and under_data:
                return {
                    'over': over_data,
                    'under': under_data
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Totals extraction failed: {e}")
            return None
    
    def _read_odds_value(self, image: np.ndarray) -> Optional[int]:
        """Lê valor de odds de uma imagem
        
        Returns:
            Odds como inteiro (-110, +200, etc) ou None
        """
        try:
            preprocessed = self._preprocess_image(image)
            text = self.ocr.read_text(preprocessed)
            
            # Procurar padrão de odds (+200, -110, etc)
            match = re.search(r'([+-]\d{2,4})', text)
            if match:
                return int(match.group(1))
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to read odds value: {e}")
            return None
    
    def _read_spread_value(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """Lê spread e odds"""
        try:
            preprocessed = self._preprocess_image(image)
            text = self.ocr.read_text(preprocessed)
            
            # Procurar padrão: -4.5 -110
            spread_match = re.search(r'([+-]\d+\.?\d*)', text)
            odds_match = re.search(r'([+-]\d{2,4})', text)
            
            if spread_match and odds_match:
                return {
                    'spread': float(spread_match.group(1)),
                    'odds': int(odds_match.group(1))
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to read spread value: {e}")
            return None
    
    def _read_total_value(self, image: np.ndarray) -> Optional[Dict[str, Any]]:
        """Lê total e odds"""
        try:
            preprocessed = self._preprocess_image(image)
            text = self.ocr.read_text(preprocessed)
            
            # Procurar padrão: 215 -110
            total_match = re.search(r'(\d{2,3}\.?\d*)', text)
            odds_match = re.search(r'([+-]\d{2,4})', text)
            
            if total_match and odds_match:
                return {
                    'total': float(total_match.group(1)),
                    'odds': int(odds_match.group(1))
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to read total value: {e}")
            return None
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """Pré-processar imagem para melhor OCR"""
        try:
            # Converter para grayscale
            if len(image.shape) == 3:
                gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            else:
                gray = image
            
            # Aumentar contraste
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            enhanced = clahe.apply(gray)
            
            # Threshold
            _, thresh = cv2.threshold(enhanced, 127, 255, cv2.THRESH_BINARY)
            
            return thresh
            
        except Exception as e:
            logger.error(f"Image preprocessing failed: {e}")
            return image
    
    def _calculate_implied_probability(self, odds: int) -> float:
        """Calcular probabilidade implícita de odds
        
        Fórmula:
        - Se odds > 0: prob = 100 / (odds + 100)
        - Se odds < 0: prob = -odds / (-odds + 100)
        """
        try:
            if odds > 0:
                return 100 / (odds + 100)
            else:
                return -odds / (-odds + 100)
        except:
            return 0.5
    
    def detect_stale_odds(self, current_odds: Dict[str, Any], 
                         previous_odds: Dict[str, Any],
                         threshold_minutes: int = 5) -> List[str]:
        """Detectar odds desatualizadas
        
        Returns:
            Lista de markets com odds possivelmente desatualizadas
        """
        stale_markets = []
        
        try:
            current_time = current_odds.get('timestamp', 0)
            prev_time = previous_odds.get('timestamp', 0)
            
            time_diff_seconds = current_time - prev_time
            
            if time_diff_seconds > (threshold_minutes * 60):
                # Odds podem estar desatualizadas
                for market in current_odds.get('markets', {}).keys():
                    if market in previous_odds.get('markets', {}):
                        stale_markets.append(market)
            
            return stale_markets
            
        except Exception as e:
            logger.error(f"Stale odds detection failed: {e}")
            return []
