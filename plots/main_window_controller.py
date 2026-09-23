import pandas as pd
from PySide6.QtWidgets import QMainWindow,QFileDialog,QMessageBox,QTableWidgetItem
from PySide6.QtGui import QStandardItemModel, QStandardItem

from plots.fdd_plots_window import FDDPlotsWindow
from plots.plot_tracking_data import PlotsTrackingData
from ui_main_window import Ui_MainWindow
from global_data import global_data

class MainWindowPlotsController(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)

        # Khởi tạo UI từ file ui_main_window.py
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.setup_ui_connection()
        # Thêm thuộc tính để lưu trạng thái đơn vị hiện tại và hệ số chuyển đổi
        self.current_unit = "pixel"  # mặc định ban đầu là pixel
        self.scale_factor_x = 0
        self.scale_factor_y = 0

        # Kết nối signal và slot
        self.ui.buttonShowPlots.clicked.connect(self.show_plots)
        self.ui.buttonShowFDDPlots.clicked.connect(self.show_fdd_plots)
    def setup_ui_connection(self):

        self.ui.actionExport_Data.triggered.connect(self.export_data)
        self.ui.actionImport_Data.triggered.connect(self.import_data)
    def populate_table(self):
        roi_name_list = global_data.get_roi_name_list()
        """Điền dữ liệu vào bảng tableDataTracking (QTableView)."""
        tracking_data_list = global_data.get_tracking_data_list()
        if not tracking_data_list:
            # Nếu không có dữ liệu, xóa model để bảng trống
            self.ui.tableDataTracking.setModel(None)
            return

        num_points = len(tracking_data_list[0])  # Số bước thời gian
        num_rois = len(tracking_data_list)       # Số ROI

        # Tạo model cho QTableView
        model = QStandardItemModel(num_points, 1 + 2 * num_rois)
        self.ui.tableDataTracking.setModel(model)

        # Thiết lập tiêu đề cột
        headers = ['Thời gian (s)']
        for i in range(num_rois):
            headers.append(f'{roi_name_list[i]} DX')
            headers.append(f'{roi_name_list[i]} DY')
        model.setHorizontalHeaderLabels(headers)

        # Điền dữ liệu vào model
        for row in range(num_points):
            time = tracking_data_list[0][row][5]  # Giả sử thời gian đồng bộ giữa các ROI
            model.setItem(row, 0, QStandardItem(f"{time:.2f}"))

            for col, tracking_data in enumerate(tracking_data_list):
                dx = tracking_data[row][3]
                dy = tracking_data[row][4]
                model.setItem(row, 1 + 2*col, QStandardItem(f"{dx:.2f}"))
                model.setItem(row, 2 + 2*col, QStandardItem(f"{dy:.2f}"))

    def populate_roi_table(self):
        """Điền dữ liệu tóm tắt cho từng ROI vào bảng tableDataRois (QTableWidget)."""
        roi_data_list = global_data.get_roi_data_list()
        roi_name_list = global_data.get_roi_name_list()
        if not roi_data_list:
            # Nếu không có dữ liệu, đặt số hàng về 0 để bảng trống
            self.ui.tableDataRois.setRowCount(0)
            return

        num_rois = len(roi_data_list)
        self.ui.tableDataRois.setRowCount(num_rois)
        # Hiển thị 4 cột: ID, x1, y1, x2, y2
        self.ui.tableDataRois.setColumnCount(5)
        headers = ["ROI name", "x1", "y1", "x2", "y2"]
        self.ui.tableDataRois.setHorizontalHeaderLabels(headers)

        for i, roi in enumerate(roi_data_list):
            roi_name = f"{roi_name_list[i]}"
            x1, y1, x2, y2 = roi
            self.ui.tableDataRois.setItem(i, 0, QTableWidgetItem(roi_name))
            self.ui.tableDataRois.setItem(i, 1, QTableWidgetItem(f"{x1:.2f}"))
            self.ui.tableDataRois.setItem(i, 2, QTableWidgetItem(f"{y1:.2f}"))
            self.ui.tableDataRois.setItem(i, 3, QTableWidgetItem(f"{x2:.2f}"))
            self.ui.tableDataRois.setItem(i, 4, QTableWidgetItem(f"{y2:.2f}"))

    def update_tables(self):
        self.populate_table()
        self.populate_roi_table()
    def show_plots(self):
        tracking_data_list = global_data.get_tracking_data_list()
        if not tracking_data_list:
            QMessageBox.information(self, "No Data", "No tracking data available for plotting.")
            return
        self.plots_window = PlotsTrackingData(tracking_data_list, self)
        self.plots_window.showMaximized()
        # TODO: Gọi logic hiển thị plots

    def show_fdd_plots(self):
        tracking_data_list = global_data.get_tracking_data_list()
        # TODO: Gọi logic hiển thị FDD plots
        if not tracking_data_list:
            QMessageBox.information(self, "No Data", "No tracking data available for analysis.")
            return

        # Kiểm tra dữ liệu hợp lệ: phải có ít nhất 2 điểm cho mỗi tracking data
        valid_tracking = [data for data in tracking_data_list if data and len(data) >= 2]
        if not valid_tracking:
            QMessageBox.information(self, "No Valid Data", "No valid tracking data to analyze.")
            return

        # Kiểm tra số lượng mẫu đủ để phân tích
        n_samples = len(valid_tracking[0])
        nperseg = min(1024, n_samples)
        if nperseg % 2 == 1:
            nperseg -= 1
        if nperseg < 8:
            QMessageBox.information(self, "Insufficient Data",
                                    "Not enough data points for frequency analysis. Please collect more data.")
            return

        # Nếu đủ dữ liệu, mới hiển thị cửa sổ FDD
        self.fdd_window = FDDPlotsWindow(tracking_data_list, self)
        self.fdd_window.showMaximized()

    def show_affine_plots(self):
        # TODO: Gọi logic hiển thị Affine plots
        pass
        
    def export_data(self):
        """Xuất dữ liệu ra file Excel với 2 sheet: TrackingData và ROIData"""
        tracking_data_list = global_data.get_tracking_data_list()
        roi_data_list = global_data.get_roi_data_list()
        roi_name_list = global_data.get_roi_name_list()
        if not tracking_data_list and not roi_data_list:
            QMessageBox.warning(self, "Xuất dữ liệu", "Không có dữ liệu để xuất.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Lưu file Excel", "", "Excel Files (*.xlsx)")
        if not file_path:
            return

        try:
            # **Sheet 1: TrackingData**
            if tracking_data_list:
                num_points = len(tracking_data_list[0])
                num_rois = len(tracking_data_list)
                columns = ['Thời gian (s)']
                for i in range(num_rois):
                    columns.extend([f'{roi_name_list[i]} DX', f'{roi_name_list[i]} DY'])

                data = []
                for row in range(num_points):
                    time = tracking_data_list[0][row][5]
                    row_data = [time]
                    for tracking_data in tracking_data_list:
                        dx = tracking_data[row][3]
                        dy = tracking_data[row][4]
                        row_data.extend([dx, dy])
                    data.append(row_data)

                df_tracking = pd.DataFrame(data, columns=columns)
            else:
                df_tracking = pd.DataFrame()

            # **Sheet 2: ROIData**
            if roi_data_list:
                columns = ['ROI name', 'x1', 'y1', 'x2', 'y2']
                data = []
                for i, roi in enumerate(roi_data_list):
                    roi_name = f"{roi_name_list[i]}"
                    x1, y1, x2, y2 = roi
                    data.append([roi_name, x1, y1, x2, y2])

                df_roi = pd.DataFrame(data, columns=columns)
            else:
                df_roi = pd.DataFrame()

            # Lưu vào file Excel với 2 sheet
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                df_tracking.to_excel(writer, sheet_name='TrackingData', index=False)
                df_roi.to_excel(writer, sheet_name='ROIData', index=False)

            QMessageBox.information(self, "Xuất dữ liệu", f"Dữ liệu đã được xuất thành công:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi xuất dữ liệu:\n{str(e)}")

    def import_data(self):
        """Nhập dữ liệu từ file Excel và cập nhật global_data, sau đó hiển thị lại bảng"""
        file_path, _ = QFileDialog.getOpenFileName(self, "Chọn file Excel", "", "Excel Files (*.xlsx)")
        if not file_path:
            return

        try:
            # **Đọc Sheet 2: ROIData trước để lấy danh sách tên ROI**
            df_roi = pd.read_excel(file_path, sheet_name='ROIData')
            roi_data_list = []
            roi_name_list = []
            for _, row in df_roi.iterrows():
                roi_name = row['ROI name']
                x1 = row['x1']
                y1 = row['y1']
                x2 = row['x2']
                y2 = row['y2']
                roi_name_list.append(roi_name)
                roi_data_list.append((x1, y1, x2, y2))

            # **Đọc Sheet 1: TrackingData**
            df_tracking = pd.read_excel(file_path, sheet_name='TrackingData')
            num_rois = len(roi_name_list)
            tracking_data_list = [[] for _ in range(num_rois)]

            for _, row in df_tracking.iterrows():
                time = row['Thời gian (s)']
                for i, roi_name in enumerate(roi_name_list):
                    dx = row[f'{roi_name} DX']
                    dy = row[f'{roi_name} DY']
                    tracking_data_list[i].append((None, None, None, dx, dy, time))

            # Cập nhật global_data
            global_data.set_tracking_data_list(tracking_data_list)
            global_data.set_roi_data_list(roi_data_list)
            global_data.set_roi_name_list(roi_name_list)

            # Hiển thị lại các bảng
            self.update_tables()

            QMessageBox.information(self, "Nhập dữ liệu", f"Dữ liệu đã được nhập thành công từ:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi nhập dữ liệu:\n{str(e)}")