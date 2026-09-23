from PySide6.QtCore import QObject, Signal


class FrameSignalOptimized(QObject):
    """Optimized frame signal handler"""
    camera = Signal(object)
    rtsp = Signal(object) 