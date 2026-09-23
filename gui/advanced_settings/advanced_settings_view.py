# -*- coding: utf-8 -*-

################################################################################
## Form generated from reading UI file 'advanced_settingslwciTF.ui'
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
from PySide6.QtWidgets import (QApplication, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QPushButton, QSizePolicy,
    QSpacerItem, QWidget, QCheckBox)

class Ui_MainWindow(object):
    def setupUi(self, MainWindow):
        if not MainWindow.objectName():
            MainWindow.setObjectName(u"MainWindow")
        MainWindow.resize(435, 416)
        sizePolicy = QSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        sizePolicy.setHorizontalStretch(0)
        sizePolicy.setVerticalStretch(0)
        sizePolicy.setHeightForWidth(MainWindow.sizePolicy().hasHeightForWidth())
        MainWindow.setSizePolicy(sizePolicy)
        self.centralwidget = QWidget(MainWindow)
        self.centralwidget.setObjectName(u"centralwidget")
        self.gridLayout = QGridLayout(self.centralwidget)
        self.gridLayout.setObjectName(u"gridLayout")
        self.horizontalLayoutExposureTime = QHBoxLayout()
        self.horizontalLayoutExposureTime.setObjectName(u"horizontalLayoutExposureTime")
        
        self.lineEditExposureTime = QLineEdit(self.centralwidget)
        self.lineEditExposureTime.setObjectName(u"lineEditExposureTime")
        self.lineEditExposureTime.setMinimumSize(QSize(50, 30))

        self.horizontalLayoutExposureTime.addWidget(self.lineEditExposureTime)

        self.checkBoxAutoExposureTime = QCheckBox(self.centralwidget)
        self.checkBoxAutoExposureTime.setObjectName(u"checkBoxAutoExposureTime")
        self.checkBoxAutoExposureTime.setMinimumSize(QSize(100, 30))

        self.horizontalLayoutExposureTime.addWidget(self.checkBoxAutoExposureTime)


        self.gridLayout.addLayout(self.horizontalLayoutExposureTime, 3, 0, 1, 2)

        self.verticalSpacer_2 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout.addItem(self.verticalSpacer_2, 10, 0, 1, 1)

        self.labelExposureTime = QLabel(self.centralwidget)
        self.labelExposureTime.setObjectName(u"labelExposureTime")
        font = QFont()
        font.setBold(True)
        self.labelExposureTime.setFont(font)

        self.gridLayout.addWidget(self.labelExposureTime, 2, 0, 1, 2)

        self.labelCameraBasler = QLabel(self.centralwidget)
        self.labelCameraBasler.setObjectName(u"labelCameraBasler")
        font1 = QFont()
        font1.setPointSize(14)
        self.labelCameraBasler.setFont(font1)

        self.gridLayout.addWidget(self.labelCameraBasler, 0, 0, 1, 2)

        self.layoutOffset = QGridLayout()
        self.layoutOffset.setObjectName(u"layoutOffset")
        
        self.buttonAjustROISettings = QPushButton(self.centralwidget)
        self.buttonAjustROISettings.setObjectName(u"buttonAjustROISettings")
        self.buttonAjustROISettings.setMinimumSize(QSize(0, 30))

        self.layoutOffset.addWidget(self.buttonAjustROISettings, 0, 0, 1, 1)

        self.verticalSpacer_4 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.layoutOffset.addItem(self.verticalSpacer_4, 1, 0, 1, 1)


        self.gridLayout.addLayout(self.layoutOffset, 8, 0, 1, 2)

        self.labelFPS = QLabel(self.centralwidget)
        self.labelFPS.setObjectName(u"labelFPS")
        self.labelFPS.setFont(font)

        self.gridLayout.addWidget(self.labelFPS, 4, 0, 1, 2)

        self.horizontalLayoutAction = QHBoxLayout()
        self.horizontalLayoutAction.setObjectName(u"horizontalLayoutAction")
        self.buttonSetAsDefaults = QPushButton(self.centralwidget)
        self.buttonSetAsDefaults.setObjectName(u"buttonSetAsDefaults")
        self.buttonSetAsDefaults.setMinimumSize(QSize(120, 30))

        self.horizontalLayoutAction.addWidget(self.buttonSetAsDefaults)

        self.horizontalSpacer_2 = QSpacerItem(40, 20, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.horizontalLayoutAction.addItem(self.horizontalSpacer_2)

        self.buttonApplySettings = QPushButton(self.centralwidget)
        self.buttonApplySettings.setObjectName(u"buttonApplySettings")
        self.buttonApplySettings.setMinimumSize(QSize(150, 30))

        self.horizontalLayoutAction.addWidget(self.buttonApplySettings)

        self.buttonCancel = QPushButton(self.centralwidget)
        self.buttonCancel.setObjectName(u"buttonCancel")
        self.buttonCancel.setMinimumSize(QSize(100, 30))

        self.horizontalLayoutAction.addWidget(self.buttonCancel)


        self.gridLayout.addLayout(self.horizontalLayoutAction, 11, 0, 1, 2)

        self.horizontalLayoutFPS = QHBoxLayout()
        self.horizontalLayoutFPS.setObjectName(u"horizontalLayoutFPS")
        
        self.lineEditFPS = QLineEdit(self.centralwidget)
        self.lineEditFPS.setObjectName(u"lineEditFPS")
        self.lineEditFPS.setMinimumSize(QSize(50, 30))

        self.horizontalLayoutFPS.addWidget(self.lineEditFPS)

        self.checkBoxMaxFPS = QCheckBox(self.centralwidget)
        self.checkBoxMaxFPS.setObjectName(u"checkBoxMaxFPS")
        self.checkBoxMaxFPS.setMinimumSize(QSize(100, 30))

        self.horizontalLayoutFPS.addWidget(self.checkBoxMaxFPS)


        self.gridLayout.addLayout(self.horizontalLayoutFPS, 5, 0, 1, 2)

        self.verticalSpacer_3 = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout.addItem(self.verticalSpacer_3, 6, 0, 1, 1)

        self.labelOffsetImage = QLabel(self.centralwidget)
        self.labelOffsetImage.setObjectName(u"labelOffsetImage")
        self.labelOffsetImage.setFont(font)

        self.gridLayout.addWidget(self.labelOffsetImage, 7, 0, 1, 2)

        self.verticalSpacer = QSpacerItem(20, 40, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Expanding)

        self.gridLayout.addItem(self.verticalSpacer, 1, 0, 1, 1)

        MainWindow.setCentralWidget(self.centralwidget)

        self.retranslateUi(MainWindow)

        QMetaObject.connectSlotsByName(MainWindow)
    # setupUi

    def retranslateUi(self, MainWindow):
        MainWindow.setWindowTitle(QCoreApplication.translate("MainWindow", u"Advanced Settings", None))
        self.checkBoxAutoExposureTime.setText(QCoreApplication.translate("MainWindow", u"Set Auto", None))
        self.labelExposureTime.setText(QCoreApplication.translate("MainWindow", u"Exposure Time", None))
        self.labelCameraBasler.setText(QCoreApplication.translate("MainWindow", u"Advanced Settings", None))
        self.buttonAjustROISettings.setText(QCoreApplication.translate("MainWindow", u"Adjust Camera ROI", None))
        self.labelFPS.setText(QCoreApplication.translate("MainWindow", u"FPS", None))
        self.buttonSetAsDefaults.setText(QCoreApplication.translate("MainWindow", u"Set Defaults", None))
        self.buttonApplySettings.setText(QCoreApplication.translate("MainWindow", u"Apply Settings", None))
        self.buttonCancel.setText(QCoreApplication.translate("MainWindow", u" Cancel", None))
        self.checkBoxMaxFPS.setText(QCoreApplication.translate("MainWindow", u"Set Max", None))
        self.labelOffsetImage.setText(QCoreApplication.translate("MainWindow", u"ROI Settings", None))
    # retranslateUi

