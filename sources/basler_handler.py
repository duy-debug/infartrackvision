import asyncio
import cv2
import logging
from pypylon import pylon
from sources.base_source_handler import BaseSourceHandler

logger = logging.getLogger(__name__)


class BaslerHandler(BaseSourceHandler):
    def __init__(self, device_info, source_id):
        super().__init__(source_id, "basler")
        self.device_info = device_info
        self.camera = None
        self.latest_frame = None

    async def _initialize(self):
        self.camera = pylon.InstantCamera(pylon.TlFactory.GetInstance().CreateDevice(self.device_info))
        self.camera.Open()

        logger.info("Basler camera initialized: %s", self.source_id)

    async def _grab_frames(self):
        try:
            self.camera.StartGrabbing(pylon.GrabStrategy_LatestImageOnly)
            while self.is_running:
                grab_result = self.camera.RetrieveResult(5000, pylon.TimeoutHandling_ThrowException)
                if grab_result.GrabSucceeded():
                    image_array = grab_result.Array
                    if len(image_array.shape) == 2:
                        image_bgr = cv2.cvtColor(image_array, cv2.COLOR_GRAY2BGR)
                    else:
                        image_bgr = image_array

                    # Direct update latest frame for real-time (no queue, no copy)
                    self.latest_frame = image_bgr

                grab_result.Release()
                await asyncio.sleep(0.001)  # Minimal sleep to not block event loop
        except Exception as e:
            self.last_error = str(e)
            logger.error("Error grabbing from Basler %s: %s", self.source_id, str(e))
        finally:
            try:
                if self.camera and self.camera.IsGrabbing():
                    self.camera.StopGrabbing()
            except Exception as e:
                logger.warning("Warning stopping camera grabbing %s: %s", self.source_id, str(e))

    async def _stop_grabbing(self):
        try:
            if self.camera and self.camera.IsGrabbing():
                self.camera.StopGrabbing()
        except Exception as e:
            logger.warning("Warning stopping camera grabbing %s: %s", self.source_id, str(e))

    async def _reset(self):
        if self.camera:
            try:
                if self.camera.IsGrabbing():
                    self.camera.StopGrabbing()
            except Exception as e:
                logger.warning("Warning stopping camera grabbing during reset %s: %s", self.source_id, str(e))
            try:
                self.camera.Close()
            except Exception as e:
                logger.warning("Warning closing camera during reset %s: %s", self.source_id, str(e))
            self.camera = None

    def get_available_settings(self):
        if not self.camera or self.released:
            return {}
        try:
            settings = {}

            # Exposure time with auto option
            if hasattr(self.camera, "ExposureTime"):
                try:
                    current_value = self.camera.ExposureTime.GetValue()
                    is_auto = False
                    if hasattr(self.camera, "ExposureAuto"):
                        try:
                            is_auto = self.camera.ExposureAuto.GetValue() != "Off"
                        except Exception:
                            logger.debug("Cannot read ExposureAuto, assuming Off")

                    settings["exposure_time"] = {
                        "type": "auto_float",
                        "min": self.camera.ExposureTime.Min,
                        "max": self.camera.ExposureTime.Max,
                        "current": "auto" if is_auto else current_value,
                        "supports_auto": hasattr(self.camera, "ExposureAuto")
                    }
                except Exception as e:
                    logger.debug(f"Cannot get ExposureTime parameter: {str(e)}")

            # Gain with auto option
            if hasattr(self.camera, "Gain"):
                try:
                    current_value = self.camera.Gain.GetValue()
                    is_auto = False
                    if hasattr(self.camera, "GainAuto"):
                        try:
                            is_auto = self.camera.GainAuto.GetValue() != "Off"
                        except Exception:
                            logger.debug("Cannot read GainAuto, assuming Off")

                    settings["gain"] = {
                        "type": "auto_float",
                        "min": self.camera.Gain.Min,
                        "max": self.camera.Gain.Max,
                        "current": "auto" if is_auto else current_value,
                        "supports_auto": hasattr(self.camera, "GainAuto")
                    }
                except Exception as e:
                    logger.debug(f"Cannot get Gain parameter: {str(e)}")

            # Balance White Auto - check carefully as it can cause errors
            if hasattr(self.camera, "BalanceWhiteAuto"):
                try:
                    current_value = self.camera.BalanceWhiteAuto.GetValue()
                    settings["balance_white"] = {
                        "type": "auto_only",
                        "current": current_value,
                        "options": ["Off", "Once", "Continuous"]
                    }
                except Exception as e:
                    logger.debug(f"Cannot read BalanceWhiteAuto: {str(e)}")
                    # Don't add balance_white to settings if cannot read

            # Frame rate with auto option
            if hasattr(self.camera, "AcquisitionFrameRate"):
                try:
                    current_value = self.camera.AcquisitionFrameRate.GetValue()
                    # Check if frame rate supports auto
                    is_auto = False
                    if hasattr(self.camera, "AcquisitionFrameRateEnable"):
                        try:
                            is_auto = not self.camera.AcquisitionFrameRateEnable.GetValue()
                        except Exception:
                            logger.debug("Cannot read AcquisitionFrameRateEnable, assuming False")

                    settings["frame_rate"] = {
                        "type": "auto_float",
                        "min": 1.0,
                        "max": self.camera.AcquisitionFrameRate.Max,
                        "current": "auto" if is_auto else current_value,
                        "supports_auto": hasattr(self.camera, "AcquisitionFrameRateEnable")
                    }

                    # Add fps_max (if possible)
                    try:
                        if hasattr(self.camera, "ResultingFrameRate"):
                            settings["fps_max"] = {
                                "type": "float",
                                "min": 1.0,
                                "max": self.camera.ResultingFrameRate.Max,
                                "current": self.camera.ResultingFrameRate.GetValue()
                            }
                        else:
                            settings["fps_max"] = {
                                "type": "float",
                                "min": 1.0,
                                "max": 120.0,
                                "current": current_value
                            }
                    except Exception as e:
                        logger.debug(f"Cannot get fps_max parameter: {str(e)}")
                except Exception as e:
                    logger.debug(f"Cannot get AcquisitionFrameRate parameter: {str(e)}")

            # Add width
            if hasattr(self.camera, "Width"):
                try:
                    settings["width"] = {
                        "type": "int",
                        "min": self.camera.Width.Min,
                        "max": self.camera.Width.Max,
                        "current": self.camera.Width.GetValue()
                    }
                except Exception as e:
                    logger.debug(f"Cannot get Width parameter: {str(e)}")

            # Add height
            if hasattr(self.camera, "Height"):
                try:
                    settings["height"] = {
                        "type": "int",
                        "min": self.camera.Height.Min,
                        "max": self.camera.Height.Max,
                        "current": self.camera.Height.GetValue()
                    }
                except Exception as e:
                    logger.debug(f"Cannot get Height parameter: {str(e)}")

            # Add offset X
            if hasattr(self.camera, "OffsetX"):
                try:
                    settings["offset_x"] = {
                        "type": "int",
                        "min": self.camera.OffsetX.Min,
                        "max": self.camera.OffsetX.Max,
                        "current": self.camera.OffsetX.GetValue()
                    }
                except Exception as e:
                    logger.debug(f"Cannot get OffsetX parameter: {str(e)}")

            # Add offset Y
            if hasattr(self.camera, "OffsetY"):
                try:
                    settings["offset_y"] = {
                        "type": "int",
                        "min": self.camera.OffsetY.Min,
                        "max": self.camera.OffsetY.Max,
                        "current": self.camera.OffsetY.GetValue()
                    }
                except Exception as e:
                    logger.debug(f"Cannot get OffsetY parameter: {str(e)}")

            return settings

        except Exception as e:
            self.last_error = str(e)
            logger.error("Failed to get settings for %s: %s", self.source_id, str(e))
            return {}

    async def update_setting(self, setting_name, value):
        if not self.camera or self.released:
            self.last_error = "Camera not initialized or released"
            logger.warning(self.last_error)
            return False
        try:
            if setting_name == "default":
                # Set automatic mode for parameters
                if hasattr(self.camera, "ExposureAuto"):
                    self.camera.ExposureAuto.SetValue("Continuous")
                if hasattr(self.camera, "GainAuto"):
                    self.camera.GainAuto.SetValue("Continuous")
                if hasattr(self.camera, "BalanceWhiteAuto"):
                    self.camera.BalanceWhiteAuto.SetValue("Continuous")
                if hasattr(self.camera, "AutoFunctionProfile"):
                    self.camera.AutoFunctionProfile.SetValue("GainMinimum")
                # Set Auto Function AOI if needed
                if hasattr(self.camera, "AutoFunctionAOISelector"):
                    self.camera.AutoFunctionAOISelector.SetValue("AOI1")
                    self.camera.AutoFunctionAOIOffsetX.SetValue(0)
                    self.camera.AutoFunctionAOIOffsetY.SetValue(0)
                    self.camera.AutoFunctionAOIWidth.SetValue(self.camera.Width.GetValue())
                    self.camera.AutoFunctionAOIHeight.SetValue(self.camera.Height.GetValue())
                logger.info("Camera settings set to default (auto) mode for %s", self.source_id)
                return True

            if setting_name == "exposure_time":
                if value == "auto" or value == "Auto":
                    if hasattr(self.camera, "ExposureAuto"):
                        self.camera.ExposureAuto.SetValue("Continuous")
                    else:
                        self.last_error = "Auto exposure not supported by this camera"
                        logger.warning(self.last_error)
                        return False
                else:
                    # Turn off auto exposure before setting manual value
                    if hasattr(self.camera, "ExposureAuto"):
                        self.camera.ExposureAuto.SetValue("Off")

                    # Check which attribute is available ExposureTime or ExposureTimeAbs
                    if hasattr(self.camera, "ExposureTime"):
                        self.camera.ExposureTime.SetValue(float(value))
                    elif hasattr(self.camera, "ExposureTimeAbs"):
                        self.camera.ExposureTimeAbs.SetValue(float(value))
                    else:
                        self.last_error = "Exposure time control not found"
                        logger.warning(self.last_error)
                        return False

            elif setting_name == "gain":
                if value == "auto" or value == "Auto":
                    if hasattr(self.camera, "GainAuto"):
                        self.camera.GainAuto.SetValue("Continuous")
                    else:
                        self.last_error = "Auto gain not supported by this camera"
                        logger.warning(self.last_error)
                        return False
                else:
                    # Turn off auto gain before setting manual value
                    if hasattr(self.camera, "GainAuto"):
                        self.camera.GainAuto.SetValue("Off")
                    self.camera.Gain.SetValue(float(value))

            elif setting_name == "balance_white":
                if hasattr(self.camera, "BalanceWhiteAuto"):
                    self.camera.BalanceWhiteAuto.SetValue(value)
                else:
                    self.last_error = "White balance control not supported"
                    logger.warning(self.last_error)
                    return False

            elif setting_name == "frame_rate":
                if value == "auto" or value == "Auto":
                    if hasattr(self.camera, "AcquisitionFrameRateEnable"):
                        self.camera.AcquisitionFrameRateEnable.SetValue(False)
                    else:
                        self.last_error = "Auto frame rate not supported by this camera"
                        logger.warning(self.last_error)
                        return False
                else:
                    # Enable manual frame rate control
                    if hasattr(self.camera, "AcquisitionFrameRateEnable"):
                        self.camera.AcquisitionFrameRateEnable.SetValue(True)

                    # Set value
                    if hasattr(self.camera, "AcquisitionFrameRate"):
                        self.camera.AcquisitionFrameRate.SetValue(float(value))
                    elif hasattr(self.camera, "AcquisitionFrameRateAbs"):
                        self.camera.AcquisitionFrameRateAbs.SetValue(float(value))
                    else:
                        self.last_error = "Frame rate control not found"
                        logger.warning(self.last_error)
                        return False

            elif setting_name == "fps_max":
                if hasattr(self.camera, "ResultingFrameRate"):
                    self.camera.ResultingFrameRate.SetValue(float(value))
                else:
                    self.last_error = "ResultingFrameRate not supported by this camera"
                    return False

            elif setting_name == "width":
                self.camera.Width.SetValue(int(value))

            elif setting_name == "height":
                self.camera.Height.SetValue(int(value))

            elif setting_name == "offset_x":
                self.camera.OffsetX.SetValue(int(value))

            elif setting_name == "offset_y":
                self.camera.OffsetY.SetValue(int(value))

            else:
                self.last_error = f"Unknown setting: {setting_name}"
                logger.warning(self.last_error)
                return False

            logger.info("Updated %s to %s for %s", setting_name, value, self.source_id)
            return True

        except Exception as e:
            self.last_error = str(e)
            logger.error("Failed to update %s for %s: %s", setting_name, self.source_id, str(e))
            return False