from abc import ABC, abstractmethod
import asyncio

class SourceInterface(ABC):
    @property
    @abstractmethod
    def source_id(self):
        """Trả về ID duy nhất của nguồn."""
        pass

    @property
    @abstractmethod
    def source_type(self):
        """Trả về loại nguồn (basler, rtsp)."""
        pass

    @abstractmethod
    async def initialize(self):
        """Khởi tạo nguồn."""
        pass

    @abstractmethod
    async def start_grabbing(self):
        """Bắt đầu lấy khung hình."""
        pass

    @abstractmethod
    async def stop_grabbing(self):
        """Dừng lấy khung hình."""
        pass

    @abstractmethod
    async def reset(self):
        """Đóng tài nguyên và reset nguồn."""
        pass

    @abstractmethod
    async def get_frame(self):
        """Lấy khung hình mới nhất (real-time)."""
        pass

    @abstractmethod
    def get_now_frame(self):
        """Trả về frame mới nhất (realtime)."""
        pass

    @abstractmethod
    def get_status(self):
        """Trả về trạng thái hiện tại của nguồn."""
        pass

    @abstractmethod
    def get_available_settings(self):
        """Lấy danh sách các thông số cấu hình khả dụng."""
        pass

    @abstractmethod
    async def update_setting(self, setting_name, value):
        """Cập nhật một thông số cấu hình."""
        pass