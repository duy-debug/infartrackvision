import asyncio

from PySide6 import QtWidgets
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import QMessageBox, QMainWindow, QTableWidgetItem, QLineEdit, QPushButton
from gui.identify_targets.identify_targets_view import Ui_MainWindow


class IdentifyTargetsController(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)

        self.source_manager = None
        self.roi_manager = None
        self.basler_source_id = None
        self.rtsp_source_id = None
        self.selected_source_id = None
        
        # Task management to prevent concurrent operations
        self.current_roi_task = None

        self.setup_ui_connection()

    def setup_ui_connection(self):
        # Connect buttons directly to the ROI manager's methods
        self.ui.buttonSelectROIs.clicked.connect(self.on_select_roi_clicked)
        self.ui.buttonDetectROIs.clicked.connect(self.on_detect_roi_clicked)
        
        # Setup source selection ComboBox
        self.setup_source_combobox()
        
        self.setup_table()

    def setup_source_combobox(self):
        """Setup ComboBox for source selection"""
        # Connect to the actual ComboBox from UI
        if hasattr(self.ui, 'comboBoxChooseSource'):
            self.ui.comboBoxChooseSource.clear()
            self.ui.comboBoxChooseSource.activated[int].connect(self.on_source_selected)
        
    def on_source_selected(self, index):
        """Handle source selection from ComboBox"""
        if hasattr(self.ui, 'comboBoxChooseSource'):
            source_data = self.ui.comboBoxChooseSource.itemData(index)
            if source_data:
                self.selected_source_id = source_data
    
    def populate_source_combobox(self):
        """Populate ComboBox with available sources"""
        if not hasattr(self.ui, 'comboBoxChooseSource'):
            return
            
        self.ui.comboBoxChooseSource.clear()
        
        if self.basler_source_id:
            self.ui.comboBoxChooseSource.addItem("Basler Camera", self.basler_source_id)
            
        if self.rtsp_source_id:
            self.ui.comboBoxChooseSource.addItem("RTSP Camera", self.rtsp_source_id)
            
        if hasattr(self, 'video_source_id') and self.video_source_id:
            self.ui.comboBoxChooseSource.addItem("Video Source", self.video_source_id)
        
        # Select first item by default
        if self.ui.comboBoxChooseSource.count() > 0:
            self.ui.comboBoxChooseSource.setCurrentIndex(0)
            self.selected_source_id = self.ui.comboBoxChooseSource.itemData(0)

    async def _cancel_current_task(self):
        """Cancel current ROI task if running"""
        if self.current_roi_task and not self.current_roi_task.done():
            self.current_roi_task.cancel()
            try:
                await self.current_roi_task
            except asyncio.CancelledError:
                pass
            self.current_roi_task = None

    def on_select_roi_clicked(self):
        """Handle Select ROI button click"""
        # Create task and run in the current event loop
        loop = asyncio.get_event_loop()
        # Cancel any existing task first
        if self.current_roi_task and not self.current_roi_task.done():
            return  # Prevent concurrent tasks
        self.current_roi_task = loop.create_task(self._async_select_roi())

    def on_detect_roi_clicked(self):
        """Handle Detect ROI button click"""
        # Create task and run in the current event loop
        loop = asyncio.get_event_loop()
        # Cancel any existing task first
        if self.current_roi_task and not self.current_roi_task.done():
            return  # Prevent concurrent tasks
        self.current_roi_task = loop.create_task(self._async_auto_detect_qr_roi())

    def setup_table(self):
        """Setup table structure for displaying ROIs"""
        table = self.ui.tableListROIs
        table.setColumnCount(6)  # Added one more column for source
        table.setHorizontalHeaderLabels(["ROIs Name", "Position", "W×H(pixel)", "WxH(mm)", "Source", "Action"])
        table.setEditTriggers(table.EditTrigger.DoubleClicked | table.EditTrigger.EditKeyPressed)
        table.cellChanged.connect(self.handle_cell_changed)

        # Align header labels to the left
        for i in range(table.columnCount()):
            header_item = table.horizontalHeaderItem(i)
            if header_item:
                header_item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        # Make ROI Name column stretch to use available space
        table.horizontalHeader().setSectionResizeMode(0, QtWidgets.QHeaderView.Stretch)

        # Set reasonable widths for other columns
        table.horizontalHeader().setSectionResizeMode(1, QtWidgets.QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QtWidgets.QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(3, QtWidgets.QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(4, QtWidgets.QHeaderView.ResizeToContents)

        # Set action column to be wide enough for buttons
        table.horizontalHeader().setSectionResizeMode(5, QtWidgets.QHeaderView.Interactive)
        table.setColumnWidth(5, 120)  # Wide enough for the delete button

    def update_table(self):
        """Update the table with ROIs from roi_manager"""
        if self.roi_manager is None:
            return

        rois = self.roi_manager.get_rois()
        table = self.ui.tableListROIs
        table.blockSignals(True)

        # Set row count
        table.setRowCount(len(rois))

        for i, roi_data in enumerate(rois):
            # Handle both old format (template, rect, name) and new format (template, rect, name, source_id)
            meta = None
            if len(roi_data) == 3:
                template, rect, name = roi_data
                source_id = "Unknown"
            elif len(roi_data) == 4:
                template, rect, name, source_id = roi_data
            elif len(roi_data) >= 5:
                template, rect, name, source_id, meta = roi_data[:5]
            else:
                continue  # Skip invalid ROI data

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
            if isinstance(meta, dict) and meta.get('type') == 'targetFitQR':
                mm_input.setText(str(meta.get('qr_side_mm', 0.0) or 0.0))
                mm_input.setPlaceholderText("QR side (mm)")
                # Allow editing; update meta when user finishes editing.
                mm_input.editingFinished.connect(lambda row=i, le=mm_input: self._update_qr_side_mm(row, le))
            else:
                mm_input.setText("23x23")  # Default value
            table.setCellWidget(i, 3, mm_input)

            # Source column
            if source_id == self.basler_source_id:
                source_name = "Basler"
            elif source_id == self.rtsp_source_id:
                source_name = "RTSP"
            elif hasattr(self, 'video_source_id') and source_id == self.video_source_id:
                source_name = "Video"
            else:
                source_name = "Unknown"
            table.setItem(i, 4, QTableWidgetItem(source_name))

            # Action column with delete button
            delete_button = QPushButton("Delete")
            delete_button.setFixedSize(100, 30)

            # Kết nối nút xóa với lambda hàm, lưu chỉ số hàng hiện tại
            row_num = i  # Lưu trữ i trong một biến để tránh nó thay đổi trong lambda
            delete_button.clicked.connect(lambda checked, row=row_num: self.delete_roi(row))

            # Create a widget to hold the button
            action_widget = QtWidgets.QWidget()
            action_layout = QtWidgets.QHBoxLayout(action_widget)
            action_layout.setContentsMargins(0, 0, 0, 0)
            action_layout.addWidget(delete_button)

            # Set the widget as the cell content
            table.setCellWidget(i, 5, action_widget)

        table.blockSignals(False)

    def _update_qr_side_mm(self, row, line_edit):
        try:
            if self.roi_manager is None:
                return

            rois = self.roi_manager.get_rois()
            if not (0 <= row < len(rois)):
                return

            roi_data = rois[row]
            if len(roi_data) < 5:
                return

            template, rect, name, source_id, meta = roi_data[:5]
            if not isinstance(meta, dict) or meta.get('type') != 'targetFitQR':
                return

            try:
                qr_side_mm = float(line_edit.text().strip())
            except Exception:
                qr_side_mm = 0.0

            roi_width_px = int(rect[2] - rect[0])
            roi_height_px = int(rect[3] - rect[1])
            sfx = (qr_side_mm / roi_width_px) if (qr_side_mm > 0 and roi_width_px > 0) else 0.0
            sfy = (qr_side_mm / roi_height_px) if (qr_side_mm > 0 and roi_height_px > 0) else 0.0

            meta = dict(meta)
            meta['qr_side_mm'] = float(qr_side_mm)
            meta['roi_width_px'] = roi_width_px
            meta['roi_height_px'] = roi_height_px
            meta['sfx'] = float(sfx)
            meta['sfy'] = float(sfy)

            # Preserve tuple shape
            rois[row] = (template, rect, name, source_id, meta)
        except Exception:
            pass

    @Slot(int, int)
    def handle_cell_changed(self, row, column):
        """Handle cell changes in the table (for renaming ROIs)"""
        if self.roi_manager is None:
            return

        if column == 0:  # ROI Name column
            rois = self.roi_manager.get_rois()
            if 0 <= row < len(rois):
                new_name = self.ui.tableListROIs.item(row, column).text()
                roi_data = rois[row]
                
                # Handle both old and new format
                if len(roi_data) == 3:
                    template, rect, _ = roi_data
                    rois[row] = (template, rect, new_name)
                elif len(roi_data) == 4:
                    template, rect, _, source_id = roi_data
                    rois[row] = (template, rect, new_name, source_id)
                elif len(roi_data) >= 5:
                    template, rect, _, source_id, meta = roi_data[:5]
                    rois[row] = (template, rect, new_name, source_id, meta)

    def delete_roi(self, row):
        """Delete a ROI at the specified row"""
        if self.roi_manager is None:
            return

        if hasattr(self.roi_manager, 'delete_roi'):
            self.roi_manager.delete_roi(row)
        else:
            # If no delete method exists, modify the ROIs list directly
            rois = self.roi_manager.get_rois()
            if 0 <= row < len(rois):
                del rois[row]

        # Update the table to reflect the changes
        self.update_table()

    def set_source_manager(self, source_manager):
        """Thiết lập SourceManager cho controller."""
        self.source_manager = source_manager

    def set_roi_manager(self, roi_manager, basler_source_id, rtsp_source_id=None, video_source_id=None):
        """Thiết lập ROIManager cho controller với cả hai source IDs."""
        self.roi_manager = roi_manager
        self.basler_source_id = basler_source_id
        self.rtsp_source_id = rtsp_source_id
        self.video_source_id = video_source_id
        
        # Populate ComboBox with available sources
        self.populate_source_combobox()

    async def get_frame(self):
        """Get a frame from the selected source"""
        if self.source_manager is None:
            QMessageBox.critical(self, "Error", "SourceManager not set.")
            return None

        if self.selected_source_id is None:
            QMessageBox.critical(self, "Error", "Please select a camera source from the dropdown.")
            return None

        try:
            # Get a frame from the selected source
            frame = await self.source_manager.get_frame(self.selected_source_id)

            if frame is None:
                QMessageBox.critical(self, "Error", f"Failed to get frame from selected source: {self.selected_source_id}")
                return None

            return frame
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error getting frame: {str(e)}")
            return None

    async def _async_select_roi(self):
        """Asynchronous method to select ROIs"""
        try:
            if self.roi_manager is None:
                QMessageBox.critical(self, "Error", "ROIManager not set.")
                return

            # Get the frame
            frame = await self.get_frame()

            if frame is not None:
                # Use run_in_executor to offload blocking ROI selection to a thread pool
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, lambda: self.roi_manager.select_roi(frame, self.selected_source_id))
                # Update the table after selecting ROIs
                self.update_table()
        except asyncio.CancelledError:
            pass  # Task was cancelled, clean exit
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error selecting ROI: {str(e)}")
        finally:
            # Mark task as completed
            self.current_roi_task = None

    async def _async_auto_detect_qr_roi(self):
        """Asynchronous method to auto-detect QR ROIs"""
        try:
            if self.roi_manager is None:
                QMessageBox.critical(self, "Error", "ROIManager not set.")
                return

            # Get the frame
            frame = await self.get_frame()

            if frame is not None:
                # Use run_in_executor to offload blocking QR detection to a thread pool
                loop = asyncio.get_event_loop()
                await loop.run_in_executor(None, lambda: self.roi_manager.toggle_auto_detect_qr_roi(frame, self.selected_source_id))
                # Update the table after detecting ROIs
                self.update_table()
        except asyncio.CancelledError:
            pass  # Task was cancelled, clean exit
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error detecting QR ROI: {str(e)}")
        finally:
            # Mark task as completed
            self.current_roi_task = None

    def show_window(self):
        """Phương thức hiển thị cửa sổ."""
        if self.source_manager is None:
            QMessageBox.critical(self, "Error", "SourceManager not set.")
            return

        if self.roi_manager is None:
            QMessageBox.critical(self, "Error", "ROIManager not set.")
            return

        self.update_table()
        self.show()

    async def cleanup(self):
        """Cleanup method to cancel any running tasks"""
        await self._cancel_current_task()
