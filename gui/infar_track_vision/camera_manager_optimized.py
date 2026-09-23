import asyncio
import time
import logging
from PySide6.QtCore import QObject

logger = logging.getLogger(__name__)


class CameraManagerOptimized(QObject):
    """Tách riêng camera management logic"""
    
    def __init__(self, source_manager, controller=None):
        super().__init__()
        self.source_manager = source_manager
        self.current_source_id = None
        self.rtsp_source_id = None
        self.frame_timer = None
        self.frame_timer_rtsp = None
        self.current_frame = None
        self.current_rtsp_frame = None  # Store current RTSP frame for tracking
        
        # Real FPS from camera settings
        self.basler_real_fps = 0
        
        # Weak reference to controller for direct tracking
        import weakref
        self._controller_ref = weakref.ref(controller) if controller else None
        
        # Real FPS from camera settings
        self.basler_real_fps = 0

    async def _clear_primary_live_source(self):
        """Remove the current Source 1 live source and stop its frame loop."""
        await self._cancel_task(self.frame_timer)
        self.frame_timer = None

        if self.current_source_id:
            await self.source_manager.stop_source(self.current_source_id)
            await self.source_manager.remove_source(self.current_source_id)
            self.current_source_id = None

    async def _clear_primary_video_source(self):
        """Remove the current Source 1 video source and stop its frame loop."""
        await self._cancel_task(getattr(self, 'frame_timer_video', None))
        self.frame_timer_video = None

        if hasattr(self, 'video_source_id') and self.video_source_id:
            await self.source_manager.stop_source(self.video_source_id)
            await self.source_manager.remove_source(self.video_source_id)
            self.video_source_id = None
        
    async def initialize_basler_camera(self, device):
        """Initialize Basler camera"""
        await self._clear_primary_video_source()
        await self._clear_primary_live_source()
        
        source_id = await self.source_manager.add_source(
            source_type="basler",
            source_info=device["device_info"],
            source_id=None
        )
        if not source_id:
            return False
            
        self.current_source_id = source_id
        await self._optimize_camera_for_high_fps(source_id)
        return True
        
    async def initialize_rtsp_camera_source1(self, rtsp_url):
        """Initialize RTSP camera for Source 1"""
        await self._clear_primary_video_source()
        await self._clear_primary_live_source()
            
        self.current_source_id = await self.source_manager.add_source(
            source_type="rtsp", 
            source_info=rtsp_url, 
            source_id="rtsp_source_1"
        )
        return self.current_source_id is not None

    async def initialize_rtsp_camera(self, rtsp_url):
        """Initialize RTSP camera for Source 2"""
        if self.rtsp_source_id:
            await self.source_manager.stop_source(self.rtsp_source_id)
            await self.source_manager.remove_source(self.rtsp_source_id)
            self.rtsp_source_id = None
        
        self.rtsp_source_id = await self.source_manager.add_source(
            source_type="rtsp2", 
            source_info=rtsp_url, 
            source_id="rtsp_dual_cam"
        )
        return self.rtsp_source_id is not None

    async def initialize_basler_camera_source2(self, device):
        """Initialize Basler camera for Source 2"""
        if self.rtsp_source_id:
            await self.source_manager.stop_source(self.rtsp_source_id)
            await self.source_manager.remove_source(self.rtsp_source_id)
            
        self.rtsp_source_id = await self.source_manager.add_source(
            source_type="basler",
            source_info=device["device_info"],
            source_id=None
        )
        await self._optimize_camera_for_high_fps(self.rtsp_source_id)
        return self.rtsp_source_id is not None
        
    async def initialize_video_source2(self, video_path):
        """Initialize video source 2"""
        if self.rtsp_source_id:
            await self.source_manager.stop_source(self.rtsp_source_id)
            await self.source_manager.remove_source(self.rtsp_source_id)
            
        self.rtsp_source_id = await self.source_manager.add_source(
            source_type="video",
            source_info=video_path,
            source_id="video_source_2"
        )
        return self.rtsp_source_id is not None
    
    async def initialize_video_source(self, video_path, source_id="video_source"):
        """Initialize video source"""
        # Source 1 video replaces any existing Source 1 live/video source.
        await self._clear_primary_live_source()
        await self._clear_primary_video_source()
            
        self.video_source_id = await self.source_manager.add_source(
            source_type="video",
            source_info=video_path,
            source_id=source_id
        )
        return self.video_source_id is not None
        
    async def start_frame_loops(self, signal_handler):
        """Start optimized frame loops"""
        if self.current_source_id:
            await self._cancel_task(self.frame_timer)
            self.frame_timer = asyncio.create_task(
                self._basler_frame_loop(signal_handler)
            )
            
        if self.rtsp_source_id:
            await self._cancel_task(self.frame_timer_rtsp)
            self.frame_timer_rtsp = asyncio.create_task(
                self._rtsp_frame_loop(signal_handler)
            )
            
        if hasattr(self, 'video_source_id') and self.video_source_id:
            logger.info("Starting video frame loop task for %s", self.video_source_id)
            await self._cancel_task(getattr(self, 'frame_timer_video', None))
            self.frame_timer_video = asyncio.create_task(
                self._video_frame_loop(signal_handler)
            )
            logger.debug("Video frame loop task created")
    
    async def _basler_frame_loop(self, signal_handler):
        """DIRECT PROCESSING - Zero frame loss, immediate tracking"""
        
        # Performance tracking
        frames_captured = 0
        frames_tracked = 0
        last_stats_time = time.time()
        
        # Reset frame tracking for this source
        self.source_manager.reset_frame_tracking(self.current_source_id)
        
        while self.current_source_id:
            try:
                frame = await self.source_manager.get_now_frame(self.current_source_id)
                if frame is not None:
                    # We now have a guaranteed new frame (source manager handles deduplication)
                    self.current_frame = frame
                    frames_captured += 1
                    
                    # DIRECT TRACKING - Only for truly new frames
                    if self._controller_ref and self._controller_ref():
                        controller = self._controller_ref()
                        if controller and controller.is_tracking and controller.tracking_manager:
                            try:
                                controller.tracking_manager.track(frame)
                                frames_tracked += 1
                                    
                            except Exception as e:
                                logger.error(f"Direct tracking error: {e}")
                    
                    # Emit for UI rendering (async, non-blocking)
                    signal_handler.camera.emit(frame)
                    
                    # Minimal sleep for cooperative scheduling
                    await asyncio.sleep(0.001)
                else:
                    # No new frame available, sleep a bit longer
                    await asyncio.sleep(0.005)
                
                # Performance logging every 5 seconds
                current_time = time.time()
                if current_time - last_stats_time > 5.0:
                    elapsed = current_time - last_stats_time
                    capture_fps = frames_captured / elapsed
                    tracking_fps = frames_tracked / elapsed
                    tracking_ratio = (frames_tracked / frames_captured * 100) if frames_captured > 0 else 0
                    
                    logger.info(f"DIRECT PROCESSING - Capture: {capture_fps:.1f} FPS, "
                              f"Tracking: {tracking_fps:.1f} FPS, Coverage: {tracking_ratio:.1f}%")
                    
                    # Debug tracking data patterns
                    if self._controller_ref and self._controller_ref():
                        controller = self._controller_ref()
                        if controller and controller.tracking_manager:
                            self.debug_tracking_data_patterns(controller.tracking_manager, "Basler")
                    
                    frames_captured = 0
                    frames_tracked = 0
                    last_stats_time = current_time
                    
            except Exception as e:
                logger.error(f"Frame loop error: {e}")
                await asyncio.sleep(0.002)
    
    async def _rtsp_frame_loop(self, signal_handler):
        """RTSP frame loop with tracking - balanced priority"""
        rtsp_target_fps = 30  # Increase RTSP FPS for better tracking data
        base_sleep = 1.0 / rtsp_target_fps  # 33ms for 30 FPS
        
        frame_count = 0
        frames_tracked = 0
        last_stats_time = time.time()
        
        # Reset frame tracking for RTSP source
        self.source_manager.reset_frame_tracking(self.rtsp_source_id)
        
        while self.rtsp_source_id:
            try:
                # Get fresh frame for tracking (source manager handles deduplication)
                frame = await self.source_manager.get_now_frame(self.rtsp_source_id)
                if frame is not None:
                    # We now have a guaranteed new frame
                    frame_count += 1
                    
                    # Store current RTSP frame for tracking
                    self.current_rtsp_frame = frame
                    
                    # RTSP TRACKING - Use current frame, guaranteed no duplicates
                    if self._controller_ref and self._controller_ref():
                        controller = self._controller_ref()
                        if controller and controller.is_tracking and controller.rtsp_tracking_manager:
                            try:
                                controller.rtsp_tracking_manager.track(frame)
                                frames_tracked += 1
                                    
                            except Exception as e:
                                logger.error(f"RTSP tracking error: {e}")
                    
                    # Emit for UI rendering
                    signal_handler.rtsp.emit(frame)
                    
                    # Performance logging every 5 seconds
                    current_time = time.time()
                    if current_time - last_stats_time > 5.0:
                        elapsed = current_time - last_stats_time
                        capture_fps = frame_count / elapsed
                        tracking_fps = frames_tracked / elapsed
                        tracking_ratio = (frames_tracked / frame_count * 100) if frame_count > 0 else 0
                        
                        logger.info(f"RTSP - Capture: {capture_fps:.1f} FPS, "
                                  f"Tracking: {tracking_fps:.1f} FPS, Coverage: {tracking_ratio:.1f}%")
                        
                        # Debug tracking data patterns
                        if self._controller_ref and self._controller_ref():
                            controller = self._controller_ref()
                            if controller and controller.rtsp_tracking_manager:
                                self.debug_tracking_data_patterns(controller.rtsp_tracking_manager, "RTSP")
                        
                        frame_count = 0
                        frames_tracked = 0
                        last_stats_time = current_time
                else:
                    # If no frame available, sleep a bit longer
                    await asyncio.sleep(base_sleep * 2)
                    continue
                    
                # Moderate sleep to give priority to Basler tracking
                await asyncio.sleep(base_sleep)
                    
            except Exception as e:
                logger.error(f"RTSP frame loop error: {e}")
                await asyncio.sleep(base_sleep + 0.010)  # Longer sleep on error
    
    async def _video_frame_loop(self, signal_handler):
        """Video frame loop with stack-based sequential processing"""
        video_target_fps = 30  # Video playback FPS
        base_sleep = 1.0 / video_target_fps  # 33ms for 30 FPS
        
        frame_count = 0
        frames_tracked = 0
        last_stats_time = time.time()
        
        # Check if we're in tracking mode to switch to sequential mode
        if self._controller_ref and self._controller_ref():
            controller = self._controller_ref()
            if controller and controller.is_tracking:
                # Switch to sequential mode for tracking
                success = self.source_manager.switch_video_to_sequential_mode(self.video_source_id)
                if success:
                    logger.info("Video switched to sequential mode for tracking")
                else:
                    logger.warning("Failed to switch video to sequential mode")
        
        logger.info("VIDEO FRAME LOOP STARTED - video_source_id: %s", self.video_source_id)
        
        while self.video_source_id:
            try:
                # Check for cancellation at the beginning of each iteration
                await asyncio.sleep(0.001)  # Cancellation point
                
                # Get frame using appropriate method based on tracking state
                if self._controller_ref and self._controller_ref():
                    controller = self._controller_ref()
                    if controller and controller.is_tracking:
                        # Use sequential approach for tracking (direct access, no frame loss)
                        frame = await self.source_manager.get_video_head_frame_async(self.video_source_id)
                        if frame is not None:
                            logger.debug("Got frame sequentially: %s", frame.shape)
                        else:
                            logger.debug("No frame available")
                    else:
                        # Use real-time approach for preview
                        frame = await self.source_manager.get_frame(self.video_source_id)
                else:
                    # Default to real-time approach
                    frame = await self.source_manager.get_frame(self.video_source_id)
                
                # Small delay to prevent tight loop and allow cancellation
                await asyncio.sleep(0.01)  # 10ms delay
                
                if frame is not None:
                    frame_count += 1
                    tracking_overlay = None
                    
                    # VIDEO TRACKING - Use sequential direct access processing
                    if self._controller_ref and self._controller_ref():
                        controller = self._controller_ref()
                        if controller and controller.is_tracking:
                            # Check if we have a video tracking manager
                            video_tracking_manager = getattr(controller, 'video_tracking_manager', None)
                            if video_tracking_manager:
                                try:
                                    # Print frame tracking info
                                    roi_count = len(video_tracking_manager.tracking_data_list)
                                    logger.debug(f"VIDEO TRACKING - Frame #{frame_count}, ROIs: {roi_count}")
                                    
                                    # Track with the frame from sequential access (guaranteed sequential)
                                    video_tracking_manager.track(frame)
                                    frames_tracked += 1
                                    
                                    # Prepare tracking overlay for bounding box display
                                    tracking_data = [data_list[-1] if data_list else None for data_list in video_tracking_manager.tracking_data_list]
                                    roi_rects = controller.get_rois_for_source(self.video_source_id)
                                    if tracking_data and roi_rects:
                                        tracking_overlay = (tracking_data, roi_rects)
                                        
                                except Exception as e:
                                    logger.error(f"Video tracking error: {e}")
                    
                    # Emit for UI rendering with tracking overlay
                    if tracking_overlay:
                        # Render frame with bounding boxes
                        controller = self._controller_ref()
                        if controller:
                            controller.frame_renderer.render_basler_frame(frame, tracking_overlay)
                    else:
                        # Emit normal frame
                        signal_handler.camera.emit(frame)
                    
                    # Performance logging every 5 seconds
                    current_time = time.time()
                    if current_time - last_stats_time > 5.0:
                        elapsed = current_time - last_stats_time
                        capture_fps = frame_count / elapsed
                        tracking_fps = frames_tracked / elapsed
                        tracking_ratio = (frames_tracked / frame_count * 100) if frame_count > 0 else 0
                        
                        logger.info(f"VIDEO - Capture: {capture_fps:.1f} FPS, "
                                  f"Tracking: {tracking_fps:.1f} FPS, Coverage: {tracking_ratio:.1f}%")
                        
                        # Debug tracking data patterns
                        if self._controller_ref and self._controller_ref():
                            controller = self._controller_ref()
                            if controller and hasattr(controller, 'video_tracking_manager') and controller.video_tracking_manager:
                                self.debug_tracking_data_patterns(controller.video_tracking_manager, "Video")
                        
                        frame_count = 0
                        frames_tracked = 0
                        last_stats_time = current_time
                else:
                    # No frame available - video might have ended
                    if self._controller_ref and self._controller_ref():
                        controller = self._controller_ref()
                        if controller and controller.is_tracking:
                            logger.info("VIDEO TRACKING COMPLETED - No more frames available")
                            logger.info("Video tracking completed - auto stopping tracking")
                            
                            # Auto stop tracking when video ends
                            try:
                                # Force stop tracking instead of toggle
                                if controller.is_tracking:
                                    controller.is_tracking = False
                                    logger.debug("FORCE STOPPING TRACKING - Video processing finished")
                                    
                                    # Collect tracking data and show results
                                    dual_tracking_data = controller.get_dual_tracking_data()
                                    if dual_tracking_data:
                                        controller.target_displacement_controller.set_dual_tracking_data(dual_tracking_data)
                                        controller.target_displacement_controller.show()
                                        logger.debug("TRACKING RESULTS DISPLAYED")
                                    
                                    # Update button text and re-enable (for video-only processing)
                                    has_camera_sources = controller.camera_manager.current_source_id or controller.camera_manager.rtsp_source_id
                                    if not has_camera_sources:
                                        # Video-only: re-enable button
                                        controller.ui.pushButtonStartStopTracking.setText("Start Tracking")
                                        controller.ui.pushButtonStartStopTracking.setEnabled(True)
                                        logger.debug("TRACKING BUTTON RE-ENABLED (video-only completed)")
                                    else:
                                        # Mixed sources: just update text
                                        controller.ui.pushButtonStartStopTracking.setText("Start Tracking")
                                        logger.debug("VIDEO COMPLETED - Mixed source tracking continues")
                                    
                                    # Clear tracking managers
                                    controller.tracking_manager = None
                                    controller.rtsp_tracking_manager = None
                                    controller.video_tracking_manager = None
                                    logger.debug("TRACKING MANAGERS CLEARED")
                                    
                            except Exception as e:
                                logger.error(f"Error auto-stopping tracking: {e}")
                            break
                    await asyncio.sleep(base_sleep * 2)
                    continue
                    
                # Sleep based on video FPS
                await asyncio.sleep(base_sleep)
                    
            except asyncio.CancelledError:
                logger.info("VIDEO FRAME LOOP CANCELLED - video_source_id: %s", self.video_source_id)
                logger.info("Video frame loop cancelled")
                break
            except Exception as e:
                logger.error(f"Video frame loop error: {e}")
                await asyncio.sleep(base_sleep + 0.010)  # Longer sleep on error
    
    async def _optimize_camera_for_high_fps(self, source_id):
        """Optimize camera settings and get real FPS"""
        try:
            await self.source_manager.update_basler_setting(source_id, "frame_rate", "auto")
            settings = self.source_manager.get_basler_settings(source_id)
            
            # Try to get ACTUAL FPS like Pylon app
            if "fps_max" in settings:
                # Use ResultingFrameRate (actual FPS) - this should match Pylon
                actual_fps = settings["fps_max"].get("current", 0)
                if actual_fps > 0:
                    self.basler_real_fps = actual_fps
                    logger.info(f"Basler real FPS (ResultingFrameRate): {self.basler_real_fps}")
                else:
                    # Fallback to configured frame rate
                    frame_rate_settings = settings.get("frame_rate", {})
                    current_fps = frame_rate_settings.get("current", 0)
                    max_fps = frame_rate_settings.get("max", 120)
                    self.basler_real_fps = current_fps if current_fps > 0 else max_fps
                    logger.info(f"Basler real FPS (fallback): {self.basler_real_fps}")
            elif "frame_rate" in settings:
                # Fallback to frame_rate if fps_max not available
                current_fps = settings["frame_rate"].get("current", 0)
                max_fps = settings["frame_rate"].get("max", 120)
                self.basler_real_fps = current_fps if current_fps > 0 else max_fps
                logger.info(f"Basler real FPS (configured): {self.basler_real_fps}")
            else:
                # Last resort fallback
                self.basler_real_fps = 60
                logger.warning("No FPS settings found, using default: 60")
                
            # Debug all FPS values for comparison
            self._debug_fps_values(settings)
                    
        except Exception as e:
            logger.error(f"Failed to get camera FPS: {str(e)}")
            self.basler_real_fps = 60  # Safe default
    
    async def cleanup_rtsp_only(self):
        """Clean up RTSP only"""
        if self.rtsp_source_id:
            await self.source_manager.stop_source(self.rtsp_source_id)
            await self.source_manager.remove_source(self.rtsp_source_id)
            self.rtsp_source_id = None
        await self._cancel_task(self.frame_timer_rtsp)
    
    async def cleanup_all(self):
        """Clean up all camera resources"""
        if self.current_source_id:
            await self.source_manager.stop_source(self.current_source_id)
            await self.source_manager.remove_source(self.current_source_id)
        
        if self.rtsp_source_id:
            await self.source_manager.stop_source(self.rtsp_source_id)
            await self.source_manager.remove_source(self.rtsp_source_id)
            
        if hasattr(self, 'video_source_id') and self.video_source_id:
            await self.source_manager.stop_source(self.video_source_id)
            await self.source_manager.remove_source(self.video_source_id)
            self.video_source_id = None
        
        await self._cancel_task(self.frame_timer)
        await self._cancel_task(self.frame_timer_rtsp)
        await self._cancel_task(getattr(self, 'frame_timer_video', None))
    
    async def _cancel_task(self, task):
        """Cancel task safely"""
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
    
    def get_current_frame(self):
        """Get current frame for tracking"""
        return self.current_frame
    
    def get_current_rtsp_frame(self):
        """Get current RTSP frame for tracking"""
        return getattr(self, 'current_rtsp_frame', None)
    
    def _debug_fps_values(self, settings):
        """Debug method to show all FPS values from camera"""
        try:
            logger.info("=== DEBUG FPS VALUES ===")
            
            if "frame_rate" in settings:
                logger.info(f"AcquisitionFrameRate: {settings['frame_rate']}")
            
            if "fps_max" in settings:
                logger.info(f"ResultingFrameRate: {settings['fps_max']}")
            
            logger.info(f"Current used FPS: {self.basler_real_fps}")
            logger.info("========================")
            
        except Exception as e:
            logger.error(f"Debug FPS failed: {str(e)}")
    
    def debug_tracking_data_patterns(self, tracking_manager, source_name):
        """Debug method to analyze tracking data for patterns that indicate issues"""
        pass 
