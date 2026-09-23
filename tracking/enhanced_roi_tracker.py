import cv2
import numpy as np
from image_registration import chi2_shift, cross_correlation_shifts
from scipy.optimize import curve_fit, minimize

class EnhancedROITracker:
    # Định nghĩa các phương pháp nội suy
    INTERPOLATION_NONE = 'none'
    INTERPOLATION_QUADRATIC = 'quadratic'
    INTERPOLATION_GAUSSIAN = 'gaussian'

    @staticmethod
    def template_match(image, template, initial_x, initial_y, initial_search_area=50, interpolation_method='quadratic',gaussian_kernel_size=3,kernel_size=3):
        # Chuyển đổi ảnh và template sang grayscale nếu cần
        gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if len(image.shape) == 3 else image
        gray_template = cv2.cvtColor(template, cv2.COLOR_BGR2GRAY) if len(template.shape) == 3 else template

        # Áp dụng median blur để làm mịn ảnh và template
        # Đảm bảo kernel_size là số lẻ
        kernel_size = max(3, kernel_size if kernel_size % 2 == 1 else kernel_size + 1)
        # gray_image = cv2.medianBlur(gray_image, kernel_size)
        # gray_template = cv2.medianBlur(gray_template, kernel_size)

        # Điều chỉnh kích thước template: lẻ + 1, chẵn giữ nguyên
        h, w = gray_template.shape[:2]
        if h % 2 != 0:  # h lẻ
            h += 1
            gray_template = cv2.resize(gray_template, (w, h))
        if w % 2 != 0:  # w lẻ
            w += 1
            gray_template = cv2.resize(gray_template, (w, h))

        search_area = initial_search_area

        while search_area <= max(gray_image.shape[:2]):
            # Xác định vùng tìm kiếm
            x1 = max(0, initial_x - search_area)
            y1 = max(0, initial_y - search_area)
            x2 = min(gray_image.shape[1], initial_x + search_area)
            y2 = min(gray_image.shape[0], initial_y + search_area)

            # Đảm bảo kích thước search_region là chẵn
            if (y2 - y1) % 2 != 0:
                y2 -= 1
            if (x2 - x1) % 2 != 0:
                x2 -= 1

            x1_i = int(x1)
            y1_i = int(y1)
            x2_i = int(x2)
            y2_i = int(y2)

            search_region = gray_image[y1_i:y2_i, x1_i:x2_i]
            result = cv2.matchTemplate(search_region, gray_template, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(result)

            if max_val > 0.65:
                # Lấy kích thước của ma trận result
                result_h, result_w = result.shape

                # Tính toán tọa độ QR trong không gian result
                qr_result_x = max_loc[0]
                qr_result_y = max_loc[1]
                # Tính toán tọa độ toàn cục
                # Use integer crop origin to match actual search_region slicing.
                found_x = x1_i + qr_result_x + w / 2.0
                found_y = y1_i + qr_result_y + h / 2.0
                #print(f"found chua sub:{found_x},{found_y}")
                # Lấy vùng QR từ result matrix
                result_qr_region = result[
                                   max(0, qr_result_y - h // 4):min(result.shape[0], qr_result_y + h // 4),
                                   max(0, qr_result_x - w // 4):min(result.shape[1], qr_result_x + w // 4)
                                   ]

                # Áp dụng phương pháp nội suy được chọn
                if interpolation_method == EnhancedROITracker.INTERPOLATION_QUADRATIC:
                    sub_pixel_offset_x, sub_pixel_offset_y = EnhancedROITracker._subpixel_refinement_quadratic(result,
                                                                                                               max_loc)
                elif interpolation_method == EnhancedROITracker.INTERPOLATION_GAUSSIAN:
                    sub_pixel_offset_x, sub_pixel_offset_y = EnhancedROITracker._subpixel_refinement_gaussian(result,
                                                                                                              max_loc,
                                                                                                              gaussian_kernel_size)
                else:  # INTERPOLATION_NONE hoặc các phương pháp khác
                    sub_pixel_offset_x, sub_pixel_offset_y = 0, 0

                # print(f"subpixel templet{sub_pixel_offset_x}, {sub_pixel_offset_y}")
                found_x = found_x + sub_pixel_offset_x
                found_y = found_y + sub_pixel_offset_y
                return found_x, found_y, max_val

            search_area *= 2
        return None

    @staticmethod
    def _subpixel_refinement_gaussian(result, max_loc, Nbd=3):
        """
        Performs Gaussian peak fitting for sub-pixel accuracy.

        Args:
            result (ndarray): The correlation result matrix
            max_loc (tuple): (x, y) location of maximum correlation
            Nbd (int): Size of neighborhood for fitting

        Returns:
            tuple: (dx, dy) sub-pixel offsets
        """
        try:
            x, y = max_loc

            # Check if we have enough points around max_loc
            if (y < Nbd or x < Nbd or
                    y >= result.shape[0] - Nbd or
                    x >= result.shape[1] - Nbd):
                return 0, 0

            # Extract neighborhood around peak
            z = result[y - Nbd:y + Nbd + 1, x - Nbd:x + Nbd + 1]

            # Create coordinate grids
            y_coords, x_coords = np.mgrid[-Nbd:Nbd + 1, -Nbd:Nbd + 1]
            x_coords = x_coords.flatten()
            y_coords = y_coords.flatten()
            z_data = z.flatten()

            # Define 2D Gaussian function
            def gaussian_2d(coords, a1, a2, x0, sx, y0, sy):
                x, y = coords
                return a1 + a2 * np.exp(-((x - x0) / sx) ** 2 - ((y - y0) / sy) ** 2)

            # Initial parameter estimates
            p0 = [
                np.min(z_data),  # a1: baseline
                np.max(z_data) - np.min(z_data),  # a2: amplitude
                0,  # x0: x center
                1,  # sx: x width
                0,  # y0: y center
                1  # sy: y width
            ]

            # Perform the fit
            try:
                popt, _ = curve_fit(
                    gaussian_2d,
                    (x_coords, y_coords),
                    z_data,
                    p0=p0,
                    bounds=(
                        [-np.inf, 0, -Nbd, 0.1, -Nbd, 0.1],  # lower bounds
                        [np.inf, np.inf, Nbd, Nbd, Nbd, Nbd]  # upper bounds
                    )
                )
            except RuntimeError:
                return 0, 0

            # Extract fitted parameters
            _, _, x0, _, y0, _ = popt

            #print(f"gaussian x0, y0: {x0}, {y0}")
            # Return sub-pixel offsets
            return x0, y0

        except Exception as e:
            return 0, 0
    @staticmethod
    def _subpixel_refinement_quadratic(result, max_loc):
        x, y = max_loc
        h, w = result.shape

        if x < 1 or y < 1 or x >= w - 1 or y >= h - 1:
            return 0, 0

        # Ma trận T đã cho
        T = np.array([[1 / 6, -1 / 3, 1 / 6, 1 / 6, -1 / 3, 1 / 6, 1 / 6, -1 / 3, 1 / 6],
                      [-1 / 4, 0, 1 / 4, 0, 0, 0, 1 / 4, 0, -1 / 4],
                      [1 / 6, 1 / 6, 1 / 6, -1 / 3, -1 / 3, -1 / 3, 1 / 6, 1 / 6, 1 / 6],
                      [-1 / 6, 0, 1 / 6, -1 / 6, 0, 1 / 6, -1 / 6, 0, 1 / 6],
                      [1 / 6, 1 / 6, 1 / 6, 0, 0, 0, -1 / 6, -1 / 6, -1 / 6],
                      [-1 / 9, 2 / 9, -1 / 9, 2 / 9, 5 / 9, 2 / 9, -1 / 9, 2 / 9, -1 / 9]])

        # Lấy các giá trị xung quanh điểm max_loc
        S = np.array([
            result[y - 1, x - 1],
            result[y - 1, x],
            result[y - 1, x + 1],
            result[y, x - 1],
            result[y, x],
            result[y, x + 1],
            result[y + 1, x - 1],
            result[y + 1, x],
            result[y + 1, x + 1]
        ])
        try:
            # Tính toán r = T * S
            r = np.dot(T, S)

            # Các giá trị a, b, c, d, e, f từ kết quả r
            a, b, c, d, e, f = r[:6]

            # Kiểm tra điều kiện chia cho 0
            denominator = (b ** 2 - 4 * a * c)
            if abs(denominator) < 1e-10:
                return 0, 0

            # Tính tọa độ sub-pixel
            xs = (2 * c * d - b * e) / denominator
            ys = (b * d - 2 * a * e) / denominator

            # Giới hạn offset trong khoảng hợp lý
            xs = np.clip(xs, -1, 1)
            ys = np.clip(ys, -1, 1)

            return xs, ys
        except Exception:
            return 0, 0
