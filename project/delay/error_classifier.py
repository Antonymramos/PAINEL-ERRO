"""
Error classifier module
Classifies and categorizes delays and errors
"""
import logging
from typing import Any

logger = logging.getLogger(__name__)


class ErrorClassifier:
    """Classifies delays and errors"""
    
    def __init__(self):
        logger.info("ErrorClassifier initialized")
    
    def classify_delay(self, delay_info: dict[str, Any]) -> dict[str, Any]:
        """
        Classify a delay
        
        Args:
            delay_info: Delay information dict
        
        Returns:
            Classification dict
        """
        try:
            delay_ms = delay_info.get('delay_ms', 0)
            severity = delay_info.get('severity', 'NORMAL')
            
            # Type guard for delay_ms
            if not isinstance(delay_ms, (int, float)):
                delay_ms = 0
            # Type guard for severity
            if not isinstance(severity, str):
                severity = 'NORMAL'
            
            classification: dict[str, Any] = {
                'type': 'MARKET_DELAY',
                'severity': severity,
                'actionable': severity in ['HIGH', 'CRITICAL'],
                'priority': self._get_priority(severity),
                'recommended_action': self._get_recommended_action(severity, int(delay_ms)),
            }
            
            return classification
            
        except Exception as e:
            logger.error(f"Delay classification failed: {e}")
            return {
                'type': 'UNKNOWN',
                'severity': 'NORMAL',
                'actionable': False,
            }
    
    def _get_priority(self, severity: str) -> int:
        """
        Get priority level (1-5, 5 being highest)
        
        Args:
            severity: Severity level
        
        Returns:
            Priority level
        """
        priority_map = {
            'NORMAL': 1,
            'MEDIUM': 2,
            'HIGH': 4,
            'CRITICAL': 5,
        }
        return priority_map.get(severity, 1)
    
    def _get_recommended_action(self, severity: str, delay_ms: int) -> str:
        """
        Get recommended action
        
        Args:
            severity: Severity level
            delay_ms: Delay in milliseconds
        
        Returns:
            Action description
        """
        if severity == 'CRITICAL':
            return f'IMMEDIATE OPPORTUNITY - {delay_ms}ms delay detected'
        elif severity == 'HIGH':
            return f'HIGH PRIORITY - {delay_ms}ms delay detected'
        elif severity == 'MEDIUM':
            return f'Monitor closely - {delay_ms}ms delay'
        else:
            return 'No action required'


def get_error_classifier() -> ErrorClassifier:
    """Get error classifier instance"""
    return ErrorClassifier()
