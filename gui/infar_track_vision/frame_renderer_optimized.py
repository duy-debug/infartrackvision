import time
import cv2
import logging
from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QGraphicsPixmapItem

logger = logging.getLogger(__name__)


class FrameRendererOptimized(QObject):
    """Tách riêng frame rendering logic"""
    
    def __init__(self, ui):
        super().__init__()
        self.ui = ui
        
        # Simple RTSP FPS tracking
        self.rtsp_frame_count = 0
        self.rtsp_last_fps_time = time.time()
        self.rtsp_fps = 0
        
        # Rendering optimization
        self._last_render_time = 0
        self._render_skip_threshold = 0.016
        self._frame_drop_counter = 0
        self._last_rtsp_render_time = 0
        self._rtsp_target_fps = 50
        
        # Cache
        self._cached_pixmap_size = None
        self._rtsp_cached_size = None
        self.first_render = True
        self.rtsp_first_render = True  # For RTSP optimization like original
        
        # Graphics items
        self.pixmap_item1 = QGraphicsPixmapItem()
        self.pixmap_item2 = None
        
        # Enhanced performance optimization like original
        self._frame_buffer_pool = []  # Pool of reusable frame buffers
        self._max_buffer_pool_size = 10
    
    def render_basler_frame(self, frame, tracking_overlay=None):
        """Render Basler frame - ultra-fast with minimal overhead"""
        current_time = time.time()
        
        # More aggressive render throttling during tracking for better performance
        time_since_last_render = current_time - self._last_render_time
        render_threshold = 0.050 if tracking_overlay else 0.025  # 20 FPS during tracking, 40 FPS normal
        if time_since_last_render < render_threshold:
            return  # Skip rendering to maintain frame capture performance
        
        self._last_render_time = current_time
        
        if frame is None:
            return
            
        try:
            display_frame = self._prepare_display_frame(frame, tracking_overlay)
            h, w, c = display_frame.shape
            
            # Debug frame info
            if tracking_overlay:
                if not hasattr(self, '_last_render_debug_time'):
                    self._last_render_debug_time = 0
                if current_time - self._last_render_debug_time > 2.0:
                    self._last_render_debug_time = current_time
            
            # Optimized color conversion - minimal operations
            if c == 3:
                if display_frame is frame:
                    rgb_frame = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                else:
                    cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB, display_frame)
                    rgb_frame = display_frame
            else:
                rgb_frame = display_frame
            
            self._render_qimage_optimized(rgb_frame, w, h, c)
            
            # Debug render success
        except Exception as e:
            pass
    
    def render_rtsp_frame(self, frame, tracking_overlay=None):
        """Render RTSP frame with optional tracking overlay"""
        current_time = time.time()
        
        # Count every frame for accurate FPS
        self.rtsp_frame_count += 1
        
        # Update FPS every 1 second
        if current_time - self.rtsp_last_fps_time >= 1.0:
            elapsed = current_time - self.rtsp_last_fps_time
            self.rtsp_fps = self.rtsp_frame_count / elapsed
            self.rtsp_frame_count = 0
            self.rtsp_last_fps_time = current_time
        
        # Render throttling for performance
        time_since_last_render = current_time - self._last_rtsp_render_time
        min_render_interval = 1.0 / self._rtsp_target_fps
        if time_since_last_render < min_render_interval:
            return
        
        self._last_rtsp_render_time = current_time
        
        if frame is None:
            return
            
        try:
            # Prepare frame with tracking overlay if provided
            if tracking_overlay:
                display_frame = self._prepare_display_frame(frame, tracking_overlay)
            else:
                display_frame = frame
                
            h, w, c = display_frame.shape
            
            if c == 3:
                if display_frame is frame:
                    display_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                else:
                    cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB, display_frame)
            
            bytes_per_line = c * w
            qimg = QImage(display_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
            
            if self.pixmap_item2 is None:
                self.pixmap_item2 = QGraphicsPixmapItem()
                self.ui.scene2.addItem(self.pixmap_item2)
            
            self.pixmap_item2.setPixmap(QPixmap.fromImage(qimg))
            
            if not hasattr(self, '_rtsp_cached_size') or self._rtsp_cached_size != (w, h):
                self.ui.graphicsView_2.setSceneRect(0, 0, w, h)
                self.ui.graphicsView_2.fitInView(0, 0, w, h, Qt.KeepAspectRatio)
                self._rtsp_cached_size = (w, h)
                
        except Exception:
            pass
    
    def _prepare_display_frame(self, frame, tracking_overlay):
        """Prepare frame with tracking overlay - ultra-optimized for tracking performance"""
        if tracking_overlay is None:
            return frame  # No copy needed when not tracking
        
        # Use buffer pool to avoid repeated allocations like original
        if self._frame_buffer_pool:
            display_frame = self._frame_buffer_pool.pop()
            if display_frame.shape != frame.shape:
                display_frame = frame.copy()  # Fallback if shape mismatch
            else:
                display_frame[:] = frame  # Fast copy into existing buffer
        else:
            display_frame = frame.copy()
        
        try:
            tracking_data, roi_rects = tracking_overlay
            
            # Debug logging for tracking overlay
            if not hasattr(self, '_last_frame_debug_time'):
                self._last_frame_debug_time = 0
            current_time = time.time()
            if current_time - self._last_frame_debug_time > 2.0:  # Debug every 2 seconds
                valid_data_count = 0
                if tracking_data:
                    for i, data in enumerate(tracking_data):
                        if data and data[0] is not None:
                            valid_data_count += 1
                self._last_frame_debug_time = current_time
            
            # Pre-defined colors for performance
            default_colors = [
                (0, 255, 0), (255, 0, 0), (0, 0, 255), (0, 255, 255),
                (255, 0, 255), (255, 128, 0), (128, 0, 255), (0, 128, 128)
            ]
            
            # Optimized loop - minimal operations during tracking
            for i, rect in enumerate(roi_rects):
                if not rect:
                    continue
                    
                box = self._extract_box_coordinates(rect)
                if not box:
                    continue
                
                # Check if we have valid tracking data for this ROI
                valid_tracking_data = (i < len(tracking_data) and 
                                     tracking_data[i] and 
                                     tracking_data[i][0] is not None and 
                                     tracking_data[i][1] is not None)
                
                # Apply tracking offset with error handling
                if valid_tracking_data:
                    original_box = box
                    box = self._apply_tracking_offset(box, tracking_data[i])
                
                # Fast drawing operations
                color = default_colors[i % len(default_colors)]
                
                # DEBUG: Check bounds and pixel values
                if current_time - self._last_frame_debug_time > 1.9:
                    frame_h, frame_w = display_frame.shape[:2]
                    box_in_bounds = (0 <= box[0] < frame_w and 0 <= box[1] < frame_h and 
                                   0 <= box[2] < frame_w and 0 <= box[3] < frame_h)
                    
                    pixel_before = display_frame[box[1], box[0]].copy() if box[1] < frame_h and box[0] < frame_w else "out_of_bounds"
                
                cv2.rectangle(display_frame, (box[0], box[1]), (box[2], box[3]), color, 2)
                
                # Debug rectangle drawing
                if current_time - self._last_frame_debug_time > 1.9:  # Show once per debug cycle
                    frame_h, frame_w = display_frame.shape[:2]
                    pixel_after = display_frame[box[1], box[0]].copy() if box[1] < frame_h and box[0] < frame_w else "out_of_bounds"
                
                # Only draw label if rect has label info - avoid string operations during tracking
                if isinstance(rect, (tuple, list)) and len(rect) > 2 and rect[2]:
                    label = str(rect[2])
                    cv2.putText(display_frame, label, 
                              (box[0], box[1] - 10 if box[1] > 20 else box[1] + 20),
                              cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
                
                # Draw tracking point with minimal computation
                if valid_tracking_data and len(tracking_data[i]) >= 2:
                    try:
                        x, y = int(float(tracking_data[i][0])), int(float(tracking_data[i][1]))
                        cv2.circle(display_frame, (x, y), 3, (0, 0, 255), -1)
                    except (ValueError, IndexError) as e:
                        logger.debug(f"Could not draw tracking point for ROI {i}: {e}")
                        
        except Exception as e:
            logger.error(f"Error in _prepare_display_frame: {e}")
        
        # Return buffer to pool for reuse like original
        if len(self._frame_buffer_pool) < self._max_buffer_pool_size and display_frame is not frame:
            self._frame_buffer_pool.append(display_frame)
        
        return display_frame
    
    def _extract_box_coordinates(self, rect):
        """Extract box coordinates from rect"""
        if isinstance(rect, (tuple, list)):
            if len(rect) >= 2 and isinstance(rect[1], (tuple, list)) and len(rect[1]) == 4:
                return rect[1]
            elif len(rect) == 4 and all(isinstance(x, (int, float)) for x in rect):
                return rect
        return None
    
    def _apply_tracking_offset(self, box, tracking_data):
        """Apply tracking location to box (centered at found_x/found_y)."""
        try:
            cx = float(tracking_data[0])
            cy = float(tracking_data[1])
            w = float(box[2] - box[0])
            h = float(box[3] - box[1])

            x1 = cx - (w / 2.0)
            y1 = cy - (h / 2.0)
            x2 = x1 + w
            y2 = y1 + h
            return (int(round(x1)), int(round(y1)), int(round(x2)), int(round(y2)))
        except:
            return box
    
    def _render_qimage_optimized(self, frame, w, h, c):
        """Optimized QImage rendering"""
        bytes_per_line = c * w
        qimg = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        
        try:
            pixmap = QPixmap.fromImage(qimg)
            self.pixmap_item1.setPixmap(pixmap)
            
            # Always update scene rect when frame size changes to handle ROI adjustments
            if not hasattr(self, '_cached_pixmap_size') or self._cached_pixmap_size != (w, h):
                self._cached_pixmap_size = (w, h)
                self.ui.graphicsView_1.setSceneRect(pixmap.rect())
                self.ui.graphicsView_1.fitInView(pixmap.rect(), Qt.KeepAspectRatio)
                self.first_render = False
        except Exception:
            pixmap = QPixmap.fromImage(qimg)
            self.pixmap_item1.setPixmap(pixmap)
    
    def force_refresh_graphics_view(self):
        """Force refresh graphics view - useful after ROI changes"""
        self.first_render = True
        self._cached_pixmap_size = None
        if hasattr(self, '_rtsp_cached_size'):
            self._rtsp_cached_size = None
        logger.info("Graphics view forced refresh")

    def get_rtsp_fps(self):
        """Get RTSP FPS only - Basler FPS comes from camera manager"""
        return self.rtsp_fps
