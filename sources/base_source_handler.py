import asyncio
import logging
from abc import abstractmethod

import cv2
from PySide6.QtGui import QImage, QPixmap

from sources.source_interface import SourceInterface
from sources.state_machine import SourceStateMachine

logger = logging.getLogger(__name__)


class BaseSourceHandler(SourceInterface):
    def __init__(self, source_id, source_type):
        self._source_id = source_id
        self._source_type = source_type
        self.is_running = False
        self.state_machine = SourceStateMachine()
        self.released = False
        self.last_error = None
        self.latest_frame = None  # Lưu frame mới nhất (real-time)

        # FIXED: Don't auto-create a task in __init__
        # This was causing "no running event loop" errors
        # The initialization will be handled by the source manager

    @property
    def source_id(self):
        return self._source_id

    @property
    def source_type(self):
        return self._source_type

    # This method will be called explicitly by the source manager
    async def auto_initialize(self):
        try:
            if await self.initialize():
                task = await self.start_grabbing()
                return True
            return False
        except Exception as e:
            self.last_error = str(e)
            logger.error("Auto-initialize failed for %s: %s", self.source_id, str(e))
            return False

    async def initialize(self):
        if self.state_machine.current_state != self.state_machine.idle:
            self.last_error = f"Cannot initialize: Invalid state ({self.state_machine.current_state.name})"
            logger.warning(self.last_error)
            return False
        try:
            await self._initialize()
            self.state_machine.initialize()
            return True
        except Exception as e:
            self.last_error = str(e)
            logger.error("Failed to initialize %s: %s", self.source_id, str(e))
            return False

    async def start_grabbing(self):
        if self.state_machine.current_state != self.state_machine.initialized:
            self.last_error = f"Cannot start grabbing: Invalid state ({self.state_machine.current_state.name})"
            logger.warning(self.last_error)
            return False
        try:
            self.is_running = True
            self.state_machine.start_grabbing()
            # Return the task so it can be tracked
            return asyncio.create_task(self._grab_frames())
        except Exception as e:
            self.last_error = str(e)
            logger.error("Failed to start grabbing %s: %s", self.source_id, str(e))
            return False

    async def stop_grabbing(self):
        if self.state_machine.current_state != self.state_machine.grabbing:
            self.last_error = f"Cannot stop grabbing: Invalid state ({self.state_machine.current_state.name})"
            logger.warning(self.last_error)
            return
        self.is_running = False
        await self._stop_grabbing()
        self.state_machine.stop_grabbing()

    async def reset(self):
        if self.state_machine.current_state in (self.state_machine.stopped, self.state_machine.initialized):
            await self._reset()
            self.state_machine.reset()
            self.released = True
            logger.info("Source %s released", self.source_id)

    async def get_frame(self):
        """
        Trả về frame mới nhất trực tiếp (real-time, no queue).
        """
        return self.latest_frame

    def get_now_frame(self, roi_rects=None, roi_names=None):
        """
        Trả về frame mới nhất (real-time, không copy).
        """
        if roi_rects is None and roi_names is None:
            return self.latest_frame
        else:
            if self.latest_frame is not None:
                return self._draw_bounding_box(self.latest_frame, roi_rects, roi_names)
            else:
                return None

    def get_status(self):
        status = self.state_machine.current_state.name.lower()
        if self.released:
            status = "released"
        elif self.last_error:
            status = "failed"
        return {"status": status, "last_error": self.last_error}

    def get_available_settings(self):
        return {}

    async def update_setting(self, setting_name, value):
        self.last_error = f"Setting {setting_name} not supported for {self.source_type}"
        logger.warning(self.last_error)
        return False

    @abstractmethod
    async def _initialize(self):
        pass

    @abstractmethod
    async def _grab_frames(self):
        pass

    @abstractmethod
    async def _stop_grabbing(self):
        pass

    @abstractmethod
    async def _reset(self):
        pass
