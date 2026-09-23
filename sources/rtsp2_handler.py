import asyncio
import cv2
import logging
import threading
import time
import os
import logging
import threading
import time
import logging
import threading
from sources.base_source_handler import BaseSourceHandler

logger = logging.getLogger(__name__)

class RTSP2Handler(BaseSourceHandler):
    def __init__(self, rtsp_url, source_id):
        super().__init__(source_id, "rtsp2")
        self.rtsp_url = rtsp_url
        self.cap = None
        self._grab_thread = None
        self._thread_running = False
        self._is_opened_event = threading.Event()
        self._video_props = {}

    def _threaded_worker(self):
        """Worker thread handling BOTH initialization and frame grabbing (fixes OpenCV deadlock)"""
        try:
            # Force TCP for RTSP (Fixes UDP dropouts and 30s timeout hangs)
            os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp"
            
            # 1. Initialization Phase
            self.cap = cv2.VideoCapture(self.rtsp_url, cv2.CAP_FFMPEG)
            self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
            self.cap.set(cv2.CAP_PROP_FPS, 60)
            
            if not self.cap.isOpened():
                self.last_error = f"Cannot open RTSP stream: {self.rtsp_url}"
                self._is_opened_event.set()
                return

            # Store properties before grabbing starts
            self._video_props['fps'] = self.cap.get(cv2.CAP_PROP_FPS)
            self._video_props['width'] = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            self._video_props['height'] = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            # Signal initialization complete
            self._is_opened_event.set()

            # 2. Frame Grabbing Phase
            while self._thread_running and self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                if ret and frame is not None:
                    self.latest_frame = frame
                else:
                    self.last_error = "Error reading RTSP stream or stream ended"
                    break
                    
        except Exception as e:
            self.last_error = str(e)
            logger.error("Error in RTSP2 background thread %s: %s", self.source_id, str(e))
            self._is_opened_event.set()  # Prevent async loop deadlock if exception occurs during init
        finally:
            self._thread_running = False
            if self.cap:
                self.cap.release()
                self.cap = None

    async def _initialize(self):
        """Initialize RTSP stream without blocking UI, waiting for background thread"""
        self._is_opened_event.clear()
        self._thread_running = True
        
        # Launch dedicated worker thread for this RTSP connection
        self._grab_thread = threading.Thread(target=self._threaded_worker, daemon=True)
        self._grab_thread.start()
        
        # Wait asynchronously until camera completes opening in the background
        timeout = 10.0  # 10 seconds max wait for UI response
        start_time = time.time()
        while not self._is_opened_event.is_set():
            if time.time() - start_time > timeout:
                self._thread_running = False
                self.last_error = "Camera connection timed out (Mạng chậm hoặc Link RTSP không tồn tại)."
                break
            await asyncio.sleep(0.1)
            
        if not self.cap or not self.cap.isOpened():
            self._thread_running = False
            raise ValueError(self.last_error or f"Failed to open RTSP stream: {self.rtsp_url}")
            
        logger.info("RTSP2 stream initialized: %s, FPS: %.1f, Resolution: %dx%d", 
                   self.rtsp_url, 
                   self._video_props.get('fps', 0), 
                   self._video_props.get('width', 0), 
                   self._video_props.get('height', 0))

    async def _grab_frames(self):
        """Keep async function alive while the background thread does the heavy lifting"""
        try:
            while self.is_running and self._thread_running:
                await asyncio.sleep(0.1)
        except Exception as e:
            self.last_error = str(e)
            logger.error("Error monitoring RTSP2 thread %s: %s", self.source_id, str(e))

    async def _stop_grabbing(self):
        """Safely signal background thread to stop and wait for it"""
        self._thread_running = False
        if self._grab_thread and self._grab_thread.is_alive():
            await asyncio.get_event_loop().run_in_executor(None, self._grab_thread.join, 2.0)

    async def _reset(self):
        """Reset RTSP handler completely"""
        await self._stop_grabbing()
        self.latest_frame = None
        self.last_error = None
