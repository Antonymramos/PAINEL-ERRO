"""
Delay detector module
Detects market delays after events
"""
import logging
from typing import Any, Optional
from datetime import datetime, timedelta
from django.conf import settings

logger = logging.getLogger(__name__)


class DelayDetector:
    """Detects delays between event detection and market updates"""
    
    def __init__(self, threshold_ms: Optional[int] = None):
        """
        Initialize delay detector
        
        Args:
            threshold_ms: Delay threshold in milliseconds
        """
        self.threshold_ms = threshold_ms or getattr(settings, 'DELAY_THRESHOLD_MS', 3000)
        self.event_timestamps: dict[str, datetime] = {}
        logger.info(f"DelayDetector initialized (threshold: {self.threshold_ms}ms)")
    
    def record_event(self, event_id: str, timestamp: Optional[datetime] = None):
        """
        Record when an event was detected
        
        Args:
            event_id: Unique event identifier
            timestamp: Event detection time (default: now)
        """
        try:
            if timestamp is None:
                timestamp = datetime.now()
            
            self.event_timestamps[event_id] = timestamp
            logger.debug(f"Event recorded: {event_id}")
            
        except Exception as e:
            logger.error(f"Failed to record event: {e}")
    
    def check_delay(self, event_id: str, market_update_time: Optional[datetime] = None) -> Optional[dict[str, Any]]:
        """
        Check delay between event and market update
        
        Args:
            event_id: Event identifier
            market_update_time: When market was updated (default: now)
        
        Returns:
            Delay info dict or None if no delay
        """
        try:
            if event_id not in self.event_timestamps:
                logger.warning(f"Unknown event: {event_id}")
                return None
            
            if market_update_time is None:
                market_update_time = datetime.now()
            
            event_time = self.event_timestamps[event_id]
            delay = market_update_time - event_time
            delay_ms = int(delay.total_seconds() * 1000)
            
            if delay_ms >= self.threshold_ms:
                return {
                    'event_id': event_id,
                    'delay_ms': delay_ms,
                    'event_time': event_time,
                    'market_time': market_update_time,
                    'severity': self._calculate_severity(delay_ms),
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Delay check failed: {e}")
            return None
    
    def detect_ongoing_delay(self, event_id: str) -> Optional[dict[str, Any]]:
        """
        Check if there's an ongoing delay (market hasn't updated yet)
        
        Args:
            event_id: Event identifier
        
        Returns:
            Current delay info or None
        """
        try:
            if event_id not in self.event_timestamps:
                return None
            
            event_time = self.event_timestamps[event_id]
            current_time = datetime.now()
            delay = current_time - event_time
            delay_ms = int(delay.total_seconds() * 1000)
            
            if delay_ms >= self.threshold_ms:
                return {
                    'event_id': event_id,
                    'delay_ms': delay_ms,
                    'event_time': event_time,
                    'still_delayed': True,
                    'severity': self._calculate_severity(delay_ms),
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Ongoing delay detection failed: {e}")
            return None
    
    def _calculate_severity(self, delay_ms: int) -> str:
        """
        Calculate delay severity
        
        Args:
            delay_ms: Delay in milliseconds
        
        Returns:
            Severity: NORMAL, MEDIUM, HIGH, CRITICAL
        """
        if delay_ms < self.threshold_ms:
            return 'NORMAL'
        elif delay_ms < self.threshold_ms * 1.5:
            return 'MEDIUM'
        elif delay_ms < self.threshold_ms * 2:
            return 'HIGH'
        else:
            return 'CRITICAL'
    
    def cleanup_old_events(self, max_age_seconds: int = 300):
        """
        Remove old events from tracking
        
        Args:
            max_age_seconds: Max age to keep
        """
        try:
            cutoff = datetime.now() - timedelta(seconds=max_age_seconds)
            
            old_events = [
                event_id for event_id, timestamp in self.event_timestamps.items()
                if timestamp < cutoff
            ]
            
            for event_id in old_events:
                del self.event_timestamps[event_id]
            
            if old_events:
                logger.debug(f"Cleaned up {len(old_events)} old events")
                
        except Exception as e:
            logger.error(f"Cleanup failed: {e}")


# Singleton instance
_detector_instance = None


def get_delay_detector() -> DelayDetector:
    """Get or create delay detector instance"""
    global _detector_instance
    
    if _detector_instance is None:
        _detector_instance = DelayDetector()
    
    return _detector_instance
