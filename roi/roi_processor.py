"""
ROI Processing Module
Handles ROI coordinate processing, validation, duplicate detection, and template extraction
"""
import logging
import numpy as np
import cv2

logger = logging.getLogger(__name__)


class ROIProcessor:
    """ROI processing utility class for coordinate validation and template extraction"""
    
    def __init__(self, allow_duplicates=True):
        """
        Initialize ROI processor
        
        Args:
            allow_duplicates (bool): If True, allows ROIs at overlapping positions.
                                   If False, prevents duplicate ROIs based on center point proximity.
        """
        self.duplicate_threshold = 100  # pixels
        self.allow_duplicates = allow_duplicates
    
    def process_roi_selection(self, roi_data, frame, source_id=None, existing_rois=None):
        """
        Process ROI selection data from graphics view
        
        Args:
            roi_data (dict): ROI data with keys {x, y, width, height}
            frame (numpy.ndarray): Original frame for template extraction
            source_id (str): Source identifier
            existing_rois (list): List of existing ROI data for duplicate checking
            
        Returns:
            dict or None: Processed ROI data ready for roi_manager, or None if invalid/duplicate
                         Format: {
                             'template': numpy.ndarray,
                             'rect': tuple (x1, y1, x2, y2),
                             'name': str,
                             'source_id': str,
                             'center_x': int,
                             'center_y': int
                         }
        """
        try:
            if not self._validate_roi_data(roi_data):
                return None
                
            if not self._validate_frame(frame):
                return None
            
            # Extract coordinates
            x = int(roi_data['x'])
            y = int(roi_data['y'])
            width = int(roi_data['width'])
            height = int(roi_data['height'])
            
            # Calculate end coordinates
            x2 = x + width
            y2 = y + height
            
            # Validate and clamp coordinates to frame bounds
            x, y, x2, y2 = self._clamp_coordinates_to_frame(x, y, x2, y2, frame.shape)
            
            # Ensure even dimensions (required by roi_manager)
            x2 = self._ensure_even_width(x, x2)
            y2 = self._ensure_even_height(y, y2)
            
            # Calculate center point for duplicate detection
            center_x = round((x + x2) / 2)
            center_y = round((y + y2) / 2)
            
            # Check for duplicates against existing ROIs (only if not allowing duplicates)
            if not self.allow_duplicates:
                if self._is_duplicate_roi(center_x, center_y, existing_rois):
                    logger.info(f"ROI at ({center_x}, {center_y}) is duplicate, skipping")
                    return None
            else:
                logger.debug(f"Duplicate checking disabled - allowing ROI at ({center_x}, {center_y})")
            
            # Extract and process template
            template = self._extract_template(frame, x, y, x2, y2)
            if template is None:
                return None
            
            # Create rect in roi_manager format (x1, y1, x2, y2)
            rect = (x, y, x2, y2)
            
            # Generate ROI name
            roi_count = len(existing_rois) if existing_rois else 0
            name = f"ROI_{roi_count}"
            
            # Build processed ROI data
            processed_roi = {
                'template': template,
                'rect': rect,
                'name': name,
                'center_x': center_x,
                'center_y': center_y
            }

            meta = None
            if bool(roi_data.get('is_target_fit_qr')) or ('qr_side_mm' in roi_data):
                qr_side_mm = float(roi_data.get('qr_side_mm', 0.0) or 0.0)
                roi_width_px = int(rect[2] - rect[0])
                roi_height_px = int(rect[3] - rect[1])
                sfx = (qr_side_mm / roi_width_px) if (qr_side_mm > 0 and roi_width_px > 0) else 0.0
                sfy = (qr_side_mm / roi_height_px) if (qr_side_mm > 0 and roi_height_px > 0) else 0.0
                meta = {
                    'type': 'targetFitQR',
                    'qr_side_mm': qr_side_mm,
                    'roi_width_px': roi_width_px,
                    'roi_height_px': roi_height_px,
                    'sfx': float(sfx),
                    'sfy': float(sfy),
                }

            if meta is not None:
                processed_roi['meta'] = meta
            
            # Add source_id if provided
            if source_id is not None:
                processed_roi['source_id'] = source_id
            
            logger.info(f"Processed ROI: {name} at ({center_x}, {center_y}), rect: {rect}")
            return processed_roi
            
        except Exception as e:
            logger.error(f"Error processing ROI selection: {e}")
            return None

    def fit_qr_black_border_rect(self, frame, x, y, width, height, min_dark_ratio=0.2):
        """
        Heuristic: fit ROI to the inner black area of a QR target (white border outside, black area inside).

        Returns
        -------
        tuple | None
            (new_x, new_y, new_width, new_height) in image coordinates, or None if fitting fails.
        """
        try:
            if frame is None or not isinstance(frame, np.ndarray):
                return None

            x1 = int(round(float(x)))
            y1 = int(round(float(y)))
            x2 = int(round(float(x) + float(width)))
            y2 = int(round(float(y) + float(height)))
            x1, y1, x2, y2 = self._clamp_coordinates_to_frame(x1, y1, x2, y2, frame.shape)
            if x2 - x1 < 10 or y2 - y1 < 10:
                return None

            roi = frame[y1:y2, x1:x2]
            gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY) if len(roi.shape) == 3 else roi
            gray = cv2.GaussianBlur(gray, (3, 3), 0)

            # Otsu threshold to separate white border and black region.
            _, thr = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            dark = (thr == 0).astype(np.uint8)

            # Column/row dark ratios (robust to QR internal pattern).
            col_ratio = dark.mean(axis=0)
            row_ratio = dark.mean(axis=1)

            cols = np.where(col_ratio >= float(min_dark_ratio))[0]
            rows = np.where(row_ratio >= float(min_dark_ratio))[0]
            if cols.size == 0 or rows.size == 0:
                return None

            left = int(cols[0])
            right = int(cols[-1])
            top = int(rows[0])
            bottom = int(rows[-1])

            # Basic sanity checks: must shrink somewhat and be a meaningful rectangle.
            roi_w = int(x2 - x1)
            roi_h = int(y2 - y1)
            new_w = int(right - left + 1)
            new_h = int(bottom - top + 1)
            if new_w < 10 or new_h < 10:
                return None

            # Prefer fits that are inside the original ROI (white border exists).
            shrink_x = roi_w - new_w
            shrink_y = roi_h - new_h
            if shrink_x < 4 or shrink_y < 4:
                # If we didn't meaningfully shrink, consider this not a QR-with-white-border case.
                return None

            new_x = int(x1 + left)
            new_y = int(y1 + top)

            return (new_x, new_y, new_w, new_h)

        except Exception as e:
            logger.error(f"Error fitting QR black border rect: {e}")
            return None
    
    def process_multiple_roi_selections(self, roi_list, frame, source_id=None, existing_rois=None):
        """
        Process multiple ROI selections in batch
        
        Args:
            roi_list (list): List of ROI data dictionaries
            frame (numpy.ndarray): Original frame for template extraction
            source_id (str): Source identifier
            existing_rois (list): List of existing ROI data for duplicate checking
            
        Returns:
            list: List of processed ROI data ready for roi_manager
        """
        processed_rois = []
        working_existing_rois = list(existing_rois) if existing_rois else []
        
        for roi_data in roi_list:
            processed_roi = self.process_roi_selection(
                roi_data, frame, source_id, working_existing_rois
            )
            
            if processed_roi is not None:
                processed_rois.append(processed_roi)
                # Add to working list to prevent duplicates within the batch (only if not allowing duplicates)
                if not self.allow_duplicates:
                    working_existing_rois.append({
                        'center_x': processed_roi['center_x'],
                        'center_y': processed_roi['center_y']
                    })
        
        return processed_rois
    
    def _validate_roi_data(self, roi_data):
        """Validate ROI data structure"""
        required_keys = ['x', 'y', 'width', 'height']
        
        if not isinstance(roi_data, dict):
            logger.error("ROI data must be a dictionary")
            return False
        
        for key in required_keys:
            if key not in roi_data:
                logger.error(f"Missing required key '{key}' in ROI data")
                return False
            
            if not isinstance(roi_data[key], (int, float)):
                logger.error(f"ROI data '{key}' must be numeric")
                return False
        
        if roi_data['width'] <= 0 or roi_data['height'] <= 0:
            logger.error(f"ROI dimensions must be positive: width={roi_data['width']}, height={roi_data['height']}")
            return False
        
        return True
    
    def _validate_frame(self, frame):
        """Validate frame data"""
        if frame is None:
            logger.error("Frame is None")
            return False
        
        if not isinstance(frame, np.ndarray):
            logger.error("Frame must be numpy array")
            return False
        
        if frame.size == 0:
            logger.error("Frame is empty")
            return False
        
        return True
    
    def _clamp_coordinates_to_frame(self, x1, y1, x2, y2, frame_shape):
        """Clamp coordinates to frame boundaries"""
        frame_height, frame_width = frame_shape[:2]
        
        # Clamp coordinates
        x1 = max(0, min(x1, frame_width - 1))
        y1 = max(0, min(y1, frame_height - 1))
        x2 = max(x1 + 1, min(x2, frame_width))
        y2 = max(y1 + 1, min(y2, frame_height))
        
        return x1, y1, x2, y2
    
    def _ensure_even_width(self, x1, x2):
        """Ensure ROI width is even (roi_manager requirement)"""
        width = x2 - x1
        if width % 2 != 0:
            x2 += 1
        return x2
    
    def _ensure_even_height(self, y1, y2):
        """Ensure ROI height is even (roi_manager requirement)"""
        height = y2 - y1
        if height % 2 != 0:
            y2 += 1
        return y2
    
    def _is_duplicate_roi(self, center_x, center_y, existing_rois):
        """Check if ROI is duplicate based on center point proximity"""
        if not existing_rois:
            return False
        
        for existing_roi in existing_rois:
            # Handle different formats of existing ROI data
            if isinstance(existing_roi, dict):
                if 'center_x' in existing_roi and 'center_y' in existing_roi:
                    ex_center_x = existing_roi['center_x']
                    ex_center_y = existing_roi['center_y']
                elif 'rect' in existing_roi:
                    # Calculate center from rect (x1, y1, x2, y2)
                    rect = existing_roi['rect']
                    ex_center_x = round((rect[0] + rect[2]) / 2)
                    ex_center_y = round((rect[1] + rect[3]) / 2)
                else:
                    continue
            elif isinstance(existing_roi, (tuple, list)) and len(existing_roi) >= 4:
                # Handle roi_manager format (template, rect, name, source_id)
                rect = existing_roi[1]  # rect is at index 1
                ex_center_x = round((rect[0] + rect[2]) / 2)
                ex_center_y = round((rect[1] + rect[3]) / 2)
            else:
                continue
            
            # Check distance
            distance = abs(center_x - ex_center_x) + abs(center_y - ex_center_y)
            if distance < self.duplicate_threshold:
                return True
        
        return False
    
    def _extract_template(self, frame, x1, y1, x2, y2):
        """Extract and process template from frame"""
        try:
            # Extract ROI from frame
            template = frame[y1:y2, x1:x2].copy()
            
            if template.size == 0:
                logger.error(f"Empty template extracted from coordinates ({x1}, {y1}) to ({x2}, {y2})")
                return None
            
            # Apply Gaussian blur (roi_manager standard)
            template = cv2.GaussianBlur(template, (3, 3), 0)
            
            return template
            
        except Exception as e:
            logger.error(f"Error extracting template: {e}")
            return None
    
    def convert_to_roi_manager_format(self, processed_roi):
        """
        Convert processed ROI to roi_manager tuple format
        
        Args:
            processed_roi (dict): Processed ROI data
            
        Returns:
            tuple: ROI in roi_manager format (template, rect, name, source_id) or (template, rect, name)
        """
        try:
            template = processed_roi['template']
            rect = processed_roi['rect']
            name = processed_roi['name']
            meta = processed_roi.get('meta')
            
            if 'source_id' in processed_roi and processed_roi['source_id'] is not None:
                if meta is not None:
                    return (template, rect, name, processed_roi['source_id'], meta)
                return (template, rect, name, processed_roi['source_id'])
            else:
                if meta is not None:
                    return (template, rect, name, None, meta)
                return (template, rect, name)
                
        except Exception as e:
            logger.error(f"Error converting to roi_manager format: {e}")
            return None
    
    def set_duplicate_threshold(self, threshold):
        """Set the threshold for duplicate detection"""
        self.duplicate_threshold = max(1, int(threshold))
        logger.info(f"Duplicate threshold set to {self.duplicate_threshold} pixels")
    
    def set_allow_duplicates(self, allow_duplicates):
        """
        Set whether to allow duplicate ROIs at overlapping positions
        
        Args:
            allow_duplicates (bool): If True, allows ROIs at overlapping positions.
                                   If False, prevents duplicate ROIs based on center point proximity.
        """
        self.allow_duplicates = bool(allow_duplicates)
        logger.info(f"Allow duplicates set to: {self.allow_duplicates}")
