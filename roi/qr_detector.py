"""
QR Code Detection Module
Handles QR code detection using zxingcpp library with proper bounding box calculation
"""
import logging
import numpy as np
import zxingcpp

logger = logging.getLogger(__name__)


class QRDetector:
    """QR code detection utility class"""
    
    def __init__(self):
        """Initialize QR detector"""
        self.last_detection_count = 0
    
    def detect_qr_codes(self, frame, check_duplicates=True, existing_centers=None):
        """
        Detect QR codes in the given frame with roi_manager logic applied
        
        Args:
            frame (numpy.ndarray): Input image frame
            check_duplicates (bool): Whether to check for duplicates (default True)
            existing_centers (list): List of existing (center_x, center_y) for duplicate checking
            
        Returns:
            list: List of QR code data dictionaries with keys:
                  - 'text': QR code text content
                  - 'x': Bounding box x coordinate
                  - 'y': Bounding box y coordinate  
                  - 'width': Bounding box width
                  - 'height': Bounding box height
                  - 'center_x': QR code center x coordinate
                  - 'center_y': QR code center y coordinate
                  - 'points': List of 4 corner points [(x1,y1), (x2,y2), (x3,y3), (x4,y4)]
        """
        qr_results = []
        detected_qr_codes = []  # Track centers to avoid duplicates within this detection
        
        if existing_centers is None:
            existing_centers = []
        
        try:
            if frame is None or not isinstance(frame, np.ndarray):
                logger.warning("Invalid frame provided for QR detection")
                return qr_results
            
            # Detect QR codes using zxingcpp
            results = zxingcpp.read_barcodes(frame)
            
            for result in results:
                if not hasattr(result, 'position') or not result.position:
                    continue
                
                try:
                    # Extract QR position data
                    position = result.position
                    
                    # Get corner points (roi_manager format)
                    points = [
                        (round(position.top_left.x), round(position.top_left.y)),
                        (round(position.top_right.x), round(position.top_right.y)),
                        (round(position.bottom_right.x), round(position.bottom_right.y)),
                        (round(position.bottom_left.x), round(position.bottom_left.y))
                    ]
                    
                    # Calculate center point (roi_manager logic)
                    center_x = round(sum(pt[0] for pt in points) / 4)
                    center_y = round(sum(pt[1] for pt in points) / 4)
                    
                    # Check for duplicates with 100px threshold (roi_manager logic)
                    if check_duplicates:
                        # Check against existing centers
                        is_duplicate_existing = any(
                            abs(center_x - cx) < 100 and abs(center_y - cy) < 100
                            for cx, cy in existing_centers
                        )
                        
                        # Check against QR codes detected in this session
                        is_duplicate_internal = any(
                            abs(center_x - cx) < 100 and abs(center_y - cy) < 100
                            for cx, cy in detected_qr_codes
                        )
                        
                        if is_duplicate_existing or is_duplicate_internal:
                            logger.info(f"QR at ({center_x}, {center_y}) is duplicate, skipping")
                            continue
                    
                    # Add to detected QR codes list
                    detected_qr_codes.append((center_x, center_y))
                    
                    # Calculate ROI coordinates with rounding (roi_manager logic)
                    x_min = round(min(pt[0] for pt in points))
                    y_min = round(min(pt[1] for pt in points))
                    x_max = round(max(pt[0] for pt in points))
                    y_max = round(max(pt[1] for pt in points))
                    
                    # Ensure even dimensions for ROI (roi_manager logic)
                    width = x_max - x_min
                    height = y_max - y_min
                    if width % 2 != 0:
                        x_max += 1
                        width = x_max - x_min
                    if height % 2 != 0:
                        y_max += 1
                        height = y_max - y_min
                    
                    # Validate bounding box (enhanced validation)
                    if width <= 0 or height <= 0:
                        logger.warning(f"Invalid QR bounding box: width={width}, height={height}")
                        continue
                    
                    # Frame bounds validation (prevent oversized ROI)
                    frame_height, frame_width = frame.shape[:2]
                    if x_min < 0 or y_min < 0 or x_max > frame_width or y_max > frame_height:
                        logger.warning(f"QR bounding box out of frame bounds: ({x_min},{y_min}) to ({x_max},{y_max})")
                        # Clamp to frame bounds
                        x_min = max(0, x_min)
                        y_min = max(0, y_min)
                        x_max = min(frame_width, x_max)
                        y_max = min(frame_height, y_max)
                        width = x_max - x_min
                        height = y_max - y_min
                        
                        # Recheck after clamping
                        if width <= 10 or height <= 10:  # Minimum size threshold
                            logger.warning(f"QR too small after clamping: {width}x{height}")
                            continue
                    
                    # Size validation (prevent oversized ROI like roi_manager)
                    max_reasonable_size = min(frame_width, frame_height) // 2
                    if width > max_reasonable_size or height > max_reasonable_size:
                        logger.warning(f"QR ROI too large: {width}x{height}, max allowed: {max_reasonable_size}")
                        continue
                    
                    # Get QR text content
                    text = result.text if hasattr(result, 'text') else 'QR Code'
                    
                    # Create QR data structure (roi_manager compatible)
                    qr_data = {
                        'text': text,
                        'x': x_min,
                        'y': y_min,
                        'width': width,
                        'height': height,
                        'center_x': center_x,
                        'center_y': center_y,
                        'points': points
                    }
                    
                    qr_results.append(qr_data)
                    logger.debug(f"Valid QR detected: {text} at ({center_x},{center_y}), size: {width}x{height}")
                    
                except Exception as e:
                    logger.error(f"Error processing QR position data: {e}")
                    continue
            
            self.last_detection_count = len(qr_results)
            logger.info(f"Detected {len(qr_results)} valid QR codes (roi_manager logic applied)")
            
        except Exception as e:
            logger.error(f"Error in QR detection: {e}")
        
        return qr_results
    
    def detect_qr_codes_for_roi_manager(self, frame, existing_centers=None):
        """
        Detect QR codes in format compatible with roi_manager
        
        Args:
            frame (numpy.ndarray): Input image frame
            existing_centers (list): List of existing (center_x, center_y) for duplicate checking
            
        Returns:
            list: List of tuples in format (text, points) where:
                  - text: QR code text content
                  - points: List of 4 corner points as tuples
        """
        roi_manager_results = []
        
        try:
            # Use enhanced detection with roi_manager logic
            qr_results = self.detect_qr_codes(
                frame, 
                check_duplicates=True, 
                existing_centers=existing_centers
            )
            
            for qr_data in qr_results:
                text = qr_data['text']
                points = qr_data['points']
                roi_manager_results.append((text, points))
            
        except Exception as e:
            logger.error(f"Error converting QR results for roi_manager: {e}")
        
        return roi_manager_results
    
    def filter_duplicate_qr_codes(self, qr_results, existing_centers=None, threshold=100):
        """
        Filter out duplicate QR codes based on center point proximity
        
        Args:
            qr_results (list): List of QR detection results
            existing_centers (list): List of existing (x, y) center points
            threshold (int): Distance threshold for duplicate detection
            
        Returns:
            list: Filtered QR results without duplicates
        """
        if existing_centers is None:
            existing_centers = []
        
        filtered_results = []
        new_centers = list(existing_centers)
        
        for qr_data in qr_results:
            center_x = qr_data['center_x']
            center_y = qr_data['center_y']
            
            # Check for duplicates
            is_duplicate = any(
                abs(center_x - cx) < threshold and abs(center_y - cy) < threshold
                for cx, cy in new_centers
            )
            
            if not is_duplicate:
                filtered_results.append(qr_data)
                new_centers.append((center_x, center_y))
        
        return filtered_results
    
    def get_detection_count(self):
        """Get the count of QR codes from the last detection"""
        return self.last_detection_count
