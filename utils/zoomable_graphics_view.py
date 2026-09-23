from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QGraphicsRectItem
from PySide6.QtCore import Qt, QEvent, Signal, QRectF, QTimer, QPointF
from PySide6.QtGui import QTouchEvent, QPen, QBrush, QColor
import math

class ZoomableGraphicsView(QGraphicsView):
    # Signal emitted when ROI is selected (x, y, width, height in scene coordinates)
    roi_selected = Signal(float, float, float, float)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        # Don't create scene here - let graphics_view_manager handle it
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setDragMode(QGraphicsView.NoDrag)  # Disable default drag, use custom
        self.setCursor(Qt.OpenHandCursor)
        self._zoom_level = 0
        self._zoom_factor = 1.25
        self._fit_on_resize = True  # Chỉ fit lần đầu
        
        # Enable touch events
        self.setAttribute(Qt.WA_AcceptTouchEvents, True)
        self.viewport().setAttribute(Qt.WA_AcceptTouchEvents, True)
        
        # Touch state tracking
        self._touch_zoom_active = False
        self._touch_pan_active = False
        self._initial_touch_distance = 0
        self._initial_zoom_level = 0
        self._touch_start_time = 0
        self._touch_center_point = QPointF()
        self._last_touch_center = QPointF()
        
        # Enhanced gesture detection
        self._gesture_threshold = 10  # pixels
        self._long_press_threshold = 500  # milliseconds
        self._double_tap_threshold = 300  # milliseconds
        self._last_tap_time = 0
        self._tap_count = 0
        
        # Mouse dragging state
        self._last_pan_point = None
        self._is_panning = False
        
        # Timer for gesture detection
        self._gesture_timer = QTimer()
        self._gesture_timer.setSingleShot(True)
        self._gesture_timer.timeout.connect(self._on_gesture_timeout)
        
        # ROI selection mode
        self._roi_selection_mode = False
        self._roi_start_point = None
        self._roi_current_rect = None
        self._is_selecting_roi = False

    def wheelEvent(self, event):
        if self.sceneRect().isNull():
            return super().wheelEvent(event)
        if event.angleDelta().y() > 0:
            zoom_factor = self._zoom_factor
            self._zoom_level += 1
        else:
            zoom_factor = 1 / self._zoom_factor
            self._zoom_level -= 1
        self.scale(zoom_factor, zoom_factor)
        self._fit_on_resize = False

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Chỉ fit khi chưa zoom và chỉ fit một lần duy nhất đến khi người dùng zoom
        if self._zoom_level == 0 and self._fit_on_resize:
            self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

    def resetZoom(self):
        """Reset zoom về mặc định và fit lại scene."""
        self.resetTransform()
        self._zoom_level = 0
        self._fit_on_resize = True
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)
    
    def set_roi_selection_mode(self, enabled):
        """Enable/disable ROI selection mode. When enabled, drag to select ROI instead of pan."""
        self._roi_selection_mode = enabled
        if enabled:
            self.setCursor(Qt.CrossCursor)
        else:
            self.setCursor(Qt.OpenHandCursor)
            # Only clear if we're actually disabling (don't reset _is_selecting_roi during active selection)
            if not self._is_selecting_roi:
                self._clear_roi_selection()
    
    def is_roi_selection_mode(self):
        """Check if ROI selection mode is active."""
        return self._roi_selection_mode
    
    def _clear_roi_selection(self):
        """Clear current ROI selection rectangle."""
        if self._roi_current_rect:
            self.scene().removeItem(self._roi_current_rect)
            self._roi_current_rect = None
        self._roi_start_point = None
        self._is_selecting_roi = False
    
    def clear_all_roi_rectangles(self):
        """Clear all ROI rectangles from scene"""
        try:
            if self.scene():
                # Find and remove all ROI rectangles
                for item in self.scene().items():
                    if isinstance(item, QGraphicsRectItem) and item.zValue() >= 1000:
                        self.scene().removeItem(item)
        except Exception as e:
            pass
    
    def add_roi_rectangle(self, x, y, width, height, color=None):
        """Add ROI rectangle directly to scene (for external use like QR detection)"""
        try:
            if not self.scene():
                return None
            
            
            # Create rectangle
            rect = QRectF(x, y, width, height)
            rect_item = QGraphicsRectItem(rect)
            
            # Set styling
            if color is None:
                color = QColor(255, 0, 0)  # Default red
                
            pen = QPen(color)
            pen.setWidth(2)
            pen.setStyle(Qt.SolidLine)
            rect_item.setPen(pen)
            
            # Semi-transparent fill
            brush = QBrush(QColor(color.red(), color.green(), color.blue(), 50))
            rect_item.setBrush(brush)
            
            # Set z-value to appear on top
            rect_item.setZValue(1000)
            
            # Add to scene
            self.scene().addItem(rect_item)
            
            return rect_item
            
        except Exception as e:
            return None
    
    def event(self, event):
        """Handle touch events for enhanced mobile/touch screen support."""
        if event.type() == QEvent.TouchBegin:
            return self._handleTouchBegin(event)
        elif event.type() == QEvent.TouchUpdate:
            return self._handleTouchUpdate(event)
        elif event.type() == QEvent.TouchEnd:
            return self._handleTouchEnd(event)
        elif event.type() == QEvent.TouchCancel:
            return self._handleTouchCancel(event)
        
        return super().event(event)
    
    def _handleTouchBegin(self, event):
        """Handle touch begin event with enhanced gesture detection."""
        touch_points = event.touchPoints()
        current_time = event.timestamp()
        
        if len(touch_points) == 1:
            # Single touch - potential pan, tap, or ROI selection
            touch_point = touch_points[0]
            self._touch_start_time = current_time
            
            # Calculate center point for single touch
            self._touch_center_point = touch_point.pos()
            self._last_touch_center = self._touch_center_point
            
            # Check for double tap
            if current_time - self._last_tap_time < self._double_tap_threshold:
                self._tap_count += 1
                if self._tap_count == 2:
                    # Double tap detected - reset zoom
                    self._handleDoubleTap()
                    self._tap_count = 0
                    event.accept()
                    return True
            else:
                self._tap_count = 1
                
            self._last_tap_time = current_time
            
            # Start gesture timer for long press detection
            self._gesture_timer.start(self._long_press_threshold)
            
            if self._roi_selection_mode:
                # Handle touch ROI selection
                scene_pos = self.mapToScene(touch_point.pos().toPoint())
                self._roi_start_point = scene_pos
                self._is_selecting_roi = True
                
                # Clear any existing selection
                if self._roi_current_rect:
                    self.scene().removeItem(self._roi_current_rect)
                    self._roi_current_rect = None
                    
                event.accept()
                return True
            else:
                # Prepare for potential panning
                self._touch_pan_active = True
                
        elif len(touch_points) == 2:
            # Two finger zoom/pan
            self._touch_zoom_active = True
            self._touch_pan_active = False
            self._initial_touch_distance = self._getTouchDistance(touch_points)
            self._initial_zoom_level = self._zoom_level
            self._touch_center_point = self._getTouchCenter(touch_points)
            self._last_touch_center = self._touch_center_point
            self._fit_on_resize = False
            
            # Stop gesture timer
            self._gesture_timer.stop()
            
            event.accept()
            return True
        
        # Multiple touches (>2) - not supported, cancel all gestures
        self._cancelAllTouchGestures()
        return super().event(event)
    
    def _handleTouchUpdate(self, event):
        """Handle touch update event with enhanced gesture support."""
        touch_points = event.touchPoints()
        
        if len(touch_points) == 1 and (self._touch_pan_active or self._is_selecting_roi):
            # Single touch pan or ROI selection
            touch_point = touch_points[0]
            current_pos = touch_point.pos()
            
            # Check if we've moved enough to start gesture
            movement_distance = self._getDistance(current_pos, self._touch_center_point)
            
            if movement_distance > self._gesture_threshold:
                # Stop gesture timer (no longer a tap)
                self._gesture_timer.stop()
                
                if self._is_selecting_roi and self._roi_start_point is not None:
                    # Update ROI selection
                    self._updateTouchROISelection(current_pos)
                elif self._touch_pan_active and not self._roi_selection_mode:
                    # Handle touch panning
                    self._handleTouchPanning(current_pos)
                    
            event.accept()
            return True
            
        elif len(touch_points) == 2 and self._touch_zoom_active:
            # Two finger pinch to zoom with enhanced smoothness
            current_distance = self._getTouchDistance(touch_points)
            current_center = self._getTouchCenter(touch_points)
            
            if self._initial_touch_distance > 0:
                # Calculate scale factor
                scale_factor = current_distance / self._initial_touch_distance
                
                # Apply zoom with center point preservation
                if abs(scale_factor - 1.0) > 0.05:  # Threshold to prevent tiny movements
                    # Set transform anchor to touch center
                    scene_center = self.mapToScene(current_center.toPoint())
                    self.setTransformationAnchor(QGraphicsView.NoAnchor)
                    
                    # Calculate zoom difference and apply smoothly
                    zoom_change = scale_factor / (current_distance / self._initial_touch_distance if hasattr(self, '_last_scale_factor') else 1.0)
                    if hasattr(self, '_last_scale_factor'):
                        zoom_change = scale_factor / self._last_scale_factor
                    else:
                        zoom_change = scale_factor
                        
                    if abs(zoom_change - 1.0) > 0.02:  # Minimum change threshold
                        # Apply zoom
                        if zoom_change > 1.0:
                            zoom_factor = min(zoom_change, 1.2)  # Limit max zoom per update
                        else:
                            zoom_factor = max(zoom_change, 0.8)   # Limit max zoom per update
                            
                        self.scale(zoom_factor, zoom_factor)
                        
                        # Update zoom level tracking
                        if zoom_factor > 1.0:
                            self._zoom_level += 1
                        else:
                            self._zoom_level -= 1
                    
                    self._last_scale_factor = scale_factor
                    
                    # Reset transformation anchor
                    self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
            
            # Handle two-finger panning (translate gesture)
            center_movement = current_center - self._last_touch_center
            if self._getDistance(current_center, self._last_touch_center) > 5:  # Threshold
                # Apply panning
                self.horizontalScrollBar().setValue(
                    self.horizontalScrollBar().value() - int(center_movement.x())
                )
                self.verticalScrollBar().setValue(
                    self.verticalScrollBar().value() - int(center_movement.y())
                )
                self._last_touch_center = current_center
            
            event.accept()
            return True
        
        # Unsupported gesture or no active touch
        return super().event(event)
    
    def _handleTouchEnd(self, event):
        """Handle touch end event with gesture completion."""
        touch_points = event.touchPoints()
        
        # Stop gesture timer
        self._gesture_timer.stop()
        
        if self._is_selecting_roi and self._roi_start_point is not None:
            # Complete ROI selection
            if hasattr(self, '_touch_end_pos'):
                scene_pos = self.mapToScene(self._touch_end_pos.toPoint())
            else:
                # Use last known position
                scene_pos = self._roi_start_point
                
            rect = QRectF(self._roi_start_point, scene_pos).normalized()
            
            # Only emit if rectangle has meaningful size
            if rect.width() > 10 and rect.height() > 10:
                self.roi_selected.emit(rect.x(), rect.y(), rect.width(), rect.height())
                # Keep rectangle visible
                self._roi_current_rect = None
            else:
                # Remove small rectangle
                if self._roi_current_rect:
                    self.scene().removeItem(self._roi_current_rect)
                    self._roi_current_rect = None
            
            # Clear selection state
            self._is_selecting_roi = False
            self._roi_start_point = None
            
        # Reset touch states
        if self._touch_zoom_active:
            self._touch_zoom_active = False
            self._initial_touch_distance = 0
            if hasattr(self, '_last_scale_factor'):
                delattr(self, '_last_scale_factor')
                
        if self._touch_pan_active:
            self._touch_pan_active = False
            
        # Clear touch data
        self._touch_center_point = QPointF()
        self._last_touch_center = QPointF()
        
        event.accept()
        return True
    
    def _getTouchDistance(self, touch_points):
        """Calculate distance between two touch points."""
        if len(touch_points) < 2:
            return 0
        
        point1 = touch_points[0].pos()
        point2 = touch_points[1].pos()
        
        dx = point2.x() - point1.x()
        dy = point2.y() - point1.y()
        
        return math.sqrt(dx * dx + dy * dy)
    
    def _getTouchCenter(self, touch_points):
        """Calculate center point between multiple touch points."""
        if not touch_points:
            return QPointF()
        
        sum_x = sum(point.pos().x() for point in touch_points)
        sum_y = sum(point.pos().y() for point in touch_points)
        
        return QPointF(sum_x / len(touch_points), sum_y / len(touch_points))
    
    def _getDistance(self, point1, point2):
        """Calculate distance between two QPointF points."""
        dx = point2.x() - point1.x()
        dy = point2.y() - point1.y()
        return math.sqrt(dx * dx + dy * dy)
    
    def _handleTouchCancel(self, event):
        """Handle touch cancel event."""
        self._cancelAllTouchGestures()
        event.accept()
        return True
    
    def _cancelAllTouchGestures(self):
        """Cancel all active touch gestures."""
        self._touch_zoom_active = False
        self._touch_pan_active = False
        self._initial_touch_distance = 0
        self._gesture_timer.stop()
        
        # Cancel ROI selection if active
        if self._is_selecting_roi:
            if self._roi_current_rect:
                self.scene().removeItem(self._roi_current_rect)
                self._roi_current_rect = None
            self._is_selecting_roi = False
            self._roi_start_point = None
    
    def _handleDoubleTap(self):
        """Handle double tap gesture - reset zoom."""
        self.resetZoom()
    
    def _on_gesture_timeout(self):
        """Handle gesture timeout (long press detected)."""
        if self._touch_pan_active and not self._roi_selection_mode:
            # Long press detected - could trigger context menu or special action
            # For now, just prevent accidental panning
            pass
    
    def _updateTouchROISelection(self, current_pos):
        """Update ROI selection rectangle for touch input."""
        if self._roi_start_point is None:
            return
            
        # Store position for touch end handling
        self._touch_end_pos = current_pos
        
        # Convert to scene coordinates
        current_scene_pos = self.mapToScene(current_pos.toPoint())
        
        # Create rectangle from start to current point
        rect = QRectF(self._roi_start_point, current_scene_pos).normalized()
        
        # Remove previous rectangle if exists
        if self._roi_current_rect:
            self.scene().removeItem(self._roi_current_rect)
            self._roi_current_rect = None
        
        # Only draw if rectangle has meaningful size
        if rect.width() > 5 and rect.height() > 5:
            # Create new selection rectangle
            self._roi_current_rect = QGraphicsRectItem(rect)
            
            # Set pen (outline) - solid red line
            pen = QPen(QColor(255, 0, 0))
            pen.setWidth(3)  # Slightly thicker for touch
            pen.setStyle(Qt.SolidLine)
            self._roi_current_rect.setPen(pen)
            
            # Set brush (fill) - semi-transparent red
            brush = QBrush(QColor(255, 0, 0, 60))  # More visible for touch
            self._roi_current_rect.setBrush(brush)
            
            # Set z-value to appear on top
            self._roi_current_rect.setZValue(1000)
            
            # Add to scene
            if self.scene():
                self.scene().addItem(self._roi_current_rect)
    
    def _handleTouchPanning(self, current_pos):
        """Handle touch-based panning."""
        if self._last_touch_center.isNull():
            self._last_touch_center = current_pos
            return
            
        # Calculate movement delta
        delta = current_pos - self._last_touch_center
        
        # Apply panning with touch sensitivity
        touch_sensitivity = 1.2  # Make touch panning slightly more sensitive
        
        self.horizontalScrollBar().setValue(
            self.horizontalScrollBar().value() - int(delta.x() * touch_sensitivity)
        )
        self.verticalScrollBar().setValue(
            self.verticalScrollBar().value() - int(delta.y() * touch_sensitivity)
        )
        
        # Update last position
        self._last_touch_center = current_pos
    
    def mousePressEvent(self, event):
        """Handle mouse press for panning or ROI selection with enhanced touch compatibility."""
        if event.button() == Qt.LeftButton:
            # Cancel any active touch gestures when mouse is used
            self._cancelAllTouchGestures()
            
            if self._roi_selection_mode:
                # Clear any existing selection first (but preserve state)
                if self._roi_current_rect:
                    self.scene().removeItem(self._roi_current_rect)
                    self._roi_current_rect = None
                
                # Start ROI selection
                scene_pos = self.mapToScene(event.position().toPoint())
                self._roi_start_point = scene_pos
                self._is_selecting_roi = True
                
                # Don't call super() to prevent other mouse handling that might reset our state
                event.accept()
                return
            else:
                # Start panning
                self._last_pan_point = event.position()
                self._is_panning = True
                self.setCursor(Qt.ClosedHandCursor)
        elif event.button() == Qt.RightButton and not self._roi_selection_mode:
            # Right click - potential context menu or reset zoom
            if self._zoom_level != 0:
                self.resetZoom()
                event.accept()
                return
        
        # Only call super if not in ROI selection mode
        super().mousePressEvent(event)
    
    def mouseMoveEvent(self, event):
        """Handle mouse move for panning or ROI selection."""
        if self._is_selecting_roi and self._roi_start_point is not None:
            # Update ROI selection rectangle
            current_point = self.mapToScene(event.position().toPoint())
            
            # Create rectangle from start to current point
            rect = QRectF(self._roi_start_point, current_point).normalized()
            
            # Remove previous rectangle if exists
            if self._roi_current_rect:
                self.scene().removeItem(self._roi_current_rect)
                self._roi_current_rect = None
            
            # Only draw if rectangle has meaningful size
            if rect.width() > 5 and rect.height() > 5:
                # Create new selection rectangle
                self._roi_current_rect = QGraphicsRectItem(rect)
                
                # Set pen (outline) - solid red line
                pen = QPen(QColor(255, 0, 0))  # Solid red
                pen.setWidth(2)
                pen.setStyle(Qt.SolidLine)  # Solid line instead of dash
                self._roi_current_rect.setPen(pen)
                
                # Set brush (fill) - semi-transparent red
                brush = QBrush(QColor(255, 0, 0, 50))  # More visible transparency
                self._roi_current_rect.setBrush(brush)
                
                # Set z-value to appear on top
                self._roi_current_rect.setZValue(1000)  # High z-value to appear on top
                
                # Add to scene
                if self.scene():
                    self.scene().addItem(self._roi_current_rect)
            
            # Don't call super() when we're actively selecting ROI
            event.accept()
            return
            
        elif self._is_panning and self._last_pan_point is not None:
            # Handle panning
            delta = event.position() - self._last_pan_point
            self._last_pan_point = event.position()
            
            # Pan the view
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - int(delta.x())
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - int(delta.y())
            )
        
        # Only call super if not actively selecting ROI
        super().mouseMoveEvent(event)
    
    def mouseReleaseEvent(self, event):
        """Handle mouse release to stop panning or complete ROI selection."""
        if event.button() == Qt.LeftButton:
            if self._is_selecting_roi and self._roi_start_point is not None:
                # Complete ROI selection
                current_point = self.mapToScene(event.position().toPoint())
                rect = QRectF(self._roi_start_point, current_point).normalized()
                
                # Only emit if rectangle has meaningful size (at least 10x10 scene units)
                if rect.width() > 10 and rect.height() > 10:
                    # Emit ROI coordinates in scene coordinates
                    self.roi_selected.emit(rect.x(), rect.y(), rect.width(), rect.height())
                    
                    # Keep the rectangle visible by NOT removing it from scene
                    # Set current rect to None so next selection won't remove this one
                    self._roi_current_rect = None
                else:
                    # Rectangle too small, remove it
                    if self._roi_current_rect:
                        self.scene().removeItem(self._roi_current_rect)
                        self._roi_current_rect = None
                
                # Clear selection state
                self._is_selecting_roi = False
                self._roi_start_point = None
                
                # Don't call super() to prevent other handling
                event.accept()
                return
                
            elif self._is_panning:
                # Stop panning
                self._is_panning = False
                self._last_pan_point = None
                if not self._roi_selection_mode:
                    self.setCursor(Qt.OpenHandCursor)
        
        # Only call super if not in ROI selection mode
        super().mouseReleaseEvent(event)
    
    def get_touch_support_info(self):
        """Get information about current touch support status."""
        return {
            'touch_enabled': self.testAttribute(Qt.WA_AcceptTouchEvents),
            'viewport_touch_enabled': self.viewport().testAttribute(Qt.WA_AcceptTouchEvents),
            'zoom_active': self._touch_zoom_active,
            'pan_active': self._touch_pan_active,
            'roi_selection_active': self._is_selecting_roi,
            'current_zoom_level': self._zoom_level,
            'gesture_threshold': self._gesture_threshold
        }
    
    def set_touch_sensitivity(self, zoom_sensitivity=1.0, pan_sensitivity=1.2, gesture_threshold=10):
        """Configure touch sensitivity settings."""
        self._zoom_factor = 1.25 * zoom_sensitivity
        self._gesture_threshold = max(5, int(gesture_threshold))
        # Pan sensitivity is handled in _handleTouchPanning
        
    def enable_enhanced_touch_features(self, enable=True):
        """Enable or disable enhanced touch features."""
        if enable:
            # Enable all touch attributes
            self.setAttribute(Qt.WA_AcceptTouchEvents, True)
            self.viewport().setAttribute(Qt.WA_AcceptTouchEvents, True)
            
            # Set optimal settings for touch
            self.setDragMode(QGraphicsView.NoDrag)  # Use custom touch handling
            self._gesture_threshold = 8  # Smaller threshold for better responsiveness
            
        else:
            # Disable enhanced touch features (fallback to basic)
            self.setAttribute(Qt.WA_AcceptTouchEvents, False)
            self.viewport().setAttribute(Qt.WA_AcceptTouchEvents, False)
            
            # Cancel any active gestures
            self._cancelAllTouchGestures()
    
    def get_zoom_range(self):
        """Get current zoom level range information."""
        return {
            'current_level': self._zoom_level,
            'zoom_factor': self._zoom_factor,
            'can_zoom_in': self._zoom_level < 20,  # Reasonable zoom limit
            'can_zoom_out': self._zoom_level > -10,  # Reasonable zoom limit
            'is_fit_mode': self._fit_on_resize and self._zoom_level == 0
        }
    
    def cleanup_touch_resources(self):
        """Clean up touch-related resources."""
        # Stop all timers
        if hasattr(self, '_gesture_timer'):
            self._gesture_timer.stop()
            
        # Cancel all gestures
        self._cancelAllTouchGestures()
        
        # Clear any temporary graphics items
        if self._roi_current_rect and self.scene():
            self.scene().removeItem(self._roi_current_rect)
            self._roi_current_rect = None