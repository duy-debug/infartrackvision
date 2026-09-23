from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QProgressBar, QApplication
from PySide6.QtCore import Qt, QTimer, QThread, Signal, QObject
import sys

class LoadingWorker(QObject):
    finished = Signal()
    error = Signal(str)
    
    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs
        
    def run(self):
        try:
            result = self.func(*self.args, **self.kwargs)
            self.finished.emit()
        except Exception as e:
            self.error.emit(str(e))

class LoadingDialog(QDialog):
    def __init__(self, title="Đang xử lý..."):
        super().__init__()
        self.setWindowTitle(title)
        self.setModal(False)
        self.setFixedSize(300, 100)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.WindowStaysOnTopHint)
        
        # Prevent dialog from being closed by user
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowType.WindowCloseButtonHint)

        layout = QVBoxLayout()
        layout.setContentsMargins(10, 10, 10, 10)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self.progress.setTextVisible(False)

        layout.addWidget(self.progress)
        self.setLayout(layout)

    def end(self):
        try:
            self.close()
        except RuntimeError:
            pass  # Object already deleted in C++
        except Exception:
            pass

def showDialog(title="Đang xử lý...") -> LoadingDialog:
    # Ensure we have QApplication running
    if not QApplication.instance():
        app = QApplication(sys.argv)
    
    dlg = LoadingDialog(title)
    dlg.show()
    return dlg

def showDialogWithTask(title, func, *args, **kwargs):
    """Show dialog and run heavy task in background thread"""
    dlg = showDialog(title)
    
    # Create worker thread
    thread = QThread()
    worker = LoadingWorker(func, *args, **kwargs)
    worker.moveToThread(thread)
    
    # Connect signals
    thread.started.connect(worker.run)
    worker.finished.connect(thread.quit)
    worker.finished.connect(worker.deleteLater)
    worker.finished.connect(dlg.end)
    worker.error.connect(lambda err: print(f"Error: {err}"))
    worker.error.connect(thread.quit)
    worker.error.connect(worker.deleteLater)
    worker.error.connect(dlg.end)
    thread.finished.connect(thread.deleteLater)
    
    # Start thread
    thread.start()
    
    return dlg, thread