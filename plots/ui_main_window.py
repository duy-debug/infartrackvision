from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QAction, QBrush, QColor, QConicalGradient,
    QCursor, QFont, QFontDatabase, QGradient,
    QIcon, QImage, QKeySequence, QLinearGradient,
    QPainter, QPalette, QPixmap, QRadialGradient,
    QTransform)
from PySide6.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QHeaderView,
                               QLabel, QMainWindow, QMenu, QMenuBar,
                               QPushButton, QSizePolicy, QSpacerItem, QStatusBar,
                               QTabWidget, QTableView, QTableWidget, QTableWidgetItem,
                               QWidget, QComboBox,QToolBar)


class Ui_MainWindow:
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(867, 508)
        self.actionDataCollectionCameraBasler = QAction(MainWindow)
        self.actionDataCollectionCameraBasler.setObjectName(u"actionDataCollectionCameraBasler")
        self.actionDataCollectionVideo = QAction(MainWindow)
        self.actionDataCollectionVideo.setObjectName(u"actionDataCollectionVideo")
        self.dualActionDataCollectionCameraBasler = QAction(MainWindow)
        self.dualActionDataCollectionCameraBasler.setObjectName(u"actionDataCollectionCameraBasler")

        self.actionImport_Data = QAction(MainWindow)
        self.actionImport_Data.setObjectName("actionImport_Data")
        self.actionImport_Data.setText("Import Data")  # ← thêm text hiển thị

        self.actionExport_Data = QAction(MainWindow)
        self.actionExport_Data.setObjectName("actionExport_Data")
        self.actionExport_Data.setText("Export Data")  # ← thêm text hiển thị

        # Thêm vào toolbar
        self.toolbar = QToolBar("Toolbar")
        MainWindow.addToolBar(self.toolbar)
        self.toolbar.addAction(self.actionImport_Data)  # ← import
        self.toolbar.addAction(self.actionExport_Data)  # ← export
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.gridLayout = QGridLayout(self.centralwidget)
        self.gridLayout.setObjectName(u"gridLayout")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.buttonShowPlots = QPushButton(self.centralwidget)
        self.buttonShowPlots.setObjectName(u"buttonShowPlots")
        self.buttonShowPlots.setMinimumSize(QSize(180, 30))
        self.buttonShowPlots.setText("Show Plots")

        self.horizontalLayout.addWidget(self.buttonShowPlots)

        self.buttonShowFDDPlots = QPushButton(self.centralwidget)
        self.buttonShowFDDPlots.setObjectName(u"buttonShowFDDPlots")
        self.buttonShowFDDPlots.setMinimumSize(QSize(250, 30))
        self.buttonShowFDDPlots.setText("Show FDD Plots")
        self.horizontalLayout.addWidget(self.buttonShowFDDPlots)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer)


        self.gridLayout.addLayout(self.horizontalLayout, 1, 0, 1, 1)

        self.tabTrackingData = QTabWidget(self.centralwidget)
        self.tabTrackingData.setObjectName(u"tabTrackingData")
        self.tabTracking = QWidget()
        self.tabTracking.setObjectName(u"tabTracking")
        self.gridLayout_2 = QGridLayout(self.tabTracking)
        self.gridLayout_2.setObjectName(u"gridLayout_2")
        self.horizontalLayout_2 = QHBoxLayout()
        self.horizontalLayout_2.setObjectName(u"horizontalLayout_2")
        self.changeUnit = QComboBox(self.tabTracking)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout_2.addItem(self.horizontalSpacer_2)

        self.gridLayout_2.addLayout(self.horizontalLayout_2, 0, 0, 1, 1)
        self.tableDataTracking = QTableView(self.tabTracking)
        self.tableDataTracking.setObjectName(u"tableDataTracking")

        self.gridLayout_2.addWidget(self.tableDataTracking, 1, 0, 1, 1)

        self.tabTrackingData.addTab(self.tabTracking, "")
        self.tabROIs = QWidget()
        self.tabROIs.setObjectName(u"tabROIs")
        self.gridLayout_3 = QGridLayout(self.tabROIs)
        self.gridLayout_3.setObjectName(u"gridLayout_3")
        self.tableDataRois = QTableWidget(self.tabROIs)
        self.tableDataRois.setObjectName(u"tableDataRois")

        self.gridLayout_3.addWidget(self.tableDataRois, 0, 0, 1, 1)

        self.tabTrackingData.addTab(self.tabROIs, "")

        self.gridLayout.addWidget(self.tabTrackingData, 2, 0, 1, 1)

        self.labelTitle = QLabel(self.centralwidget)
        self.labelTitle.setObjectName(u"labelTitle")
        font = QFont()
        font.setPointSize(14)
        font.setBold(False)
        self.labelTitle.setFont(font)

        self.gridLayout.addWidget(self.labelTitle, 0, 0, 1, 1)

        MainWindow.setCentralWidget(self.centralwidget)
        self.menubar = QMenuBar(MainWindow)
        self.menubar.setObjectName(u"menubar")
        self.menubar.setGeometry(QRect(0, 0, 867, 33))
        self.menuDataCollection = QMenu(self.menubar)
        self.menuDataCollection.setObjectName(u"menuDataCollection")
        # Nếu bạn muốn đưa vào menu "Data":
        self.menuData = QMenu(self.menubar)
        self.menuData.setObjectName("menuData")
        self.menubar.addAction(self.menuData.menuAction())
        self.menuData.addAction(self.actionImport_Data)
        self.menuData.addAction(self.actionExport_Data)
        MainWindow.setMenuBar(self.menubar)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)
        self.menuData.addAction(self.actionImport_Data)
        self.menuData.addAction(self.actionExport_Data)
        self.tabTrackingData.setCurrentIndex(0)

        QMetaObject.connectSlotsByName(MainWindow)