import asyncio
import cv2
import logging
import os
from sources.base_source_handler import BaseSourceHandler

logger = logging.getLogger(__name__)


class VideoHandler(BaseSourceHandler):
    def __init__(self, video_path, source_id):
        super().__init__(source_id, "video")
        self.video_path = video_path
        self.cap = None
        self._frame_count = 0
        self._total_frames = 0
        self._fps = 30
        self._loop_video = True  # Lặp video khi hết
        self._playback_speed = 1.0  # Tốc độ phát (1.0 = bình thường)
        
        # Sequential direct access for frame processing
        self.is_sequential_mode = False  # Chế độ sequential hay real-time
        self.sequential_initialized = False
        self._current_frame_index = 0  # Current frame position for sequential access
        
        # Thread-safe video reading
        self._sequential_cap = None  # Separate VideoCapture for sequential access
        self._lock = asyncio.Lock()  # Async lock for thread safety
        
    async def _initialize(self):
        """Initialize video file with optimized settings"""
        if not os.path.exists(self.video_path):
            raise FileNotFoundError(f"Video file not found: {self.video_path}")
            
        self.cap = cv2.VideoCapture(self.video_path)
        
        if not self.cap.isOpened():
            raise ValueError(f"Cannot open video file: {self.video_path}")
            
        # Get video properties
        self._total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self._fps = self.cap.get(cv2.CAP_PROP_FPS)
        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = self._total_frames / self._fps if self._fps > 0 else 0
        
        logger.info("Video initialized: %s, FPS: %.1f, Resolution: %dx%d, Duration: %.1fs, Frames: %d", 
                   self.video_path, self._fps, width, height, duration, self._total_frames)

    async def _grab_frames(self):
        """Grab frames from video with timing control"""
        try:
            frame_delay = 1.0 / (self._fps * self._playback_speed) if self._fps > 0 else 0.033
            
            while self.is_running and self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                
                if ret and frame is not None:
                    self.latest_frame = frame
                    self._frame_count += 1
                    
                    # Sleep to maintain proper playback speed
                    await asyncio.sleep(frame_delay)
                    
                else:
                    # End of video
                    if self._loop_video:
                        # Reset to beginning
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        self._frame_count = 0
                        logger.info("Video looped: %s", self.source_id)
                    else:
                        logger.info("Video ended: %s", self.source_id)
                        break
                        
        except Exception as e:
            self.last_error = str(e)
            logger.error("Error in video grab loop %s: %s", self.source_id, str(e))

    async def _stop_grabbing(self):
        """Stop video grabbing"""
        if self.cap:
            self.cap.release()
            self.cap = None
            
        # Also release sequential VideoCapture
        if self._sequential_cap:
            self._sequential_cap.release()
            self._sequential_cap = None

    async def _reset(self):
        """Reset video handler completely"""
        await self._stop_grabbing()
        self.latest_frame = None
        self.last_error = None
        self._frame_count = 0
        self._current_frame_index = 0
        self.is_sequential_mode = False
        self.sequential_initialized = False

    def get_available_settings(self):
        """Return available video settings"""
        return {
            "loop_video": {
                "current": self._loop_video,
                "type": "bool",
                "description": "Loop video when it ends"
            },
            "playback_speed": {
                "current": self._playback_speed,
                "min": 0.1,
                "max": 5.0,
                "type": "float",
                "description": "Playback speed multiplier"
            },
            "seek_frame": {
                "current": self._frame_count,
                "min": 0,
                "max": self._total_frames - 1,
                "type": "int",
                "description": "Seek to specific frame"
            }
        }

    async def update_setting(self, setting_name, value):
        """Update video-specific settings"""
        try:
            if setting_name == "loop_video":
                self._loop_video = bool(value)
                logger.info("Video loop set to %s for %s", self._loop_video, self.source_id)
                return True
                
            elif setting_name == "playback_speed":
                speed = float(value)
                if 0.1 <= speed <= 5.0:
                    self._playback_speed = speed
                    logger.info("Playback speed set to %.1fx for %s", speed, self.source_id)
                    return True
                else:
                    self.last_error = "Playback speed must be between 0.1 and 5.0"
                    return False
                    
            elif setting_name == "seek_frame":
                frame_num = int(value)
                if 0 <= frame_num < self._total_frames:
                    if self.cap:
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_num)
                        self._frame_count = frame_num
                        logger.info("Seeked to frame %d for %s", frame_num, self.source_id)
                        return True
                else:
                    self.last_error = f"Frame number must be between 0 and {self._total_frames - 1}"
                    return False
                    
            else:
                self.last_error = f"Setting {setting_name} not supported for video source"
                return False
                
        except Exception as e:
            self.last_error = str(e)
            logger.error("Failed to update setting %s for %s: %s", setting_name, self.source_id, str(e))
            return False

    def get_video_info(self):
        """Get detailed video information"""
        return {
            "path": self.video_path,
            "current_frame": self._frame_count,
            "total_frames": self._total_frames,
            "fps": self._fps,
            "playback_speed": self._playback_speed,
            "loop_enabled": self._loop_video,
            "progress_percent": (self._frame_count / self._total_frames * 100) if self._total_frames > 0 else 0,
            "sequential_mode": self.is_sequential_mode,
            "current_frame_index": self._current_frame_index,
            "sequential_initialized": self.sequential_initialized
        }
    
    def init_frame(self):
        """Khởi tạo sequential processing - direct frame access"""
        if not self.cap or not self.cap.isOpened():
            logger.error("Video not initialized. Call _initialize() first.")
            return False
            
        try:
            # Switch to sequential mode
            self.is_sequential_mode = True
            self.sequential_initialized = False
            
            # Create separate VideoCapture for sequential access to avoid threading issues
            if self._sequential_cap:
                self._sequential_cap.release()
            
            self._sequential_cap = cv2.VideoCapture(self.video_path)
            if not self._sequential_cap.isOpened():
                logger.error("Failed to open video for sequential access")
                return False
            
            # Reset video to beginning
            self._sequential_cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            self._frame_count = 0
            self._current_frame_index = 0
            
            self.sequential_initialized = True
            logger.info("Video sequential mode initialized: %s, Total frames: %d", 
                       self.source_id, self._total_frames)
            return True
            
        except Exception as e:
            self.last_error = str(e)
            logger.error("Failed to initialize video sequential mode %s: %s", self.source_id, str(e))
            return False
    
    def _get_frame_at_index(self, frame_index):
        """Get frame at specific index - direct access using separate VideoCapture"""
        if not self._sequential_cap or not self._sequential_cap.isOpened():
            return None
            
        if frame_index >= self._total_frames:
            return None
            
        try:
            # Seek to specific frame
            self._sequential_cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
            ret, frame = self._sequential_cap.read()
            
            if ret and frame is not None:
                return frame.copy()
        except Exception as e:
            logger.error(f"Error reading frame at index {frame_index}: {e}")
        
        return None
    
    async def get_head_frame_async(self):
        """Lấy frame tiếp theo theo thứ tự sequential - async version with thread safety"""
        if not self.is_sequential_mode:
            logger.warning("Not in sequential mode. Call init_frame() first.")
            return None
            
        if not self.sequential_initialized:
            logger.warning("Sequential mode not initialized. Call init_frame() first.")
            return None
        
        # Check if we've reached the end
        if self._current_frame_index >= self._total_frames:
            logger.info("Video ended in sequential mode: %s", self.source_id)
            return None
        
        # Use async lock to prevent threading issues
        async with self._lock:
            try:
                # Direct synchronous call since we're using separate VideoCapture
                frame = self._get_frame_at_index(self._current_frame_index)
                
                if frame is not None:
                    self._current_frame_index += 1
                    self._frame_count += 1
                    
                    if self._frame_count % 100 == 0:  # Log every 100 frames
                        logger.debug("Processed %d/%d frames", self._frame_count, self._total_frames)
                    
                    return frame
            except asyncio.CancelledError:
                logger.info("Frame processing cancelled")
                raise
            except Exception as e:
                logger.error(f"Error getting frame at index {self._current_frame_index}: {e}")
        
        return None

    def get_head_frame(self):
        """Lấy frame tiếp theo theo thứ tự sequential - sync version for backward compatibility"""
        if not self.is_sequential_mode:
            logger.warning("Not in sequential mode. Call init_frame() first.")
            return None
            
        if not self.sequential_initialized:
            logger.warning("Sequential mode not initialized. Call init_frame() first.")
            return None
        
        # Check if we've reached the end
        if self._current_frame_index >= self._total_frames:
            logger.info("Video ended in sequential mode: %s", self.source_id)
            return None
        
        # Get frame at current index
        frame = self._get_frame_at_index(self._current_frame_index)
        
        if frame is not None:
            self._current_frame_index += 1
            self._frame_count += 1
            
            if self._frame_count % 100 == 0:  # Log every 100 frames
                logger.debug("Processed %d/%d frames", self._frame_count, self._total_frames)
            
            return frame
        
        return None
    
    def switch_to_sequential_mode(self):
        """Switch from real-time to sequential mode"""
        if not self.is_sequential_mode:
            return self.init_frame()
        return True
    
    def switch_to_realtime_mode(self):
        """Switch back to real-time mode"""
        if self.is_sequential_mode:
            self.is_sequential_mode = False
            self.sequential_initialized = False
            self._current_frame_index = 0
            
            # Release sequential VideoCapture
            if self._sequential_cap:
                self._sequential_cap.release()
                self._sequential_cap = None
                
            logger.info("Switched to real-time mode: %s", self.source_id)
        return True
    
    def get_sequential_status(self):
        """Get sequential mode status information"""
        return {
            "is_sequential_mode": self.is_sequential_mode,
            "sequential_initialized": self.sequential_initialized,
            "current_frame_index": self._current_frame_index,
            "frames_processed": self._frame_count,
            "total_frames": self._total_frames,
            "progress_percent": (self._current_frame_index / self._total_frames * 100) if self._total_frames > 0 else 0
        }
    
    # Keep old method names for backward compatibility
    def switch_to_stack_mode(self):
        """Backward compatibility - switch to sequential mode"""
        return self.switch_to_sequential_mode()
    
    def get_stack_status(self):
        """Backward compatibility - get sequential status"""
        return self.get_sequential_status() 