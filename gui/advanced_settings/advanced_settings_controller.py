import asyncio
import cv2
import screeninfo
import logging
from PySide6.QtWidgets import QMessageBox, QMainWindow
from PySide6.QtCore import QTimer

from gui.advanced_settings.advanced_settings_view import Ui_MainWindow

logger = logging.getLogger(__name__)


class AdvancedSettingsController(QMainWindow):
    def __init__(self, parent=None):
        super().__init__(parent)
        # Settings variables
        self.exposure_time_type = None
        self.exposure_time_min = None
        self.exposure_time_max = None
        self.exposure_time_current = None
        self.exposure_time_supports_auto = None
        
        self.gain_type = None
        self.gain_min = None
        self.gain_max = None
        self.gain_current = None
        self.gain_supports_auto = None
        
        self.frame_rate_type = None
        self.frame_rate_min = None
        self.frame_rate_max = None
        self.frame_rate_current = None
        self.frame_rate_supports_auto = None
        
        self.fps_max_type = None
        self.fps_max_min = None
        self.fps_max_max = None
        self.fps_max_current = None
        
        # ROI information
        self.current_roi_info = None
        
        self.source_manager = None
        self.source_id = None
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        
        # Delayed FPS refresh timer
        self.fps_refresh_timer = QTimer()
        self.fps_refresh_timer.setSingleShot(True)
        self.fps_refresh_timer.timeout.connect(self._delayed_refresh_fps)
        
        self.setup_ui()
        self.setup_ui_connection()

    def setup_ui(self):
        self.ui.lineEditExposureTime.setMaximumSize(40000, 30)  # Set both width and height
        self.ui.lineEditFPS.setMinimumSize(130, 30)  # Ensure both width and height are set

    def setup_ui_connection(self):
        # Connect UI events to handler methods
        self.ui.lineEditExposureTime.editingFinished.connect(self.on_exposure_time_edit_finished)
        self.ui.checkBoxAutoExposureTime.toggled.connect(self.on_auto_exposure_toggled)

        self.ui.lineEditFPS.editingFinished.connect(self.on_fps_edit_finished)
        self.ui.checkBoxMaxFPS.toggled.connect(self.on_max_fps_toggled)

        self.ui.buttonAjustROISettings.clicked.connect(self.on_adjust_roi_clicked)

        self.ui.buttonSetAsDefaults.clicked.connect(self.on_set_defaults_clicked)
        self.ui.buttonApplySettings.clicked.connect(self.on_apply_settings_clicked)
        self.ui.buttonCancel.clicked.connect(self.on_cancel_clicked)

    def set_source_manager(self, source_manager, source_id):
        """Thiết lập SourceManager cho controller."""
        self.source_manager = source_manager
        self.source_id = source_id

    def update_settings_value(self):
        setting_value = self.source_manager.get_basler_settings(self.source_id)

        # Exposure Time
        exp = setting_value['exposure_time']
        self.exposure_time_type = exp['type']  # 'auto_float'
        self.exposure_time_min = exp['min']  # 42.0
        self.exposure_time_max = exp['max']  # 10000000.0
        self.exposure_time_current = exp['current']  # 10000.0
        self.exposure_time_supports_auto = exp['supports_auto']  # True

        # Gain
        gn = setting_value['gain']
        self.gain_type = gn['type']  # 'auto_float'
        self.gain_min = gn['min']  # 0.0
        self.gain_max = gn['max']  # 23.0593...
        self.gain_current = gn['current']  # 0.0
        self.gain_supports_auto = gn['supports_auto']  # True

        # Frame Rate
        fr = setting_value['frame_rate']
        self.frame_rate_type = fr['type']  # 'auto_float'
        self.frame_rate_min = fr['min']  # 1.0
        self.frame_rate_max = fr['max']  # 1000000.0
        self.frame_rate_current = fr['current']  # 'auto'
        self.frame_rate_supports_auto = fr['supports_auto']  # True

        # FPS Max
        fm = setting_value['fps_max']
        self.fps_max_type = fm['type']  # 'float'
        self.fps_max_min = fm['min']  # 1.0
        self.fps_max_max = fm['max']  # 1.7976e+308
        self.fps_max_current = fm['current']  # 50.6252...

        # Try to get current ROI settings for display
        try:
            source = self.source_manager.sources.get(self.source_id)
            if source and hasattr(source, 'camera') and source.camera:
                camera = source.camera
                current_width = camera.Width.GetValue()
                current_height = camera.Height.GetValue()
                current_offset_x = camera.OffsetX.GetValue()
                current_offset_y = camera.OffsetY.GetValue()
                
                # Store ROI info for display
                self.current_roi_info = {
                    'width': current_width,
                    'height': current_height,
                    'offset_x': current_offset_x,
                    'offset_y': current_offset_y
                }
            else:
                self.current_roi_info = None
        except Exception as e:
            print(f"Could not get ROI info: {e}")
            self.current_roi_info = None

        # After retrieving settings, update the UI
        self.update_ui_with_settings()

    def update_ui_with_settings(self):
        """Update UI elements with current settings values."""
        # Update Exposure Time controls
        is_auto_exposure = isinstance(self.exposure_time_current, str) and self.exposure_time_current == "auto"
        
        if is_auto_exposure:
            self.ui.lineEditExposureTime.setText("Auto")
            self.ui.lineEditExposureTime.setEnabled(False)
            self.ui.checkBoxAutoExposureTime.setChecked(True)
        else:
            self.ui.lineEditExposureTime.setText(f"{self.exposure_time_current:.2f}")
            self.ui.lineEditExposureTime.setEnabled(True)
            self.ui.checkBoxAutoExposureTime.setChecked(False)

        # Enable/disable auto checkbox based on supports_auto
        self.ui.checkBoxAutoExposureTime.setEnabled(self.exposure_time_supports_auto)

        # Update FPS controls
        is_max_fps = isinstance(self.frame_rate_current, str) and self.frame_rate_current == "auto"
        
        if is_max_fps:
            self.ui.lineEditFPS.setText("Max")
            self.ui.lineEditFPS.setEnabled(False)
            self.ui.checkBoxMaxFPS.setChecked(True)
        else:
            self.ui.lineEditFPS.setText(f"{self.frame_rate_current:.2f}")
            self.ui.lineEditFPS.setEnabled(True)
            self.ui.checkBoxMaxFPS.setChecked(False)

        # Enable/disable max FPS checkbox
        self.ui.checkBoxMaxFPS.setEnabled(True)
        
        # Update ROI button text with current ROI info
        self._update_roi_button_text()
        
        # Enable/disable ROI button based on camera support
        self.ui.buttonAjustROISettings.setEnabled(self._check_roi_support())
        
        # Enable/disable Set Defaults button based on User Set support
        self.ui.buttonSetAsDefaults.setEnabled(self._check_user_set_support())

    # Event handlers
    def on_exposure_time_edit_finished(self):
        """Handle exposure time text field change"""
        if self.ui.checkBoxAutoExposureTime.isChecked():
            return  # Don't process if auto mode is enabled
            
        try:
            value = float(self.ui.lineEditExposureTime.text())
            value = max(self.exposure_time_min, min(value, self.exposure_time_max))
            self.ui.lineEditExposureTime.setText(f"{value:.2f}")
            # Apply the setting immediately
            self.apply_exposure_time_setting(value)
        except ValueError:
            # Restore to current value if invalid input
            if isinstance(self.exposure_time_current, float):
                self.ui.lineEditExposureTime.setText(f"{self.exposure_time_current:.2f}")
            else:
                self.ui.lineEditExposureTime.setText("Auto")

    def on_auto_exposure_toggled(self, checked):
        """Handle auto exposure checkbox toggle"""
        if checked:
            self.ui.lineEditExposureTime.setText("Auto")
            self.ui.lineEditExposureTime.setEnabled(False)
            # Apply auto exposure setting
            self.apply_exposure_time_setting("auto")
        else:
            self.ui.lineEditExposureTime.setEnabled(True)
            # Restore to manual value
            if isinstance(self.exposure_time_current, float):
                self.ui.lineEditExposureTime.setText(f"{self.exposure_time_current:.2f}")
            else:
                # Set to a reasonable default if no previous value
                default_value = max(self.exposure_time_min, min(10000.0, self.exposure_time_max))
                self.ui.lineEditExposureTime.setText(f"{default_value:.2f}")
                self.apply_exposure_time_setting(default_value)

    def on_fps_edit_finished(self):
        """Handle FPS text field change"""
        if self.ui.checkBoxMaxFPS.isChecked():
            return  # Don't process if max mode is enabled
            
        try:
            value = float(self.ui.lineEditFPS.text())
            value = max(self.frame_rate_min, min(value, self.frame_rate_max))
            self.ui.lineEditFPS.setText(f"{value:.2f}")
            # Apply the setting immediately
            logger.info(f"Applying FPS setting: {value}")
            self.apply_frame_rate_setting(value)
        except ValueError:
            # Restore to current value if invalid input
            if isinstance(self.frame_rate_current, float):
                self.ui.lineEditFPS.setText(f"{self.frame_rate_current:.2f}")
            else:
                self.ui.lineEditFPS.setText("Max")

    def on_max_fps_toggled(self, checked):
        """Handle max FPS checkbox toggle"""
        if checked:
            self.ui.lineEditFPS.setText("Max")
            self.ui.lineEditFPS.setEnabled(False)
            # Apply max FPS setting
            logger.info("Applying max FPS setting (auto)")
            self.apply_frame_rate_setting("auto")
        else:
            self.ui.lineEditFPS.setEnabled(True)
            # Restore to manual value
            if isinstance(self.frame_rate_current, float):
                self.ui.lineEditFPS.setText(f"{self.frame_rate_current:.2f}")
            else:
                # Set to a reasonable default if no previous value
                default_value = max(self.frame_rate_min, min(30.0, self.frame_rate_max))
                self.ui.lineEditFPS.setText(f"{default_value:.2f}")
                logger.info(f"Applying default FPS setting: {default_value}")
                self.apply_frame_rate_setting(default_value)

    def apply_exposure_time_setting(self, value):
        """Apply exposure time setting to camera"""
        if self.source_manager and self.source_id:
            try:
                # Use a simple approach - create a task and run it
                import asyncio
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # If loop is already running, schedule the coroutine
                    task = loop.create_task(
                        self._apply_exposure_time_setting_async(value)
                    )
                else:
                    # If no loop is running, run it synchronously
                    loop.run_until_complete(
                        self._apply_exposure_time_setting_async(value)
                    )
                
            except Exception as e:
                QMessageBox.warning(self, "Warning", f"Error updating exposure time: {str(e)}")

    async def _apply_exposure_time_setting_async(self, value):
        """Async method to apply exposure time setting and refresh FPS display"""
        try:
            # Apply the setting
            success = await self.source_manager.update_basler_setting(self.source_id, "exposure_time", value)
            
            if success:
                # Schedule delayed FPS refresh
                self._schedule_fps_refresh(1000)  # 1 second delay
                logger.info(f"Exposure time setting applied: {value}, scheduled FPS refresh")
            else:
                logger.error("Failed to apply exposure time setting")
                
        except Exception as e:
            logger.error(f"Error in async exposure time setting: {e}")

    def apply_frame_rate_setting(self, value):
        """Apply frame rate setting to camera"""
        if self.source_manager and self.source_id:
            try:
                # Use a simple approach - create a task and run it
                import asyncio
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    # If loop is already running, schedule the coroutine
                    task = loop.create_task(
                        self._apply_frame_rate_setting_async(value)
                    )
                else:
                    # If no loop is running, run it synchronously
                    loop.run_until_complete(
                        self._apply_frame_rate_setting_async(value)
                    )
                
            except Exception as e:
                QMessageBox.warning(self, "Warning", f"Error updating frame rate: {str(e)}")

    async def _apply_frame_rate_setting_async(self, value):
        """Async method to apply frame rate setting and refresh FPS display"""
        try:
            # Apply the setting
            success = await self.source_manager.update_basler_setting(self.source_id, "frame_rate", value)
            
            if success:
                # Schedule delayed FPS refresh
                self._schedule_fps_refresh(1000)  # 1 second delay
                logger.info(f"Frame rate setting applied: {value}, scheduled FPS refresh")
            else:
                logger.error("Failed to apply frame rate setting")
                
        except Exception as e:
            logger.error(f"Error in async frame rate setting: {e}")

    def _delayed_refresh_fps(self):
        """Delayed FPS refresh method called by timer"""
        try:
            logger.info("Executing delayed FPS refresh")
            self._refresh_main_ui_fps()
        except Exception as e:
            logger.error(f"Error in delayed FPS refresh: {e}")

    def on_adjust_roi_clicked(self):
        """Handle ROI adjustment button click"""
        if not self.source_manager or not self.source_id:
            QMessageBox.critical(self, "Error", "Camera not initialized.")
            return
        
        # Check if camera supports ROI adjustment
        if not self._check_roi_support():
            QMessageBox.warning(self, "Warning", "Camera does not support ROI adjustment.")
            return
        
        # Get current frame from camera
        current_frame = self._get_current_frame()
        if current_frame is None:
            QMessageBox.critical(self, "Error", "Cannot get frame from camera.")
            return
        
        # Adjust ROI window size based on screen
        try:
            screen = screeninfo.get_monitors()[0] if screeninfo.get_monitors() else None
            screen_width, screen_height = (screen.width, screen.height) if screen else (1920, 1080)
            max_window_width = int(screen_width * 0.7)
            max_window_height = int(screen_height * 0.7)
            
            frame_height, frame_width = current_frame.shape[:2]
            scale_factor = min(max_window_width / frame_width, max_window_height / frame_height)
            new_width = int(frame_width * scale_factor)
            new_height = int(frame_height * scale_factor)
            
            # Show ROI selection window
            window_name = "Select Camera ROI - Current view is already cropped"
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, new_width, new_height)
            
            # Resize frame first
            resized_frame = cv2.resize(current_frame, (new_width, new_height))
            
            # Add text overlay to show current ROI info
            display_frame = resized_frame.copy()
            current_roi = self._get_current_roi_info()
            
            roi_resized = cv2.selectROI(window_name, display_frame, showCrosshair=True, fromCenter=False)
            cv2.destroyWindow(window_name)
            
            # Convert ROI coordinates back to original size
            scale_back = 1.0 / scale_factor
            roi_x = int(roi_resized[0] * scale_back)
            roi_y = int(roi_resized[1] * scale_back)
            roi_width = int(roi_resized[2] * scale_back)
            roi_height = int(roi_resized[3] * scale_back)
            
            if roi_width <= 0 or roi_height <= 0:
                QMessageBox.warning(self, "Warning", "Invalid ROI selection.")
                return
            
            # IMPORTANT: Add current camera offset to get absolute coordinates
            # The displayed frame is already cropped, so we need to add current offset
            current_roi = self._get_current_roi_info()
            if current_roi:
                absolute_x = roi_x + current_roi['offset_x']
                absolute_y = roi_y + current_roi['offset_y']
                logger.info(f"ROI conversion: relative({roi_x},{roi_y}) + offset({current_roi['offset_x']},{current_roi['offset_y']}) = absolute({absolute_x},{absolute_y})")
            else:
                absolute_x = roi_x
                absolute_y = roi_y
                logger.info(f"ROI conversion: no current offset, using relative coordinates({roi_x},{roi_y})")
            
            # Apply ROI settings with absolute coordinates
            self._apply_roi_settings(absolute_x, absolute_y, roi_width, roi_height)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"ROI adjustment failed: {str(e)}")
    
    def _get_current_frame(self):
        """Get current frame from camera"""
        try:
            # Get the source handler
            source = self.source_manager.sources.get(self.source_id)
            if source and hasattr(source, 'latest_frame') and source.latest_frame is not None:
                return source.latest_frame.copy()
            return None
        except Exception as e:
            print(f"Error getting current frame: {e}")
            return None
    
    def _apply_roi_settings(self, x, y, width, height):
        """Apply ROI settings to camera with proper grabbing control"""
        try:
            # Get the source handler
            source = self.source_manager.sources.get(self.source_id)
            if not source or not hasattr(source, 'camera') or not source.camera:
                QMessageBox.critical(self, "Error", "Camera not accessible.")
                return
            
            camera = source.camera
            
            # Stop grabbing before adjusting ROI
            was_grabbing = camera.IsGrabbing()
            if was_grabbing:
                camera.StopGrabbing()
            
            # Adjust ROI according to camera limits
            width_min, width_max = camera.Width.Min, camera.Width.Max
            height_min, height_max = camera.Height.Min, camera.Height.Max
            width_inc, height_inc = camera.Width.Inc, camera.Height.Inc
            
            # Get sensor max dimensions
            sensor_width = camera.WidthMax.GetValue()
            sensor_height = camera.HeightMax.GetValue()
            
            # Adjust width and height to camera constraints
            width = max(width_min, min(width, width_max))
            width = width_min + ((width - width_min) // width_inc) * width_inc
            height = max(height_min, min(height, height_max))
            height = height_min + ((height - height_min) // height_inc) * height_inc
            
            # Adjust x and y to ensure ROI fits within sensor
            x = max(0, min(x, sensor_width - width))
            y = max(0, min(y, sensor_height - height))
            
            logger.info(f"ROI validation: sensor({sensor_width}x{sensor_height}), "
                       f"requested({x},{y},{width},{height}), "
                       f"constraints(w:{width_min}-{width_max}:{width_inc}, h:{height_min}-{height_max}:{height_inc})")
            
            # Apply ROI settings
            try:
                # Set width and height first
                camera.Width.SetValue(width)
                camera.Height.SetValue(height)
                
                # Then set offsets
                camera.OffsetX.SetValue(x)
                camera.OffsetY.SetValue(y)
                
                # Restart grabbing if it was active
                if was_grabbing:
                    camera.StartGrabbing()
                
                QMessageBox.information(self, "Success", 
                                      f"ROI applied successfully:\n"
                                      f"Width: {width}, Height: {height}\n"
                                      f"Offset X: {x}, Offset Y: {y}")
                
                logger.info(f"ROI settings applied: W={width}, H={height}, X={x}, Y={y}")
                
                # Reset frame renderer to handle new frame size
                try:
                    # Get main controller to reset frame renderer
                    if hasattr(self, 'parent') and self.parent():
                        main_controller = self.parent()
                        if hasattr(main_controller, 'frame_renderer'):
                            # Use the new force refresh method
                            main_controller.frame_renderer.force_refresh_graphics_view()
                            logger.info("Frame renderer reset for new ROI")
                except Exception as e:
                    logger.warning(f"Could not reset frame renderer: {e}")
                
                # Update UI to reflect new settings
                self.update_settings_value()
                
                # Schedule delayed FPS refresh after ROI change
                self._schedule_fps_refresh(1000)  # 1 second delay
                
            except Exception as e:
                # Restart grabbing if it was active and we failed
                if was_grabbing and not camera.IsGrabbing():
                    try:
                        camera.StartGrabbing()
                    except:
                        pass
                raise e
                
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to apply ROI settings: {str(e)}")

    def on_set_defaults_clicked(self):
        """Handle set defaults button click - Reset camera to Default User Set"""
        if not self.source_manager or not self.source_id:
            QMessageBox.critical(self, "Error", "Camera not initialized.")
            return
        
        # Confirm with user before resetting
        reply = QMessageBox.question(self, "Reset to Defaults", 
                                   "This will reset all camera settings to factory defaults.\n"
                                   "Current ROI, exposure, gain, and other settings will be lost.\n\n"
                                   "Do you want to continue?",
                                   QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                   QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        try:
            # Get the source handler
            source = self.source_manager.sources.get(self.source_id)
            if not source or not hasattr(source, 'camera') or not source.camera:
                QMessageBox.critical(self, "Error", "Camera not accessible.")
                return
            
            camera = source.camera
            
            # Stop grabbing before resetting
            was_grabbing = camera.IsGrabbing()
            if was_grabbing:
                camera.StopGrabbing()
                logger.info("Stopped camera grabbing for default reset")
            
            try:
                # Check if camera supports User Set functionality
                if not (hasattr(camera, 'UserSetSelector') and hasattr(camera, 'UserSetLoad')):
                    QMessageBox.warning(self, "Warning", "Camera does not support User Set functionality.")
                    return
                
                # Select "Default" user set
                camera.UserSetSelector.SetValue("Default")
                logger.info("Selected Default user set")
                
                # Execute load command to apply default settings
                camera.UserSetLoad.Execute()
                logger.info("Executed UserSetLoad to apply default settings")
                
                # Immediately set exposure time to auto mode after reset
                try:
                    if hasattr(camera, 'ExposureAuto'):
                        camera.ExposureAuto.SetValue("Continuous")
                        logger.info("Set exposure time to auto mode after reset")
                    elif hasattr(camera, 'ExposureTimeAbs') and hasattr(camera, 'ExposureMode'):
                        camera.ExposureMode.SetValue("Auto")
                        logger.info("Set exposure mode to auto after reset")
                except Exception as auto_exp_error:
                    logger.warning(f"Could not set exposure to auto after reset: {auto_exp_error}")
                
                # Restart grabbing if it was active
                if was_grabbing:
                    camera.StartGrabbing()
                    logger.info("Restarted camera grabbing after default reset")
                
                logger.info("Camera successfully reset to default settings with auto exposure")
                
                # Refresh the UI with new settings
                self.update_settings_value()
                
                # Schedule delayed FPS refresh after reset
                self._schedule_fps_refresh(1000)  # 1 second delay
                
                # Show success notification
                QMessageBox.information(self, "Success", 
                                      "Camera has been reset to default settings and exposure set to auto mode.")
                
            except Exception as e:
                # Restart grabbing if it was active and we failed
                if was_grabbing and not camera.IsGrabbing():
                    try:
                        camera.StartGrabbing()
                        logger.info("Restarted camera grabbing after failed reset")
                    except Exception as restart_error:
                        logger.error(f"Failed to restart grabbing: {restart_error}")
                raise e
                
        except Exception as e:
            error_msg = f"Error resetting camera to defaults: {str(e)}"
            logger.error(error_msg)
            QMessageBox.critical(self, "Error", error_msg)

    def on_apply_settings_clicked(self):
        """Handle apply settings button click"""
        QMessageBox.information(self, "Apply Settings", "Settings have been applied successfully")
        self.close()

    def on_cancel_clicked(self):
        """Handle cancel button click"""
        self.close()

    def show_window(self):
        """Phương thức hiển thị cửa sổ."""
        self.update_settings_value()  # Get latest settings before showing window
        self._refresh_main_ui_fps()  # Ensure main UI FPS display is up-to-date
        self.show()

    def _update_roi_button_text(self):
        """Update ROI button text with current ROI information"""
        if self.current_roi_info:
            roi_info = self.current_roi_info
            button_text = f"Adjust ROI ({roi_info['width']}x{roi_info['height']})"
        else:
            button_text = "Adjust Camera ROI"
        
        self.ui.buttonAjustROISettings.setText(button_text)

    def _check_roi_support(self):
        """Check if camera supports ROI adjustment"""
        try:
            source = self.source_manager.sources.get(self.source_id)
            if not source or not hasattr(source, 'camera') or not source.camera:
                return False
                
            camera = source.camera
            # Check if camera has required ROI properties
            return (hasattr(camera, 'Width') and hasattr(camera, 'Height') and 
                   hasattr(camera, 'OffsetX') and hasattr(camera, 'OffsetY'))
        except Exception:
            return False
    
    def _get_current_roi_info(self):
        """Get current ROI information from camera"""
        try:
            source = self.source_manager.sources.get(self.source_id)
            if source and hasattr(source, 'camera') and source.camera:
                camera = source.camera
                return {
                    'width': camera.Width.GetValue(),
                    'height': camera.Height.GetValue(),
                    'offset_x': camera.OffsetX.GetValue(),
                    'offset_y': camera.OffsetY.GetValue()
                }
            return None
        except Exception as e:
            logger.error(f"Error getting current ROI info: {e}")
            return None
        
    def _check_user_set_support(self):
        """Check if camera supports User Set functionality and list available sets"""
        try:
            source = self.source_manager.sources.get(self.source_id)
            if not source or not hasattr(source, 'camera') or not source.camera:
                return False
                
            camera = source.camera
            
            # Check if camera has User Set functionality
            if not (hasattr(camera, 'UserSetSelector') and hasattr(camera, 'UserSetLoad')):
                return False
            
            # Try to get available User Sets
            try:
                current_set = camera.UserSetSelector.GetValue()
                logger.info(f"Current User Set: {current_set}")
                
                # Try to get available options (this might not work on all cameras)
                if hasattr(camera.UserSetSelector, 'GetSymbolics'):
                    available_sets = camera.UserSetSelector.GetSymbolics()
                    logger.info(f"Available User Sets: {list(available_sets)}")
                
                return True
                
            except Exception as e:
                logger.debug(f"Could not get User Set details: {e}")
                # Still return True if basic functionality exists
                return True
                
        except Exception as e:
            logger.error(f"Error checking User Set support: {e}")
            return False

    def _refresh_main_ui_fps(self):
        """Refresh FPS display in main UI after settings change"""
        try:
            # Find main controller - try different approaches
            main_controller = None
            
            # Try direct parent first
            if hasattr(self, 'parent') and self.parent():
                main_controller = self.parent()
            
            # If not found, try to find it through window hierarchy
            if not main_controller or not hasattr(main_controller, 'camera_manager'):
                # Look for the main window in the application
                from PySide6.QtWidgets import QApplication
                for widget in QApplication.topLevelWidgets():
                    if hasattr(widget, 'camera_manager') and hasattr(widget, 'ui'):
                        main_controller = widget
                        break
            
            # Use the main controller's refresh method
            if main_controller and hasattr(main_controller, 'refresh_fps_display'):
                main_controller.refresh_fps_display()
                logger.info("Successfully refreshed main UI FPS display")
                
        except Exception as e:
            logger.error(f"Error refreshing main UI FPS: {e}")

    def _schedule_fps_refresh(self, delay_ms=1000):
        """Schedule FPS refresh with delay, canceling any existing timer"""
        try:
            # Cancel existing timer if running
            if self.fps_refresh_timer.isActive():
                self.fps_refresh_timer.stop()
                logger.info("Cancelled existing FPS refresh timer")
            
            # Start new timer
            self.fps_refresh_timer.start(delay_ms)
            logger.info(f"Scheduled FPS refresh in {delay_ms}ms")
            
        except Exception as e:
            logger.error(f"Error scheduling FPS refresh: {e}")