# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'targets_displacementrVyAPy.ui'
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
from PySide6.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QHeaderView,
    QMainWindow, QMenu, QMenuBar, QPushButton,
    QSizePolicy, QSpacerItem, QStatusBar, QTabWidget,
    QTableView, QTableWidget, QTableWidgetItem, QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(867, 508)
        self.actionDataCollectionCameraBasler = QAction(MainWindow)
        self.actionDataCollectionCameraBasler.setObjectName(u"actionDataCollectionCameraBasler")
        self.actionDataCollectionVideo = QAction(MainWindow)
        self.actionDataCollectionVideo.setObjectName(u"actionDataCollectionVideo")
        self.actionImport_Data = QAction(MainWindow)
        self.actionImport_Data.setObjectName(u"actionImport_Data")
        self.actionExport_Data = QAction(MainWindow)
        self.actionExport_Data.setObjectName(u"actionExport_Data")
        self.actionImport_Data_2 = QAction(MainWindow)
        self.actionImport_Data_2.setObjectName(u"actionImport_Data_2")
        self.actionExport_Data_2 = QAction(MainWindow)
        self.actionExport_Data_2.setObjectName(u"actionExport_Data_2")
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.gridLayout = QGridLayout(self.centralwidget)
        self.gridLayout.setObjectName(u"gridLayout")
        self.tabTrackingData = QTabWidget(self.centralwidget)
        self.tabTrackingData.setObjectName(u"tabTrackingData")
        self.tabTracking = QWidget()
        self.tabTracking.setObjectName(u"tabTracking")
        self.gridLayout_2 = QGridLayout(self.tabTracking)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.tableDataTracking = QTableView(self.tabTracking)
        self.tableDataTracking.setObjectName(u"tableDataTracking")

        self.gridLayout_2.addWidget(self.tableDataTracking, 0, 0, 1, 1)

        self.tabTrackingData.addTab(self.tabTracking, "")
        self.tabROIs = QWidget()
        self.tabROIs.setObjectName(u"tabROIs")
        self.gridLayout_3 = QGridLayout(self.tabROIs)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.tableDataRois = QTableWidget(self.tabROIs)
        self.tableDataRois.setObjectName(u"tableDataRois")

        self.gridLayout_3.addWidget(self.tableDataRois, 0, 0, 1, 1)

        self.tabTrackingData.addTab(self.tabROIs, "")

        self.gridLayout.addWidget(self.tabTrackingData, 1, 0, 1, 1)

        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.buttonShowPlots = QPushButton(self.centralwidget)
        self.buttonShowPlots.setObjectName(u"buttonShowPlots")
        self.buttonShowPlots.setMinimumSize(QSize(120, 30))

        self.horizontalLayout.addWidget(self.buttonShowPlots)

        self.buttonShowAffinePlots = QPushButton(self.centralwidget)
        self.buttonShowAffinePlots.setObjectName(u"buttonShowAffinePlots")
        self.buttonShowAffinePlots.setMinimumSize(QSize(120, 30))

        self.horizontalLayout.addWidget(self.buttonShowAffinePlots)

        self.buttonShowFDDPlots = QPushButton(self.centralwidget)
        self.buttonShowFDDPlots.setObjectName(u"buttonShowFDDPlots")
        self.buttonShowFDDPlots.setMinimumSize(QSize(120, 30))

        self.horizontalLayout.addWidget(self.buttonShowFDDPlots)

        self.buttonShowPlotsTest = QPushButton(self.centralwidget)
        self.buttonShowPlotsTest.setObjectName(u"buttonShowPlotsTest")
        self.buttonShowPlotsTest.setMinimumSize(QSize(150, 30))

        self.horizontalLayout.addWidget(self.buttonShowPlotsTest)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer)


        self.gridLayout.addLayout(self.horizontalLayout, 0, 0, 1, 1)

        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 867, 33))
        self.menuFile = QMenu(self.menubar)
        self.menuFile.setObjectName(u"menuFile")
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.menubar.addAction(self.menuFile.menuAction())
        self.menuFile.addSeparator()
        self.menuFile.addAction(self.actionImport_Data_2)
        self.menuFile.addAction(self.actionExport_Data_2)

        self.retranslateUi(MainWindow)

        self.tabTrackingData.setCurrentIndex(0)


        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"Targets Displacement", None))
        self.actionDataCollectionCameraBasler.setText(QCoreApplication.translate("MainWindow", u"Data Collections with Basler Camera", None))
        self.actionDataCollectionVideo.setText(QCoreApplication.translate("MainWindow", u"Data Collection with Video", None))
        self.actionImport_Data.setText(QCoreApplication.translate("MainWindow", u"Import Data", None))
        self.actionExport_Data.setText(QCoreApplication.translate("MainWindow", u"Export Data", None))
        self.actionImport_Data_2.setText(QCoreApplication.translate("MainWindow", u"Import Data", None))
        self.actionExport_Data_2.setText(QCoreApplication.translate("MainWindow", u"Export Data", None))
        self.tabTrackingData.setTabText(self.tabTrackingData.indexOf(self.tabTracking), QCoreApplication.translate("MainWindow", u"Data Tracking", None))
        self.tabTrackingData.setTabText(self.tabTrackingData.indexOf(self.tabROIs), QCoreApplication.translate("MainWindow", u"ROIs List", None))
        self.buttonShowPlots.setText(QCoreApplication.translate("MainWindow", u"Show Plots", None))
        self.buttonShowAffinePlots.setText(QCoreApplication.translate("MainWindow", u"Show Affine Plots", None))
        self.buttonShowFDDPlots.setText(QCoreApplication.translate("MainWindow", u"Show FDD Plots", None))
        self.buttonShowPlotsTest.setText(QCoreApplication.translate("MainWindow", u"Show Plots Test", None))
        self.menuFile.setTitle(QCoreApplication.translate("MainWindow", u"File", None))
    # retranslateUi

