import cv2
import numpy as np
from roi.opencv_display_manager import OpenCVDisplayManager
from roi.qr_detector import QRDetector
from roi.roi_processor import ROIProcessor


class Roi:
    def __init__(self):
        # Initialize properties
        self.rois = []
        self.frame_method = None
        self.is_auto_detecting = False
        self.laser_positions_original = None
        self.qr_position_original = None
        
        # Initialize OpenCV display manager
        self.display_manager = OpenCVDisplayManager()
        
        # Initialize QR detector
        self.qr_detector = QRDetector()
        
        # Initialize ROI processor
        self.roi_processor = ROIProcessor()

        # Initialize sample data
        #self.initialize_sample_data()

    def get_rois(self):
        return self.rois
    
    def add_processed_rois(self, roi_list, frame, source_id=None):
        """
        Add ROIs that have been selected externally (e.g., from graphics view)
        
        Args:
            roi_list (list): List of ROI data dictionaries with {x, y, width, height, text}
            frame (numpy.ndarray): Original frame for template extraction
            source_id (str): Source identifier
            
        Returns:
            int: Number of ROIs successfully added
        """
        try:
            if not roi_list:
                return 0
            
            # Process ROIs using roi_processor
            processed_rois = self.roi_processor.process_multiple_roi_selections(
                roi_list, frame, source_id, self.rois
            )
            
            added_count = 0
            for processed_roi in processed_rois:
                # Convert to roi_manager tuple format
                roi_tuple = self.roi_processor.convert_to_roi_manager_format(processed_roi)
                if roi_tuple:
                    self.rois.append(roi_tuple)
                    added_count += 1
            
            # Update laser and QR positions if we have enough ROIs
            self._update_tracking_positions()
            
            return added_count
            
        except Exception as e:
            print(f"Error adding processed ROIs: {e}")
            return 0
    
    def _update_tracking_positions(self):
        """Update laser and QR tracking positions based on current ROIs"""
        try:
            if len(self.rois) >= 4:
                self.laser_positions_original = np.array([
                    [round((r[1][0] + r[1][2]) / 2), round((r[1][1] + r[1][3]) / 2)]
                    for r in self.rois[:3]
                ])
                self.qr_position_original = np.array([
                    round((self.rois[3][1][0] + self.rois[3][1][2]) / 2),
                    round((self.rois[3][1][1] + self.rois[3][1][3]) / 2)
                ])
            else:
                self.laser_positions_original = None
                self.qr_position_original = None
        except Exception as e:
            print(f"Error updating tracking positions: {e}")

    def select_roi(self, frame, source_id=None):
        if self.is_auto_detecting:
            self.is_auto_detecting = False

        # Get window dimensions and setup display
        window_width, window_height = self.display_manager.get_screen_dimensions()
        frame_copy = frame.copy()
        
        # Create display frame
        display_frame = self.display_manager.create_display_frame(frame_copy, window_width, window_height)
        
        # Create OpenCV window
        window_name = "Select ROI (ESC to finish)"
        self.display_manager.create_window(window_name, window_width, window_height)

        # Array to store detected ROI center points, avoid duplicates
        detected_roi_centers = []
        new_rois = []

        while True:
            # Interactive ROI selection
            roi = self.display_manager.select_roi_interactive(display_frame)

            # If user presses ESC or doesn't select ROI (roi == (0,0,0,0)), exit loop
            if roi[2] == 0 or roi[3] == 0:
                break

            # Convert ROI coordinates from scaled frame back to original frame
            original_x, original_y, original_x_end, original_y_end = self.display_manager.convert_roi_to_original_coordinates(roi, frame.shape)

            # Calculate ROI center point
            center_x = round((original_x + original_x_end) / 2)
            center_y = round((original_y + original_y_end) / 2)

            # Check if this ROI overlaps with any already selected ROI (100px threshold)
            is_duplicate = any(
                abs(center_x - cx) < 100 and abs(center_y - cy) < 100
                for cx, cy in detected_roi_centers
            )

            if not is_duplicate:  # Only process ROI if not duplicate
                # Add center point to list to avoid duplicates
                detected_roi_centers.append((center_x, center_y))

                # Round coordinates
                original_x = round(original_x)
                original_y = round(original_y)
                original_x_end = round(original_x_end)
                original_y_end = round(original_y_end)

                # Ensure even size for ROI
                width = original_x_end - original_x
                height = original_y_end - original_y
                if width % 2 != 0:
                    original_x_end += 1
                if height % 2 != 0:
                    original_y_end += 1

                # Cut template from original frame and save ROI info
                template = frame[original_y:original_y_end, original_x:original_x_end].copy()

                # Apply Gaussian blur to template
                template = cv2.GaussianBlur(template, (3, 3), 0)

                rect = (original_x, original_y, original_x_end, original_y_end)
                name = f"ROI_{len(self.rois) + len(new_rois)}"
                # Add source_id to the ROI tuple
                if source_id is not None:
                    new_rois.append((template, rect, name, source_id))
                else:
                    new_rois.append((template, rect, name))

                # Track laser and QR positions if enough ROIs
                if len(new_rois) + len(self.rois) >= 4:
                    combined_rois = self.rois + new_rois
                    self.laser_positions_original = np.array([
                        [round((r[1][0] + r[1][2]) / 2), round((r[1][1] + r[1][3]) / 2)]
                        for r in combined_rois[:3]
                    ])
                    self.qr_position_original = np.array([
                        round((combined_rois[3][1][0] + combined_rois[3][1][2]) / 2),
                        round((combined_rois[3][1][1] + combined_rois[3][1][3]) / 2)
                    ])

                # Draw rectangle on display frame so user can see selected ROI
                self.display_manager.draw_roi_rectangle(original_x, original_y, original_x_end, original_y_end)
                self.display_manager.show_frame()

        # Add new ROIs to rois array
        self.rois.extend(new_rois)

        # Close windows and cleanup
        self.display_manager.close_windows()

    def toggle_auto_detect_qr_roi(self, frame, source_id=None):
        print("Da vao ham toggle_auto_detect_qr_roi")

        self.is_auto_detecting = not self.is_auto_detecting
        if self.is_auto_detecting:

            # Keep camera exposure unchanged (don't increase gradually)
            # Still keep auto exposure set before

            # Initialize tracking positions
            self.laser_positions_original = None
            self.qr_position_original = None

            # Array to store detected QR positions
            detected_qr_codes = []

            # Get window dimensions and setup display
            window_width, window_height = self.display_manager.get_screen_dimensions()
            
            if frame is None:
                self.is_auto_detecting = False
                print("Error", "Cannot get frame from camera")
                return

            frame_copy = frame.copy()

            # Get QR codes using QR detector
            qr_codes = self.qr_detector.detect_qr_codes_for_roi_manager(frame_copy)

            # Create display frame using display manager
            display_frame = self.display_manager.create_display_frame(frame_copy, window_width, window_height)
            
            # Create OpenCV window
            window_name = "QR Detection"
            self.display_manager.create_window(window_name, window_width, window_height)

            # Process and draw QR codes
            for text, points in qr_codes:
                pts = np.array(points, dtype=np.int32)

                # Calculate center point
                center_x = round(sum(pt[0] for pt in points) / 4)
                center_y = round(sum(pt[1] for pt in points) / 4)

                # Check for duplicates with larger threshold (100px)
                is_duplicate = any(
                    abs(center_x - cx) < 100 and abs(center_y - cy) < 100
                    for cx, cy in detected_qr_codes
                )

                if not is_duplicate:
                    # Add to detected QR codes
                    detected_qr_codes.append((center_x, center_y))

                    # Calculate ROI coordinates with rounding
                    x_min = round(min(pt[0] for pt in points))
                    y_min = round(min(pt[1] for pt in points))
                    x_max = round(max(pt[0] for pt in points))
                    y_max = round(max(pt[1] for pt in points))

                    # Ensure even dimensions for ROI
                    width = x_max - x_min
                    height = y_max - y_min
                    if width % 2 != 0:
                        x_max += 1
                    if height % 2 != 0:
                        y_max += 1

                    # Create ROI rectangle
                    rect = (x_min, y_min, x_max, y_max)

                    # Extract and preprocess template with Gaussian blur
                    template = frame[y_min:y_max, x_min:x_max].copy()
                    template = cv2.GaussianBlur(template, (3, 3), 0)

                    # Generate name
                    name = text or f"QR_{len(self.rois)}"

                    # Add to ROIs with source_id
                    if source_id is not None:
                        self.rois.append((template, rect, name, source_id))
                    else:
                        self.rois.append((template, rect, name))

                    # Track laser points and QR position
                    if len(self.rois) >= 4:
                        self.laser_positions_original = np.array([
                            [round((r[1][0] + r[1][2]) / 2), round((r[1][1] + r[1][3]) / 2)]
                            for r in self.rois[:3]
                        ])
                        self.qr_position_original = np.array([
                            round((self.rois[3][1][0] + self.rois[3][1][2]) / 2),
                            round((self.rois[3][1][1] + self.rois[3][1][3]) / 2)
                        ])

                    # Draw QR polygon using display manager
                    self.display_manager.draw_qr_polygon(points)

                    # Draw QR rectangle using display manager
                    self.display_manager.draw_qr_rectangle(x_min, y_min, x_max, y_max)

                    # Draw QR info text using display manager
                    self.display_manager.draw_text(
                        f"QR Code ({center_x}, {center_y})", 
                        x_min, y_min - 10
                    )

            # Show info on display frame
            self.display_manager.draw_info_text(f"Found: {len(detected_qr_codes)} QR codes")
            
            # Show frame and wait for user input
            self.display_manager.show_frame()
            self.display_manager.wait_for_key(0)  # Wait for any key
            self.display_manager.close_windows()
            self.is_auto_detecting = False

            # Show message with completion info
            if detected_qr_codes:
                print(f"QR codes selected: {len(detected_qr_codes)} tracking points")
    def get_all_wxh_mm_inputs(self):
        """
        Simulate getting size values in mm from table.
        In this test version, we will return default values.
        """
        values = []
        for _ in range(len(self.rois)):
            values.append((23, 23))  # Default value "23x23"
        print("WxH (mm) values:", values)
        return values

    def set_frame_method(self, frame_method):
        """Set frame method (camera or video)"""
        self.frame_method = frame_method
        print(f"Set frame method to: {frame_method}")

    def clear_rois(self):
        """Delete all ROIs"""
        self.rois = []
        print("Deleted all ROIs")

    def handle_cell_changed(self, row, column):
        """Handle when cell value in table changes"""
        if column == 0 and row < len(self.rois):
            new_name = f"New_{row}"  # Simulate new name
            template, rect, _ = self.rois[row]
            self.rois[row] = (template, rect, new_name)
            print(f"Changed ROI name at row {row} to {new_name}")

    def delete_roi(self, row):
        """Delete a ROI at the specified row"""
        if 0 <= row < len(self.rois):
            deleted = self.rois[row]
            del self.rois[row]
            print(f"Deleted ROI: {deleted[2]}")
            # If there are methods that depend on ROI positions (like laser positioning), update them
            if len(self.rois) >= 4:
                self.laser_positions_original = np.array([
                    [round((r[1][0] + r[1][2]) / 2), round((r[1][1] + r[1][3]) / 2)]
                    for r in self.rois[:3]
                ])
                self.qr_position_original = np.array([
                    round((self.rois[3][1][0] + self.rois[3][1][2]) / 2),
                    round((self.rois[3][1][1] + self.rois[3][1][3]) / 2)
                ])
            else:
                # Reset positioning if there are not enough ROIs
                self.laser_positions_original = None
                self.qr_position_original = None
    
    def cleanup(self):
        """Cleanup ROI manager resources"""
        if hasattr(self, 'display_manager'):
            self.display_manager.cleanup()
        # QRDetector and ROIProcessor don't need explicit cleanup