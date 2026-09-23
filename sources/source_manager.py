import asyncio
import logging
import weakref
import time
import cv2
import numpy as np
from pypylon import pylon
from sources.source_factory import SourceFactory
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)


class SourceManager:
    def __init__(self):
        self.sources = weakref.WeakValueDictionary()
        self.metadata = {}
        self.source_counter = {}
        self.executor = ThreadPoolExecutor()
        self._grab_tasks = {}  # Track async tasks for frame grabbing
        
        # Unified frame manager
        self._unified_loop_task = None
        self._frame_rate_limit = 120  # Max FPS để tận dụng Basler
        self._last_frame_time = {}
        self._is_unified_mode = False
        
        # Frame deduplication tracking per source
        self._last_frame_refs = {}  # Track last frame reference per source
        self._frame_sequence = {}   # Track frame sequence number per source

    async def add_source(self, source_type, source_info, source_id=None):
        if source_id is None:
            self.source_counter.setdefault(source_type, 0)
            self.source_counter[source_type] += 1
            source_id = f"{source_type}_{self.source_counter[source_type]}"

        try:
            # Create the source
            source = await self._create_source_async(source_type, source_info, source_id)

            # Explicitly initialize and start the source
            success = await source.auto_initialize()
            if success:
                self.sources[source_id] = source
                self.metadata[source_id] = {
                    "source_type": source_type,
                    "status": "active",
                    "last_error": None
                }

                logger.info("Added source: %s", source_id)
                return source_id
            else:
                self.metadata[source_id] = {
                    "source_type": source_type,
                    "status": "failed",
                    "last_error": source.last_error
                }

                logger.error("Failed to initialize source %s: %s", source_id, source.last_error)
                return None
        except Exception as e:
            logger.error("Failed to add source %s: %s", source_id, str(e))
            self.metadata[source_id] = {
                "source_type": source_type,
                "status": "failed",
                "last_error": str(e)
            }
            return None

    async def _create_source_async(self, source_type, source_info, source_id):
        """Helper method to create a source, potentially in an async-safe way."""
        if hasattr(SourceFactory.create_source, '__await__'):
            # If create_source is already async, await it directly
            return await SourceFactory.create_source(source_type, source_info, source_id)
        else:
            # Otherwise run it in the thread pool
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                self.executor,
                lambda: SourceFactory.create_source(source_type, source_info, source_id)
            )

    async def stop_source(self, source_id):
        source = self.sources.get(source_id)
        if source and not source.released:
            await source.stop_grabbing()
            # Note: No need to cancel grab tasks since we removed queue-based grabbing
            self.metadata[source_id]["status"] = "stopped"
            logger.info("Stopped source: %s", source_id)
        else:
            logger.warning("Cannot stop source %s: Not found or released", source_id)

    async def remove_source(self, source_id):
        source = self.sources.get(source_id)
        if source and not source.released:
            await self.stop_source(source_id)
            await source.reset()
            self.metadata[source_id]["status"] = "released"
            # Remove from sources dictionary
            if source_id in self.sources:
                del self.sources[source_id]
            logger.info("Removed source: %s", source_id)
        else:
            self.metadata[source_id]["status"] = "released"
            logger.warning("Cannot remove source %s: Not found or already released", source_id)

    async def get_frame(self, source_id):
        source = self.sources.get(source_id)
        if source and not source.released:
            return source.latest_frame  # Trực tiếp trả frame (real-time)
        logger.warning("Cannot get frame from %s: Not found or released", source_id)
        return None

    async def get_now_frame(self, source_id):
        source = self.sources.get(source_id)
        if source and not source.released:
            current_frame = source.latest_frame
            if current_frame is None:
                return None
            
            # Simple frame deduplication using memory reference
            last_frame_ref = self._last_frame_refs.get(source_id)
            current_frame_ref = id(current_frame)
            
            # Check if this is the same frame reference as last time
            if current_frame_ref == last_frame_ref:
                return None
            
            # Update frame reference tracking
            self._last_frame_refs[source_id] = current_frame_ref
            self._frame_sequence[source_id] = self._frame_sequence.get(source_id, 0) + 1
            
            # Return a copy to prevent reference issues
            return current_frame.copy()
            
        logger.warning("Cannot get frame from %s: Not found or released", source_id)
        return None

    def get_status(self, source_id):
        source = self.sources.get(source_id)
        if source and not source.released:
            return source.get_status()
        return self.metadata.get(source_id, {"status": "released", "last_error": None})

    def is_released(self, source_id):
        return source_id not in self.sources or self.metadata.get(source_id, {}).get("status") == "released"

    def list_sources(self):
        return [
            {"source_id": source_id, "source_type": self.metadata.get(source_id, {}).get("source_type", "unknown"),
             **self.get_status(source_id)}
            for source_id in self.metadata
        ]

    async def shutdown(self):
        # Disable unified mode first
        if self._is_unified_mode:
            await self.disable_unified_mode()
        
        # Stop and remove all sources
        for source_id in list(self.sources.keys()):
            await self.remove_source(source_id)

        # Clear any remaining metadata
        self._grab_tasks.clear()
        self._last_frame_time.clear()

        self.executor.shutdown(wait=True)
        logger.info("SourceManager shutdown")

    async def get_available_basler_devices(self):
        try:
            # Define a function that will be executed in the thread pool
            def scan_devices():
                factory = pylon.TlFactory.GetInstance()
                devices = factory.EnumerateDevices()
                return [
                    {
                        "friendly_name": device.GetFriendlyName(),
                        "device_info": device
                    }
                    for device in devices
                ]

            # Using run_in_executor correctly with explicit args
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(self.executor, scan_devices)
        except Exception as e:
            logger.error("Failed to scan Basler cameras: %s", str(e))
            return []

    def get_basler_settings(self, source_id):
        source = self.sources.get(source_id)
        if source and source.source_type == "basler" and not source.released:
            return source.get_available_settings()
        logger.warning("Cannot get settings for %s: Not found, not Basler, or released", source_id)
        return {}

    async def update_basler_setting(self, source_id, setting_name, value):
        source = self.sources.get(source_id)
        if source and source.source_type == "basler" and not source.released:
            return await source.update_setting(setting_name, value)
        logger.warning("Cannot update setting for %s: Not found, not Basler, or released", source_id)
        return False

    async def enable_unified_mode(self, target_fps=30):
        """Enable unified frame grabbing mode for better resource management"""
        self._frame_rate_limit = target_fps
        self._is_unified_mode = True
        
        # Don't stop individual grabbing - let them continue but unified loop will override frames
        # This preserves source lifecycle and camera state
        
        if self._unified_loop_task is None or self._unified_loop_task.done():
            self._unified_loop_task = asyncio.create_task(self._unified_frame_loop())
        
        logger.info("Unified mode enabled with %d FPS limit", target_fps)

    async def disable_unified_mode(self):
        """Disable unified mode and return to individual source grabbing"""
        self._is_unified_mode = False
        
        if self._unified_loop_task and not self._unified_loop_task.done():
            self._unified_loop_task.cancel()
            try:
                await self._unified_loop_task
            except asyncio.CancelledError:
                pass
        
        # Sources should already be running their individual grabbing
        logger.info("Unified mode disabled")

    async def _unified_frame_loop(self):
        """Optimized unified loop for high-fps sources like Basler 120fps"""
        frame_interval = 1.0 / self._frame_rate_limit
        
        try:
            while self._is_unified_mode:
                start_time = time.time()
                
                # Process all active sources in parallel for better performance
                tasks = []
                for source_id, source in list(self.sources.items()):
                    if source.released:
                        continue
                    
                    # For high-fps sources, reduce rate limiting
                    last_time = self._last_frame_time.get(source_id, 0)
                    if source.source_type == "basler":
                        # Allow Basler to run at full speed
                        min_interval = 1.0 / 120  # Max 120 FPS for Basler
                    else:
                        # RTSP typically limited to 30fps
                        min_interval = 1.0 / 30
                    
                    if start_time - last_time < min_interval:
                        continue
                    
                    # Create async task for each source
                    if source.source_type == "basler":
                        task = asyncio.create_task(self._grab_basler_frame_unified(source))
                    elif source.source_type == "rtsp":
                        task = asyncio.create_task(self._grab_rtsp_frame_unified(source))
                    elif source.source_type == "video":
                        task = asyncio.create_task(self._grab_video_frame_unified(source))
                    else:
                        continue
                    
                    tasks.append((source_id, task))
                    self._last_frame_time[source_id] = start_time
                
                # Wait for all frame grabbing tasks to complete
                if tasks:
                    for source_id, task in tasks:
                        try:
                            await task
                        except Exception as e:
                            logger.error("Error grabbing frame from %s: %s", source_id, str(e))
                
                # Minimal sleep for high performance
                elapsed = time.time() - start_time
                sleep_time = max(0.001, frame_interval - elapsed)  # Minimum 1ms sleep
                await asyncio.sleep(sleep_time)
                
        except asyncio.CancelledError:
            logger.info("Unified frame loop cancelled")
        except Exception as e:
            logger.error("Error in unified frame loop: %s", str(e))

    async def _grab_basler_frame_unified(self, source):
        """Optimized Basler frame grabbing for high FPS"""
        if not hasattr(source, 'camera') or not source.camera:
            return
            
        try:
            # Ensure grabbing is active
            if not source.camera.IsGrabbing():
                source.camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
            
            # Use shorter timeout for high-fps grabbing
            grab_result = source.camera.RetrieveResult(50, pylon.TimeoutHandling_Return)
            if grab_result.GrabSucceeded():
                image_array = grab_result.Array
                
                # Optimize color conversion
                if len(image_array.shape) == 2:
                    # Grayscale to BGR conversion
                    image_bgr = cv2.cvtColor(image_array, cv2.COLOR_GRAY2BGR)
                else:
                    # Already color image
                    image_bgr = image_array
                
                # Direct assignment for speed
                source.latest_frame = image_bgr
            
            grab_result.Release()
            
        except Exception as e:
            source.last_error = str(e)
            # Don't log every frame error to avoid spam at high FPS

    async def _grab_rtsp_frame_unified(self, source):
        """Unified RTSP frame grabbing"""
        if not hasattr(source, 'cap') or not source.cap or not source.cap.isOpened():
            return
        
        try:
            ret, frame = source.cap.read()
            if ret:
                source.latest_frame = frame
            else:
                source.last_error = "Error reading RTSP stream"
        except Exception as e:
            source.last_error = str(e)
    
    async def _grab_video_frame_unified(self, source):
        """Unified video frame grabbing"""
        if not hasattr(source, 'cap') or not source.cap or not source.cap.isOpened():
            return
        
        try:
            ret, frame = source.cap.read()
            if ret:
                source.latest_frame = frame
                source._frame_count += 1
            else:
                # End of video - handle looping
                if hasattr(source, '_loop_video') and source._loop_video:
                    source.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    source._frame_count = 0
                else:
                    source.last_error = "Video ended"
        except Exception as e:
            source.last_error = str(e)

    def reset_frame_tracking(self, source_id=None):
        """Reset frame tracking for a source or all sources"""
        if source_id:
            self._last_frame_refs.pop(source_id, None)
            self._frame_sequence.pop(source_id, None)
        else:
            self._last_frame_refs.clear()
            self._frame_sequence.clear()
    
    def get_frame_stats(self, source_id):
        """Get frame statistics for a source"""
        return {
            'sequence': self._frame_sequence.get(source_id, 0),
            'has_frame_ref': source_id in self._last_frame_refs
        }
    
    def get_supported_video_formats(self):
        """Get list of supported video formats"""
        return [
            ".mp4", ".avi", ".mov", ".mkv", ".wmv", ".flv", 
            ".webm", ".m4v", ".3gp", ".ts", ".mts", ".m2ts"
        ]
    
    def is_video_file(self, file_path):
        """Check if file is a supported video format"""
        import os
        _, ext = os.path.splitext(file_path.lower())
        return ext in self.get_supported_video_formats()
    
    def get_video_settings(self, source_id):
        """Get video-specific settings"""
        source = self.sources.get(source_id)
        if source and source.source_type == "video" and not source.released:
            return source.get_available_settings()
        logger.warning("Cannot get video settings for %s: Not found, not video, or released", source_id)
        return {}
    
    async def update_video_setting(self, source_id, setting_name, value):
        """Update video-specific setting"""
        source = self.sources.get(source_id)
        if source and source.source_type == "video" and not source.released:
            return await source.update_setting(setting_name, value)
        logger.warning("Cannot update video setting for %s: Not found, not video, or released", source_id)
        return False
    
    def get_video_info(self, source_id):
        """Get detailed video information"""
        source = self.sources.get(source_id)
        if source and source.source_type == "video" and not source.released:
            if hasattr(source, 'get_video_info'):
                return source.get_video_info()
        logger.warning("Cannot get video info for %s: Not found, not video, or released", source_id)
        return {}
    
    def init_video_sequential(self, source_id):
        """Initialize video for sequential processing"""
        source = self.sources.get(source_id)
        if source and source.source_type == "video" and not source.released:
            if hasattr(source, 'init_frame'):
                return source.init_frame()
        logger.warning("Cannot init video sequential for %s: Not found, not video, or released", source_id)
        return False
    
    # Keep old method name for backward compatibility
    def init_video_stack(self, source_id):
        """Backward compatibility - initialize video sequential"""
        return self.init_video_sequential(source_id)
    
    async def get_video_head_frame_async(self, source_id):
        """Get next frame from video sequential processing - async version"""
        source = self.sources.get(source_id)
        if source and source.source_type == "video" and not source.released:
            if hasattr(source, 'get_head_frame_async'):
                return await source.get_head_frame_async()
        logger.warning("Cannot get video head frame async for %s: Not found, not video, or released", source_id)
        return None

    def get_video_head_frame(self, source_id):
        """Get next frame from video sequential processing"""
        source = self.sources.get(source_id)
        if source and source.source_type == "video" and not source.released:
            if hasattr(source, 'get_head_frame'):
                return source.get_head_frame()
        logger.warning("Cannot get video head frame for %s: Not found, not video, or released", source_id)
        return None
    
    def switch_video_to_sequential_mode(self, source_id):
        """Switch video to sequential mode"""
        source = self.sources.get(source_id)
        if source and source.source_type == "video" and not source.released:
            if hasattr(source, 'switch_to_sequential_mode'):
                return source.switch_to_sequential_mode()
        logger.warning("Cannot switch video to sequential mode for %s: Not found, not video, or released", source_id)
        return False
    
    # Keep old method name for backward compatibility
    def switch_video_to_stack_mode(self, source_id):
        """Backward compatibility - switch video to sequential mode"""
        return self.switch_video_to_sequential_mode(source_id)
    
    def switch_video_to_realtime_mode(self, source_id):
        """Switch video to real-time mode"""
        source = self.sources.get(source_id)
        if source and source.source_type == "video" and not source.released:
            if hasattr(source, 'switch_to_realtime_mode'):
                return source.switch_to_realtime_mode()
        logger.warning("Cannot switch video to real-time mode for %s: Not found, not video, or released", source_id)
        return False
    
    def get_video_sequential_status(self, source_id):
        """Get video sequential status"""
        source = self.sources.get(source_id)
        if source and source.source_type == "video" and not source.released:
            if hasattr(source, 'get_sequential_status'):
                return source.get_sequential_status()
        logger.warning("Cannot get video sequential status for %s: Not found, not video, or released", source_id)
        return {}
    
    # Keep old method name for backward compatibility
    def get_video_stack_status(self, source_id):
        """Backward compatibility - get video sequential status"""
        return self.get_video_sequential_status(source_id)