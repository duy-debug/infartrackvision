import time
import cv2
from collections import deque
from tracking.enhanced_roi_tracker import EnhancedROITracker
from typing import List, Tuple, Optional


class Tracking:
    def __init__(self, gaussian_kernel_size: int | None, subpixel_method: str):
        self.templates: list = []
        self.roi_rects: list[tuple[float, float, float, float]] | None = None
        self.rois_name: list[str] = []

        self.selected_interpolation_method = subpixel_method
        self.gaussian_kernel_size = gaussian_kernel_size

        self.tracking_data_list: list[list[tuple]] = []
        self.initial_points: list[tuple[float, float]] = []  # NEW
        self.is_tracking = False
        self.start_time: float | None = None
        self.last_track_time = 0.0  # Track last successful tracking time
        self.history_limit: int | None = None
        self.sample_callback = None
        
        # Video-specific timing
        self.is_video_source = False
        self.video_fps = 30.0
        self.frame_index = 0

        # Parallelism
        import concurrent.futures
        import os
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 8)

    # --------------------------------------------------
    # public helpers
    # --------------------------------------------------
    def start_tracking(self, rois, history_limit=None, sample_callback=None):
        """Khởi tạo theo dõi – GIỮ NGUYÊN TÂM BAN ĐẦU."""
        if not rois:
            raise ValueError("Danh sách ROI rỗng!")

        self.templates.clear()
        self.roi_rects = []
        self.rois_name.clear()
        self.tracking_data_list = []

        # lưu template + rect + tên
        for template, rect, name in rois:
            self.templates.append(template)
            self.roi_rects.append(rect)
            self.rois_name.append(name)

        # tâm ban đầu (chỉ tính MỘT lần)
        self.initial_points = [
            ((x1 + x2) / 2.0, (y1 + y2) / 2.0) for (x1, y1, x2, y2) in self.roi_rects
        ]

        self.history_limit = history_limit if history_limit and history_limit > 0 else None
        self.sample_callback = sample_callback
        self.tracking_data_list = [deque(maxlen=self.history_limit) for _ in self.templates]
        self.start_time = time.time()
        self.frame_index = 0  # Reset frame index
        self.is_tracking = True

    def set_video_source(self, fps=30.0):
        """Configure for video source with specific FPS"""
        self.is_video_source = True
        self.video_fps = fps
        self.frame_index = 0

    def set_camera_source(self):
        """Configure for real-time camera source"""
        self.is_video_source = False
        self.frame_index = 0

    def track(self, frame):
        """Theo dõi một khung hình duy nhất (gọi hàm này liên tục)."""
        if frame is None or not self.is_tracking:
            return

        # Calculate timestamp based on source type
        if self.is_video_source:
            # For video: use frame index and FPS for accurate timing
            current_time = self.frame_index / self.video_fps
            self.frame_index += 1
        else:
            # For real-time sources: use actual time
            current_time = time.time() - self.start_time
        
        # Debug logging removed
        
        # Check for suspiciously close timing (indicates potential duplicate calls)
        time_since_last = current_time - self.last_track_time
        if time_since_last < 0.001:  # Less than 1ms since last tracking call
            # This might indicate duplicate frame processing
            pass  # For now just note it, could add logging if needed
        
        self.last_track_time = current_time
        
        # Additional validation: check if we're getting the same timestamp repeatedly
        # This would indicate frames aren't truly unique
        frame_processing_time = time.time()

        # PARALLEL EXECUTION OF TEMPLATE MATCHING FOR ALL ROIS
        futures = []
        for idx in range(len(self.templates)):
            template = self.templates[idx]

            # Search around the current ROI center for stability (still keep initial_points as the dx/dy reference).
            x1, y1, x2, y2 = self.roi_rects[idx]
            search_cx = (x1 + x2) / 2.0
            search_cy = (y1 + y2) / 2.0

            init_cx, init_cy = self.initial_points[idx]

            w = float(x2 - x1)
            h = float(y2 - y1)
            initial_search_area = int(max(20.0, 0.75 * max(w, h)))
            future = self.executor.submit(
                EnhancedROITracker.template_match,
                frame,
                template,
                search_cx,
                search_cy,
                initial_search_area,
                self.selected_interpolation_method,
                3 if self.gaussian_kernel_size is None else int(self.gaussian_kernel_size),
            )
            futures.append((idx, template, self.roi_rects[idx], init_cx, init_cy, future))

        # GATHER RESULTS SEQUENTIALLY TO AVOID RACE CONDITIONS ON LISTS
        for idx, template, roi_rect, init_cx, init_cy, future in futures:
            result = future.result()

            if result:
                found_x, found_y, confidence = result
                
                # Tracking successful
                
                # Validate tracking result
                if confidence < 0.5:  # Very low confidence
                    # Use previous position or skip this frame
                    if self.tracking_data_list[idx]:
                        # Use last known good position
                        last_data = self.tracking_data_list[idx][-1]
                        found_x, found_y = last_data[0], last_data[1]
                        confidence = 0.3  # Mark as low confidence
                    else:
                        continue

                # cập nhật bounding box
                x1, y1, x2, y2 = roi_rect
                w, h = x2 - x1, y2 - y1
                new_x1 = found_x - w / 2.0
                new_y1 = found_y - h / 2.0
                self.roi_rects[idx] = (new_x1, new_y1, new_x1 + w, new_y1 + h)

                # dịch chuyển tuyệt đối so với tâm gốc
                dx = found_x - init_cx
                dy = found_y - init_cy

                sample = (found_x, found_y, confidence, dx, dy, current_time)
                self.tracking_data_list[idx].append(sample)
                if self.sample_callback:
                    self.sample_callback(idx, self.rois_name[idx], sample)
            else:
                # Tracking failed completely, try to use last known position
                if self.tracking_data_list[idx]:
                    last_data = self.tracking_data_list[idx][-1]
                    found_x, found_y = last_data[0], last_data[1]
                    confidence = 0.1  # Very low confidence for failed tracking
                    dx = last_data[3]
                    dy = last_data[4]
                    sample = (found_x, found_y, confidence, dx, dy, current_time)
                    self.tracking_data_list[idx].append(sample)
                    if self.sample_callback:
                        self.sample_callback(idx, self.rois_name[idx], sample)
        
        # End of parallel templatematch block

    def stop_tracking(self):
        """Kết thúc và reset."""
        self.is_tracking = False
        self.templates.clear()
        self.roi_rects = []
        self.rois_name.clear()
        self.tracking_data_list = []
        self.initial_points = []
        self.start_time = None
        self.last_track_time = 0.0
        self.frame_index = 0
        self.history_limit = None
        self.sample_callback = None

    def get_top_tracking_data(self) -> List[Tuple]:
        """
        Trả về tuple mới nhất của mỗi ROI:
        (x, y, confidence, dx, dy, time).
        Nếu ROI nào chưa có dữ liệu, trả (None, …).

        Returns
        -------
        list[tuple | None]
        """
        latest = []
        for i, data in enumerate(self.tracking_data_list):
            if data:
                latest_data = data[-1]
                latest.append(latest_data)
                # Debug removed
            else:
                latest.append((None, None, None, None, None, None))
        
        # Debug summary removed
        
        return latest
