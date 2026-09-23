"""
OpenCV Display Manager
Handles all OpenCV window management, display operations, and user interactions
"""
import cv2
import numpy as np
import logging
from screeninfo import screeninfo

logger = logging.getLogger(__name__)


class OpenCVDisplayManager:
    """Manages OpenCV display operations for ROI selection and QR detection"""
    
    def __init__(self):
        """Initialize OpenCV display manager"""
        self.window_name = None
        self.display_frame = None
        self.scale = 1.0
        self.x_offset = 0
        self.y_offset = 0
    
    def get_screen_dimensions(self):
        """Get screen dimensions for window sizing"""
        try:
            screen = screeninfo.get_monitors()[0]
            screen_width, screen_height = screen.width, screen.height
            window_width = screen_width // 2  # Half screen width
            window_height = screen_height // 2  # Half screen height
            return window_width, window_height
        except Exception as e:
            logger.error(f"Error getting screen dimensions: {e}")
            return 800, 600  # Default fallback
    
    def calculate_display_scale(self, frame, window_width, window_height):
        """Calculate scale ratio to maintain aspect ratio"""
        frame_height, frame_width = frame.shape[:2]
        aspect_ratio = frame_width / frame_height
        window_aspect_ratio = window_width / window_height
        
        if aspect_ratio > window_aspect_ratio:
            scale = window_width / frame_width
            new_width = window_width
            new_height = int(new_width / aspect_ratio)
        else:
            scale = window_height / frame_height
            new_height = window_height
            new_width = int(new_height * aspect_ratio)
        
        return scale, new_width, new_height
    
    def create_display_frame(self, frame, window_width, window_height):
        """Create a display frame with the input frame centered and scaled"""
        try:
            # Calculate scaling
            self.scale, new_width, new_height = self.calculate_display_scale(frame, window_width, window_height)
            
            # Resize image maintaining ratio
            scaled_frame = cv2.resize(frame, (new_width, new_height), interpolation=cv2.INTER_AREA)
            
            # Create black display frame
            self.display_frame = np.zeros((window_height, window_width, 3), dtype=np.uint8)
            
            # Calculate offsets to center the image
            self.x_offset = (window_width - new_width) // 2
            self.y_offset = (window_height - new_height) // 2
            
            # Place resized image in center of frame
            self.display_frame[self.y_offset:self.y_offset + new_height, 
                             self.x_offset:self.x_offset + new_width] = scaled_frame
            
            return self.display_frame
        except Exception as e:
            logger.error(f"Error creating display frame: {e}")
            return frame
    
    def create_window(self, window_name, window_width, window_height):
        """Create OpenCV window with specified dimensions"""
        try:
            self.window_name = window_name
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, window_width, window_height)
            return True
        except Exception as e:
            logger.error(f"Error creating OpenCV window: {e}")
            return False
    
    def show_frame(self, frame=None):
        """Show frame in the OpenCV window"""
        try:
            if frame is not None:
                cv2.imshow(self.window_name, frame)
            elif self.display_frame is not None:
                cv2.imshow(self.window_name, self.display_frame)
            return True
        except Exception as e:
            logger.error(f"Error showing frame: {e}")
            return False
    
    def select_roi_interactive(self, display_frame):
        """Interactive ROI selection on display frame"""
        try:
            roi = cv2.selectROI(self.window_name, display_frame, showCrosshair=True, fromCenter=False)
            return roi
        except Exception as e:
            logger.error(f"Error in ROI selection: {e}")
            return (0, 0, 0, 0)
    
    def convert_roi_to_original_coordinates(self, roi, original_frame_shape):
        """Convert ROI coordinates from scaled display frame back to original frame"""
        try:
            x, y, w, h = roi
            frame_height, frame_width = original_frame_shape[:2]
            
            # Convert coordinates back to original frame
            original_x = int((x - self.x_offset) / self.scale)
            original_y = int((y - self.y_offset) / self.scale)
            original_w = int(w / self.scale)
            original_h = int(h / self.scale)
            
            # Ensure coordinates are within original frame bounds
            original_x = max(0, min(original_x, frame_width - 1))
            original_y = max(0, min(original_y, frame_height - 1))
            original_x_end = max(0, min(original_x + original_w, frame_width))
            original_y_end = max(0, min(original_y + original_h, frame_height))
            
            return original_x, original_y, original_x_end, original_y_end
        except Exception as e:
            logger.error(f"Error converting ROI coordinates: {e}")
            return 0, 0, 0, 0
    
    def draw_roi_rectangle(self, x1, y1, x2, y2, color=(0, 255, 0), thickness=2):
        """Draw ROI rectangle on display frame"""
        try:
            if self.display_frame is not None:
                # Convert original coordinates to display coordinates
                scaled_x1 = int(x1 * self.scale) + self.x_offset
                scaled_y1 = int(y1 * self.scale) + self.y_offset
                scaled_x2 = int(x2 * self.scale) + self.x_offset
                scaled_y2 = int(y2 * self.scale) + self.y_offset
                
                cv2.rectangle(self.display_frame, (scaled_x1, scaled_y1), (scaled_x2, scaled_y2), color, thickness)
                return True
        except Exception as e:
            logger.error(f"Error drawing ROI rectangle: {e}")
        return False
    
    def draw_qr_polygon(self, points, color=(0, 255, 0), thickness=2):
        """Draw QR code polygon on display frame"""
        try:
            if self.display_frame is not None:
                # Scale points to display coordinates
                scaled_pts = np.array(points) * self.scale
                scaled_pts[:, 0] += self.x_offset
                scaled_pts[:, 1] += self.y_offset
                scaled_pts = scaled_pts.astype(int)
                
                # Draw polygon connecting points
                for i in range(4):
                    cv2.line(self.display_frame,
                             (scaled_pts[i][0], scaled_pts[i][1]),
                             (scaled_pts[(i + 1) % 4][0], scaled_pts[(i + 1) % 4][1]),
                             color, thickness)
                return True
        except Exception as e:
            logger.error(f"Error drawing QR polygon: {e}")
        return False
    
    def draw_qr_rectangle(self, x_min, y_min, x_max, y_max, color=(0, 255, 0), thickness=2):
        """Draw QR code bounding rectangle on display frame"""
        try:
            if self.display_frame is not None:
                # Convert to display coordinates
                scaled_x_min = int(x_min * self.scale) + self.x_offset
                scaled_y_min = int(y_min * self.scale) + self.y_offset
                scaled_x_max = int(x_max * self.scale) + self.x_offset
                scaled_y_max = int(y_max * self.scale) + self.y_offset
                
                cv2.rectangle(self.display_frame,
                              (scaled_x_min, scaled_y_min),
                              (scaled_x_max, scaled_y_max),
                              color, thickness)
                return True
        except Exception as e:
            logger.error(f"Error drawing QR rectangle: {e}")
        return False
    
    def draw_text(self, text, x, y, color=(0, 255, 0), font_scale=0.5, thickness=2):
        """Draw text on display frame"""
        try:
            if self.display_frame is not None:
                # Convert coordinates to display coordinates if they're in original frame coordinates
                if x < 1.0 and y < 1.0:  # Assume normalized coordinates
                    scaled_x = int(x * self.display_frame.shape[1])
                    scaled_y = int(y * self.display_frame.shape[0])
                else:  # Assume original frame coordinates
                    scaled_x = int(x * self.scale) + self.x_offset
                    scaled_y = int(y * self.scale) + self.y_offset
                
                cv2.putText(self.display_frame, text, (scaled_x, scaled_y),
                           cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness)
                return True
        except Exception as e:
            logger.error(f"Error drawing text: {e}")
        return False
    
    def draw_info_text(self, text, position=(10, 30), color=(0, 255, 0), font_scale=0.7, thickness=2):
        """Draw information text at specified position on display frame"""
        try:
            if self.display_frame is not None:
                cv2.putText(self.display_frame, text, position,
                           cv2.FONT_HERSHEY_SIMPLEX, font_scale, color, thickness)
                return True
        except Exception as e:
            logger.error(f"Error drawing info text: {e}")
        return False
    
    def wait_for_key(self, timeout=0):
        """Wait for key press"""
        try:
            return cv2.waitKey(timeout)
        except Exception as e:
            logger.error(f"Error waiting for key: {e}")
            return -1
    
    def close_windows(self):
        """Close all OpenCV windows"""
        try:
            cv2.destroyAllWindows()
            self.window_name = None
            self.display_frame = None
            logger.info("OpenCV windows closed successfully")
        except Exception as e:
            logger.error(f"Error closing OpenCV windows: {e}")
    
    def cleanup(self):
        """Cleanup OpenCV display manager resources"""
        try:
            self.close_windows()
            self.scale = 1.0
            self.x_offset = 0
            self.y_offset = 0
            logger.info("OpenCV display manager cleaned up")
        except Exception as e:
            logger.error(f"Error during OpenCV cleanup: {e}")
