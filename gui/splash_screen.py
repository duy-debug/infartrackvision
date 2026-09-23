import sys
import time
from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtSvgWidgets import QSvgWidget
import os

class SvgSplashScreen(QWidget):
    def __init__(self, svg_path):
        super().__init__()
        self.setWindowFlags(Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.svg_widget = QSvgWidget(svg_path, self)
        self.svg_widget.setGeometry(0, 0, 600, 400)
        self.setFixedSize(600, 400)
        self.center_on_screen()

    def center_on_screen(self):
        screen = QApplication.primaryScreen().geometry()
        x = (screen.width() - self.width()) // 2
        y = (screen.height() - self.height()) // 2
        self.move(x, y)

def show_splash_screen():
    svg_path = os.path.join(os.path.dirname(__file__), 'splash.svg')
    splash = SvgSplashScreen(svg_path)
    splash.show()
    return splash 