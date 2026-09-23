"""
Optimized InfarTrack Vision Controller - Modular Architecture
Tách class thành các module nhỏ để dễ maintain, không động vào file gốc
"""
import asyncio
import logging
import time
import os
import sqlite3
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QMainWindow, QInputDialog, QMessageBox, QApplication
from qasync import asyncSlot

from gui.advanced_settings.advanced_settings_controller import AdvancedSettingsController
from gui.identify_targets.identify_targets_controller import IdentifyTargetsController
from gui.infar_track_vision.infar_track_vision_view import Ui_MainWindow
from gui.targets_displacement.targets_displacement_controller import TargetsDisplacementController
from gui.infar_track_vision.simple_frame_buffer import SimpleFrameBuffer
from gui.infar_track_vision.frame_signal_optimized import FrameSignalOptimized
from gui.infar_track_vision.camera_manager_optimized import CameraManagerOptimized
from gui.infar_track_vision.frame_renderer_optimized import FrameRendererOptimized
from gui.infar_track_vision.graphics_view_manager import GraphicsViewManager
from roi.roi_manager import Roi
from sql_lite_handle import SQLiteTrackingLogger
from sources.source_manager import SourceManager
from tracking.tracking_controller import Tracking
from utils.dialog_processing import showDialog

logger = logging.getLogger(__name__)

def save_rtsp_url(url):
    """Save RTSP URL to file"""
    try:
        config_dir = "config"
        if not os.path.exists(config_dir):
            os.makedirs(config_dir)
        
        config_path = os.path.join(config_dir, "rtsp_config.txt")
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(url.strip())
        logger.info(f"RTSP URL saved to {config_path}")
    except Exception as e:
        logger.error(f"Error saving RTSP URL: {e}")


def load_rtsp_url():
    """Load RTSP URL from file"""
    try:
        config_path = os.path.join("config", "rtsp_config.txt")
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                url = f.read().strip()
                if url:
                    logger.info(f"RTSP URL loaded from {config_path}")
                    return url
    except Exception as e:
        logger.error(f"Error loading RTSP URL: {e}")
    return ""


