"""
Graphics View Manager
Handles all graphics view setup, optimization, and management for InfarTrack Vision
Also manages custom UI buttons and their functionality
"""
import logging
import numpy as np
from PySide6.QtCore import Qt, QObject, Signal
from PySide6.QtWidgets import (
    QGraphicsScene,
    QGraphicsView,
    QGraphicsPixmapItem,
    QPushButton,
    QHBoxLayout,
    QWidget,
    QMessageBox,
    QGraphicsRectItem,
    QInputDialog,
)
from PySide6.QtGui import QPen, QBrush, QColor
from roi.qr_detector import QRDetector
from roi.roi_processor import ROIProcessor

logger = logging.getLogger(__name__)


class GraphicsViewManager(QObject):
    """Manages graphics views, scenes, and custom buttons for the main application"""
    
    # Signals for button actions
    select_roi_mode_triggered = Signal()
    
    def __init__(self, ui, parent_controller=None):
        """Initialize graphics view manager with UI reference"""
        super().__init__()
        self.ui = ui
        self.parent_controller = parent_controller
        self.scene1 = None
        self.scene2 = None
        self.pixmap_item1 = None
        self.pixmap_item2 = None
        
        # Custom button management
        self.select_roi_button = None
        self.auto_detect_qr_button = None
        self.save_targets_button = None
        self.clear_all_targets_button = None
        self.undo_button = None
        self.redo_button = None
        self.continuous_display_button = None
        self.view_targets_button = None
        self.roi_selection_mode = False
        
        # Graphics view modes (True = continuous display, False = static image mode)
        self.graphics_view1_continuous_mode = True
        self.graphics_view2_continuous_mode = True
        
        # Static images for static display mode
        self.static_image_view1 = None
        self.static_image_view2 = None
        
        # ROI selection storage (temporary - before Save)
        self.view1_selected_rois = []
        self.view2_selected_rois = []
        
        # QR detection results storage  
        self.view1_qr_rectangles = []
        self.view2_qr_rectangles = []
        
        # Temporary ROI storage for undo/redo functionality
        self.temp_rois_view1 = []  # Temporary ROIs for view 1
        self.temp_rois_view2 = []  # Temporary ROIs for view 2
        
        # Undo/Redo stacks
        self.undo_stack = []  # Stack of previous states
        self.redo_stack = []  # Stack for redo operations
        self.max_undo_levels = 10  # Maximum undo levels
        
        # Initialize QR detector
        self.qr_detector = QRDetector()
        
        # Initialize ROI processor
        self.roi_processor = ROIProcessor()

        # Remember last QR size input (mm) to reduce typing.
        self._last_qr_side_mm = 0.0
        
        # Store reference to original spacer for restoration
        self.original_spacer = None
        
        # Store reference to button spacer
        self.button_spacer = None
        
        # Initialize graphics scenes and views
        self._initialize_scenes()
        self._optimize_graphics_views()
        self._initialize_pixmap_items()
        self._setup_roi_connections()
        self._setup_splitter()
        
        # Initialize custom buttons if parent controller is provided
        if self.parent_controller:
            self._create_custom_buttons()
            self._setup_button_connections()
    
    def _initialize_scenes(self):
        """Initialize graphics scenes"""
        try:
            self.scene1 = QGraphicsScene()
            self.scene2 = QGraphicsScene()
            
            # Set scenes to graphics views
            self.ui.graphicsView_1.setScene(self.scene1)
            self.ui.graphicsView_2.setScene(self.scene2)
            
            # Store references in UI for backward compatibility
            self.ui.scene1 = self.scene1
            self.ui.scene2 = self.scene2
            
            logger.info("Graphics scenes initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing graphics scenes: {e}")
    
    def _optimize_graphics_views(self):
        """Optimize graphics views for performance"""
        views = [self.ui.graphicsView_1, self.ui.graphicsView_2]
        
        for view in views:
            try:
                # Performance optimizations
                view.setOptimizationFlag(QGraphicsView.OptimizationFlag.DontAdjustForAntialiasing, True)
                view.setOptimizationFlag(QGraphicsView.OptimizationFlag.DontSavePainterState, True)
                view.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.MinimalViewportUpdate)
                view.setCacheMode(QGraphicsView.CacheMode.CacheBackground)
                
                # Disable interactions for better performance
                view.setDragMode(QGraphicsView.DragMode.NoDrag)
                view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                view.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                
                logger.debug(f"Graphics view {view.objectName()} optimized successfully")
            except Exception as e:
                logger.warning(f"Error optimizing graphics view {view.objectName()}: {e}")
    
    def _initialize_pixmap_items(self):
        """Initialize pixmap items for frame display"""
        try:
            # Create pixmap items for frame display
            self.pixmap_item1 = QGraphicsPixmapItem()
            self.pixmap_item2 = QGraphicsPixmapItem()
            
            # Add items to scenes
            if self.scene1:
                self.scene1.addItem(self.pixmap_item1)
            if self.scene2:
                self.scene2.addItem(self.pixmap_item2)
            
            logger.info("Pixmap items initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing pixmap items: {e}")
    
    def _setup_roi_connections(self):
        """Setup ROI selection signal connections"""
        try:
            # Connect ROI selection signals from both graphics views
            if hasattr(self.ui.graphicsView_1, 'roi_selected'):
                self.ui.graphicsView_1.roi_selected.connect(self._on_view1_roi_selected)
            
            if hasattr(self.ui.graphicsView_2, 'roi_selected'):
                self.ui.graphicsView_2.roi_selected.connect(self._on_view2_roi_selected)
            
            logger.info("ROI selection connections setup successfully")
        except Exception as e:
            logger.error(f"Error setting up ROI connections: {e}")
    
    def _setup_splitter(self):
        """Setup splitter styling and behavior"""
        try:
            if hasattr(self.ui, 'graphicsViewSplitter'):
                splitter = self.ui.graphicsViewSplitter
                
                # Style the splitter handle for better visibility and usability
                splitter.setStyleSheet("""
                    QSplitter::handle {
                        background-color: #d0d0d0;
                        border: 1px solid #aaa;
                        width: 4px;
                        margin: 2px;
                        border-radius: 2px;
                    }
                    QSplitter::handle:hover {
                        background-color: #2196F3;
                    }
                    QSplitter::handle:pressed {
                        background-color: #1976D2;
                    }
                """)
                
                # Set handle to be easily grabbable
                splitter.setHandleWidth(6)
                
                # Allow both views to be collapsible
                splitter.setChildrenCollapsible(True)
                
                logger.info("Splitter configured successfully")
            else:
                logger.warning("GraphicsViewSplitter not found in UI")
                
        except Exception as e:
            logger.error(f"Error setting up splitter: {e}")
    
    def _on_view1_roi_selected(self, x, y, width, height):
        """Handle ROI selection from graphics view 1"""
        try:
            # Save state for undo before adding new ROI
            self._save_state_for_undo()
            
            roi_data = {
                'x': x,
                'y': y, 
                'width': width,
                'height': height
            }
            self.view1_selected_rois.append(roi_data)
            logger.info(f"View 1 ROI selected: x={x:.1f}, y={y:.1f}, w={width:.1f}, h={height:.1f}")
            logger.info(f"Total View 1 ROIs: {len(self.view1_selected_rois)}")

            frame = self.static_image_view1
            if frame is None and self.parent_controller and getattr(self.parent_controller, "_latest_basler_frame", None) is not None:
                frame = self.parent_controller._latest_basler_frame

            if frame is not None:
                self._maybe_fit_qr_and_prompt_size(roi_data, frame, label="View 1 ROI")
                self._clear_all_roi_rectangles()
                self._redraw_all_roi_rectangles()
             
        except Exception as e:
            logger.error(f"Error handling view 1 ROI selection: {e}")
    
    def _on_view2_roi_selected(self, x, y, width, height):
        """Handle ROI selection from graphics view 2"""
        try:
            # Save state for undo before adding new ROI
            self._save_state_for_undo()
            
            roi_data = {
                'x': x,
                'y': y,
                'width': width, 
                'height': height
            }
            self.view2_selected_rois.append(roi_data)
            logger.info(f"View 2 ROI selected: x={x:.1f}, y={y:.1f}, w={width:.1f}, h={height:.1f}")
            logger.info(f"Total View 2 ROIs: {len(self.view2_selected_rois)}")

            frame = self.static_image_view2
            if frame is None and self.parent_controller and getattr(self.parent_controller, "_latest_rtsp_frame", None) is not None:
                frame = self.parent_controller._latest_rtsp_frame

            if frame is not None:
                self._maybe_fit_qr_and_prompt_size(roi_data, frame, label="View 2 ROI")
                self._clear_all_roi_rectangles()
                self._redraw_all_roi_rectangles()
             
        except Exception as e:
            logger.error(f"Error handling view 2 ROI selection: {e}")

    def _prompt_qr_side_mm(self, title, default_value=0.0):
        try:
            value, ok = QInputDialog.getDouble(
                self.parent_controller,
                title,
                "Nhập kích thước cạnh QR (mm):",
                float(default_value or 0.0),
                0.0,
                1000000.0,
                3,
            )
            if not ok:
                return 0.0

            self._last_qr_side_mm = float(value)
            return float(value)
        except Exception:
            return 0.0

    def _maybe_fit_qr_and_prompt_size(self, roi_data, frame, label="ROI", force_qr=False):
        """
        If the ROI looks like a QR target (white border + black inner square), fit to the black border
        and prompt for the real QR side length (mm). The metadata is kept in the ROI dict and later
        converted to `targetFitQR` meta on Save Target.
        """
        try:
            if roi_data is None or frame is None:
                return

            # Already marked QR -> only ensure size exists.
            already_qr = bool(roi_data.get('is_target_fit_qr'))

            fit = self.roi_processor.fit_qr_black_border_rect(
                frame,
                roi_data.get('x', 0),
                roi_data.get('y', 0),
                roi_data.get('width', 0),
                roi_data.get('height', 0),
            )

            if fit is None and not (already_qr or force_qr):
                return

            if fit is not None:
                new_x, new_y, new_w, new_h = fit
                roi_data['x'] = float(new_x)
                roi_data['y'] = float(new_y)
                roi_data['width'] = float(new_w)
                roi_data['height'] = float(new_h)
                roi_data['qr_fit_applied'] = True

            roi_data['is_target_fit_qr'] = True

            if 'qr_side_mm' not in roi_data:
                roi_data['qr_side_mm'] = self._prompt_qr_side_mm(
                    f"QR Size - {label}",
                    default_value=self._last_qr_side_mm,
                )
        except Exception as e:
            logger.error(f"Error in QR fit+prompt: {e}")

    def _clear_all_roi_rectangles(self):
        try:
            if hasattr(self.ui.graphicsView_1, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_1.clear_all_roi_rectangles()
            if hasattr(self.ui.graphicsView_2, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_2.clear_all_roi_rectangles()
        except Exception:
            pass
    
    def setup_single_camera_mode(self):
        """Setup graphics views for single camera mode"""
        try:
            # Hide second view
            self.ui.graphicsView_2.setVisible(False)
            
            # Set splitter sizes to give all space to first view
            self.set_splitter_sizes(800, 0)
            
            logger.info("Graphics views configured for single camera mode")
        except Exception as e:
            logger.error(f"Error setting up single camera mode: {e}")
    
    def setup_dual_camera_mode(self):
        """Setup graphics views for dual camera mode"""
        try:
            # Show both views
            self.ui.graphicsView_1.setVisible(True)
            self.ui.graphicsView_2.setVisible(True)
            
            # Set splitter sizes to equal distribution
            self.set_splitter_sizes(400, 400)
            
            logger.info("Graphics views configured for dual camera mode")
        except Exception as e:
            logger.error(f"Error setting up dual camera mode: {e}")
    
    def get_pixmap_item1(self):
        """Get the first pixmap item for frame rendering"""
        return self.pixmap_item1
    
    def get_pixmap_item2(self):
        """Get the second pixmap item for frame rendering"""
        return self.pixmap_item2
    
    def get_scene1(self):
        """Get the first graphics scene"""
        return self.scene1
    
    def get_scene2(self):
        """Get the second graphics scene"""
        return self.scene2
    
    def clear_scenes(self):
        """Clear all graphics scenes"""
        try:
            if self.scene1:
                self.scene1.clear()
            if self.scene2:
                self.scene2.clear()
            logger.info("Graphics scenes cleared")
        except Exception as e:
            logger.error(f"Error clearing graphics scenes: {e}")
    
    def _create_custom_buttons(self):
        """Create custom buttons and add them directly to the main layout"""
        try:
            
            # Create Continuous Display button
            self.continuous_display_button = QPushButton("Continuous Display")
            self.continuous_display_button.setMinimumSize(130, 30)
            self.continuous_display_button.setMaximumSize(160, 35)
            self.continuous_display_button.setToolTip("Switch to continuous display mode to see tracking results")
            
            # Create Save Targets button
            self.save_targets_button = QPushButton("Save Target")
            self.save_targets_button.setMinimumSize(110, 30)
            self.save_targets_button.setMaximumSize(130, 35)
            self.save_targets_button.setToolTip("Save selected ROIs to targets table")

            
            # Create Auto Detect QR button
            self.auto_detect_qr_button = QPushButton("Auto Detect QR")
            self.auto_detect_qr_button.setMinimumSize(120, 30)
            self.auto_detect_qr_button.setMaximumSize(140, 35)
            self.auto_detect_qr_button.setToolTip("Auto detect QR codes and create ROIs")
            
            
            # Create Undo button
            self.undo_button = QPushButton("Undo")
            self.undo_button.setMinimumSize(60, 30)
            self.undo_button.setMaximumSize(80, 35)
            self.undo_button.setToolTip("Undo last ROI operation")
            self.undo_button.setEnabled(False)  # Initially disabled
            
            # Create Redo button
            self.redo_button = QPushButton("Redo")
            self.redo_button.setMinimumSize(60, 30)
            self.redo_button.setMaximumSize(80, 35)
            self.redo_button.setToolTip("Redo last undone operation")
            self.redo_button.setEnabled(False)  # Initially disabled
            
            # Create Clear All Targets button
            self.clear_all_targets_button = QPushButton("Clear All")
            self.clear_all_targets_button.setMinimumSize(80, 30)
            self.clear_all_targets_button.setMaximumSize(100, 35)
            self.clear_all_targets_button.setToolTip("Clear all temporary ROI selections")
            
            # Create View Targets button (replacement for original)
            self.view_targets_button = QPushButton("View Targets")
            self.view_targets_button.setMinimumSize(110, 30)
            self.view_targets_button.setMaximumSize(130, 35)
            self.view_targets_button.setToolTip("Open identify targets window")

            # Add buttons directly to the main layout
            self._insert_custom_buttons_to_layout()
            
            # Initially hide buttons (show only when in Identify Target mode)
            self._update_button_visibility()
            
            logger.info("Custom buttons created successfully")
            
        except Exception as e:
            logger.error(f"Error creating custom buttons: {e}")
    
    def _insert_custom_buttons_to_layout(self):
        """Insert custom buttons directly into the main layout"""
        try:
            # Check if we have the main layout
            if not hasattr(self.ui, 'gridLayout_2'):
                logger.error("gridLayout_2 not found")
                return
            
            target_layout = self.ui.gridLayout_2
            
            # Store reference to original spacer for restoration
            self.original_spacer = None
            if hasattr(self.ui, 'horizontalSpacer'):
                self.original_spacer = self.ui.horizontalSpacer
                target_layout.removeItem(self.ui.horizontalSpacer)
                logger.info("Removed horizontal spacer (stored for restoration)")
            
            # Add custom buttons to layout in order: Continuous Display -> Save Target -> Auto Detect QR -> Undo -> Redo -> Clear All -> View Targets
            # Row 0: Labels (Source, Subpixel method)
            # Row 1: Controls (Source combo, Subpixel combo, Custom buttons...)
            
            # Position custom buttons starting from col 1 (left aligned after removing Source/Subpixel when in Identify Target mode)
            col_start = 1
            
            # Add buttons horizontally with compact spacing
            target_layout.addWidget(self.continuous_display_button, 1, col_start, 1, 1)
            target_layout.addWidget(self.save_targets_button, 1, col_start + 1, 1, 1)  
            target_layout.addWidget(self.auto_detect_qr_button, 1, col_start + 2, 1, 1)
            target_layout.addWidget(self.undo_button, 1, col_start + 3, 1, 1)
            target_layout.addWidget(self.redo_button, 1, col_start + 4, 1, 1)
            target_layout.addWidget(self.clear_all_targets_button, 1, col_start + 5, 1, 1)
            target_layout.addWidget(self.view_targets_button, 1, col_start + 6, 1, 1)
            
            # Add spacer after buttons to push them to the left
            from PySide6.QtWidgets import QSpacerItem, QSizePolicy
            self.button_spacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            target_layout.addItem(self.button_spacer, 1, col_start + 7, 1, -1)  # Fill remaining space
            
            logger.info("Custom buttons inserted directly into layout")
                
        except Exception as e:
            logger.error(f"Error inserting custom buttons to layout: {e}")
    
    def _setup_button_connections(self):
        """Setup button connections"""
        try:
            if self.select_roi_button:
                self.select_roi_button.clicked.connect(self._on_select_roi_mode_clicked)
            
            if self.auto_detect_qr_button:
                self.auto_detect_qr_button.clicked.connect(self._on_auto_detect_qr_clicked)
                
            if self.save_targets_button:
                self.save_targets_button.clicked.connect(self._on_save_targets_clicked)
                
            if self.clear_all_targets_button:
                self.clear_all_targets_button.clicked.connect(self._on_clear_all_targets_clicked)
                
            if self.undo_button:
                self.undo_button.clicked.connect(self._on_undo_clicked)
                
            if self.redo_button:
                self.redo_button.clicked.connect(self._on_redo_clicked)
                
            if self.continuous_display_button:
                self.continuous_display_button.clicked.connect(self._on_continuous_display_clicked)
                
            if self.view_targets_button:
                self.view_targets_button.clicked.connect(self._on_view_targets_clicked)
            
            # Connect internal signals to parent controller methods
            self.select_roi_mode_triggered.connect(self._handle_select_roi_mode)
            
            logger.info("Custom button connections setup successfully")
            
        except Exception as e:
            logger.error(f"Error setting up button connections: {e}")
    
    def _update_button_visibility(self):
        """Update button visibility based on Identify Target mode status"""
        try:
            # Check if any view is in Identify Target mode (not continuous)
            show_buttons = not self.graphics_view1_continuous_mode or not self.graphics_view2_continuous_mode
            
            # Check if both views are in continuous mode (for Continuous Display button state)
            both_continuous = self.graphics_view1_continuous_mode and self.graphics_view2_continuous_mode
            
            # Hide/Show original buttons and labels based on mode
            # Hide when in Identify Target mode, Show when in Continuous mode
            if hasattr(self.ui, 'pushButtonStartStopTracking'):
                self.ui.pushButtonStartStopTracking.setVisible(not show_buttons)
                logger.debug(f"Start Tracking button visibility: {not show_buttons}")
            
            # Hide/Show original View Targets button
            if hasattr(self.ui, 'pushButtonIdentityTargets'):
                self.ui.pushButtonIdentityTargets.setVisible(not show_buttons)
                logger.debug(f"Original View Targets button visibility: {not show_buttons}")
            
            # Hide/Show FPS label as it's related to tracking functionality
            if hasattr(self.ui, 'labelFPS'):
                self.ui.labelFPS.setVisible(not show_buttons)
                logger.debug(f"FPS label visibility: {not show_buttons}")
            
            # Hide/Show ROI Selected label as it's related to tracking functionality
            if hasattr(self.ui, 'labelROISeleted'):
                self.ui.labelROISeleted.setVisible(not show_buttons)
                logger.debug(f"ROI Selected label visibility: {not show_buttons}")
            
            # Hide/Show Source controls (label and combo)
            if hasattr(self.ui, 'label'):  # Source label
                self.ui.label.setVisible(not show_buttons)
                logger.debug(f"Source label visibility: {not show_buttons}")
            
            if hasattr(self.ui, 'comboBoxSource'):
                self.ui.comboBoxSource.setVisible(not show_buttons)
                logger.debug(f"Source combo visibility: {not show_buttons}")

            # Hide/Show Source 2 controls (label and combo)
            if hasattr(self.ui, 'comboBoxSource_2'):
                if not show_buttons:
                    # Check if dual camera mode is active (the "Switch to dual" action is disabled when active)
                    in_dual_mode = not self.ui.actionSwitch_to_dual_cameras.isEnabled() if hasattr(self.ui, 'actionSwitch_to_dual_cameras') else False
                    self.ui.comboBoxSource_2.setVisible(in_dual_mode)
                    if hasattr(self.ui, 'label_3'):
                        self.ui.label_3.setVisible(in_dual_mode)
                else:
                    self.ui.comboBoxSource_2.setVisible(False)
                    if hasattr(self.ui, 'label_3'):
                        self.ui.label_3.setVisible(False)
            
            # Hide/Show Subpixel controls (label and combo)
            if hasattr(self.ui, 'label_2'):  # Subpixel method label
                self.ui.label_2.setVisible(not show_buttons)
                logger.debug(f"Subpixel label visibility: {not show_buttons}")
            
            if hasattr(self.ui, 'comboBoxSubpixelMethod'):
                self.ui.comboBoxSubpixelMethod.setVisible(not show_buttons)
                logger.debug(f"Subpixel combo visibility: {not show_buttons}")
            
            # Hide/Show individual custom buttons
            custom_buttons = [
                self.continuous_display_button,
                self.save_targets_button,
                self.auto_detect_qr_button,
                self.undo_button,
                self.redo_button,
                self.clear_all_targets_button,
                self.view_targets_button
            ]
            
            for button in custom_buttons:
                if button:
                    button.setVisible(show_buttons)
            
            # Update Continuous Display button state when buttons are visible
            if show_buttons and self.continuous_display_button:
                # Enable Continuous Display button only when not both views are continuous
                self.continuous_display_button.setEnabled(not both_continuous)
                
                # Update button text based on current state
                if both_continuous:
                    self.continuous_display_button.setText("Continuous Display")
                    self.continuous_display_button.setEnabled(False)
                else:
                    self.continuous_display_button.setText("Continuous Display")
                    self.continuous_display_button.setEnabled(True)
            
            # Manage spacer visibility based on button visibility
            if hasattr(self.ui, 'gridLayout_2'):
                target_layout = self.ui.gridLayout_2
                
                if not show_buttons:
                    # Hide buttons (continuous mode), show original spacer and hide button spacer
                    if hasattr(self, 'original_spacer') and self.original_spacer:
                        if target_layout.indexOf(self.original_spacer) == -1:
                            # Spacer not in layout, add it back
                            target_layout.addItem(self.original_spacer, 1, 4, 1, 1)  # At col 4, span 1 column
                            logger.debug("Restored horizontal spacer (continuous mode)")
                    
                    # Remove button spacer if it exists
                    if hasattr(self, 'button_spacer') and self.button_spacer:
                        if target_layout.indexOf(self.button_spacer) != -1:
                            target_layout.removeItem(self.button_spacer)
                            logger.debug("Removed button spacer for continuous mode")
                else:
                    # Show buttons (identify target mode), hide original spacer and ensure button spacer exists
                    if hasattr(self, 'original_spacer') and self.original_spacer:
                        if target_layout.indexOf(self.original_spacer) != -1:
                            target_layout.removeItem(self.original_spacer)
                            logger.debug("Removed horizontal spacer for button display")
                    
                    # Ensure button spacer is in layout for left alignment
                    if hasattr(self, 'button_spacer') and self.button_spacer:
                        if target_layout.indexOf(self.button_spacer) == -1:
                            target_layout.addItem(self.button_spacer, 1, 8, 1, -1)  # Add after buttons
                            logger.debug("Added button spacer for left alignment")
            
            logger.debug(f"UI visibility updated: Custom buttons={show_buttons}, Start Tracking+Labels={not show_buttons}, Continuous Display enabled: {not both_continuous}")
            
        except Exception as e:
            logger.error(f"Error updating button visibility: {e}")
    
    def _on_select_roi_mode_clicked(self):
        """Handle Select ROI Mode button click"""
        try:
            self.roi_selection_mode = self.select_roi_button.isChecked()
            
            if self.roi_selection_mode:
                self.select_roi_button.setText("Exit ROI Mode")
                logger.info("Entering ROI selection mode")
            else:
                self.select_roi_button.setText("Select ROI Mode")
                logger.info("Exiting ROI selection mode")
            
            # Emit signal for parent controller to handle
            self.select_roi_mode_triggered.emit()
            
        except Exception as e:
            logger.error(f"Error handling Select ROI Mode click: {e}")
    
    def _handle_select_roi_mode(self):
        """Handle ROI selection mode toggle"""
        try:
            if self.roi_selection_mode:
                # Enter ROI selection mode
                self._enter_roi_selection_mode()
            else:
                # Exit ROI selection mode
                self._exit_roi_selection_mode()
                
        except Exception as e:
            logger.error(f"Error handling ROI selection mode: {e}")
    
    def _enter_roi_selection_mode(self):
        """Enter ROI selection mode"""
        try:
            if not self.parent_controller:
                return
            
            # Check if we have an active camera source
            if not self.parent_controller.camera_manager.current_source_id:
                QMessageBox.warning(
                    self.parent_controller, 
                    "No Camera Source", 
                    "Please select a camera source before entering ROI selection mode."
                )
                self.select_roi_button.setChecked(False)
                self.roi_selection_mode = False
                self.select_roi_button.setText("Select ROI Mode")
                return
            
            # Initialize ROI manager if not already done
            if not self.parent_controller.roi_manager:
                from roi.roi_manager import Roi
                self.parent_controller.roi_manager = Roi()
            
            # Show instructions to user
            QMessageBox.information(
                self.parent_controller,
                "ROI Selection Mode",
                "ROI Selection Mode is now active!\n\n"
                "Click anywhere on the video display to quickly create ROIs.\n"
                "Right-click to exit ROI selection mode.\n\n"
                "Note: This is a quick ROI creation mode. For advanced ROI management, "
                "use the 'Identify Targets' window."
            )
            
            logger.info("Entered ROI selection mode")
            
        except Exception as e:
            logger.error(f"Error entering ROI selection mode: {e}")
            QMessageBox.critical(
                self.parent_controller,
                "Error",
                f"Failed to enter ROI selection mode: {str(e)}"
            )
    
    def _exit_roi_selection_mode(self):
        """Exit ROI selection mode"""
        try:
            logger.info("Exited ROI selection mode")
            
        except Exception as e:
            logger.error(f"Error exiting ROI selection mode: {e}")
    
    def _on_auto_detect_qr_clicked(self):
        """Handle Auto Detect QR button click - only detect on views in Identify Target mode"""
        try:
            detected_any = False
            
            # Check view 1 - only if in static image mode (Identify Target mode)
            if not self.graphics_view1_continuous_mode:
                if self.static_image_view1 is not None:
                    self._detect_qr_codes_on_view1()
                    detected_any = True
                elif self.parent_controller and hasattr(self.parent_controller, '_latest_basler_frame'):
                    if self.parent_controller._latest_basler_frame is not None:
                        self._detect_qr_codes_on_view1(self.parent_controller._latest_basler_frame)
                        detected_any = True
            
            # Check view 2 - only if in static image mode (Identify Target mode)
            if not self.graphics_view2_continuous_mode:
                if self.static_image_view2 is not None:
                    self._detect_qr_codes_on_view2()
                    detected_any = True
                elif self.parent_controller and hasattr(self.parent_controller, '_latest_rtsp_frame'):
                    if self.parent_controller._latest_rtsp_frame is not None:
                        self._detect_qr_codes_on_view2(self.parent_controller._latest_rtsp_frame)
                        detected_any = True
            
            # Show message if no views are in Identify Target mode
            if not detected_any:
                QMessageBox.information(
                    self.parent_controller,
                    "QR Detection",
                    "QR Detection only works on views in 'Identify Target' mode.\n\n"
                    "Please switch at least one view to Identify Target mode first using:\n"
                    "• Views → Identify Target → Identify Target Basler/RTSP"
                )
                    
        except Exception as e:
            logger.error(f"Error in auto detect QR: {e}")
            QMessageBox.critical(self.parent_controller, "Error", f"Failed to detect QR codes: {str(e)}")
    
    def _detect_qr_codes_on_view1(self, frame=None):
        """Detect QR codes on graphics view 1"""
        try:
            # Use static image if available, otherwise use provided frame
            image_to_process = frame if frame is not None else self.static_image_view1
            
            if image_to_process is None or not isinstance(image_to_process, np.ndarray):
                return
            
            # Get existing ROI centers for duplicate checking
            existing_centers = []
            if self.parent_controller and hasattr(self.parent_controller, 'roi_manager') and self.parent_controller.roi_manager:
                existing_rois = self.parent_controller.roi_manager.get_rois()
                existing_centers = [
                    (round((roi[1][0] + roi[1][2]) / 2), round((roi[1][1] + roi[1][3]) / 2))
                    for roi in existing_rois
                ]
            
            # Use QR detector with roi_manager logic (no duplicates, proper sizing)
            qr_results = self.qr_detector.detect_qr_codes(
                image_to_process, 
                check_duplicates=True, 
                existing_centers=existing_centers
            )
            
            # Clear previous QR data for view 1
            self.view1_qr_rectangles.clear()
            
            # Process each QR code found
            for qr_data in qr_results:
                try:
                    roi_qr_data = {
                        'x': qr_data['x'],
                        'y': qr_data['y'],
                        'width': qr_data['width'],
                        'height': qr_data['height'],
                        'text': qr_data['text']
                    }

                    # Always treat auto-detected QR as QR target.
                    self._maybe_fit_qr_and_prompt_size(
                        roi_qr_data,
                        image_to_process,
                        label=str(qr_data.get('text') or 'QR'),
                        force_qr=True,
                    )
                    
                    # NOTE: Do NOT emit roi_selected signal to avoid duplicate ROI saving
                    # QR detection ROIs are stored separately in view1_qr_rectangles
                    
                    # Store QR data in our format
                    self.view1_qr_rectangles.append(roi_qr_data)
                    
                except Exception as e:
                    logger.error(f"Error processing QR data for view 1: {e}")
                    continue

            # Redraw everything with updated fitted QR rectangles
            self._clear_all_roi_rectangles()
            self._redraw_all_roi_rectangles()
            
            logger.info(f"Detected {len(qr_results)} QR codes on view 1 (roi_manager logic applied)")
            
        except Exception as e:
            logger.error(f"Error detecting QR codes on view 1: {e}")
    
    def _detect_qr_codes_on_view2(self, frame=None):
        """Detect QR codes on graphics view 2"""
        try:
            # Use static image if available, otherwise use provided frame
            image_to_process = frame if frame is not None else self.static_image_view2
            
            if image_to_process is None or not isinstance(image_to_process, np.ndarray):
                return
            
            # Get existing ROI centers for duplicate checking
            existing_centers = []
            if self.parent_controller and hasattr(self.parent_controller, 'roi_manager') and self.parent_controller.roi_manager:
                existing_rois = self.parent_controller.roi_manager.get_rois()
                existing_centers = [
                    (round((roi[1][0] + roi[1][2]) / 2), round((roi[1][1] + roi[1][3]) / 2))
                    for roi in existing_rois
                ]
            
            # Use QR detector with roi_manager logic (no duplicates, proper sizing)
            qr_results = self.qr_detector.detect_qr_codes(
                image_to_process, 
                check_duplicates=True, 
                existing_centers=existing_centers
            )
            
            # Clear previous QR data for view 2
            self.view2_qr_rectangles.clear()
            
            # Process each QR code found
            for qr_data in qr_results:
                try:
                    roi_qr_data = {
                        'x': qr_data['x'],
                        'y': qr_data['y'],
                        'width': qr_data['width'],
                        'height': qr_data['height'],
                        'text': qr_data['text']
                    }

                    # Always treat auto-detected QR as QR target.
                    self._maybe_fit_qr_and_prompt_size(
                        roi_qr_data,
                        image_to_process,
                        label=str(qr_data.get('text') or 'QR'),
                        force_qr=True,
                    )
                    
                    # NOTE: Do NOT emit roi_selected signal to avoid duplicate ROI saving
                    # QR detection ROIs are stored separately in view2_qr_rectangles
                    
                    # Store QR data in our format
                    self.view2_qr_rectangles.append(roi_qr_data)
                    
                except Exception as e:
                    logger.error(f"Error processing QR data for view 2: {e}")
                    continue

            # Redraw everything with updated fitted QR rectangles
            self._clear_all_roi_rectangles()
            self._redraw_all_roi_rectangles()
            
            logger.info(f"Detected {len(qr_results)} QR codes on view 2 (roi_manager logic applied)")
            
        except Exception as e:
            logger.error(f"Error detecting QR codes on view 2: {e}")
    
    def _on_save_targets_clicked(self):
        """Handle Save Targets button click"""
        try:
            # Check if we have any ROIs to save
            total_rois = len(self.view1_selected_rois) + len(self.view2_selected_rois) + len(self.view1_qr_rectangles) + len(self.view2_qr_rectangles)
            
            if total_rois == 0:
                QMessageBox.information(
                    self.parent_controller,
                    "No ROIs to Save",
                    "Please select ROIs or detect QR codes before saving."
                )
                return
            
            # IMPORTANT: Open identify targets window first to ensure it's initialized
            self._ensure_identify_targets_window_open()
            
            saved_count = 0
            
            # Save View 1 ROIs (manual selections)
            if self.view1_selected_rois and not self.graphics_view1_continuous_mode:
                frame = self.static_image_view1 if self.static_image_view1 is not None else self.parent_controller._latest_basler_frame
                source_id = self.parent_controller.get_view1_source_id()
                saved_count += self._save_rois_to_manager(self.view1_selected_rois, frame, source_id, "View1")
            
            # Save View 1 QR rectangles  
            if self.view1_qr_rectangles and not self.graphics_view1_continuous_mode:
                frame = self.static_image_view1 if self.static_image_view1 is not None else self.parent_controller._latest_basler_frame
                source_id = self.parent_controller.get_view1_source_id()
                saved_count += self._save_rois_to_manager(self.view1_qr_rectangles, frame, source_id, "View1_QR")
            
            # Save View 2 ROIs (manual selections)
            if self.view2_selected_rois and not self.graphics_view2_continuous_mode:
                frame = self.static_image_view2 if self.static_image_view2 is not None else self.parent_controller._latest_rtsp_frame
                source_id = self.parent_controller.camera_manager.rtsp_source_id
                saved_count += self._save_rois_to_manager(self.view2_selected_rois, frame, source_id, "View2")
            
            # Save View 2 QR rectangles
            if self.view2_qr_rectangles and not self.graphics_view2_continuous_mode:
                frame = self.static_image_view2 if self.static_image_view2 is not None else self.parent_controller._latest_rtsp_frame
                source_id = self.parent_controller.camera_manager.rtsp_source_id
                saved_count += self._save_rois_to_manager(self.view2_qr_rectangles, frame, source_id, "View2_QR")
            
            if saved_count > 0:
                # Update identify targets table if window exists
                self._update_identify_targets_table()
                
                # Clear temporary data after successful save
                self._clear_temporary_rois()
                
                QMessageBox.information(
                    self.parent_controller,
                    "Save Successful",
                    f"Successfully saved {saved_count} ROI targets!\n\n"
                    f"The 'Identify Targets' window has been opened to show your saved targets."
                )
                logger.info(f"Saved {saved_count} ROI targets successfully")
            else:
                QMessageBox.warning(
                    self.parent_controller,
                    "Nothing to Save",
                    "No ROIs were saved. Make sure views are in Identify Target mode."
                )
            
        except Exception as e:
            logger.error(f"Error in save targets: {e}")
            QMessageBox.critical(self.parent_controller, "Error", f"Failed to save targets: {str(e)}")
    
    def _save_rois_to_manager(self, roi_list, frame, source_id, prefix="ROI"):
        """Save a list of ROIs to the roi_manager using roi_processor"""
        try:
            if frame is None or not isinstance(frame, np.ndarray):
                logger.warning(f"Invalid frame for {prefix} ROI saving")
                return 0
            
            if not roi_list:
                return 0
            
            # Use roi_manager's add_processed_rois method which uses roi_processor internally
            saved_count = self.parent_controller.roi_manager.add_processed_rois(
                roi_list, frame, source_id
            )
            
            logger.info(f"Saved {saved_count} ROIs using roi_processor for {prefix}")
            return saved_count
                    
        except Exception as e:
            logger.error(f"Error in _save_rois_to_manager: {e}")
            return 0
    
    def _update_identify_targets_table(self):
        """Update the identify targets table if window is open"""
        try:
            if hasattr(self.parent_controller, 'identify_targets_window') and self.parent_controller.identify_targets_window:
                # Update the table in the identify targets controller
                self.parent_controller.identify_targets_window.update_table()
                logger.info("Updated identify targets table")
            else:
                logger.warning("Identify targets window not available for table update")
        except Exception as e:
            logger.error(f"Error updating identify targets table: {e}")
    
    def _clear_temporary_rois(self):
        """Clear temporary ROI data after successful save"""
        try:
            # Save state for undo before clearing
            self._save_state_for_undo()
            
            # Clear temporary data
            self.view1_selected_rois.clear()
            self.view2_selected_rois.clear()
            self.view1_qr_rectangles.clear()
            self.view2_qr_rectangles.clear()
            
            # Clear visual rectangles
            if hasattr(self.ui.graphicsView_1, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_1.clear_all_roi_rectangles()
            if hasattr(self.ui.graphicsView_2, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_2.clear_all_roi_rectangles()
            
            logger.info("Cleared temporary ROI data after save")
            
        except Exception as e:
            logger.error(f"Error clearing temporary ROIs: {e}")
    
    def _ensure_identify_targets_window_open(self):
        """Ensure identify targets window is open and initialized before saving"""
        try:
            if not hasattr(self.parent_controller, 'identify_targets_window') or not self.parent_controller.identify_targets_window:
                # Open identify targets window using the main controller method
                self.parent_controller.open_identify_targets()
                logger.info("Opened identify targets window for saving ROIs")
            else:
                # Window exists, just make sure it's visible
                self.parent_controller.identify_targets_window.show()
                self.parent_controller.identify_targets_window.raise_()
                self.parent_controller.identify_targets_window.activateWindow()
                logger.info("Ensured identify targets window is visible")
                
        except Exception as e:
            logger.error(f"Error ensuring identify targets window is open: {e}")
            # Fallback: try to initialize roi_manager directly if window opening fails
            if not self.parent_controller.roi_manager:
                from roi.roi_manager import Roi
                self.parent_controller.roi_manager = Roi()
    
    def _on_clear_all_targets_clicked(self):
        """Handle Clear All Targets button click"""
        try:
            # Save current state for undo before clearing
            self._save_state_for_undo()
            
            # Clear temporary ROI data
            self.temp_rois_view1.clear()
            self.temp_rois_view2.clear()
            self.view1_selected_rois.clear()
            self.view2_selected_rois.clear()
            
            # Clear visual ROI rectangles from both views
            if hasattr(self.ui.graphicsView_1, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_1.clear_all_roi_rectangles()
            if hasattr(self.ui.graphicsView_2, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_2.clear_all_roi_rectangles()
            
            # Clear QR rectangles as well
            self.view1_qr_rectangles.clear()
            self.view2_qr_rectangles.clear()
            
            # Update undo/redo button states
            self._update_undo_redo_buttons()
            
            logger.info("All targets cleared")
            
        except Exception as e:
            logger.error(f"Error clearing all targets: {e}")
            QMessageBox.critical(self.parent_controller, "Error", f"Failed to clear targets: {str(e)}")
    
    def _on_undo_clicked(self):
        """Handle Undo button click"""
        try:
            if not self.undo_stack:
                return
            
            # Save current state to redo stack
            current_state = self._get_current_state()
            self.redo_stack.append(current_state)
            
            # Restore previous state
            previous_state = self.undo_stack.pop()
            self._restore_state(previous_state)
            
            # Update button states
            self._update_undo_redo_buttons()
            
            logger.info("Undo operation completed")
            
        except Exception as e:
            logger.error(f"Error in undo operation: {e}")
    
    def _on_redo_clicked(self):
        """Handle Redo button click"""
        try:
            if not self.redo_stack:
                return
            
            # Save current state to undo stack
            current_state = self._get_current_state()
            self.undo_stack.append(current_state)
            
            # Restore redo state
            redo_state = self.redo_stack.pop()
            self._restore_state(redo_state)
            
            # Update button states
            self._update_undo_redo_buttons()
            
            logger.info("Redo operation completed")
            
        except Exception as e:
            logger.error(f"Error in redo operation: {e}")
    
    def _save_state_for_undo(self):
        """Save current state to undo stack"""
        try:
            current_state = self._get_current_state()
            self.undo_stack.append(current_state)
            
            # Limit undo stack size
            if len(self.undo_stack) > self.max_undo_levels:
                self.undo_stack.pop(0)  # Remove oldest state
            
            # Clear redo stack when new action is performed
            self.redo_stack.clear()
            
            # Update button states
            self._update_undo_redo_buttons()
            
        except Exception as e:
            logger.error(f"Error saving state for undo: {e}")
    
    def _get_current_state(self):
        """Get current ROI state for undo/redo"""
        return {
            'temp_rois_view1': self.temp_rois_view1.copy(),
            'temp_rois_view2': self.temp_rois_view2.copy(),
            'view1_selected_rois': self.view1_selected_rois.copy(),
            'view2_selected_rois': self.view2_selected_rois.copy(),
            'view1_qr_rectangles': self.view1_qr_rectangles.copy(),
            'view2_qr_rectangles': self.view2_qr_rectangles.copy()
        }
    
    def _restore_state(self, state):
        """Restore ROI state from undo/redo"""
        try:
            # Restore data
            self.temp_rois_view1 = state['temp_rois_view1'].copy()
            self.temp_rois_view2 = state['temp_rois_view2'].copy()
            self.view1_selected_rois = state['view1_selected_rois'].copy()
            self.view2_selected_rois = state['view2_selected_rois'].copy()
            self.view1_qr_rectangles = state['view1_qr_rectangles'].copy()
            self.view2_qr_rectangles = state['view2_qr_rectangles'].copy()
            
            # Clear current visual rectangles
            if hasattr(self.ui.graphicsView_1, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_1.clear_all_roi_rectangles()
            if hasattr(self.ui.graphicsView_2, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_2.clear_all_roi_rectangles()
            
            # Redraw ROI rectangles
            self._redraw_all_roi_rectangles()
            
        except Exception as e:
            logger.error(f"Error restoring state: {e}")
    
    def _redraw_all_roi_rectangles(self):
        """Redraw all ROI rectangles on both views"""
        try:
            # Redraw view 1 ROIs
            for roi in self.view1_selected_rois:
                if hasattr(self.ui.graphicsView_1, 'add_roi_rectangle'):
                    self.ui.graphicsView_1.add_roi_rectangle(
                        roi['x'], roi['y'], roi['width'], roi['height']
                    )
            
            # Redraw view 1 QR rectangles
            for qr in self.view1_qr_rectangles:
                if hasattr(self.ui.graphicsView_1, 'add_roi_rectangle'):
                    self.ui.graphicsView_1.add_roi_rectangle(
                        qr['x'], qr['y'], qr['width'], qr['height']
                    )
            
            # Redraw view 2 ROIs
            for roi in self.view2_selected_rois:
                if hasattr(self.ui.graphicsView_2, 'add_roi_rectangle'):
                    self.ui.graphicsView_2.add_roi_rectangle(
                        roi['x'], roi['y'], roi['width'], roi['height']
                    )
            
            # Redraw view 2 QR rectangles
            for qr in self.view2_qr_rectangles:
                if hasattr(self.ui.graphicsView_2, 'add_roi_rectangle'):
                    self.ui.graphicsView_2.add_roi_rectangle(
                        qr['x'], qr['y'], qr['width'], qr['height']
                    )
            
        except Exception as e:
            logger.error(f"Error redrawing ROI rectangles: {e}")
    
    def _update_undo_redo_buttons(self):
        """Update undo/redo button enabled states"""
        try:
            if self.undo_button:
                self.undo_button.setEnabled(len(self.undo_stack) > 0)
            if self.redo_button:
                self.redo_button.setEnabled(len(self.redo_stack) > 0)
                
        except Exception as e:
            logger.error(f"Error updating undo/redo buttons: {e}")
    
    def _on_continuous_display_clicked(self):
        """Handle Continuous Display button click"""
        try:
            if self.parent_controller:
                # Call the controller's set_continuous_display_mode method
                self.parent_controller.set_continuous_display_mode()
                logger.info("Continuous Display mode activated via button")
            else:
                logger.warning("No parent controller available for Continuous Display")
                
        except Exception as e:
            logger.error(f"Error handling Continuous Display click: {e}")
            QMessageBox.critical(None, "Error", f"Failed to switch to Continuous Display mode: {str(e)}")
    
    def _on_view_targets_clicked(self):
        """Handle View Targets button click"""
        try:
            if self.parent_controller:
                # Call the controller's open_identify_targets method
                self.parent_controller.open_identify_targets()
                logger.info("View Targets window opened via button")
            else:
                logger.warning("No parent controller available for View Targets")
                
        except Exception as e:
            logger.error(f"Error handling View Targets click: {e}")
            QMessageBox.critical(None, "Error", f"Failed to open View Targets window: {str(e)}")

    
    def is_roi_selection_mode_active(self):
        """Check if ROI selection mode is currently active"""
        return self.roi_selection_mode
    
    def force_exit_roi_mode(self):
        """Force exit ROI selection mode (useful when switching modes)"""
        try:
            if self.roi_selection_mode and self.select_roi_button:
                self.select_roi_button.setChecked(False)
                self.roi_selection_mode = False
                self.select_roi_button.setText("Select ROI Mode")
                logger.info("Forced exit from ROI selection mode")
                
        except Exception as e:
            logger.error(f"Error forcing exit from ROI mode: {e}")
    

    
    def toggle_graphics_view1_mode(self, static_image=None):
        """
        Toggle between continuous display mode and ROI selection mode for graphics view 1
        
        Args:
            static_image: Image to display in ROI selection mode (numpy array or QPixmap)
        
        Returns:
            bool: True if switched to continuous mode, False if switched to ROI selection mode
        """
        try:
            self.graphics_view1_continuous_mode = not self.graphics_view1_continuous_mode
            
            if self.graphics_view1_continuous_mode:
                # Switch to continuous display mode
                self._enable_continuous_mode_view1()
                logger.info("Graphics View 1: Switched to continuous display mode")
                # Update button visibility
                self._update_button_visibility()
                return True
            else:
                # Switch to static image mode
                if static_image is not None:
                    self.static_image_view1 = static_image
                    self._enable_static_image_mode_view1()
                    logger.info("Graphics View 1: Switched to static image mode")
                    # Update button visibility
                    self._update_button_visibility()
                    return False
                else:
                    # No image provided, switch back to continuous mode
                    self.graphics_view1_continuous_mode = True
                    logger.warning("No static image provided for static image mode, staying in continuous mode")
                    # Update button visibility
                    self._update_button_visibility()
                    return True
                    
        except Exception as e:
            logger.error(f"Error toggling graphics view 1 mode: {e}")
            return self.graphics_view1_continuous_mode
    
    def toggle_graphics_view2_mode(self, static_image=None):
        """
        Toggle between continuous display mode and ROI selection mode for graphics view 2
        
        Args:
            static_image: Image to display in ROI selection mode (numpy array or QPixmap)
        
        Returns:
            bool: True if switched to continuous mode, False if switched to ROI selection mode
        """
        try:
            self.graphics_view2_continuous_mode = not self.graphics_view2_continuous_mode
            
            if self.graphics_view2_continuous_mode:
                # Switch to continuous display mode
                self._enable_continuous_mode_view2()
                logger.info("Graphics View 2: Switched to continuous display mode")
                # Update button visibility
                self._update_button_visibility()
                return True
            else:
                # Switch to static image mode
                if static_image is not None:
                    self.static_image_view2 = static_image
                    self._enable_static_image_mode_view2()
                    logger.info("Graphics View 2: Switched to static image mode")
                    # Update button visibility
                    self._update_button_visibility()
                    return False
                else:
                    # No image provided, switch back to continuous mode
                    self.graphics_view2_continuous_mode = True
                    logger.warning("No static image provided for static image mode, staying in continuous mode")
                    # Update button visibility
                    self._update_button_visibility()
                    return True
                    
        except Exception as e:
            logger.error(f"Error toggling graphics view 2 mode: {e}")
            return self.graphics_view2_continuous_mode
    
    def _enable_continuous_mode_view1(self):
        """Enable continuous display mode for graphics view 1"""
        try:
            # Clear any static image
            self.static_image_view1 = None
            
            # Disable ROI selection mode and clear ROI rectangles
            if hasattr(self.ui.graphicsView_1, 'set_roi_selection_mode'):
                self.ui.graphicsView_1.set_roi_selection_mode(False)
            if hasattr(self.ui.graphicsView_1, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_1.clear_all_roi_rectangles()
            
            # Restore the pixmap item for normal frame display
            if self.scene1:
                try:
                    # Store current pixmap data before clearing
                    current_pixmap = None
                    if self.pixmap_item1:
                        try:
                            if not self.pixmap_item1.pixmap().isNull():
                                current_pixmap = self.pixmap_item1.pixmap()
                        except RuntimeError:
                            # Item already deleted, skip getting pixmap
                            pass
                    
                    # Clear scene (this will delete the pixmap item)
                    self.scene1.clear()
                    
                    # Create new pixmap item
                    from PySide6.QtWidgets import QGraphicsPixmapItem
                    self.pixmap_item1 = QGraphicsPixmapItem()
                    
                    # Restore pixmap data if available
                    if current_pixmap:
                        self.pixmap_item1.setPixmap(current_pixmap)
                    
                    # Add new item to scene
                    self.scene1.addItem(self.pixmap_item1)
                    
                    # Update frame renderer reference
                    if self.parent_controller and hasattr(self.parent_controller, 'frame_renderer'):
                        self.parent_controller.frame_renderer.pixmap_item1 = self.pixmap_item1
                    
                    # Force a view update to ensure proper display
                    self.ui.graphicsView_1.update()
                    
                    # If pixmap has content, fit the view
                    if current_pixmap:
                        self.ui.graphicsView_1.fitInView(self.pixmap_item1, Qt.AspectRatioMode.KeepAspectRatio)
                        
                except Exception as e:
                    # Fallback: just create new pixmap item
                    from PySide6.QtWidgets import QGraphicsPixmapItem
                    self.pixmap_item1 = QGraphicsPixmapItem()
                    self.scene1.addItem(self.pixmap_item1)
                    if self.parent_controller and hasattr(self.parent_controller, 'frame_renderer'):
                        self.parent_controller.frame_renderer.pixmap_item1 = self.pixmap_item1
            
            logger.info("Graphics View 1: Continuous mode enabled")
            
        except Exception as e:
            logger.error(f"Error enabling continuous mode for view 1: {e}")
    
    def _enable_continuous_mode_view2(self):
        """Enable continuous display mode for graphics view 2"""
        try:
            # Clear any static image
            self.static_image_view2 = None
            
            # Disable ROI selection mode and clear ROI rectangles
            if hasattr(self.ui.graphicsView_2, 'set_roi_selection_mode'):
                self.ui.graphicsView_2.set_roi_selection_mode(False)
            if hasattr(self.ui.graphicsView_2, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_2.clear_all_roi_rectangles()
            
            # Restore the pixmap item for normal frame display
            if self.scene2:
                try:
                    # Store current pixmap data before clearing
                    current_pixmap = None
                    if self.pixmap_item2:
                        try:
                            if not self.pixmap_item2.pixmap().isNull():
                                current_pixmap = self.pixmap_item2.pixmap()
                        except RuntimeError:
                            # Item already deleted, skip getting pixmap
                            pass
                    
                    # Clear scene (this will delete the pixmap item)
                    self.scene2.clear()
                    
                    # Create new pixmap item
                    from PySide6.QtWidgets import QGraphicsPixmapItem
                    self.pixmap_item2 = QGraphicsPixmapItem()
                    
                    # Restore pixmap data if available
                    if current_pixmap:
                        self.pixmap_item2.setPixmap(current_pixmap)
                    
                    # Add new item to scene
                    self.scene2.addItem(self.pixmap_item2)
                    
                    # Update frame renderer reference
                    if self.parent_controller and hasattr(self.parent_controller, 'frame_renderer'):
                        self.parent_controller.frame_renderer.pixmap_item2 = self.pixmap_item2
                    
                    # Force a view update to ensure proper display
                    self.ui.graphicsView_2.update()
                    
                    # If pixmap has content, fit the view
                    if current_pixmap:
                        self.ui.graphicsView_2.fitInView(self.pixmap_item2, Qt.AspectRatioMode.KeepAspectRatio)
                        
                except Exception as e:
                    # Fallback: just create new pixmap item
                    from PySide6.QtWidgets import QGraphicsPixmapItem
                    self.pixmap_item2 = QGraphicsPixmapItem()
                    self.scene2.addItem(self.pixmap_item2)
                    if self.parent_controller and hasattr(self.parent_controller, 'frame_renderer'):
                        self.parent_controller.frame_renderer.pixmap_item2 = self.pixmap_item2
            
            logger.info("Graphics View 2: Continuous mode enabled")
            
        except Exception as e:
            logger.error(f"Error enabling continuous mode for view 2: {e}")
    
    def _enable_static_image_mode_view1(self):
        """Enable static image mode for graphics view 1"""
        try:
            if self.static_image_view1 is None:
                logger.warning("No static image available for static image mode view 1")
                return
            
            # Display the static image
            self._display_static_image_view1()
            
            # Enable ROI selection mode on the graphics view
            if hasattr(self.ui.graphicsView_1, 'set_roi_selection_mode'):
                self.ui.graphicsView_1.set_roi_selection_mode(True)
            
            logger.info("Graphics View 1: Static image mode with ROI selection enabled")
            
        except Exception as e:
            logger.error(f"Error enabling static image mode for view 1: {e}")
    
    def _enable_static_image_mode_view2(self):
        """Enable static image mode for graphics view 2"""
        try:
            if self.static_image_view2 is None:
                logger.warning("No static image available for static image mode view 2")
                return
            
            # Display the static image
            self._display_static_image_view2()
            
            # Enable ROI selection mode on the graphics view
            if hasattr(self.ui.graphicsView_2, 'set_roi_selection_mode'):
                self.ui.graphicsView_2.set_roi_selection_mode(True)
            
            logger.info("Graphics View 2: Static image mode with ROI selection enabled")
            
        except Exception as e:
            logger.error(f"Error enabling static image mode for view 2: {e}")
    
    def _display_static_image_view1(self):
        """Display static image in graphics view 1"""
        try:
            from PySide6.QtGui import QPixmap, QImage
            import numpy as np
            
            if self.static_image_view1 is None:
                return
            
            # Convert image to QPixmap if it's a numpy array
            if isinstance(self.static_image_view1, np.ndarray):
                # Handle BGR to RGB conversion for OpenCV images
                if len(self.static_image_view1.shape) == 3 and self.static_image_view1.shape[2] == 3:
                    # Convert BGR to RGB using cv2 to ensure contiguous memory
                    import cv2
                    rgb_image = cv2.cvtColor(self.static_image_view1, cv2.COLOR_BGR2RGB)
                    height, width, channel = rgb_image.shape
                    bytes_per_line = 3 * width
                    q_image = QImage(rgb_image.data, width, height, bytes_per_line, QImage.Format.Format_RGB888)
                    pixmap = QPixmap.fromImage(q_image)
                else:
                    # Grayscale - ensure contiguous
                    gray_image = np.ascontiguousarray(self.static_image_view1)
                    height, width = gray_image.shape[:2]
                    q_image = QImage(gray_image.data, width, height, QImage.Format.Format_Grayscale8)
                    pixmap = QPixmap.fromImage(q_image)
            else:
                pixmap = self.static_image_view1
            
            # Clear scene and add static image
            if self.scene1:
                self.scene1.clear()
                self.scene1.addPixmap(pixmap)
                
                # Scale view to fit image
                self.ui.graphicsView_1.fitInView(self.scene1.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio)
            
            logger.info("Static image displayed in graphics view 1")
            
        except Exception as e:
            logger.error(f"Error displaying static image in view 1: {e}")
    
    def _display_static_image_view2(self):
        """Display static image in graphics view 2"""
        try:
            from PySide6.QtGui import QPixmap, QImage
            import numpy as np
            
            if self.static_image_view2 is None:
                return
            
            # Convert image to QPixmap if it's a numpy array
            if isinstance(self.static_image_view2, np.ndarray):
                # Handle BGR to RGB conversion for OpenCV images
                if len(self.static_image_view2.shape) == 3 and self.static_image_view2.shape[2] == 3:
                    # Convert BGR to RGB using cv2 to ensure contiguous memory
                    import cv2
                    rgb_image = cv2.cvtColor(self.static_image_view2, cv2.COLOR_BGR2RGB)
                    height, width, channel = rgb_image.shape
                    bytes_per_line = 3 * width
                    q_image = QImage(rgb_image.data, width, height, bytes_per_line, QImage.Format.Format_RGB888)
                    pixmap = QPixmap.fromImage(q_image)
                else:
                    # Grayscale - ensure contiguous
                    gray_image = np.ascontiguousarray(self.static_image_view2)
                    height, width = gray_image.shape[:2]
                    q_image = QImage(gray_image.data, width, height, QImage.Format.Format_Grayscale8)
                    pixmap = QPixmap.fromImage(q_image)
            else:
                pixmap = self.static_image_view2
            
            # Clear scene and add static image
            if self.scene2:
                self.scene2.clear()
                self.scene2.addPixmap(pixmap)
                
                # Scale view to fit image
                self.ui.graphicsView_2.fitInView(self.scene2.itemsBoundingRect(), Qt.AspectRatioMode.KeepAspectRatio)
            
            logger.info("Static image displayed in graphics view 2")
            
        except Exception as e:
            logger.error(f"Error displaying static image in view 2: {e}")
    

    
    def is_view1_in_continuous_mode(self):
        """Check if graphics view 1 is in continuous display mode"""
        return self.graphics_view1_continuous_mode
    
    def is_view2_in_continuous_mode(self):
        """Check if graphics view 2 is in continuous display mode"""
        return self.graphics_view2_continuous_mode
    
    def get_view1_selected_rois(self):
        """Get selected ROIs for graphics view 1"""
        return self.view1_selected_rois.copy()
    
    def get_view2_selected_rois(self):
        """Get selected ROIs for graphics view 2"""
        return self.view2_selected_rois.copy()
    
    def clear_view1_rois(self):
        """Clear selected ROIs for graphics view 1"""
        self.view1_selected_rois.clear()
        logger.info("Cleared ROIs for graphics view 1")
    
    def clear_view2_rois(self):
        """Clear selected ROIs for graphics view 2"""
        self.view2_selected_rois.clear()
        logger.info("Cleared ROIs for graphics view 2")
    
    def set_splitter_sizes(self, view1_size, view2_size):
        """Set splitter sizes programmatically"""
        try:
            if hasattr(self.ui, 'graphicsViewSplitter'):
                self.ui.graphicsViewSplitter.setSizes([view1_size, view2_size])
                logger.debug(f"Splitter sizes set to: [{view1_size}, {view2_size}]")
            else:
                logger.warning("Cannot set splitter sizes - splitter not found")
        except Exception as e:
            logger.error(f"Error setting splitter sizes: {e}")
    
    def get_splitter_sizes(self):
        """Get current splitter sizes"""
        try:
            if hasattr(self.ui, 'graphicsViewSplitter'):
                sizes = self.ui.graphicsViewSplitter.sizes()
                logger.debug(f"Current splitter sizes: {sizes}")
                return sizes
            else:
                return [400, 400]  # Default sizes
        except Exception as e:
            logger.error(f"Error getting splitter sizes: {e}")
            return [400, 400]
    
    def cleanup(self):
        """Cleanup graphics resources"""
        try:
            # Force exit ROI mode
            self.force_exit_roi_mode()
            
            # Reset graphics view modes
            self.graphics_view1_continuous_mode = True
            self.graphics_view2_continuous_mode = True
            
            # Clear static images
            self.static_image_view1 = None
            self.static_image_view2 = None
            
            # Clear ROI selections
            self.view1_selected_rois.clear()
            self.view2_selected_rois.clear()
            
            # Clear QR data and rectangles from views
            self.view1_qr_rectangles.clear()
            self.view2_qr_rectangles.clear()
            
            # Clear temporary ROI storage and undo/redo stacks
            self.temp_rois_view1.clear()
            self.temp_rois_view2.clear()
            self.undo_stack.clear()
            self.redo_stack.clear()
            
            # Clear QR rectangles from graphics views
            if hasattr(self.ui.graphicsView_1, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_1.clear_all_roi_rectangles()
            if hasattr(self.ui.graphicsView_2, 'clear_all_roi_rectangles'):
                self.ui.graphicsView_2.clear_all_roi_rectangles()
            
            # Disable ROI selection modes
            if hasattr(self.ui.graphicsView_1, 'set_roi_selection_mode'):
                self.ui.graphicsView_1.set_roi_selection_mode(False)
            if hasattr(self.ui.graphicsView_2, 'set_roi_selection_mode'):
                self.ui.graphicsView_2.set_roi_selection_mode(False)
            
            self.clear_scenes()
            
            # Clear pixmap items
            self.pixmap_item1 = None
            self.pixmap_item2 = None
            
            # Clear scenes
            self.scene1 = None
            self.scene2 = None
            
            # Clean up custom buttons
            custom_buttons = [
                self.select_roi_button,
                self.auto_detect_qr_button,
                self.save_targets_button,
                self.clear_all_targets_button,
                self.undo_button,
                self.redo_button,
                self.continuous_display_button,
                self.view_targets_button
            ]
            
            for button in custom_buttons:
                if button:
                    button.deleteLater()
            
            self.select_roi_button = None
            self.auto_detect_qr_button = None
            self.save_targets_button = None
            self.clear_all_targets_button = None
            self.undo_button = None
            self.redo_button = None
            self.continuous_display_button = None
            self.view_targets_button = None
            
            # Clean up QR detector and ROI processor (no explicit cleanup needed, just clear references)
            self.qr_detector = None
            self.roi_processor = None
            
            # Clean up spacer references
            self.original_spacer = None
            self.button_spacer = None
            
            logger.info("Graphics view manager cleaned up")
        except Exception as e:
            logger.error(f"Error during graphics cleanup: {e}")
    
    def get_top_controls_container(self):
        """Get the top controls container widget"""
        return getattr(self.ui, 'topControlsContainer', None)
    
    def set_top_controls_height(self, height):
        """Set the height of the top controls container"""
        try:
            if hasattr(self.ui, 'topControlsContainer'):
                self.ui.topControlsContainer.setMinimumHeight(height)
                self.ui.topControlsContainer.setMaximumHeight(height)
                logger.debug(f"Top controls container height set to: {height}")
            else:
                logger.warning("Top controls container not found")
        except Exception as e:
            logger.error(f"Error setting top controls height: {e}")
