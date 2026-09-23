import cv2
import numpy as np
from PySide6.QtGui import QPixmap, QImage

class ImageUtils:
    @staticmethod
    def frame_to_pixmap(frame):
        if frame is None:
            return None
        height, width, channel = frame.shape
        bytes_per_line = 3 * width
        qimage = QImage(frame.data, width, height, bytes_per_line, QImage.Format_RGB888)
        return QPixmap.fromImage(qimage)