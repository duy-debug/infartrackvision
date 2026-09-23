from PySide6.QtGui import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QMessageBox, QLabel, QTableWidget, QTableWidgetItem, QAbstractScrollArea,
    QPushButton, QHBoxLayout
)
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from matplotlib.widgets import RectangleSelector
import numpy as np
from scipy import signal

from global_data import global_data

class FDDPlotsWindow(QDialog):
    def __init__(self, tracking_data_list, parent=None):
        super().__init__(parent)
        self.tracking_data_list = tracking_data_list
        self.setWindowTitle("FDD Analysis - Manual Peak Selection")
        self.setMinimumSize(800, 600)

        # Các biến cho việc chọn đỉnh
        self.selected_peaks = []
        roi_data = global_data.get_roi_data_list()
        self.max_selections = len(roi_data)  # Số lần chọn tối đa
        self.current_selections = 0
        self.freqs = None
        self.S_db = None
        self.mode_shapes = None
        self.n_channels = 0

        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Kiểm tra dữ liệu đầu vào
        if not self.tracking_data_list or all(len(data) == 0 for data in self.tracking_data_list):
            QMessageBox.information(self, "No Data", "No tracking data to analyze.")
            self.close()
            return

        # Thu thập dữ liệu từ tracking_data_list
        all_data = []
        for tracking_data in self.tracking_data_list:
            if tracking_data and len(tracking_data) >= 2:
                dx_data = np.array([data[3] for data in tracking_data])
                all_data.append(dx_data)
        if not all_data:
            QMessageBox.information(self, "No Data", "No valid tracking data to analyze.")
            self.close()
            return

        input_data = np.column_stack(all_data)
        self.n_channels = input_data.shape[1]
        n_samples = input_data.shape[0]

        # Ước lượng tần số lấy mẫu từ timestamp
        if self.tracking_data_list[0]:
            timestamps = np.array([data[5] for data in self.tracking_data_list[0]])
            time_diffs = np.diff(timestamps)
            fs = 1 / np.mean(time_diffs) if np.mean(time_diffs) > 0 else 240
        else:
            fs = 240

        # Xác định nperseg
        nperseg = min(1024, n_samples)
        if nperseg % 2 == 1:
            nperseg -= 1
        if nperseg < 8:
            QMessageBox.information(self, "Insufficient Data",
                                    "Not enough data points for frequency analysis.")
            self.close()
            return

        try:
            # Tính toán PSD
            self.freqs, _ = signal.csd(input_data[:, 0], input_data[:, 0], fs=fs, nperseg=nperseg)
            PSD = np.zeros((self.n_channels, self.n_channels, len(self.freqs)), dtype=complex)
            for i in range(self.n_channels):
                for j in range(self.n_channels):
                    _, psd_temp = signal.csd(input_data[:, i], input_data[:, j], fs=fs, nperseg=nperseg)
                    PSD[i, j, :] = psd_temp

            # Tính SVD và giá trị singular đầu tiên
            S = np.zeros(len(self.freqs))
            self.mode_shapes = np.zeros((len(self.freqs), self.n_channels), dtype=complex)
            for i in range(len(self.freqs)):
                U, s, _ = np.linalg.svd(PSD[:, :, i])
                S[i] = np.abs(s[0])
                self.mode_shapes[i, :] = U[:, 0]

            # Chuyển sang dB
            epsilon = 1e-10
            self.S_db = 20 * np.log10(S + epsilon)

            # Tạo figure và canvas cho biểu đồ
            self.fig = Figure(figsize=(8, 4))
            self.canvas = FigureCanvas(self.fig)
            self.ax = self.fig.add_subplot(111)
            self.line, = self.ax.plot(self.freqs, self.S_db, label="PSD (dB)")
            self.ax.set_xlabel("Frequency (Hz)")
            self.ax.set_ylabel("1st Singular Value (dB)")
            self.ax.set_title(
                f"Chọn vùng để tìm đỉnh (còn lại: {self.max_selections - self.current_selections} lần chọn)")
            self.ax.legend()
            self.canvas.draw()

            # Thêm hướng dẫn sử dụng
            instruction_label = QLabel(
                "Sử dụng chuột để chọn một vùng chữ nhật trên biểu đồ. Đỉnh cao nhất trong vùng sẽ được chọn.")
            instruction_label.setWordWrap(True)
            layout.addWidget(instruction_label)

            # Thêm canvas vào layout
            layout.addWidget(self.canvas)

            # Tạo bảng để hiển thị kết quả
            self.table = QTableWidget()
            self.table.setColumnCount(self.n_channels + 1)
            headers = ["Frequency (Hz)"] + [f"Point {i + 1}" for i in range(self.n_channels)]
            self.table.setHorizontalHeaderLabels(headers)

            font = self.table.font()
            font.setPointSize(12)
            self.table.setFont(font)

            self.table.setSizeAdjustPolicy(QAbstractScrollArea.AdjustToContents)
            self.table.setStyleSheet("QTableWidget::item { padding: 8px; }")

            # Thêm nhãn và bảng vào layout
            layout.addWidget(QLabel("Mode Shapes cho các tần số được chọn:"))
            layout.addWidget(self.table)

            # Thêm nút điều khiển
            button_layout = QHBoxLayout()
            self.reset_button = QPushButton("Reset Selections")
            self.reset_button.clicked.connect(self.reset_selections)
            button_layout.addWidget(self.reset_button)

            self.close_button = QPushButton("Close")
            self.close_button.clicked.connect(self.close)
            button_layout.addWidget(self.close_button)

            layout.addLayout(button_layout)

            # Thiết lập rectangle selector
            self.setup_rectangle_selector()

        except Exception as e:
            QMessageBox.warning(self, "Analysis Error",
                                f"An error occurred during frequency analysis: {str(e)}")
            self.close()

    def setup_rectangle_selector(self):
        self.rs = RectangleSelector(
            self.ax, self.on_select,
            useblit=True,
            button=[1],  # Chỉ chuột trái
            minspanx=5, minspany=5,
            spancoords='pixels',
            interactive=True
        )
        self.canvas.mpl_connect('key_press_event', self.on_key_press)

    def on_key_press(self, event):
        if event.key == 'escape':
            self.rs.set_active(False)

    def on_select(self, eclick, erelease):
        if self.current_selections >= self.max_selections:
            QMessageBox.information(self, "Limit Reached", f"Bạn đã chọn đủ {self.max_selections} đỉnh.")
            return

        x1, y1 = eclick.xdata, eclick.ydata
        x2, y2 = erelease.xdata, erelease.ydata

        # Đảm bảo x1 < x2
        if x1 > x2:
            x1, x2 = x2, x1

        # Tìm các điểm nằm trong vùng chọn
        mask = (self.freqs >= x1) & (self.freqs <= x2)
        if not np.any(mask):
            QMessageBox.information(self, "No Data", "Không có dữ liệu trong vùng chọn.")
            return

        # Tìm đỉnh cao nhất trong vùng chọn
        freq_range = self.freqs[mask]
        psd_range = self.S_db[mask]

        if len(psd_range) == 0:
            return

        peak_idx_in_range = np.argmax(psd_range)
        peak_freq = freq_range[peak_idx_in_range]
        peak_mag = psd_range[peak_idx_in_range]

        # Tìm index trong mảng gốc
        peak_idx = np.where(self.freqs == peak_freq)[0][0]

        # Thêm đỉnh vào danh sách đã chọn
        self.selected_peaks.append({
            'index': peak_idx,
            'freq': peak_freq,
            'mag': peak_mag
        })

        self.current_selections += 1

        # Cập nhật tiêu đề
        self.ax.set_title(f"Chọn vùng để tìm đỉnh (còn lại: {self.max_selections - self.current_selections} lần chọn)")

        # Đánh dấu đỉnh đã chọn
        self.ax.scatter(peak_freq, peak_mag, color='r', marker='o', s=100)
        self.ax.annotate(f"{peak_freq:.2f} Hz",
                         (peak_freq, peak_mag),
                         xytext=(5, 5),
                         textcoords='offset points')

        # Cập nhật canvas
        self.canvas.draw()

        # Cập nhật bảng mode shapes
        self.update_table()

    def update_table(self):
        # Xóa hết các hàng cũ
        self.table.setRowCount(len(self.selected_peaks))

        for i, peak in enumerate(self.selected_peaks):
            freq_item = QTableWidgetItem(f"{peak['freq']:.4f}")
            freq_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(i, 0, freq_item)

            mode_shape = self.mode_shapes[peak['index']]
            mode_shape_real = np.real(mode_shape)
            norm = np.max(np.abs(mode_shape_real))
            normalized_mode = mode_shape_real / norm if norm != 0 else mode_shape_real
            if normalized_mode[0] != 0:
                normalized_mode /= np.sign(normalized_mode[0])

            for j in range(self.n_channels):
                value_item = QTableWidgetItem(f"{normalized_mode[j]:.4f}")
                value_item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(i, j + 1, value_item)

        self.table.resizeColumnsToContents()
        self.table.resizeRowsToContents()

    def reset_selections(self):
        # Xóa các đỉnh đã chọn
        self.selected_peaks = []
        self.current_selections = 0

        # Vẽ lại biểu đồ
        self.ax.clear()
        self.ax.plot(self.freqs, self.S_db, label="PSD (dB)")
        self.ax.set_xlabel("Frequency (Hz)")
        self.ax.set_ylabel("1st Singular Value (dB)")
        self.ax.set_title(f"Chọn vùng để tìm đỉnh (còn lại: {self.max_selections - self.current_selections} lần chọn)")
        self.ax.legend()

        # Cập nhật canvas
        self.canvas.draw()

        # Xóa nội dung trong bảng
        self.table.setRowCount(0)