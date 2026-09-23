import pandas as pd
import os
from PySide6.QtWidgets import QMessageBox, QMainWindow, QFileDialog, QTableWidgetItem, QPushButton, QLineEdit, QComboBox, QLabel, QDialog, QVBoxLayout, QCheckBox, QDialogButtonBox
from PySide6.QtGui import QStandardItemModel, QStandardItem
from PySide6.QtCore import Qt

from gui.targets_displacement.targets_displacement_view import Ui_MainWindow
from plots.fdd_plots_window import FDDPlotsWindow
from plots.plot_tracking_data import PlotsTrackingData


class TargetsDisplacementController(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        # Thêm thuộc tính để lưu trạng thái đơn vị hiện tại và hệ số chuyển đổi
        self.current_unit = "pixel"  # mặc định ban đầu là pixel
        self.scale_factor_x = 0
        self.scale_factor_y = 0

        # Thêm thuộc tính để lưu dữ liệu thay vì sử dụng global data
        self.tracking_data_list = []
        self.rois = []  # Lưu trữ với định dạng [(_, rect, name), ...]

        # Thêm thuộc tính để lưu nhiều file đã import với sheets
        self.imported_files = {}  # Dictionary: {file_name: {sheet_name: {tracking_data: [], rois: []}}}
        self.current_file = None
        self.current_sheet = None

        self.setup_ui_connection()

        # Add camera source selection ComboBox programmatically
        self.setup_camera_selection()

        # Add file selection ComboBox
        self.setup_file_selection()

    def setup_ui_connection(self):
        # Kết nối các nút
        self.ui.buttonShowPlots.clicked.connect(self.show_plots)
        self.ui.buttonShowAffinePlots.clicked.connect(self.show_affine_plots)
        self.ui.buttonShowFDDPlots.clicked.connect(self.show_fdd_plots)
        self.ui.buttonShowPlotsTest.clicked.connect(self.show_plots_test)

        # Kết nối menu actions
        self.ui.actionImport_Data_2.triggered.connect(self.import_data)
        self.ui.actionExport_Data_2.triggered.connect(self.export_data)
        
        # Thêm action unimport data nếu tồn tại và ẩn mặc định
        if hasattr(self.ui, 'actionUnimport_Data'):
            self.ui.actionUnimport_Data.triggered.connect(self.unimport_data)
            self.ui.actionUnimport_Data.setVisible(False)  # Ẩn mặc định

    def setup_camera_selection(self):
        """Setup ComboBox for camera source selection (now used for sheet selection)"""
        from PySide6.QtWidgets import QComboBox, QLabel
        
        # Create ComboBox for camera/sheet selection
        self.camera_combo = QComboBox()
        self.camera_combo.setMinimumWidth(150)
        self.camera_combo.setFixedHeight(30)  # Set height to 30px
        
        # Create label
        self.camera_label = QLabel("Sheet:")
        
        # Add to horizontal layout (before the first button)
        self.ui.horizontalLayout.insertWidget(0, self.camera_label)
        self.ui.horizontalLayout.insertWidget(1, self.camera_combo)
        
        # Hide by default
        self.camera_combo.hide()
        self.camera_label.hide()
        
        # Connect to selection handler
        self.camera_combo.currentTextChanged.connect(self.on_sheet_selection_changed)

    def setup_file_selection(self):
        """Setup ComboBox for imported file selection"""
        # Create ComboBox for file selection
        self.file_combo = QComboBox()
        self.file_combo.setMinimumWidth(200)
        self.file_combo.setFixedHeight(30)
        
        # Create label
        self.file_label = QLabel("Imported Files:")
        
        # Add to horizontal layout (after camera selection)
        self.ui.horizontalLayout.insertWidget(2, self.file_label)
        self.ui.horizontalLayout.insertWidget(3, self.file_combo)
        
        # Hide by default
        self.file_combo.hide()
        self.file_label.hide()
        
        # Connect to selection handler
        self.file_combo.currentTextChanged.connect(self.on_file_selection_changed)

    # Thêm các phương thức setter và getter cho dữ liệu
    def set_tracking_data_list(self, data_list):
        self.tracking_data_list = data_list
        self.update_tables()

    def set_rois(self, rois):
        self.rois = rois
        self.update_tables()

    def get_tracking_data_list(self):
        return self.tracking_data_list

    def get_rois(self):
        return self.rois

    def get_roi_name_list(self):
        return [name for _, _, name in self.rois] if self.rois else []

    def populate_table(self):
        """Điền dữ liệu vào bảng tableDataTracking (QTableView)."""
        roi_name_list = self.get_roi_name_list()
        tracking_data_list = self.tracking_data_list

        if not tracking_data_list or not roi_name_list:
            # Nếu không có dữ liệu, xóa model để bảng trống
            self.ui.tableDataTracking.setModel(None)
            return

        num_points = len(tracking_data_list[0])  # Số bước thời gian
        num_rois = len(tracking_data_list)  # Số ROI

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
                model.setItem(row, 1 + 2 * col, QStandardItem(f"{dx:.2f}"))
                model.setItem(row, 2 + 2 * col, QStandardItem(f"{dy:.2f}"))

    def populate_roi_table(self):
        """Điền dữ liệu tóm tắt cho từng ROI vào bảng tableDataRois (QTableWidget)."""
        table = self.ui.tableDataRois
        rois = self.rois

        if not rois:
            # Nếu không có dữ liệu, đặt số hàng về 0 để bảng trống
            table.setRowCount(0)
            return

        # Chuẩn bị bảng
        table.setRowCount(len(rois))
        table.setColumnCount(4)  # ROI name, Position, WxH, WxH(mm)
        headers = ["ROI name", "Position", "W×H", "W×H(mm)"]
        table.setHorizontalHeaderLabels(headers)

        # Điền dữ liệu
        for i, (_, rect, name) in enumerate(rois):
            # ROIs Name column
            table.setItem(i, 0, QTableWidgetItem(name))

            # Position column
            table.setItem(i, 1, QTableWidgetItem(f"({rect[0]}, {rect[1]})"))

            # W×H column
            width = rect[2] - rect[0]
            height = rect[3] - rect[1]
            table.setItem(i, 2, QTableWidgetItem(f"{width} × {height}"))

            # WxH(mm) column with input
            mm_input = QLineEdit()
            mm_input.setText("23x23")  # Default value
            table.setCellWidget(i, 3, mm_input)

    def delete_roi(self, row):
        """Xóa ROI khỏi danh sách và cập nhật bảng"""
        if 0 <= row < len(self.rois):
            del self.rois[row]
            self.update_tables()

    def update_tables(self):
        """Cập nhật cả hai bảng dữ liệu"""
        self.populate_table()
        self.populate_roi_table()

    def show_plots(self):
        """Hiển thị đồ thị dữ liệu theo dõi"""
        tracking_data_list = self.tracking_data_list
        roi_name_list = self.get_roi_name_list()

        if not tracking_data_list:
            QMessageBox.information(self, "No Data", "No tracking data available for plotting.")
            return

        self.plots_window = PlotsTrackingData(tracking_data_list, self, roi_name_list)
        self.plots_window.showMaximized()

    def show_affine_plots(self):
        """Hiển thị đồ thị affine"""
        tracking_data_list = self.tracking_data_list
        if not tracking_data_list:
            QMessageBox.information(self, "No Data", "No tracking data available for affine plotting.")
            return

        # TODO: Gọi logic hiển thị Affine plots
        QMessageBox.information(self, "Show Affine Plots", "Hiển thị đồ thị affine.")

    def show_fdd_plots(self):
        """Hiển thị đồ thị FDD (Frequency Domain Decomposition)"""
        tracking_data_list = self.tracking_data_list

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

    def show_plots_test(self):
        """Hiển thị đồ thị thử nghiệm"""
        QMessageBox.information(self, "Show Plots Test", "Hiển thị đồ thị thử nghiệm.")
        # TODO: Implement test plots logic

    def export_data(self):
        """Xuất dữ liệu ra file Excel với nhiều sheet cho từng nguồn"""
        # Kiểm tra xem có dữ liệu để xuất không
        has_imported_data = bool(self.imported_files)
        has_current_data = bool(self.tracking_data_list and self.rois)
        has_dual_data = hasattr(self, 'dual_tracking_data') and bool(self.dual_tracking_data)
        
        if not has_imported_data and not has_current_data and not has_dual_data:
            QMessageBox.warning(self, "Xuất dữ liệu", "Không có dữ liệu để xuất.")
            return

        file_path, _ = QFileDialog.getSaveFileName(self, "Lưu file Excel", "", "Excel Files (*.xlsx)")
        if not file_path:
            return

        try:
            with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
                # Xuất dữ liệu từ imported files
                if has_imported_data:
                    for file_name, sheets in self.imported_files.items():
                        for sheet_name, data in sheets.items():
                            tracking_data_list = data['tracking_data']
                            rois = data['rois']
                            roi_name_list = [name for _, _, name in rois]

                            # Tạo sheet name unique
                            export_sheet_name = f"{file_name}_{sheet_name}" if len(self.imported_files) > 1 else sheet_name
                            export_sheet_name = export_sheet_name[:31]  # Excel sheet name limit

                            # **Tạo DataFrame tracking data**
                            if tracking_data_list and roi_name_list:
                                self.export_tracking_data_to_sheet(writer, tracking_data_list, roi_name_list, export_sheet_name)

                # Xuất dữ liệu từ dual tracking data (nhiều nguồn camera)
                if has_dual_data:
                    for source_name, source_data in self.dual_tracking_data.items():
                        if 'tracking_data' in source_data and 'rois' in source_data:
                            tracking_data_list = source_data['tracking_data']
                            rois = source_data['rois']
                            roi_name_list = [name for _, _, name in rois]
                            
                            if tracking_data_list and roi_name_list:
                                # Tạo sheet name cho từng nguồn
                                sheet_name = source_name.capitalize()  # Basler, Rtsp, Video
                                self.export_tracking_data_to_sheet(writer, tracking_data_list, roi_name_list, sheet_name)

                # Xuất dữ liệu hiện tại nếu không có imported files và dual data
                if has_current_data and not has_imported_data:
                    roi_name_list = self.get_roi_name_list()
                    self.export_tracking_data_to_sheet(writer, self.tracking_data_list, roi_name_list, "CurrentData")

            QMessageBox.information(self, "Xuất dữ liệu", f"Dữ liệu đã được xuất thành công:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Lỗi", f"Lỗi khi xuất dữ liệu:\n{str(e)}")

    def export_tracking_data_to_sheet(self, writer, tracking_data_list, roi_name_list, sheet_name):
        """Helper method để xuất tracking data vào sheet"""
        if not tracking_data_list or not roi_name_list:
            return
            
        num_points = len(tracking_data_list[0])
        columns = ['Thời gian (s)']
        for roi_name in roi_name_list:
            columns.extend([f'{roi_name} DX', f'{roi_name} DY'])

        data_rows = []
        for row in range(num_points):
            time = tracking_data_list[0][row][5]
            row_data = [time]
            for tracking_data in tracking_data_list:
                dx = tracking_data[row][3]
                dy = tracking_data[row][4]
                row_data.extend([dx, dy])
            data_rows.append(row_data)

        df_tracking = pd.DataFrame(data_rows, columns=columns)
        df_tracking.to_excel(writer, sheet_name=sheet_name, index=False)

    def import_data(self):
        """Nhập nhiều file Excel với nhiều sheet và lưu trữ trong dictionary"""
        file_paths, _ = QFileDialog.getOpenFileNames(self, "Chọn file Excel", "", "Excel Files (*.xlsx)")
        if not file_paths:
            return

        imported_count = 0
        for file_path in file_paths:
            try:
                # Đọc tất cả sheet names từ file
                excel_file = pd.ExcelFile(file_path)
                file_name = os.path.basename(file_path)
                
                # Khởi tạo dictionary cho file này
                if file_name not in self.imported_files:
                    self.imported_files[file_name] = {}

                # Duyệt qua từng sheet
                for sheet_name in excel_file.sheet_names:
                    try:
                        # Thử đọc dữ liệu từ sheet
                        df_data = pd.read_excel(file_path, sheet_name=sheet_name)
                        
                        # Kiểm tra format dữ liệu - tìm sheet có dữ liệu tracking
                        if 'Thời gian (s)' in df_data.columns:
                            # Đây là sheet tracking data
                            tracking_data, rois = self.parse_tracking_sheet(df_data, sheet_name)
                            
                            if tracking_data and rois:  # Chỉ lưu nếu có dữ liệu hợp lệ
                                self.imported_files[file_name][sheet_name] = {
                                    'tracking_data': tracking_data,
                                    'rois': rois
                                }
                        
                        # Kiểm tra format cũ với TrackingData và ROIData sheets
                        elif sheet_name == 'TrackingData':
                            # Đọc ROIData sheet
                            try:
                                df_roi = pd.read_excel(file_path, sheet_name='ROIData')
                                tracking_data, rois = self.parse_old_format(df_data, df_roi)
                                
                                if tracking_data and rois:
                                    # Sử dụng tên file làm tên sheet cho format cũ
                                    sheet_display_name = file_name.replace('.xlsx', '')
                                    self.imported_files[file_name][sheet_display_name] = {
                                        'tracking_data': tracking_data,
                                        'rois': rois
                                    }
                            except Exception as e:
                                print(f"Lỗi khi đọc ROIData sheet: {str(e)}")
                                continue
                            
                    except Exception as e:
                        print(f"Lỗi khi đọc sheet {sheet_name}: {str(e)}")
                        continue

                if self.imported_files[file_name]:  # Nếu có ít nhất 1 sheet hợp lệ
                    imported_count += 1
                else:
                    del self.imported_files[file_name]  # Xóa file nếu không có sheet hợp lệ

            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Lỗi khi nhập file {os.path.basename(file_path)}:\n{str(e)}")

        if imported_count > 0:
            # Cập nhật ComboBox với danh sách file đã import
            self.update_file_combo()
            
            # Hiển thị file đầu tiên
            if self.imported_files:
                first_file = list(self.imported_files.keys())[0]
                self.file_combo.setCurrentText(first_file)
                self.load_file_data(first_file)

            QMessageBox.information(self, "Nhập dữ liệu", f"Đã nhập thành công {imported_count} file(s).")

    def parse_tracking_sheet(self, df_data, sheet_name):
        """Parse dữ liệu tracking từ sheet"""
        # Tạo ROIs giả lập từ tên cột
        rois = []
        tracking_data_list = []
        
        # Tìm các cột DX, DY
        roi_columns = {}
        for col in df_data.columns:
            if ' DX' in col:
                roi_name = col.replace(' DX', '')
                if roi_name not in roi_columns:
                    roi_columns[roi_name] = {}
                roi_columns[roi_name]['dx'] = col
            elif ' DY' in col:
                roi_name = col.replace(' DY', '')
                if roi_name not in roi_columns:
                    roi_columns[roi_name] = {}
                roi_columns[roi_name]['dy'] = col

        # Tạo ROIs và tracking data
        for i, (roi_name, cols) in enumerate(roi_columns.items()):
            if 'dx' in cols and 'dy' in cols:
                # Tạo ROI giả lập
                rect = (i * 100, i * 100, (i + 1) * 100, (i + 1) * 100)
                rois.append((None, rect, roi_name))
                
                # Tạo tracking data
                tracking_data = []
                for _, row in df_data.iterrows():
                    time = row['Thời gian (s)']
                    dx = row[cols['dx']]
                    dy = row[cols['dy']]
                    tracking_data.append((None, None, None, dx, dy, time))
                
                tracking_data_list.append(tracking_data)

        return tracking_data_list, rois

    def parse_old_format(self, df_tracking, df_roi):
        """Parse dữ liệu từ format cũ với TrackingData và ROIData sheets"""
        try:
            # Đọc ROI data
            rois = []
            for _, row in df_roi.iterrows():
                roi_name = row['ROI name']
                x1 = row['x1']
                y1 = row['y1']
                x2 = row['x2']
                y2 = row['y2']
                rect = (x1, y1, x2, y2)
                rois.append((None, rect, roi_name))

            # Đọc tracking data
            roi_name_list = [name for _, _, name in rois]
            num_rois = len(roi_name_list)
            tracking_data_list = [[] for _ in range(num_rois)]

            for _, row in df_tracking.iterrows():
                time = row['Thời gian (s)']
                for i, roi_name in enumerate(roi_name_list):
                    dx = row[f'{roi_name} DX']
                    dy = row[f'{roi_name} DY']
                    tracking_data_list[i].append((None, None, None, dx, dy, time))

            return tracking_data_list, rois
            
        except Exception as e:
            print(f"Lỗi khi parse format cũ: {str(e)}")
            return [], []

    def update_file_combo(self):
        """Cập nhật ComboBox với danh sách file đã import"""
        self.file_combo.clear()
        for file_name in self.imported_files.keys():
            self.file_combo.addItem(file_name)
        
        # Show/hide based on whether there are imported files
        if self.imported_files:
            self.file_combo.show()
            self.file_label.show()
            # Hide unimport action if exists
            if hasattr(self.ui, 'actionUnimport_Data'):
                self.ui.actionUnimport_Data.setVisible(True)
        else:
            self.file_combo.hide()
            self.file_label.hide()
            # Hide unimport action if exists
            if hasattr(self.ui, 'actionUnimport_Data'):
                self.ui.actionUnimport_Data.setVisible(False)

    def load_file_data(self, file_name):
        """Load dữ liệu từ file được chọn và cập nhật sheet ComboBox"""
        if file_name in self.imported_files:
            self.current_file = file_name
            
            # Clear dual data mode
            if hasattr(self, 'dual_tracking_data'):
                self.dual_tracking_data = {}
            
            # Cập nhật sheet ComboBox
            self.camera_combo.clear()
            sheets = list(self.imported_files[file_name].keys())
            
            for sheet_name in sheets:
                self.camera_combo.addItem(sheet_name)
            
            # Hiển thị sheet đầu tiên
            if sheets:
                self.camera_combo.show()
                self.camera_label.show()
                # Update label to show it's for sheets
                self.camera_label.setText("Sheet:")
                self.current_sheet = sheets[0]
                self.camera_combo.setCurrentText(sheets[0])
                self.load_sheet_data(file_name, sheets[0])
            else:
                self.camera_combo.hide()
                self.camera_label.hide()

    def load_sheet_data(self, file_name, sheet_name):
        """Load dữ liệu từ sheet được chọn"""
        if file_name in self.imported_files and sheet_name in self.imported_files[file_name]:
            sheet_data = self.imported_files[file_name][sheet_name]
            self.tracking_data_list = sheet_data['tracking_data']
            self.rois = sheet_data['rois']
            self.current_sheet = sheet_name
            self.update_tables()

    def on_file_selection_changed(self, file_name):
        """Xử lý khi chọn file khác"""
        if file_name and file_name in self.imported_files:
            self.load_file_data(file_name)

    def on_sheet_selection_changed(self, sheet_name):
        """Xử lý khi chọn sheet khác"""
        # Nếu đang trong chế độ imported files
        if self.current_file and sheet_name and sheet_name in self.imported_files[self.current_file]:
            self.load_sheet_data(self.current_file, sheet_name)
        # Nếu đang trong chế độ dual tracking data (camera sources)
        elif hasattr(self, 'dual_tracking_data') and self.dual_tracking_data:
            self.load_dual_data_source(sheet_name)

    def load_dual_data_source(self, source_name):
        """Load dữ liệu từ dual tracking data source"""
        if not hasattr(self, 'dual_tracking_data') or not self.dual_tracking_data:
            return
            
        source_key = source_name.lower()  # Convert to lowercase for matching
        
        if source_key in self.dual_tracking_data:
            source_data = self.dual_tracking_data[source_key]
            if 'tracking_data' in source_data and 'rois' in source_data:
                self.tracking_data_list = source_data['tracking_data']
                self.rois = source_data['rois']
                self.update_tables()

    def set_dual_tracking_data(self, dual_data):
        """Set tracking data from both cameras"""
        self.dual_tracking_data = dual_data
        
        # Clear any current file selection since we're switching to dual mode
        self.current_file = None
        self.current_sheet = None
        
        # Populate camera ComboBox với tên nguồn
        self.camera_combo.clear()
        
        if 'basler' in dual_data:
            self.camera_combo.addItem("Basler")
        if 'rtsp' in dual_data:
            self.camera_combo.addItem("RTSP")
        if 'video' in dual_data:
            self.camera_combo.addItem("Video")
        
        # Show camera selection if there's dual data
        if dual_data:
            self.camera_combo.show()
            self.camera_label.show()
            # Update label to show it's for camera sources
            self.camera_label.setText("Camera Source:")
        
        # Set default to Basler if available, otherwise first available
        if 'basler' in dual_data:
            self.camera_combo.setCurrentText("Basler")
            self.tracking_data_list = dual_data['basler']['tracking_data']
            self.rois = dual_data['basler']['rois']
        elif 'video' in dual_data:
            self.camera_combo.setCurrentText("Video")
            self.tracking_data_list = dual_data['video']['tracking_data']
            self.rois = dual_data['video']['rois']
        elif 'rtsp' in dual_data:
            self.camera_combo.setCurrentText("RTSP")
            self.tracking_data_list = dual_data['rtsp']['tracking_data']
            self.rois = dual_data['rtsp']['rois']
        
        self.update_tables()
    
    def get_dual_tracking_data(self):
        """Get dual tracking data"""
        return getattr(self, 'dual_tracking_data', {})

    def on_camera_source_changed(self, source_name):
        """Handle camera source selection change (legacy method, now redirects to sheet selection)"""
        self.on_sheet_selection_changed(source_name)

    def show_window(self):
        """Phương thức hiển thị cửa sổ."""
        self.show()

    def unimport_data(self):
        """Hiển thị dialog để chọn file cần unimport"""
        if not self.imported_files:
            QMessageBox.information(self, "Thông báo", "Không có file nào đã được import.")
            return

        dialog = UnimportDialog(self.imported_files, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            files_to_remove, sheets_to_remove = dialog.get_selected_items()
            if files_to_remove or sheets_to_remove:
                self.remove_imported_items(files_to_remove, sheets_to_remove)

    def remove_imported_items(self, files_to_remove, sheets_to_remove):
        """Xóa các file và sheet đã chọn khỏi danh sách imported files"""
        removed_count = 0
        
        # Xóa các sheet cụ thể
        for file_name, sheet_name in sheets_to_remove:
            if file_name in self.imported_files and sheet_name in self.imported_files[file_name]:
                del self.imported_files[file_name][sheet_name]
                removed_count += 1
                
                # Nếu file không còn sheet nào, xóa file
                if not self.imported_files[file_name]:
                    del self.imported_files[file_name]
        
        # Xóa các file hoàn toàn
        for file_name in files_to_remove:
            if file_name in self.imported_files:
                removed_count += len(self.imported_files[file_name])
                del self.imported_files[file_name]

        # Cập nhật ComboBox (sẽ tự động hide nếu không còn file)
        self.update_file_combo()

        # Nếu không còn file nào, xóa dữ liệu hiện tại
        if not self.imported_files:
            self.tracking_data_list = []
            self.rois = []
            self.current_file = None
            self.current_sheet = None
            self.update_tables()
        else:
            # Nếu file hiện tại bị xóa, chuyển sang file đầu tiên còn lại
            if self.current_file not in self.imported_files:
                first_file = list(self.imported_files.keys())[0]
                self.file_combo.setCurrentText(first_file)
                self.load_file_data(first_file)
            elif self.current_sheet and self.current_sheet not in self.imported_files[self.current_file]:
                # Nếu sheet hiện tại bị xóa, chuyển sang sheet đầu tiên còn lại
                remaining_sheets = list(self.imported_files[self.current_file].keys())
                if remaining_sheets:
                    self.camera_combo.setCurrentText(remaining_sheets[0])
                    self.load_sheet_data(self.current_file, remaining_sheets[0])

        QMessageBox.information(self, "Thông báo", f"Đã xóa {removed_count} item(s) khỏi danh sách.")


class UnimportDialog(QDialog):
    def __init__(self, imported_files, parent=None):
        super().__init__(parent)
        self.imported_files = imported_files
        self.checkboxes = {}
        self.setup_ui()

    def setup_ui(self):
        self.setWindowTitle("Unimport Data Files")
        self.setModal(True)
        self.resize(500, 400)

        layout = QVBoxLayout()

        # Thêm label hướng dẫn
        info_label = QLabel("Chọn file(s) hoặc sheet(s) cần xóa khỏi danh sách:")
        layout.addWidget(info_label)

        # Tạo tree structure cho files và sheets
        from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabel("Files and Sheets")
        
        # Tạo tree items
        for file_name, sheets in self.imported_files.items():
            file_item = QTreeWidgetItem([file_name])
            file_item.setFlags(file_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            file_item.setCheckState(0, Qt.CheckState.Unchecked)
            file_item.setData(0, Qt.ItemDataRole.UserRole, ('file', file_name))
            
            for sheet_name in sheets.keys():
                sheet_item = QTreeWidgetItem([sheet_name])
                sheet_item.setFlags(sheet_item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                sheet_item.setCheckState(0, Qt.CheckState.Unchecked)
                sheet_item.setData(0, Qt.ItemDataRole.UserRole, ('sheet', file_name, sheet_name))
                file_item.addChild(sheet_item)
            
            self.tree_widget.addTopLevelItem(file_item)
        
        self.tree_widget.expandAll()
        layout.addWidget(self.tree_widget)

        # Thêm nút Select All và Deselect All
        select_all_btn = QPushButton("Select All")
        deselect_all_btn = QPushButton("Deselect All")
        select_all_btn.clicked.connect(self.select_all)
        deselect_all_btn.clicked.connect(self.deselect_all)

        from PySide6.QtWidgets import QHBoxLayout
        button_layout = QHBoxLayout()
        button_layout.addWidget(select_all_btn)
        button_layout.addWidget(deselect_all_btn)
        layout.addLayout(button_layout)

        # Thêm OK và Cancel buttons
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

        self.setLayout(layout)

    def select_all(self):
        """Chọn tất cả items"""
        for i in range(self.tree_widget.topLevelItemCount()):
            item = self.tree_widget.topLevelItem(i)
            item.setCheckState(0, Qt.CheckState.Checked)
            for j in range(item.childCount()):
                child = item.child(j)
                child.setCheckState(0, Qt.CheckState.Checked)

    def deselect_all(self):
        """Bỏ chọn tất cả items"""
        for i in range(self.tree_widget.topLevelItemCount()):
            item = self.tree_widget.topLevelItem(i)
            item.setCheckState(0, Qt.CheckState.Unchecked)
            for j in range(item.childCount()):
                child = item.child(j)
                child.setCheckState(0, Qt.CheckState.Unchecked)

    def get_selected_items(self):
        """Trả về danh sách file và sheet được chọn"""
        files_to_remove = []
        sheets_to_remove = []
        
        for i in range(self.tree_widget.topLevelItemCount()):
            item = self.tree_widget.topLevelItem(i)
            item_data = item.data(0, Qt.ItemDataRole.UserRole)
            
            if item.checkState(0) == Qt.CheckState.Checked:
                # File được chọn - xóa toàn bộ file
                files_to_remove.append(item_data[1])
            else:
                # Kiểm tra các sheet con
                for j in range(item.childCount()):
                    child = item.child(j)
                    if child.checkState(0) == Qt.CheckState.Checked:
                        child_data = child.data(0, Qt.ItemDataRole.UserRole)
                        sheets_to_remove.append((child_data[1], child_data[2]))
        
        return files_to_remove, sheets_to_remove