class InfarTrackVisionControllerOptimized(QMainWindow):
    """Optimized main controller with modular architecture"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        
        # Initialize graphics view manager with button management
        self.graphics_manager = GraphicsViewManager(self.ui, self)
        
        # Initialize managers (no frame buffer needed for direct processing)
        self.source_manager = SourceManager()
        self.camera_manager = CameraManagerOptimized(self.source_manager, self)
        self.frame_renderer = FrameRendererOptimized(self.ui)
        self.signal = FrameSignalOptimized()
        
        # Tracking - multi-source tracking for cameras and video
        self.tracking_manager = None  # Basler tracking
        self.rtsp_tracking_manager = None  # RTSP tracking
        self.video_tracking_manager = None  # Video tracking
        self.roi_manager = None
        self.is_tracking = False
        self._tracking_task = None
        self._rtsp_tracking_task = None
        self.gaussian_kernel_size = 3
        self.subpixel_method = 'quadratic'
        self.realtime_history_limit = 600
        self.current_tracking_db_path = None
        self.current_tracking_db_paths = []
        self.active_tracking_logger = None
        self.realtime_window = None
        self._stop_tracking_task = None
        
        # Dialog windows
        self.advanced_settings_window = None
        self.identify_targets_window = None
        self.target_displacement_controller = TargetsDisplacementController(self)
        
        # Simple tracking - no thread pool overhead
        self._tracking_running = False
        
        # Store latest frames for ROI selection mode
        self._latest_basler_frame = None
        self._latest_rtsp_frame = None
        
        # FPS update timer - update every 1 second as requested
        self.fps_timer = QTimer()
        self.fps_timer.timeout.connect(self._update_fps_display)
        self.fps_timer.start(1000)  # Update every 1 second
        
        # Frame progress update timer - update every 500ms for video tracking
        self.frame_progress_timer = QTimer()
        self.frame_progress_timer.timeout.connect(self._update_frame_progress)
        self.frame_progress_timer.start(500)  # Update every 500ms
        
        # Setup UI and connections
        self._setup_ui()
        self._setup_connections()
        
        # IMPORTANT: Must call setup_single_camera_mode() at init like original
        self.setup_single_camera_mode()
        
        # Share pixmap items between graphics manager and frame renderer
        self.frame_renderer.pixmap_item1 = self.graphics_manager.pixmap_item1
        self.frame_renderer.pixmap_item2 = self.graphics_manager.pixmap_item2
        
        # Initialize menu states
        self._update_identify_target_menu_states()
        

    
    def _setup_ui(self):
        """Setup UI components"""
        box = self.ui.comboBoxSubpixelMethod
        box.clear()
        box.addItem("No Interpolation", "none")
        box.addItem("Quadratic Interpolation", "quadratic")
        for i in range(1, 11):
            box.addItem(f"Gaussian {2*i+1}x{2*i+1}", f"gaussian_{i}")
        box.setCurrentIndex(1)
    
    def _setup_connections(self):
        """Setup signal connections"""
        # Frame signals
        self.signal.camera.connect(self._on_basler_frame, Qt.QueuedConnection)
        self.signal.rtsp.connect(self._on_rtsp_frame, Qt.QueuedConnection)
        
        # UI connections
        self.ui.pushButtonStartStopTracking.clicked.connect(self.start_stop_tracking)
        self.ui.pushButtonIdentityTargets.clicked.connect(self.open_identify_targets)
        self.ui.actionAdvanced_Setting.triggered.connect(self.open_advanced_settings)
        self.ui.actionSwitch_to_single_camera.triggered.connect(self.setup_single_camera_mode)
        self.ui.actionSwitch_to_dual_cameras.triggered.connect(self.setup_dual_camera_mode)
        self.ui.comboBoxSource.activated[int].connect(self.on_source_selected)
        if hasattr(self.ui, 'comboBoxSource_2'):
            self.ui.comboBoxSource_2.activated[int].connect(self.on_source2_selected)
        self.ui.comboBoxSubpixelMethod.activated[int].connect(self.on_subpixel_method_changed)
        self.ui.actionExport_Data.triggered.connect(self.open_data_table)
        
        # Add dynamic realtime plots button to a new "Plots" menu
        from PySide6.QtGui import QAction
        from PySide6.QtWidgets import QMenu
        if hasattr(self.ui, 'menubar'):
            self.menuPlots = QMenu("Plots", self.ui.menubar)
            self.ui.menubar.addMenu(self.menuPlots)
            self.actionRealtime_Plots = QAction("Show Realtime Plots", self)
            self.menuPlots.addAction(self.actionRealtime_Plots)
            self.actionRealtime_Plots.triggered.connect(self.show_realtime_plots)
        
        # Identify Target menu connections
        self.ui.actionIdentify_Target_Basler.triggered.connect(self.toggle_identify_target_basler)
        self.ui.actionIdentify_Target_RTSP.triggered.connect(self.toggle_identify_target_rtsp)
        self.ui.actionDouble_Identify_Target.triggered.connect(self.toggle_double_identify_target)
        self.ui.actionContinuous_Display.triggered.connect(self.set_continuous_display_mode)
        
        # Setup menu File (Show Data Table) to trigger directly when clicked
        self.ui.menuFile.aboutToShow.connect(self._on_show_data_table_menu_hover)
        
        # Hide the submenu action to make it look like a direct button
        self.ui.actionExport_Data.setVisible(False)
    
    def _on_basler_frame(self, frame):
        """Handle Basler frame - direct processing, no queue needed"""        
        # Store latest frame for ROI selection mode
        self._latest_basler_frame = frame.copy()
        
        # Prepare tracking overlay for rendering (tracking already done in frame loop)
        tracking_overlay = None
        if self.is_tracking and self.tracking_manager and self.roi_manager:
            tracking_data = self.tracking_manager.get_top_tracking_data()
            # Only show ROIs that belong to Basler camera
            basler_rois = self.get_rois_for_source(self.camera_manager.current_source_id)
            
            # Record debug timing (prints disabled)
            if not hasattr(self, '_last_debug_time'):
                self._last_debug_time = 0
            current_time = time.time()
            if current_time - self._last_debug_time > 2.0:
                self._last_debug_time = current_time
            
            # Check if we have valid tracking data (at least one ROI with valid data)
            has_valid_tracking_data = any(data and data[0] is not None for data in tracking_data) if tracking_data else False
            
            if tracking_data and basler_rois and has_valid_tracking_data:
                tracking_overlay = (tracking_data, basler_rois)
        
        # Render frame with simple throttling
        current_time = time.time()
        if not hasattr(self, '_last_basler_ui_time'):
            self._last_basler_ui_time = 0
        
        # Adaptive throttling based on dual camera mode
        throttle_interval = 0.033 if self.camera_manager.rtsp_source_id else 0.016  # 30/60 FPS
        if current_time - self._last_basler_ui_time > throttle_interval:
            self.frame_renderer.render_basler_frame(frame, tracking_overlay)
            self._last_basler_ui_time = current_time
    
    def _on_rtsp_frame(self, frame):
        """Handle RTSP frame with tracking overlay"""
        # Store latest frame for ROI selection mode
        self._latest_rtsp_frame = frame.copy()
        
        # Prepare RTSP tracking overlay
        rtsp_overlay = None
        if self.is_tracking and self.rtsp_tracking_manager and self.roi_manager:
            rtsp_tracking_data = self.rtsp_tracking_manager.get_top_tracking_data()
            # Only show ROIs that belong to RTSP camera
            rtsp_rois = self.get_rois_for_source(self.camera_manager.rtsp_source_id)
            if rtsp_rois:
                rtsp_overlay = (rtsp_tracking_data, rtsp_rois)
        
        self.frame_renderer.render_rtsp_frame(frame, rtsp_overlay)
    
    def _update_fps_display(self):
        """Simple FPS display as requested - get real FPS from camera"""
        try:
            if hasattr(self.ui, 'labelFPS'):
                # Get real Basler FPS from camera settings
                basler_fps = self.camera_manager.basler_real_fps
                
                # Get RTSP FPS from frame counting
                rtsp_fps = self.frame_renderer.get_rtsp_fps()
                
                if self.camera_manager.rtsp_source_id:
                    # Dual camera mode: Basler: ... | RTSP: ...
                    fps_text = f"Basler: {basler_fps:.0f} | RTSP: {rtsp_fps:.0f}"
                else:
                    # Single camera mode: FPS: ...
                    fps_text = f"FPS: {basler_fps:.0f}"
                
                self.ui.labelFPS.setText(fps_text)
        except Exception:
            pass
    
    def _update_frame_progress(self):
        """Update frame progress in statusbar"""
        try:
            if hasattr(self.camera_manager, 'video_source_id') and self.camera_manager.video_source_id:
                # Get video info for frame progress
                video_info = self.source_manager.get_video_info(self.camera_manager.video_source_id)
                if video_info:
                    current_frame = video_info.get('current_frame_index', 0)
                    total_frames = video_info.get('total_frames', 0)
                    
                    # Show frame progress in statusbar
                    progress_text = f"Frame: {current_frame}/{total_frames}"
                    if total_frames > 0:
                        progress_percent = (current_frame / total_frames) * 100
                        progress_text += f" ({progress_percent:.1f}%)"
                    
                    self.statusBar().showMessage(progress_text)
                else:
                    self.statusBar().showMessage("Ready")
            else:
                # No video source - show ready status
                self.statusBar().showMessage("Ready")
        except Exception:
            pass

    def refresh_fps_display(self):
        """Manually refresh FPS display - can be called from advanced settings"""
        try:
            # Update camera manager's FPS from current camera settings
            if self.camera_manager.current_source_id:
                # Retry mechanism to ensure we get the latest settings
                max_retries = 3
                for attempt in range(max_retries):
                    settings = self.source_manager.get_basler_settings(self.camera_manager.current_source_id)
                    
                    if "fps_max" in settings:
                        actual_fps = settings["fps_max"].get("current", 0)
                        if actual_fps > 0:
                            self.camera_manager.basler_real_fps = actual_fps
                            logger.info(f"Updated FPS from fps_max: {actual_fps}")
                            break
                        else:
                            frame_rate_settings = settings.get("frame_rate", {})
                            current_fps = frame_rate_settings.get("current", 0)
                            max_fps = frame_rate_settings.get("max", 120)
                            
                            # Handle auto mode
                            if isinstance(current_fps, str) and current_fps == "auto":
                                self.camera_manager.basler_real_fps = max_fps
                                logger.info(f"Updated FPS from auto mode: {max_fps}")
                                break
                            else:
                                self.camera_manager.basler_real_fps = current_fps if current_fps > 0 else max_fps
                                logger.info(f"Updated FPS from frame_rate: {self.camera_manager.basler_real_fps}")
                                break
                    elif "frame_rate" in settings:
                        current_fps = settings["frame_rate"].get("current", 0)
                        max_fps = settings["frame_rate"].get("max", 120)
                        
                        # Handle auto mode
                        if isinstance(current_fps, str) and current_fps == "auto":
                            self.camera_manager.basler_real_fps = max_fps
                            logger.info(f"Updated FPS from auto mode: {max_fps}")
                            break
                        else:
                            self.camera_manager.basler_real_fps = current_fps if current_fps > 0 else max_fps
                            logger.info(f"Updated FPS from frame_rate: {self.camera_manager.basler_real_fps}")
                            break
                    
                    # If we get here, wait a bit and retry
                    if attempt < max_retries - 1:
                        import time
                        time.sleep(0.2)
                        logger.info(f"Retrying FPS update, attempt {attempt + 2}/{max_retries}")
                
                logger.info(f"Final FPS display value: {self.camera_manager.basler_real_fps}")
            
            # Update the display immediately
            self._update_fps_display()
            
        except Exception as e:
            logger.error(f"Error manually refreshing FPS display: {e}")
    
    async def async_init(self):
        """Async initialization"""
        await self.populate_camera_combobox()
    
    async def populate_camera_combobox(self):
        """Populate camera combobox"""
        try:
            devices = await self.source_manager.get_available_basler_devices()
            self.ui.comboBoxSource.clear()
            if hasattr(self.ui, 'comboBoxSource_2'):
                self.ui.comboBoxSource_2.clear()
            
            # Add "Choose Video..." option first
            self.ui.comboBoxSource.addItem("Choose Video...", "choose_video")
            self.ui.comboBoxSource.addItem("Advance connect", "advance_connect")
            self.ui.comboBoxSource.addItem("Add RTSP Link...", "add_rtsp")
            
            if hasattr(self.ui, 'comboBoxSource_2'):
                self.ui.comboBoxSource_2.addItem("Choose Video...", "choose_video")
                self.ui.comboBoxSource_2.addItem("Advance connect", "advance_connect")
                self.ui.comboBoxSource_2.addItem("Add RTSP Link...", "add_rtsp")
            
            if not devices:
                self.ui.comboBoxSource.addItem("No cameras found", None)
                if hasattr(self.ui, 'comboBoxSource_2'):
                    self.ui.comboBoxSource_2.addItem("No cameras found", None)
                return
                
            for device in devices:
                self.ui.comboBoxSource.addItem(device["friendly_name"], userData=device)
                if hasattr(self.ui, 'comboBoxSource_2'):
                    self.ui.comboBoxSource_2.addItem(device["friendly_name"], userData=device)
        except Exception as e:
            self.ui.comboBoxSource.clear()
            self.ui.comboBoxSource.addItem("Choose Video...", "choose_video")
            self.ui.comboBoxSource.addItem("Advance connect", "advance_connect")
            self.ui.comboBoxSource.addItem("Add RTSP Link...", "add_rtsp")
            self.ui.comboBoxSource.addItem(f"Error: {str(e)}", None)
            
            if hasattr(self.ui, 'comboBoxSource_2'):
                self.ui.comboBoxSource_2.clear()
                self.ui.comboBoxSource_2.addItem("Choose Video...", "choose_video")
                self.ui.comboBoxSource_2.addItem("Advance connect", "advance_connect")
                self.ui.comboBoxSource_2.addItem("Add RTSP Link...", "add_rtsp")
                self.ui.comboBoxSource_2.addItem(f"Error: {str(e)}", None)
    
    def on_source_selected(self, index):
        """Handle camera selection (Synchronous wrapper to avoid qasync reentrancy)"""
        if index < 0:
            return
            
        item_data = self.ui.comboBoxSource.itemData(index)
        
        # Handle "Add RTSP Link..." option
        if item_data == "add_rtsp":
            from PySide6.QtWidgets import QInputDialog
            saved_rtsp_url = load_rtsp_url()
            rtsp_url, ok = QInputDialog.getText(self, "Enter RTSP URL", "RTSP URL:", text=saved_rtsp_url)
            if ok and rtsp_url:
                asyncio.create_task(self._async_connect_rtsp(rtsp_url, 1, index))
            else:
                self.ui.comboBoxSource.setCurrentIndex(0)
            return

        # Handle "Choose Video..." option
        if item_data == "choose_video":
            from PySide6.QtWidgets import QFileDialog
            video_path, _ = QFileDialog.getOpenFileName(
                self, "Choose Video File", "", "Video Files (*.mp4 *.avi *.mov *.mkv *.wmv *.flv *.webm);;All Files (*)"
            )
            if video_path:
                asyncio.create_task(self._initialize_video_source(video_path))
            else:
                self.ui.comboBoxSource.setCurrentIndex(0)
            return
        
        # Handle "Advance connect" option
        if item_data == "advance_connect":
            from PySide6.QtWidgets import QDialog
            dialog = QDialog(self)
            dialog.setWindowTitle("Advance Connect")
            dialog.setModal(True)
            dialog.resize(400, 300)
            dialog.show()
            return
            
        if isinstance(item_data, dict) and item_data.get("type") == "video":
            asyncio.create_task(self._initialize_video_source(item_data["path"]))
            return

        # Handle camera device selection
        device = item_data
        if not isinstance(device, dict) or "device_info" not in device:
            return
            
        asyncio.create_task(self._async_connect_basler(device, 1, index))

    def on_source2_selected(self, index):
        """Handle Source 2 camera selection (Synchronous wrapper)"""
        if index < 0:
            return
            
        item_data = self.ui.comboBoxSource_2.itemData(index)
        
        # Handle "Add RTSP Link..."
        if item_data == "add_rtsp":
            from PySide6.QtWidgets import QInputDialog
            saved_rtsp_url = load_rtsp_url()
            rtsp_url, ok = QInputDialog.getText(self, "Enter RTSP URL for Source 2", "RTSP URL:", text=saved_rtsp_url)
            if ok and rtsp_url:
                asyncio.create_task(self._async_connect_rtsp(rtsp_url, 2, index))
            else:
                self.ui.comboBoxSource_2.setCurrentIndex(0)
            return

        # Handle "Choose Video..."
        if item_data == "choose_video":
            from PySide6.QtWidgets import QFileDialog
            video_path, _ = QFileDialog.getOpenFileName(
                self, "Choose Video File for Source 2", "", "Video Files (*.mp4 *.avi *.mov *.mkv *.wmv *.flv *.webm);;All Files (*)"
            )
            if video_path:
                asyncio.create_task(self._initialize_video_source2(video_path))
            else:
                self.ui.comboBoxSource_2.setCurrentIndex(0)
            return
            
        # Handle "Advance connect"
        if item_data == "advance_connect":
            from PySide6.QtWidgets import QDialog
            dialog = QDialog(self)
            dialog.setWindowTitle("Advance Connect Source 2")
            dialog.setModal(True)
            dialog.resize(400, 300)
            dialog.show()
            return
            
        if isinstance(item_data, dict) and item_data.get("type") == "video":
            asyncio.create_task(self._initialize_video_source2(item_data["path"]))
            return

        # Handle camera device selection
        device = item_data
        if not isinstance(device, dict) or "device_info" not in device:
            return
            
        asyncio.create_task(self._async_connect_basler(device, 2, index))

    async def _async_connect_rtsp(self, rtsp_url, source_num, index):
        dlg = showDialog(f"Connecting RTSP Source {source_num}...")
        try:
            if source_num == 1:
                success = await self.camera_manager.initialize_rtsp_camera_source1(rtsp_url)
                combo = self.ui.comboBoxSource
            else:
                success = await self.camera_manager.initialize_rtsp_camera(rtsp_url)
                combo = self.ui.comboBoxSource_2
                
            if success:
                save_rtsp_url(rtsp_url)
                combo.setItemText(index, f"RTSP: {rtsp_url}")
                await self.camera_manager.start_frame_loops(self.signal)
                self._update_identify_target_menu_states()
            else:
                QMessageBox.critical(self, "Error", f"Failed to load Source {source_num} RTSP connection. Mạng chậm hoặc chết link.")
                combo.setCurrentIndex(0)
        finally:
            dlg.end()

    async def _async_connect_basler(self, device, source_num, index):
        dlg = showDialog(f"Processing data Source {source_num}...")
        try:
            if source_num == 1:
                success = await self.camera_manager.initialize_basler_camera(device)
                combo = self.ui.comboBoxSource
            else:
                success = await self.camera_manager.initialize_basler_camera_source2(device)
                combo = self.ui.comboBoxSource_2
                
            if success:
                await self.camera_manager.start_frame_loops(self.signal)
                self._update_identify_target_menu_states()
            else:
                QMessageBox.critical(self, "Error", f"Failed to load Source {source_num} Basler connection.")
                combo.setCurrentIndex(0)
        finally:
            dlg.end()

    
    async def _initialize_video_source(self, video_path):
        """Initialize video source and display first frame"""
        dlg = showDialog("Loading video...")
        try:
            # Initialize video source
            success = await self.camera_manager.initialize_video_source(video_path)
            if not success:
                QMessageBox.critical(self, "Error", "Failed to initialize video source")
                return
            
            # Update combobox to show video source
            import os
            video_display_name = f"Video: {os.path.basename(video_path)}"  # Show just filename
            
            # Find and update the "Choose Video..." item
            for i in range(self.ui.comboBoxSource.count()):
                if self.ui.comboBoxSource.itemData(i) == "choose_video":
                    self.ui.comboBoxSource.setItemText(i, video_display_name)
                    self.ui.comboBoxSource.setItemData(i, {"type": "video", "path": video_path})
                    break
            
            # Get and display first frame
            await self._display_first_video_frame()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load video: {str(e)}")
        finally:
            dlg.end()
    
    async def _display_first_video_frame(self):
        """Display the first frame of the video"""
        try:
            # Get first frame from video source
            if hasattr(self.camera_manager, 'video_source_id') and self.camera_manager.video_source_id:
                # Wait a bit for video to initialize
                await asyncio.sleep(0.1)
                
                # Try multiple times to get first frame
                for attempt in range(5):
                    frame = await self.source_manager.get_frame(self.camera_manager.video_source_id)
                    if frame is not None:
                        # Display frame in the first graphics view using the Basler renderer
                        self.frame_renderer.render_basler_frame(frame)
                        logger.info("First video frame displayed")
                        return
                    await asyncio.sleep(0.1)
                
                logger.warning("Could not get first frame from video after 5 attempts")
        except Exception as e:
            logger.error(f"Error displaying first video frame: {e}")

    async def _initialize_video_source2(self, video_path):
        """Initialize video source for source 2 and display first frame"""
        dlg = showDialog("Loading video Source 2...")
        try:
            success = await self.camera_manager.initialize_video_source2(video_path)
            if not success:
                QMessageBox.critical(self, "Error", "Failed to initialize video Source 2")
                return
            
            import os
            video_display_name = f"Video: {os.path.basename(video_path)}"
            for i in range(self.ui.comboBoxSource_2.count()):
                if self.ui.comboBoxSource_2.itemData(i) == "choose_video":
                    self.ui.comboBoxSource_2.setItemText(i, video_display_name)
                    self.ui.comboBoxSource_2.setItemData(i, {"type": "video", "path": video_path})
                    break
            
            await self._display_first_video_frame2()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load video: {str(e)}")
        finally:
            dlg.end()
            
    async def _display_first_video_frame2(self):
        """Display the first frame of the video for Source 2"""
        try:
            if hasattr(self.camera_manager, 'rtsp_source_id') and self.camera_manager.rtsp_source_id:
                await asyncio.sleep(0.1)
                for attempt in range(5):
                    frame = await self.source_manager.get_frame(self.camera_manager.rtsp_source_id)
                    if frame is not None:
                        self.frame_renderer.render_rtsp_frame(frame)
                        logger.info("First video frame 2 displayed")
                        return
                    await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Error displaying first video frame 2: {e}")
    
    def on_subpixel_method_changed(self, index):
        """Handle subpixel method change"""
        value = self.ui.comboBoxSubpixelMethod.itemData(index)
        if value and value.startswith("gaussian_"):
            self.subpixel_method = "gaussian"
            self.gaussian_kernel_size = int(value.split("_")[1])
        else:
            self.subpixel_method = value
            self.gaussian_kernel_size = None

    def _make_tracking_sample_callback(self, source_key, source_name):
        def callback(roi_index, roi_name, sample):
            if self.active_tracking_logger is None:
                return
            self.active_tracking_logger.enqueue_sample(source_key, source_name, roi_index, roi_name, sample)

        return callback
    
    def start_stop_tracking(self):
        """Start/stop dual tracking"""
        if not self.is_tracking:
            if self.roi_manager is None or self.roi_manager.get_rois() is None:
                QMessageBox.warning(self, "No ROIs", 
                                  "Please open 'Identify Targets' and create ROIs before starting tracking!")
                return
            self.current_tracking_db_path = None
            self.current_tracking_db_paths = []
            self.is_tracking = True
            self._tracking_task = asyncio.create_task(self.tracking())
            self.ui.pushButtonStartStopTracking.setText("Stop Tracking")
        else:
            if self._stop_tracking_task and not self._stop_tracking_task.done():
                return

            self.is_tracking = False
            self.ui.pushButtonStartStopTracking.setEnabled(False)
            self.ui.pushButtonStartStopTracking.setText("Stopping...")
            self._stop_tracking_task = asyncio.create_task(self._finish_tracking_stop())
    
    def get_dual_tracking_data(self):
        """Get tracking data from all sources"""
        result = {}
        
        if self.tracking_manager:
            basler_rois = self.get_rois_for_source(self.camera_manager.current_source_id)
            basler_tracking_data = self.tracking_manager.tracking_data_list
            result['basler'] = {
                'tracking_data': basler_tracking_data,
                'rois': basler_rois,
                'source_id': self.camera_manager.current_source_id
            }
            logger.info(f"Basler tracking data: {len(basler_tracking_data)} ROIs, "
                       f"{len(basler_tracking_data[0]) if basler_tracking_data else 0} time points each")
        
        if self.rtsp_tracking_manager:
            rtsp_rois = self.get_rois_for_source(self.camera_manager.rtsp_source_id)
            rtsp_tracking_data = self.rtsp_tracking_manager.tracking_data_list
            result['rtsp'] = {
                'tracking_data': rtsp_tracking_data,
                'rois': rtsp_rois,
                'source_id': self.camera_manager.rtsp_source_id
            }
            logger.info(f"RTSP tracking data: {len(rtsp_tracking_data)} ROIs, "
                       f"{len(rtsp_tracking_data[0]) if rtsp_tracking_data else 0} time points each")
        
        if self.video_tracking_manager:
            video_rois = self.get_rois_for_source(self.camera_manager.video_source_id)
            video_tracking_data = self.video_tracking_manager.tracking_data_list
            result['video'] = {
                'tracking_data': video_tracking_data,
                'rois': video_rois,
                'source_id': self.camera_manager.video_source_id
            }
            logger.info(f"Video tracking data: {len(video_tracking_data)} ROIs, "
                       f"{len(video_tracking_data[0]) if video_tracking_data else 0} time points each")
        
        return result

    def _get_db_source_metadata(self):
        return {
            'source1': {
                'normalized_key': 'basler',
                'display_name': 'Basler',
                'source_id': self.camera_manager.current_source_id,
                'rois': self.get_rois_for_source(self.camera_manager.current_source_id),
            },
            'source2': {
                'normalized_key': 'rtsp',
                'display_name': 'RTSP',
                'source_id': self.camera_manager.rtsp_source_id,
                'rois': self.get_rois_for_source(self.camera_manager.rtsp_source_id),
            },
            'video': {
                'normalized_key': 'video',
                'display_name': 'Video',
                'source_id': getattr(self.camera_manager, 'video_source_id', None),
                'rois': self.get_rois_for_source(getattr(self.camera_manager, 'video_source_id', None)),
            },
        }

    def _load_dual_tracking_data_from_db(self):
        db_paths = list(self.current_tracking_db_paths)
        if self.active_tracking_logger is not None:
            db_paths = self.active_tracking_logger.get_db_paths()

        db_paths = [db_path for db_path in db_paths if db_path and os.path.exists(db_path)]
        if not db_paths:
            return {}

        dual_tracking_data = {}
        source_metadata = self._get_db_source_metadata()
        rows = []

        for db_path in db_paths:
            try:
                with sqlite3.connect(db_path) as connection:
                    rows.extend(connection.execute(
                        """
                        SELECT source_key, source_name, roi_index, roi_name, elapsed_seconds, dx, dy
                        FROM tracking_samples
                        """
                    ).fetchall())
            except Exception as exc:
                logger.error(f"Failed to read tracking data from DB {db_path}: {exc}")

        if not rows:
            return {}

        rows.sort(key=lambda row: (row[0], row[2], row[4]))

        for source_key, source_name, roi_index, roi_name, elapsed_seconds, dx, dy in rows:
            metadata = source_metadata.get(source_key, {})
            normalized_key = metadata.get('normalized_key', source_key)
            display_name = metadata.get('display_name') or source_name or normalized_key.capitalize()
            source_id = metadata.get('source_id')
            configured_rois = metadata.get('rois') or []

            source_entry = dual_tracking_data.setdefault(normalized_key, {
                'tracking_data': [],
                'rois': [],
                'source_id': source_id,
                'display_name': display_name,
            })

            while len(source_entry['tracking_data']) <= roi_index:
                source_entry['tracking_data'].append([])

            while len(source_entry['rois']) <= roi_index:
                next_index = len(source_entry['rois'])
                if next_index < len(configured_rois):
                    source_entry['rois'].append(configured_rois[next_index])
                else:
                    source_entry['rois'].append((None, (0, 0, 0, 0), f"ROI_{next_index}"))

            if roi_index < len(configured_rois):
                template, rect, configured_name = configured_rois[roi_index]
                if configured_name != roi_name:
                    source_entry['rois'][roi_index] = (template, rect, roi_name)
            else:
                source_entry['rois'][roi_index] = (None, (0, 0, 0, 0), roi_name)

            source_entry['tracking_data'][roi_index].append((
                None,
                None,
                None,
                0.0 if dx is None else float(dx),
                0.0 if dy is None else float(dy),
                float(elapsed_seconds),
            ))

        return {
            source_key: source_data
            for source_key, source_data in dual_tracking_data.items()
            if any(source_data['tracking_data'])
        }

    def _apply_tracking_data_to_table(self, dual_tracking_data):
        if dual_tracking_data:
            self.target_displacement_controller.set_dual_tracking_data(dual_tracking_data)
            return

        basler_tracking_data = self.tracking_manager.tracking_data_list if self.tracking_manager else []
        basler_rois = self.get_rois_for_source(self.camera_manager.current_source_id)
        self.target_displacement_controller.set_tracking_data_list(basler_tracking_data)
        self.target_displacement_controller.set_rois(basler_rois)

    async def _finish_tracking_stop(self):
        try:
            if self._tracking_task and not self._tracking_task.done():
                await self._cancel_task(self._tracking_task)
            self._tracking_task = None

            if self.active_tracking_logger:
                self.current_tracking_db_paths = self.active_tracking_logger.get_db_paths()
                self.current_tracking_db_path = self.current_tracking_db_paths[-1] if self.current_tracking_db_paths else None
                self.active_tracking_logger.close()
                self.active_tracking_logger = None

            dual_tracking_data = self._load_dual_tracking_data_from_db()
            if not dual_tracking_data:
                dual_tracking_data = self.get_dual_tracking_data()

            self._apply_tracking_data_to_table(dual_tracking_data)
            self.target_displacement_controller.show()
            self.target_displacement_controller.raise_()
            self.target_displacement_controller.activateWindow()
        finally:
            self.tracking_manager = None
            self.rtsp_tracking_manager = None
            self.video_tracking_manager = None
            logger.info("Tracking managers cleared")

            self.ui.pushButtonStartStopTracking.setEnabled(True)
            self.ui.pushButtonStartStopTracking.setText("Start Tracking")
            logger.debug("TRACKING BUTTON RE-ENABLED (manual stop)")

            self.source_manager.reset_frame_tracking()

            if hasattr(self, 'frame_buffer'):
                self.frame_buffer.frames.clear()
                self.frame_buffer.processed_count = 0

            self._tracking_running = False
            self._stop_tracking_task = None
    
    async def tracking(self):
        """Initialize multi-source tracking managers - Direct processing handles actual tracking"""
        # Reset frame tracking for clean start
        self.source_manager.reset_frame_tracking()

        scale_factors = self._collect_target_fit_qr_scale_factors()
        self.active_tracking_logger = SQLiteTrackingLogger(
            export_dir="data_exports",
            rotate_interval_seconds=15 * 60,
            scale_factors=scale_factors,
        )
        self.current_tracking_db_path = self.active_tracking_logger.db_path
        self.current_tracking_db_paths = self.active_tracking_logger.get_db_paths()
        
        # Get ROIs for each source
        basler_rois = self.get_rois_for_source(self.camera_manager.current_source_id)
        rtsp_rois = self.get_rois_for_source(self.camera_manager.rtsp_source_id)
        
        # Initialize Basler tracking if available
        if self.camera_manager.current_source_id and basler_rois:
            if self.tracking_manager is None:
                self.tracking_manager = Tracking(self.gaussian_kernel_size, self.subpixel_method)
            self.tracking_manager.start_tracking(
                basler_rois,
                history_limit=self.realtime_history_limit,
                sample_callback=self._make_tracking_sample_callback("source1", "Source 1"),
            )
            self.tracking_manager.set_camera_source()  # Configure for real-time
            logger.info(f"Basler tracking initialized with {len(basler_rois)} ROIs")
        
        # Initialize RTSP tracking if available
        if self.camera_manager.rtsp_source_id and rtsp_rois:
            if self.rtsp_tracking_manager is None:
                self.rtsp_tracking_manager = Tracking(self.gaussian_kernel_size, self.subpixel_method)
            self.rtsp_tracking_manager.start_tracking(
                rtsp_rois,
                history_limit=self.realtime_history_limit,
                sample_callback=self._make_tracking_sample_callback("source2", "Source 2"),
            )
            self.rtsp_tracking_manager.set_camera_source()  # Configure for real-time
            logger.info(f"RTSP tracking initialized with {len(rtsp_rois)} ROIs")
        
        # Initialize Video tracking if video source is available
        if hasattr(self.camera_manager, 'video_source_id') and self.camera_manager.video_source_id:
            self.video_tracking_manager = Tracking(self.gaussian_kernel_size, self.subpixel_method)
            video_rois = self.get_rois_for_source(self.camera_manager.video_source_id)
            logger.info(f"Found {len(video_rois)} Video ROIs for tracking")
            if video_rois:
                self.video_tracking_manager.start_tracking(
                    video_rois,
                    history_limit=self.realtime_history_limit,
                    sample_callback=self._make_tracking_sample_callback("video", "Video"),
                )
                
                # Configure video timing with actual FPS
                video_info = self.source_manager.get_video_info(self.camera_manager.video_source_id)
                video_fps = video_info.get('fps', 30.0) if video_info else 30.0
                self.video_tracking_manager.set_video_source(fps=video_fps)
                
                logger.info(f"Video tracking initialized with {len(video_rois)} ROIs at {video_fps} FPS")
                
                # DISABLE tracking button ONLY if we have video source (not for camera sources)
                has_camera_sources = self.camera_manager.current_source_id or self.camera_manager.rtsp_source_id
                if not has_camera_sources:
                    # Only video source - disable button during processing
                    self.ui.pushButtonStartStopTracking.setEnabled(False)
                    self.ui.pushButtonStartStopTracking.setText("Processing Video...")
                    logger.debug("TRACKING BUTTON DISABLED - Video-only processing in progress")
                else:
                    # Mixed sources - keep button enabled for user control
                    logger.debug("VIDEO + CAMERA tracking - Button remains enabled for user control")
                
                # Initialize video sequential processing with dialog
                video_info = self.source_manager.get_video_info(self.camera_manager.video_source_id)
                total_frames = video_info.get('total_frames', 0)
                
                # Show loading dialog for video sequential initialization
                dlg = showDialog(f"Initializing video sequential...")
                
                try:
                    # Run the heavy operation in executor to avoid blocking
                    loop = asyncio.get_event_loop()
                    success = await loop.run_in_executor(
                        None, 
                        self.source_manager.init_video_sequential, 
                        self.camera_manager.video_source_id
                    )
                    
                    if success:
                        video_info = self.source_manager.get_video_info(self.camera_manager.video_source_id)
                        current_index = video_info.get('current_frame_index', 0)
                        logger.info("VIDEO SEQUENTIAL INITIALIZED - Total frames: %d, Current index: %d", total_frames, current_index)
                        await self.camera_manager.start_frame_loops(self.signal)
                    else:
                        logger.warning("Failed to initialize video sequential")
                        # Re-enable button if failed
                        self.ui.pushButtonStartStopTracking.setEnabled(True)
                        self.ui.pushButtonStartStopTracking.setText("Start Tracking")
                finally:
                    dlg.end()
            else:
                logger.warning("No Video ROIs found - Video tracking will not be active")
                self.video_tracking_manager = None
        else:
            logger.info("No Video source available - Video tracking disabled")
        
        self._tracking_running = True
        
        logger.info("Multi-source tracking initialized - Direct processing active in all frame loops")
        
        try:
            self.show_realtime_plots(reset=True)

            while self.is_tracking and self._tracking_running:
                await asyncio.sleep(0.2)
                continue
                # Combine headers
                header = ["Thời gian (s)"]
                for source in active_sources:
                    for roi_name in source['roi_names']:
                        header.extend([
                            f"[{source['display_name']}:{roi_name}] DX",
                            f"[{source['display_name']}:{roi_name}] DY",
                        ])
                
                
        except asyncio.CancelledError:
            pass
        finally:
            if self.active_tracking_logger:
                self.active_tracking_logger.close()
                self.active_tracking_logger = None
            self._tracking_running = False

    def _collect_target_fit_qr_scale_factors(self):
        """
        Collect Scale Factor rows for `targetFitQR` targets.

        Returns
        -------
        list[dict]
            Each dict is inserted into `roi_scale_factors` table for every DB part.
        """
        if not self.roi_manager:
            return []

        mapping = {}
        if self.camera_manager.current_source_id:
            mapping[self.camera_manager.current_source_id] = ("source1", "Source 1")
        if self.camera_manager.rtsp_source_id:
            mapping[self.camera_manager.rtsp_source_id] = ("source2", "Source 2")
        video_source_id = getattr(self.camera_manager, "video_source_id", None)
        if video_source_id:
            mapping[video_source_id] = ("video", "Video")

        rows = []
        for roi_data in self.roi_manager.get_rois() or []:
            if len(roi_data) < 5:
                continue

            _template, rect, roi_name, roi_source_id, meta = roi_data[:5]
            if not isinstance(meta, dict) or meta.get("type") != "targetFitQR":
                continue

            source_tuple = mapping.get(roi_source_id)
            if not source_tuple:
                continue

            source_key, source_name = source_tuple

            rows.append({
                "source_key": source_key,
                "source_name": source_name,
                "roi_name": str(roi_name),
                "qr_side_mm": float(meta.get("qr_side_mm", 0.0) or 0.0),
                "roi_width_px": int(meta.get("roi_width_px", 0) or 0),
                "roi_height_px": int(meta.get("roi_height_px", 0) or 0),
                "sfx": float(meta.get("sfx", 0.0) or 0.0),
                "sfy": float(meta.get("sfy", 0.0) or 0.0),
            })

        return rows

    def setup_single_camera_mode(self):
        """Setup single camera mode"""
        # IMPORTANT: Must call setup_single_camera_mode() at init like original
        self.graphics_manager.setup_single_camera_mode()
        self.ui.actionSwitch_to_single_camera.setEnabled(False)
        self.ui.actionSwitch_to_dual_cameras.setEnabled(True)
        
        if hasattr(self.ui, 'comboBoxSource_2'):
            self.ui.comboBoxSource_2.setVisible(False)
        if hasattr(self.ui, 'label_3'):
            self.ui.label_3.setVisible(False)
        
        # Stop RTSP tracking if running
        if self.is_tracking and self.rtsp_tracking_manager:
            self.rtsp_tracking_manager = None
            logger.info("RTSP tracking stopped due to single camera mode")
        
        # Cleanup RTSP - keep Basler running at full speed like original
        if self.camera_manager.rtsp_source_id:
            asyncio.create_task(self.camera_manager.cleanup_rtsp_only())
            # Update menu states when RTSP source is removed
            self._update_identify_target_menu_states()
    
    def setup_dual_camera_mode(self):
        """Setup dual camera mode"""
        self.graphics_manager.setup_dual_camera_mode()
        self.ui.actionSwitch_to_single_camera.setEnabled(True)
        self.ui.actionSwitch_to_dual_cameras.setEnabled(False)
        
        if hasattr(self.ui, 'comboBoxSource_2'):
            self.ui.comboBoxSource_2.setVisible(True)
        if hasattr(self.ui, 'label_3'):
            self.ui.label_3.setVisible(True)
    
    async def start_rtsp_camera(self, rtsp_url):
        """Start RTSP camera"""
        success = await self.camera_manager.initialize_rtsp_camera(rtsp_url)
        if success:
            # Save RTSP URL to file when connection is successful
            save_rtsp_url(rtsp_url)
            await self.camera_manager.start_frame_loops(self.signal)
            # Update menu states when RTSP source is added
            self._update_identify_target_menu_states()
        else:
            pass  # Failed to add RTSP source
    
    def open_identify_targets(self):
        """Open identify targets window"""
        # Exit ROI selection mode if active
        if hasattr(self, 'graphics_manager'):
            self.graphics_manager.force_exit_roi_mode()
        
        # IMPORTANT: Stop frame loop like original to prevent conflicts
        if self.camera_manager.frame_timer:
            asyncio.create_task(self.camera_manager._cancel_task(self.camera_manager.frame_timer))
            self.camera_manager.frame_timer = None
            
        if self.identify_targets_window is None:
            self.identify_targets_window = IdentifyTargetsController(self)
            self.identify_targets_window.destroyed.connect(
                lambda: setattr(self, 'identify_targets_window', None)
            )
        
        self.roi_manager = Roi()
        video_source_id = getattr(self.camera_manager, 'video_source_id', None)
        self.identify_targets_window.set_roi_manager(
            self.roi_manager, self.camera_manager.current_source_id, self.camera_manager.rtsp_source_id, video_source_id
        )
        self.identify_targets_window.set_source_manager(self.source_manager)
        self.identify_targets_window.show()
        self.identify_targets_window.raise_()
        self.identify_targets_window.activateWindow()
        
        # Restart frame loop like original
        self.camera_manager.frame_timer = asyncio.create_task(
            self.camera_manager._basler_frame_loop(self.signal)
        )
    
    def open_advanced_settings(self):
        """Open advanced settings window"""
        # Exit ROI selection mode if active
        if hasattr(self, 'graphics_manager'):
            self.graphics_manager.force_exit_roi_mode()
        
        # IMPORTANT: Stop frame loop like original to prevent conflicts
        if self.camera_manager.frame_timer:
            asyncio.create_task(self.camera_manager._cancel_task(self.camera_manager.frame_timer))
            self.camera_manager.frame_timer = None
            
        if self.advanced_settings_window is None:
            self.advanced_settings_window = AdvancedSettingsController(self)
            self.advanced_settings_window.destroyed.connect(
                lambda: setattr(self, 'advanced_settings_window', None)
            )
        
        self.advanced_settings_window.set_source_manager(
            self.source_manager, self.camera_manager.current_source_id
        )
        self.advanced_settings_window.update_settings_value()
        self.advanced_settings_window.show()
        self.advanced_settings_window.raise_()
        self.advanced_settings_window.activateWindow()
        
        # Restart frame loop like original
        self.camera_manager.frame_timer = asyncio.create_task(
            self.camera_manager._basler_frame_loop(self.signal)
        )
    
    def _on_show_data_table_menu_hover(self):
        """Handle Show Data Table menu hover/click - open directly"""
        try:
            # Open data table immediately when menu is hovered/clicked
            self.open_data_table()
            # Close the menu immediately to prevent dropdown showing
            self.ui.menuFile.close()
        except Exception as e:
            logger.error(f"Error handling single camera switch: {e}")

    def show_realtime_plots(self, reset=False):
        """Mở cửa sổ Realtime Charts, đọc dữ liệu trực tiếp trong RAM"""
        try:
            # Trì hoãn import module tránh xung đột vòng
            from realtime_plots.realtime_plot_window import RealtimePlotWindow
            
            if reset and self.realtime_window is not None:
                self.realtime_window.close()
                self.realtime_window = None

            if self.realtime_window is None:
                self.realtime_window = RealtimePlotWindow(self)

            self.realtime_window.show()
            self.realtime_window.raise_()
            self.realtime_window.activateWindow()
        except Exception as e:
            logger.error(f"Error opening Realtime Plots: {e}")
            import traceback
            traceback.print_exc()
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.critical(self, "Lỗi mở cửa sổ Plot", f"Không thể mở Realtime Plots:\n{str(e)}")

    def open_data_table(self):
        """Open the data table window"""
        dual_tracking_data = self._load_dual_tracking_data_from_db()
        if not dual_tracking_data:
            dual_tracking_data = self.get_dual_tracking_data()

        self._apply_tracking_data_to_table(dual_tracking_data)
        self.target_displacement_controller.show()
        self.target_displacement_controller.raise_()
        self.target_displacement_controller.activateWindow()
    
    def show_window(self):
        """Show main window"""
        self.showMaximized()
    
    async def cleanup(self):
        """Cleanup resources"""
        # Stop FPS timer
        if hasattr(self, 'fps_timer'):
            self.fps_timer.stop()
            
        # Stop frame progress timer
        if hasattr(self, 'frame_progress_timer'):
            self.frame_progress_timer.stop()
            
        # Clear frame buffer
        if hasattr(self, 'frame_buffer'):
            self.frame_buffer.frames.clear()
            self.frame_buffer.processed_count = 0
            
        # Cleanup graphics manager
        if hasattr(self, 'graphics_manager'):
            self.graphics_manager.cleanup()
            
        self._tracking_running = False
            
        await self.camera_manager.cleanup_all()
        await self.source_manager.shutdown()
        await self._cancel_task(self._tracking_task)
    
    async def _cancel_task(self, task):
        """Cancel task safely"""
        if task and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
    
    def closeEvent(self, event):
        """Handle close event"""
        asyncio.create_task(self.cleanup())
        event.accept()

    def get_view1_source_id(self):
        """Return the actual source currently displayed in View 1."""
        video_source_id = getattr(self.camera_manager, 'video_source_id', None)
        return video_source_id or self.camera_manager.current_source_id

    def get_active_tracking_sources(self):
        """Expose active tracking sources in a stable format for plots and exports."""
        sources = []

        def add_source(source_key, display_name, tracking_manager, source_id):
            if not tracking_manager:
                return

            rois = self.get_rois_for_source(source_id)
            tracking_data_list = tracking_manager.tracking_data_list or []
            roi_names = list(getattr(tracking_manager, 'rois_name', []) or [])

            if not roi_names:
                roi_names = [name for _, _, name in rois]

            roi_count = max(len(tracking_data_list), len(roi_names))
            if roi_count == 0:
                return

            if len(roi_names) < roi_count:
                roi_names.extend(f"ROI_{i}" for i in range(len(roi_names), roi_count))

            sources.append({
                'source_key': source_key,
                'display_name': display_name,
                'source_id': source_id,
                'tracking_manager': tracking_manager,
                'tracking_data_list': tracking_data_list,
                'roi_names': roi_names,
            })

        add_source('source1', 'Source 1', self.tracking_manager, self.camera_manager.current_source_id)
        add_source('source2', 'Source 2', self.rtsp_tracking_manager, self.camera_manager.rtsp_source_id)
        add_source('video', 'Video', self.video_tracking_manager, getattr(self.camera_manager, 'video_source_id', None))

        return sources

    def get_rois_for_source(self, source_id):
        """Get ROIs that belong to a specific source"""
        if not self.roi_manager:
            return []
            
        all_rois = self.roi_manager.get_rois()
        filtered_rois = []
        
        for roi_data in all_rois:
            # Handle both old format (template, rect, name) and new format (template, rect, name, source_id)
            if len(roi_data) == 3:
                # Old format - assume it belongs to the current/basler source for backward compatibility
                template, rect, name = roi_data
                if source_id == self.camera_manager.current_source_id:
                    filtered_rois.append(roi_data)
            elif len(roi_data) == 4:
                # New format with source_id
                template, rect, name, roi_source_id = roi_data
                if roi_source_id == source_id:
                    # Convert back to old format for tracking compatibility
                    filtered_rois.append((template, rect, name))
            elif len(roi_data) >= 5:
                template, rect, name, roi_source_id, _meta = roi_data[:5]
                if roi_source_id == source_id:
                    filtered_rois.append((template, rect, name))
        
        return filtered_rois
    
    def debug_tracking_data_patterns(self, tracking_manager, source_name):
        """Debug method to analyze tracking data for patterns that indicate issues"""
        pass
    
    def toggle_identify_target_basler(self):
        """Toggle ROI Selection Mode for Basler (Graphics View 1)"""
        try:
            # Check if we have a Basler source
            if not self.camera_manager.current_source_id:
                QMessageBox.warning(self, "No Basler Source", 
                                  "Please select a Basler camera source first.")
                return
            
            # Get current frame for ROI selection
            current_frame = None
            if self._latest_basler_frame is not None:
                current_frame = self._latest_basler_frame.copy()
            
            # Toggle the mode
            is_continuous = self.graphics_manager.toggle_graphics_view1_mode(current_frame)
            
            if is_continuous:
                logger.info("Basler: Switched to continuous display mode")
                # Force refresh frame when switching back to continuous mode
                if self._latest_basler_frame is not None:
                    self.frame_renderer.render_basler_frame(self._latest_basler_frame.copy())
            else:
                logger.info("Basler: Switched to static image mode")
                QMessageBox.information(self, "ROI Selection Mode - Basler", 
                                      "Graphics View 1 is now in ROI selection mode.\n\n"
                                      "• Mouse wheel: Zoom in/out\n"
                                      "• Drag: Select ROI area\n"
                                      "• Esc: Cancel selection\n\n"
                                      "Selected ROIs will be stored automatically.")
            
            # Update menu states
            self._update_identify_target_menu_states()
            
        except Exception as e:
            logger.error(f"Error toggling Basler ROI mode: {e}")
            QMessageBox.critical(self, "Error", f"Failed to toggle Basler ROI mode: {str(e)}")
    
    def toggle_identify_target_rtsp(self):
        """Toggle ROI Selection Mode for RTSP (Graphics View 2)"""
        try:
            # Check if we have an RTSP source
            if not self.camera_manager.rtsp_source_id:
                QMessageBox.warning(self, "No RTSP Source", 
                                  "Please set up dual camera mode with RTSP source first.")
                return
            
            # Get current frame for ROI selection
            current_frame = None
            if self._latest_rtsp_frame is not None:
                current_frame = self._latest_rtsp_frame.copy()
            
            # Toggle the mode
            is_continuous = self.graphics_manager.toggle_graphics_view2_mode(current_frame)
            
            if is_continuous:
                logger.info("RTSP: Switched to continuous display mode")
                # Force refresh frame when switching back to continuous mode
                if self._latest_rtsp_frame is not None:
                    self.frame_renderer.render_rtsp_frame(self._latest_rtsp_frame.copy())
            else:
                logger.info("RTSP: Switched to static image mode")
                QMessageBox.information(self, "ROI Selection Mode - RTSP", 
                                      "Graphics View 2 is now in ROI selection mode.\n\n"
                                      "• Mouse wheel: Zoom in/out\n"
                                      "• Drag: Select ROI area\n"
                                      "• Esc: Cancel selection\n\n"
                                      "Selected ROIs will be stored automatically.")
            
            # Update menu states
            self._update_identify_target_menu_states()
            
        except Exception as e:
            logger.error(f"Error toggling RTSP ROI mode: {e}")
            QMessageBox.critical(self, "Error", f"Failed to toggle RTSP ROI mode: {str(e)}")
    
    def toggle_double_identify_target(self):
        """Toggle ROI Selection Mode for both Basler and RTSP"""
        try:
            # Check if we have both sources
            if not self.camera_manager.current_source_id:
                QMessageBox.warning(self, "No Basler Source", 
                                  "Please select a Basler camera source first.")
                return
            
            if not self.camera_manager.rtsp_source_id:
                QMessageBox.warning(self, "No RTSP Source", 
                                  "Please set up dual camera mode with RTSP source first.")
                return
            
            # Get current frames for ROI selection
            basler_frame = None
            rtsp_frame = None
            
            if self._latest_basler_frame is not None:
                basler_frame = self._latest_basler_frame.copy()
            
            if self._latest_rtsp_frame is not None:
                rtsp_frame = self._latest_rtsp_frame.copy()
            
            # Toggle both modes
            basler_continuous = self.graphics_manager.toggle_graphics_view1_mode(basler_frame)
            rtsp_continuous = self.graphics_manager.toggle_graphics_view2_mode(rtsp_frame)
            
            if basler_continuous and rtsp_continuous:
                logger.info("Both cameras: Switched to continuous display mode")
                # Force refresh frames when switching back to continuous mode
                if self._latest_basler_frame is not None:
                    self.frame_renderer.render_basler_frame(self._latest_basler_frame.copy())
                if self._latest_rtsp_frame is not None:
                    self.frame_renderer.render_rtsp_frame(self._latest_rtsp_frame.copy())
            else:
                logger.info("Both cameras: Switched to static image mode")
                QMessageBox.information(self, "ROI Selection Mode - Both Cameras", 
                                      "Both Graphics Views are now in ROI selection mode.\n\n"
                                      "• Mouse wheel: Zoom in/out\n"
                                      "• Drag: Select ROI area\n"
                                      "• Esc: Cancel selection\n\n"
                                      "Selected ROIs will be stored automatically.")
            
            # Update menu states
            self._update_identify_target_menu_states()
            
        except Exception as e:
            logger.error(f"Error toggling double ROI mode: {e}")
            QMessageBox.critical(self, "Error", f"Failed to toggle double ROI mode: {str(e)}")
    
    def set_continuous_display_mode(self):
        """Set both graphics views to continuous display mode"""
        try:
            # Force both views to continuous mode
            if not self.graphics_manager.is_view1_in_continuous_mode():
                self.graphics_manager.toggle_graphics_view1_mode()
            
            if not self.graphics_manager.is_view2_in_continuous_mode():
                self.graphics_manager.toggle_graphics_view2_mode()
            
            logger.info("Both cameras: Forced to continuous display mode")
            
            # Force refresh frames when switching back to continuous mode
            if self._latest_basler_frame is not None:
                self.frame_renderer.render_basler_frame(self._latest_basler_frame.copy())
            if self._latest_rtsp_frame is not None:
                self.frame_renderer.render_rtsp_frame(self._latest_rtsp_frame.copy())
            
            # Update menu states
            self._update_identify_target_menu_states()
            
        except Exception as e:
            logger.error(f"Error setting continuous display mode: {e}")
            QMessageBox.critical(self, "Error", f"Failed to set continuous display mode: {str(e)}")
    
    def _update_identify_target_menu_states(self):
        """Update the enabled/disabled state of Identify Target menu items"""
        try:
            # Get current states
            view1_continuous = self.graphics_manager.is_view1_in_continuous_mode()
            view2_continuous = self.graphics_manager.is_view2_in_continuous_mode()
            
            # Check if sources are available
            has_basler = bool(self.camera_manager.current_source_id)
            has_rtsp = bool(self.camera_manager.rtsp_source_id)
            
            # Enable/disable menu items based on current state and available sources
            
            # Identify Target Basler - disable if view1 is already in static mode or no Basler source
            self.ui.actionIdentify_Target_Basler.setEnabled(has_basler and view1_continuous)
            
            # Identify Target RTSP - disable if view2 is already in static mode or no RTSP source  
            self.ui.actionIdentify_Target_RTSP.setEnabled(has_rtsp and view2_continuous)
            
            # Double Identify Target - disable if both are already in static mode or missing sources
            both_continuous = view1_continuous and view2_continuous
            both_sources = has_basler and has_rtsp
            self.ui.actionDouble_Identify_Target.setEnabled(both_sources and both_continuous)
            
            # Continuous Display - disable if both are already in continuous mode
            self.ui.actionContinuous_Display.setEnabled(not both_continuous)
            
            # Update menu text to show current state
            if view1_continuous:
                self.ui.actionIdentify_Target_Basler.setText("Identify Target Basler")
            else:
                self.ui.actionIdentify_Target_Basler.setText("Exit Static Mode Basler")
            
            if view2_continuous:
                self.ui.actionIdentify_Target_RTSP.setText("Identify Target RTSP")
            else:
                self.ui.actionIdentify_Target_RTSP.setText("Exit Static Mode RTSP")
            
            if both_continuous:
                self.ui.actionDouble_Identify_Target.setText("Double Identify Target")
            else:
                self.ui.actionDouble_Identify_Target.setText("Exit Double Static Mode")
            
            logger.debug(f"Menu states updated - Basler: {has_basler}/{view1_continuous}, "
                        f"RTSP: {has_rtsp}/{view2_continuous}")
            
        except Exception as e:
            logger.error(f"Error updating identify target menu states: {e}")
    
    def _on_source_changed(self):
        """Called when source changes to update menu states"""
        self._update_identify_target_menu_states()
