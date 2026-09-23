# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'mainZwSBIc.ui'
##
## Created by: Qt User Interface Compiler version 6.8.2
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QAction, QBrush, QColor, QConicalGradient,
    QCursor, QFont, QFontDatabase, QGradient,
    QIcon, QImage, QKeySequence, QLinearGradient,
    QPainter, QPalette, QPixmap, QRadialGradient,
    QTransform)
from PySide6.QtWidgets import (QApplication, QComboBox, QGraphicsView, QGridLayout,
    QLabel, QMainWindow, QMenu, QMenuBar,
    QPushButton, QSizePolicy, QSpacerItem, QStatusBar,
    QWidget, QSplitter)

from utils.zoomable_graphics_view import ZoomableGraphicsView

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(1078, 603)
        self.actionImport_Data = QAction(MainWindow)
        self.actionImport_Data.setObjectName(u"actionImport_Data")
        self.actionExport_Data = QAction(MainWindow)
        self.actionExport_Data.setObjectName(u"actionExport_Data")
        self.actionAdvanced_Setting = QAction(MainWindow)
        self.actionAdvanced_Setting.setObjectName(u"actionAdvanced_Setting")
        self.actionSwitch_to_single_camera = QAction(MainWindow)
        self.actionSwitch_to_single_camera.setObjectName(u"actionSwitch_to_single_camera")
        self.actionSwitch_to_dual_cameras = QAction(MainWindow)
        self.actionSwitch_to_dual_cameras.setObjectName(u"actionSwitch_to_dual_cameras")
        self.actionIdentify_Target_Basler = QAction(MainWindow)
        self.actionIdentify_Target_Basler.setObjectName(u"actionIdentify_Target_Basler")
        self.actionIdentify_Target_RTSP = QAction(MainWindow)
        self.actionIdentify_Target_RTSP.setObjectName(u"actionIdentify_Target_RTSP")
        self.actionDouble_Identify_Target = QAction(MainWindow)
        self.actionDouble_Identify_Target.setObjectName(u"actionDouble_Identify_Target")
        self.actionContinuous_Display = QAction(MainWindow)
        self.actionContinuous_Display.setObjectName(u"actionContinuous_Display")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.gridLayout = QGridLayout(self.centralwidget)
        self.gridLayout.setObjectName(u"gridLayout")
        self.graphicsView_1 = ZoomableGraphicsView(self.centralwidget)
        self.graphicsView_1.setObjectName(u"graphicsView_1")

        # Create a splitter for resizable graphics views
        self.graphicsViewSplitter = QSplitter(self.centralwidget)
        self.graphicsViewSplitter.setObjectName(u"graphicsViewSplitter")
        self.graphicsViewSplitter.setOrientation(Qt.Orientation.Horizontal)
        
        # Add graphics views to splitter
        self.graphicsViewSplitter.addWidget(self.graphicsView_1)

        # Create a container widget for top controls with fixed height
        self.topControlsContainer = QWidget(self.centralwidget)
        self.topControlsContainer.setObjectName(u"topControlsContainer")
        self.topControlsContainer.setMinimumHeight(60)
        self.topControlsContainer.setMaximumHeight(60)
        
        self.gridLayout_2 = QGridLayout(self.topControlsContainer)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.gridLayout_2.setContentsMargins(10, 5, 10, 5)  # Add margins for better spacing
        
        self.label_2 = QLabel(self.topControlsContainer)
        self.label_2.setObjectName(u"label_2")
        self.label_2.setMinimumSize(QSize(100, 0))

        self.gridLayout_2.addWidget(self.label_2, 0, 3, 1, 1)

        self.labelFPS = QLabel(self.topControlsContainer)
        self.labelFPS.setObjectName(u"labelFPS")

        self.gridLayout_2.addWidget(self.labelFPS, 0, 6, 1, 1)

        self.labelROISeleted = QLabel(self.topControlsContainer)
        self.labelROISeleted.setObjectName(u"labelROISeleted")

        self.gridLayout_2.addWidget(self.labelROISeleted, 0, 5, 1, 1)

        self.label = QLabel(self.topControlsContainer)
        self.label.setObjectName(u"label")
        self.label.setMinimumSize(QSize(50, 0))

        self.gridLayout_2.addWidget(self.label, 0, 1, 1, 1)

        self.label_3 = QLabel(self.topControlsContainer)
        self.label_3.setObjectName(u"label_3")
        self.label_3.setMinimumSize(QSize(50, 0))

        self.gridLayout_2.addWidget(self.label_3, 0, 2, 1, 1)

        self.pushButtonStartStopTracking = QPushButton(self.topControlsContainer)
        self.pushButtonStartStopTracking.setObjectName(u"pushButtonStartStopTracking")
        self.pushButtonStartStopTracking.setMinimumSize(QSize(150, 30))

        self.gridLayout_2.addWidget(self.pushButtonStartStopTracking, 1, 6, 1, 1)

        self.pushButtonIdentityTargets = QPushButton(self.topControlsContainer)
        self.pushButtonIdentityTargets.setObjectName(u"pushButtonIdentityTargets")
        self.pushButtonIdentityTargets.setMinimumSize(QSize(150, 30))
        self.pushButtonIdentityTargets.setLayoutDirection(Qt.LayoutDirection.LeftToRight)

        self.gridLayout_2.addWidget(self.pushButtonIdentityTargets, 1, 5, 1, 1)

        self.comboBoxSubpixelMethod = QComboBox(self.topControlsContainer)
        self.comboBoxSubpixelMethod.setObjectName(u"comboBoxSubpixelMethod")
        self.comboBoxSubpixelMethod.setMinimumSize(QSize(200, 30))

        self.gridLayout_2.addWidget(self.comboBoxSubpixelMethod, 1, 3, 1, 1)

        self.comboBoxSource = QComboBox(self.topControlsContainer)
        self.comboBoxSource.setObjectName(u"comboBoxSource")
        self.comboBoxSource.setMinimumSize(QSize(180, 30))

        self.gridLayout_2.addWidget(self.comboBoxSource, 1, 1, 1, 1)

        self.comboBoxSource_2 = QComboBox(self.topControlsContainer)
        self.comboBoxSource_2.setObjectName(u"comboBoxSource_2")
        self.comboBoxSource_2.setMinimumSize(QSize(180, 30))

        self.gridLayout_2.addWidget(self.comboBoxSource_2, 1, 2, 1, 1)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.gridLayout_2.addItem(self.horizontalSpacer, 1, 4, 1, 1)

        # Add the top controls container to main layout
        self.gridLayout.addWidget(self.topControlsContainer, 0, 0, 1, 2)

        self.graphicsView_2 = ZoomableGraphicsView(self.centralwidget)
        self.graphicsView_2.setObjectName(u"graphicsView_2")
        self.graphicsView_2.setEnabled(True)

        # Add second graphics view to splitter
        self.graphicsViewSplitter.addWidget(self.graphicsView_2)
        
        # Set equal initial sizes for both views
        self.graphicsViewSplitter.setSizes([400, 400])
        
        # Add splitter to main layout spanning both columns (row 1 after top controls)
        self.gridLayout.addWidget(self.graphicsViewSplitter, 1, 0, 1, 2)

        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 1078, 33))
        self.menuFile = QMenu(self.menubar)
        self.menuFile.setObjectName(u"menuFile")
        self.menuSettings = QMenu(self.menubar)
        self.menuSettings.setObjectName(u"menuSettings")
        self.menuIdentify_Target = QMenu(self.menubar)
        self.menuIdentify_Target.setObjectName(u"menuIdentify_Target")
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.menubar.addAction(self.menuFile.menuAction())
        self.menubar.addAction(self.menuSettings.menuAction())
        self.menubar.addAction(self.menuIdentify_Target.menuAction())
        self.menuFile.addAction(self.actionExport_Data)
        self.menuSettings.addAction(self.actionAdvanced_Setting)
        self.menuSettings.addAction(self.actionSwitch_to_single_camera)
        self.menuSettings.addAction(self.actionSwitch_to_dual_cameras)
        self.menuIdentify_Target.addAction(self.actionIdentify_Target_Basler)
        self.menuIdentify_Target.addAction(self.actionIdentify_Target_RTSP)
        self.menuIdentify_Target.addAction(self.actionDouble_Identify_Target)
        self.menuIdentify_Target.addSeparator()
        self.menuIdentify_Target.addAction(self.actionContinuous_Display)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"InfarTrackVision", None))
        self.actionExport_Data.setText(QCoreApplication.translate("MainWindow", u"Show Data Table", None))
        self.actionAdvanced_Setting.setText(QCoreApplication.translate("MainWindow", u"Advanced Settings", None))
        self.actionSwitch_to_single_camera.setText(QCoreApplication.translate("MainWindow", u"Switch to single camera", None))
        self.actionSwitch_to_dual_cameras.setText(QCoreApplication.translate("MainWindow", u"Switch to dual cameras", None))
        self.actionIdentify_Target_Basler.setText(QCoreApplication.translate("MainWindow", u"Identify Target Source 1", None))
        self.actionIdentify_Target_RTSP.setText(QCoreApplication.translate("MainWindow", u"Identify Target Source 2", None))
        self.actionDouble_Identify_Target.setText(QCoreApplication.translate("MainWindow", u"Identify Target Both", None))
        self.actionContinuous_Display.setText(QCoreApplication.translate("MainWindow", u"Continuous Display", None))
        self.label_2.setText(QCoreApplication.translate("MainWindow", u"Subpixel method", None))
        self.labelFPS.setText(QCoreApplication.translate("MainWindow", u"FPS - 0", None))
        self.labelROISeleted.setText(QCoreApplication.translate("MainWindow", u"", None))
        self.label.setText(QCoreApplication.translate("MainWindow", u"Source 1", None))
        self.label_3.setText(QCoreApplication.translate("MainWindow", u"Source 2", None))
        self.pushButtonStartStopTracking.setText(QCoreApplication.translate("MainWindow", u"Start Tracking", None))
        self.pushButtonIdentityTargets.setText(QCoreApplication.translate("MainWindow", u"View Targets", None))
        self.menuFile.setTitle(QCoreApplication.translate("MainWindow", u"Show Data Table", None))
        self.menuSettings.setTitle(QCoreApplication.translate("MainWindow", u"Settings", None))
        self.menuIdentify_Target.setTitle(QCoreApplication.translate("MainWindow", u"Identify Target", None))
    # retranslateUi

