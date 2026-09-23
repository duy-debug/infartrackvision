# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'identify_targetspIWoQW.ui'
##
## Created by: Qt User Interface Compiler version 6.8.2
##
## WARNING! All changes made in this file will be lost when recompiling UI file!
################################################################################

from PySide6.QtCore import (QCoreApplication, QDate, QDateTime, QLocale,
    QMetaObject, QObject, QPoint, QRect,
    QSize, QTime, QUrl, Qt)
from PySide6.QtGui import (QBrush, QColor, QConicalGradient, QCursor,
    QFont, QFontDatabase, QGradient, QIcon,
    QImage, QKeySequence, QLinearGradient, QPainter,
    QPalette, QPixmap, QRadialGradient, QTransform)
from PySide6.QtWidgets import (QApplication, QComboBox, QGridLayout, QHBoxLayout,
    QHeaderView, QMainWindow, QPushButton, QSizePolicy,
    QSpacerItem, QStatusBar, QTableWidget, QTableWidgetItem,
    QWidget)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(856, 480)
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.gridLayout = QGridLayout(self.centralwidget)
        self.gridLayout.setObjectName(u"gridLayout")
        self.horizontalLayout = QHBoxLayout()
        self.horizontalLayout.setObjectName(u"horizontalLayout")
        self.comboBoxChooseSource = QComboBox(self.centralwidget)
        self.comboBoxChooseSource.setObjectName(u"comboBoxChooseSource")
        self.comboBoxChooseSource.setMinimumSize(QSize(100, 30))

        self.horizontalLayout.addWidget(self.comboBoxChooseSource)

        self.buttonSelectROIs = QPushButton(self.centralwidget)
        self.buttonSelectROIs.setObjectName(u"buttonSelectROIs")
        self.buttonSelectROIs.setMinimumSize(QSize(180, 30))

        self.horizontalLayout.addWidget(self.buttonSelectROIs)

        self.buttonDetectROIs = QPushButton(self.centralwidget)
        self.buttonDetectROIs.setObjectName(u"buttonDetectROIs")
        self.buttonDetectROIs.setMinimumSize(QSize(180, 30))

        self.horizontalLayout.addWidget(self.buttonDetectROIs)

        self.horizontalSpacer = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayout.addItem(self.horizontalSpacer)


        self.gridLayout.addLayout(self.horizontalLayout, 0, 0, 1, 1)

        self.tableListROIs = QTableWidget(self.centralwidget)
        self.tableListROIs.setObjectName(u"tableListROIs")

        self.gridLayout.addWidget(self.tableListROIs, 1, 0, 1, 1)

        MainWindow.setCentralWidget(self.centralwidget)
        self.statusbar = QStatusBar(MainWindow)
        self.statusbar.setObjectName(u"statusbar")
        MainWindow.setStatusBar(self.statusbar)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"Identify Targets", None))
        self.buttonSelectROIs.setText(QCoreApplication.translate("MainWindow", u"Manual-Select Targets", None))
        self.buttonDetectROIs.setText(QCoreApplication.translate("MainWindow", u"Detect QR ROIs", None))
    # retranslateUi

