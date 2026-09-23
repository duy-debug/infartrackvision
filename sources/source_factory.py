import logging
from sources.basler_handler import BaslerHandler
from sources.rtsp_handler import RTSPHandler
from sources.rtsp2_handler import RTSP2Handler
from sources.video_handler import VideoHandler

logger = logging.getLogger(__name__)


class SourceFactory:
    @staticmethod
    def create_source(source_type, source_info, source_id):
        """
        Tạo instance của nguồn dựa trên source_type.

        Args:
            source_type (str): Loại nguồn (basler, rtsp, video).
            source_info: Thông tin nguồn (device_info cho Basler, url cho rtsp, path cho video).
            source_id (str): ID duy nhất của nguồn.

        Returns:
            SourceInterface: Instance của nguồn.

        Raises:
            ValueError: Nếu source_type không hợp lệ.
        """
        if source_type == "basler":
            return BaslerHandler(source_info, source_id)
        elif source_type == "rtsp":
            return RTSPHandler(source_info, source_id)
        elif source_type == "rtsp2":
            return RTSP2Handler(source_info, source_id)
        elif source_type == "video":
            return VideoHandler(source_info, source_id)
        else:
            logger.error("Invalid source type: %s", source_type)
            raise ValueError(f"Unknown source type: {source_type}")