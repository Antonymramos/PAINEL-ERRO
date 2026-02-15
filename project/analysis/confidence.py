"""
Confidence calculator module
"""
import logging
from typing import Any

logger = logging.getLogger(__name__)


class ConfidenceCalculator:
    """Calculates confidence scores for predictions"""
    
    def __init__(self):
        logger.info("ConfidenceCalculator initialized")
    
    def calculate_overall_confidence(self, factors: dict[str, Any]) -> float:
        """
        Calculate overall confidence from multiple factors
        
        Args:
            factors: Dict of confidence factors
        
        Returns:
            Overall confidence 0.0 to 1.0
        """
        try:
            weights = {
                'ocr_confidence': 0.3,
                'possession_confidence': 0.25,
                'pattern_confidence': 0.25,
                'time_confidence': 0.2,
            }
            
            total_confidence: float = 0.0
            total_weight: float = 0.0
            
            for factor, weight in weights.items():
                if factor in factors:
                    value = factors.get(factor)
                    if isinstance(value, (int, float)):
                        total_confidence += float(value) * weight
                        total_weight += weight
            
            if total_weight > 0:
                return min(total_confidence / total_weight, 1.0)
            
            return 0.5  # Default neutral confidence
            
        except Exception as e:
            logger.error(f"Confidence calculation failed: {e}")
            return 0.5
    
    def get_confidence_level(self, confidence: float) -> str:
        """
        Get confidence level label
        
        Args:
            confidence: Confidence value 0.0 to 1.0
        
        Returns:
            Label: LOW, MEDIUM, HIGH, VERY_HIGH
        """
        if confidence >= 0.85:
            return 'VERY_HIGH'
        elif confidence >= 0.7:
            return 'HIGH'
        elif confidence >= 0.5:
            return 'MEDIUM'
        else:
            return 'LOW'


def get_confidence_calculator() -> ConfidenceCalculator:
    """Get confidence calculator instance"""
    return ConfidenceCalculator()
