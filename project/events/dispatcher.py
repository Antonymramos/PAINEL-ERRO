"""
Event dispatcher module
Dispatches events to appropriate handlers
"""
import logging
from typing import Any, Callable, Optional
import asyncio

logger = logging.getLogger(__name__)


class EventDispatcher:
    """Dispatches game events to registered handlers"""
    
    def __init__(self):
        self.handlers: dict[str, list[Callable[[dict[str, Any]], Any]]] = {}
        logger.info("EventDispatcher initialized")
    
    def register_handler(self, event_type: str, handler: Callable[[dict[str, Any]], Any]):
        """
        Register a handler for specific event type
        
        Args:
            event_type: Type of event (e.g., 'SCORE', 'QUARTER_CHANGE')
            handler: Callable to handle the event
        """
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        
        self.handlers[event_type].append(handler)
        logger.info(f"Handler registered for {event_type}")
    
    def unregister_handler(self, event_type: str, handler: Callable[[dict[str, Any]], Any]):
        """Unregister a handler"""
        if event_type in self.handlers:
            try:
                self.handlers[event_type].remove(handler)
                logger.info(f"Handler unregistered for {event_type}")
            except ValueError:
                pass
    
    async def dispatch(self, event: dict[str, Any]):
        """
        Dispatch event to all registered handlers
        
        Args:
            event: Event dict with at least 'event_type' field
        """
        try:
            event_type = event.get('event_type')
            if not event_type:
                logger.warning("Event without event_type")
                return
            
            # Get handlers for this event type
            handlers = self.handlers.get(event_type, [])
            
            # Also get wildcard handlers (registered as '*')
            wildcard_handlers = self.handlers.get('*', [])
            all_handlers = handlers + wildcard_handlers
            
            if not all_handlers:
                logger.debug(f"No handlers for {event_type}")
                return
            
            # Call all handlers
            for handler in all_handlers:
                try:
                    if asyncio.iscoroutinefunction(handler):
                        await handler(event)
                    else:
                        handler(event)
                except Exception as e:
                    logger.error(f"Handler error for {event_type}: {e}")
            
            logger.debug(f"Event {event_type} dispatched to {len(all_handlers)} handlers")
            
        except Exception as e:
            logger.error(f"Event dispatch failed: {e}")
    
    def dispatch_sync(self, event: dict[str, Any]):
        """
        Synchronous dispatch (for use in sync contexts)
        
        Args:
            event: Event dict
        """
        try:
            event_type = event.get('event_type')
            if not event_type:
                return
            
            handlers = self.handlers.get(event_type, [])
            wildcard_handlers = self.handlers.get('*', [])
            
            for handler in handlers + wildcard_handlers:
                try:
                    if not asyncio.iscoroutinefunction(handler):
                        handler(event)
                    else:
                        logger.warning(f"Skipping async handler in sync dispatch: {handler}")
                except Exception as e:
                    logger.error(f"Handler error: {e}")
                    
        except Exception as e:
            logger.error(f"Sync dispatch failed: {e}")
    
    def clear_handlers(self, event_type: Optional[str] = None):
        """
        Clear handlers
        
        Args:
            event_type: Specific event type, or None to clear all
        """
        if event_type:
            if event_type in self.handlers:
                self.handlers[event_type].clear()
                logger.info(f"Handlers cleared for {event_type}")
        else:
            self.handlers.clear()
            logger.info("All handlers cleared")


# Singleton instance
_dispatcher_instance = None


def get_event_dispatcher() -> EventDispatcher:
    """Get or create event dispatcher instance"""
    global _dispatcher_instance
    
    if _dispatcher_instance is None:
        _dispatcher_instance = EventDispatcher()
    
    return _dispatcher_instance
