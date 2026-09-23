import sys
from PySide6.QtWidgets import QApplication
from main_window_controller import MainWindowPlotsController

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindowPlotsController()
    window.show()
    sys.exit(app.exec())