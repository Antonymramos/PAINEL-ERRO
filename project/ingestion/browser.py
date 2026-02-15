# pyright: reportUnknownMemberType=false
"""
Browser module using Playwright
Opens and manages browser sessions for stream ingestion
"""
import asyncio
import logging
from typing import Any, Optional
from playwright.async_api import async_playwright, Browser, Page, BrowserContext  # type: ignore

logger = logging.getLogger(__name__)


class StreamBrowser:
    """Manages browser sessions for streaming video capture"""
    
    def __init__(self):
        self.playwright: Any = None
        self.browser: Any = None
        self.context: Any = None
        self.page: Any = None
        self._is_running = False
    
    async def initialize(self):
        """Initialize Playwright and browser"""
        try:
            self.playwright = await async_playwright().start()
            
            # Launch browser with specific settings for video streaming
            self.browser = await self.playwright.chromium.launch(
                headless=False,  # Keep visible for debugging
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--no-sandbox',
                    '--disable-dev-shm-usage',
                    '--disable-web-security',
                    '--disable-features=IsolateOrigins,site-per-process',
                    '--autoplay-policy=no-user-gesture-required',
                ]
            )
            
            # Create context with video permissions
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                permissions=['autoplay'],
            )
            
            self.page = await self.context.new_page()
            
            # Block ads and unnecessary resources
            async def _abort_route(route: Any) -> None:
                await route.abort()

            await self.page.route(
                "**/*.{png,jpg,jpeg,gif,svg,css,woff,woff2}",
                _abort_route,
            )
            
            self._is_running = True
            logger.info("Browser initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize browser: {e}")
            raise
    
    async def open_stream(self, url: str) -> bool:
        """
        Open streaming URL and wait for video to load
        
        Args:
            url: Stream URL (e.g., bllsport.com/game-url)
        
        Returns:
            True if stream loaded successfully
        """
        try:
            if not self._is_running:
                await self.initialize()
            
            if self.page is None:
                raise RuntimeError("Browser page not initialized")

            logger.info(f"Opening stream: {url}")
            await self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            
            # Wait for video element to appear
            await self.page.wait_for_selector('video', timeout=15000)
            
            # Try to play video if paused
            await self.page.evaluate("""
                () => {
                    const videos = document.querySelectorAll('video');
                    videos.forEach(v => {
                        v.muted = true;
                        v.play().catch(e => console.log('Play failed:', e));
                    });
                }
            """)
            
            # Wait a bit for video to start
            await asyncio.sleep(3)
            
            logger.info("Stream opened successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to open stream: {e}")
            return False
    
    async def get_video_element(self) -> Optional[Any]:
        """Get the video element from the page"""
        try:
            if self.page is None:
                return None
            video = await self.page.query_selector('video')
            return video
        except Exception as e:
            logger.error(f"Failed to get video element: {e}")
            return None
    
    async def screenshot(self, path: Optional[str] = None) -> Optional[bytes]:
        """
        Take a screenshot of the current page
        
        Args:
            path: Optional path to save screenshot
        
        Returns:
            Screenshot bytes
        """
        try:
            if self.page is None:
                return None

            screenshot_options: dict[str, Any] = {'full_page': False}
            if path:
                screenshot_options['path'] = path
            
            screenshot = await self.page.screenshot(**screenshot_options)
            return screenshot
            
        except Exception as e:
            logger.error(f"Failed to take screenshot: {e}")
            return None
    
    async def get_video_url(self) -> Optional[str]:
        """Extract direct video stream URL from page"""
        try:
            if self.page is None:
                return None
            video_url = await self.page.evaluate("""
                () => {
                    const video = document.querySelector('video');
                    return video ? video.src || video.currentSrc : null;
                }
            """)
            return video_url
        except Exception as e:
            logger.error(f"Failed to get video URL: {e}")
            return None
    
    async def close(self):
        """Close browser and cleanup"""
        try:
            self._is_running = False
            
            if self.page is not None:
                await self.page.close()
            
            if self.context is not None:
                await self.context.close()
            
            if self.browser is not None:
                await self.browser.close()
            
            if self.playwright:
                await self.playwright.stop()
            
            logger.info("Browser closed successfully")
            
        except Exception as e:
            logger.error(f"Error closing browser: {e}")
    
    @property
    def is_running(self) -> bool:
        """Check if browser is running"""
        return self._is_running


# Singleton instance
_browser_instance = None


async def get_browser() -> StreamBrowser:
    """Get or create browser instance"""
    global _browser_instance
    
    if _browser_instance is None or not _browser_instance.is_running:
        _browser_instance = StreamBrowser()
        await _browser_instance.initialize()
    
    return _browser_instance
