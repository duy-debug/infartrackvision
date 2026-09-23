from PySide6.QtWidgets import QMainWindow, QGridLayout, QWidget
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

class PlotsTrackingData(QMainWindow):
    def __init__(self, tracking_data_list, parent=None, roi_name_list=None):
        super().__init__(parent)
        self.setWindowTitle("Biểu đồ Tracking")
        self.tracking_data_list = tracking_data_list
        self.num_rois = len(tracking_data_list)
        self.roi_name_list = roi_name_list or [f"ROI {i+1}" for i in range(self.num_rois)]

        # Điều chỉnh kích thước cửa sổ dựa trên số lượng ROI
        window_height = max(600, 300 * self.num_rois)  # Mỗi ROI tối thiểu 300px
        self.setGeometry(100, 100, 1000, window_height)

        # Tạo widget trung tâm và grid layout
        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.plots_layout = QGridLayout(self.central_widget)

        # Thêm các biểu đồ
        self.add_plots()

    def add_plots(self):
        """Thêm các biểu đồ với kích thước linh hoạt."""
        for row, tracking_data in enumerate(self.tracking_data_list):
            times = [data[5] for data in tracking_data]  # Thời gian
            dxs = [data[3] for data in tracking_data]    # Chuyển vị dx
            dys = [data[4] for data in tracking_data]    # Chuyển vị dy

            # Tính chiều cao biểu đồ dựa trên số lượng ROI
            fig_height = max(2, 6 / self.num_rois)  # Giảm chiều cao khi ROI tăng

            # Tạo biểu đồ cho dx
            fig_dx = Figure(figsize=(5, fig_height))
            canvas_dx = FigureCanvas(fig_dx)
            ax_dx = fig_dx.add_subplot(111)
            ax_dx.plot(times, dxs, linestyle='-', color='b')
            ax_dx.set_title(f'ROI {self.roi_name_list[row]} - DX', fontsize=10)
            ax_dx.set_xlabel('Thời gian (s)', fontsize=8)
            ax_dx.set_ylabel('Chuyển vị DX', fontsize=8)
            ax_dx.tick_params(axis='both', which='major', labelsize=6)

            # Tạo biểu đồ cho dy
            fig_dy = Figure(figsize=(5, fig_height))
            canvas_dy = FigureCanvas(fig_dy)
            ax_dy = fig_dy.add_subplot(111)
            ax_dy.plot(times, dys, linestyle='-', color='r')
            ax_dy.set_title(f'ROI {self.roi_name_list[row]} - DY', fontsize=10)
            ax_dy.set_xlabel('Thời gian (s)', fontsize=8)
            ax_dy.set_ylabel('Chuyển vị DY', fontsize=8)
            ax_dy.tick_params(axis='both', which='major', labelsize=6)

            # Tối ưu hóa khoảng cách để tránh chồng lấn
            fig_dx.tight_layout()
            fig_dy.tight_layout()

            # Thêm biểu đồ vào layout
            self.plots_layout.addWidget(canvas_dx, row, 0)
            self.plots_layout.addWidget(canvas_dy, row, 1)

            # Đặt kích thước tối thiểu cho canvas
            canvas_dx.setMinimumSize(400, int(200 / self.num_rois))
            canvas_dy.setMinimumSize(400, int(200 / self.num_rois))