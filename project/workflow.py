"""
Main workflow orchestrator
Coordinates all components for game analysis
"""
import logging
import asyncio
from typing import Optional

from ingestion.browser import get_browser
from ingestion.stream_capture import get_capture
from ingestion.frame_extractor import FrameExtractor
from vision.scoreboard import get_scoreboard_parser
from vision.validator import get_validator
from events.detector import get_event_detector
from events.dispatcher import get_event_dispatcher
from state.game_state import get_game_state
from state.possession import get_possession_tracker
from analysis.next_field_goal import get_next_field_goal_analyzer
from analysis.shot_type import get_shot_type_analyzer
from delay.delay_detector import get_delay_detector
from delay.error_classifier import get_error_classifier
from alerts.notifier import get_alert_notifier

logger = logging.getLogger(__name__)


class GameAnalysisWorkflow:
    """Main workflow for analyzing a game"""
    
    def __init__(self, game_id: str, stream_url: str):
        self.game_id = game_id
        self.stream_url = stream_url
        self.is_running = False
        
        # Initialize components
        self.frame_extractor = FrameExtractor()
        self.scoreboard_parser = get_scoreboard_parser()
        self.validator = get_validator()
        self.event_detector = get_event_detector()
        self.event_dispatcher = get_event_dispatcher()
        self.game_state = get_game_state(game_id)
        self.possession_tracker = get_possession_tracker()
        self.nfg_analyzer = get_next_field_goal_analyzer()
        self.shot_analyzer = get_shot_type_analyzer()
        self.delay_detector = get_delay_detector()
        self.error_classifier = get_error_classifier()
        self.notifier = get_alert_notifier()
        
        logger.info(f"Workflow initialized for game {game_id}")
    
    async def start(self):
        """Start the analysis workflow"""
        try:
            self.is_running = True
            logger.info(f"Starting workflow for game {self.game_id}")
            
            # Open browser and stream
            browser = await get_browser()
            await browser.open_stream(self.stream_url)
            
            # Start frame capture
            capture = get_capture(self.game_id)
            video_url = await browser.get_video_url()
            
            if video_url:
                capture.start_capture(video_url, self.game_id)
            else:
                # Fallback to screen capture
                capture.start_screen_capture(self.game_id)
            
            # Main analysis loop
            await self.analysis_loop(capture)
            
        except Exception as e:
            logger.error(f"Workflow error: {e}")
            self.is_running = False
    
    async def analysis_loop(self, capture):
        """Main analysis loop"""
        while self.is_running:
            try:
                # Get latest frame
                frame_path = capture.get_latest_frame(self.game_id)
                
                if not frame_path:
                    await asyncio.sleep(0.5)
                    continue
                
                # Extract frame
                frame = self.frame_extractor.extract_from_file(frame_path)
                if frame is None:
                    continue
                
                # Extract scoreboard
                scoreboard = self.frame_extractor.extract_scoreboard(frame)
                if scoreboard is None:
                    continue
                
                # Preprocess for OCR
                processed = self.frame_extractor.preprocess_for_ocr(scoreboard)
                
                # Parse scoreboard
                scoreboard_state = self.scoreboard_parser.parse(processed)
                
                if not scoreboard_state or not scoreboard_state.get('valid'):
                    await asyncio.sleep(0.5)
                    continue
                
                # Update game state
                self.game_state.update(scoreboard_state)
                
                # Detect events
                events = self.event_detector.detect_events(scoreboard_state)
                
                for event in events:
                    # Validate event
                    is_valid, reason = self.validator.validate_score_event(
                        event, scoreboard_state
                    )
                    
                    if is_valid:
                        # Process event
                        await self.process_event(event)
                    else:
                        logger.warning(f"Invalid event: {reason}")
                
                # Send score update
                self.notifier.send_score_update(self.game_id, scoreboard_state)
                
                # Cleanup old frames
                capture.cleanup_old_frames(self.game_id, keep_last=10)
                
                await asyncio.sleep(0.5)
                
            except Exception as e:
                logger.error(f"Analysis loop error: {e}")
                await asyncio.sleep(1)
    
    async def process_event(self, event):
        """Process a detected event"""
        try:
            # Update possession
            if event.get('event_type') == 'SCORE':
                self.possession_tracker.update_on_score(event.get('team'))
                self.shot_analyzer.record_shot(event.get('points'))
            
            # Record event for delay detection
            event_id = f"{self.game_id}_{event.get('timestamp')}"
            self.delay_detector.record_event(event_id)
            
            # Check for delay
            delay_info = self.delay_detector.detect_ongoing_delay(event_id)
            
            if delay_info:
                # Classify delay
                classification = self.error_classifier.classify_delay(delay_info)
                
                if classification.get('actionable'):
                    # Generate alert
                    await self.generate_alert(event, delay_info, classification)
            
            # Run analysis
            nfg_analysis = self.nfg_analyzer.analyze(
                self.game_state.get() or {}
            )
            shot_analysis = self.shot_analyzer.analyze(
                self.game_state.get() or {}
            )
            
            # Send analysis updates
            self.notifier.send_analysis_update(self.game_id, nfg_analysis)
            self.notifier.send_analysis_update(self.game_id, shot_analysis)
            
            # Dispatch event
            await self.event_dispatcher.dispatch(event)
            
        except Exception as e:
            logger.error(f"Event processing error: {e}")
    
    async def generate_alert(self, event, delay_info, classification):
        """Generate and send alert"""
        try:
            alert_data = {
                'type': 'MARKET_DELAY',
                'severity': delay_info.get('severity'),
                'market': 'NEXT_FIELD_GOAL',
                'team': event.get('team'),
                'delay_ms': delay_info.get('delay_ms'),
                'confidence': 0.85,
                'event': event,
                'classification': classification,
            }
            
            self.notifier.send_market_delay_alert(self.game_id, alert_data)
            
            logger.info(f"Alert generated: {alert_data}")
            
        except Exception as e:
            logger.error(f"Alert generation error: {e}")
    
    async def stop(self):
        """Stop the workflow"""
        self.is_running = False
        logger.info(f"Workflow stopped for game {self.game_id}")


async def start_game_analysis_workflow(game_id: str, stream_url: str):
    """Start game analysis workflow"""
    workflow = GameAnalysisWorkflow(game_id, stream_url)
    await workflow.start()
    return workflow
