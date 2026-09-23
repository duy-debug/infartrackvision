class GlobalData:

    def __init__(self):
        """
        Khởi tạo lớp GlobalData với hai danh sách rỗng.
        """
        self._trackingDataList = []
        self._roiDataList = []
        self._roiNameList=[]
        self._roisData = []  # Thuộc tính mới để lưu ROIs (template, (x1,y1,x2,y2), name)
        self._wxhData = []

    def set_wxh_data(self, wxh_data):
        """Lưu dữ liệu WxH(mm)"""
        self._wxhData = wxh_data

    def get_wxh_data(self):
        return self._wxhData
    def set_rois_data(self, data):
        """
        Lưu danh sách ROIs (hoặc dữ liệu khác) vào _roisData.

        Args:
            data (list): Danh sách ROIs, ví dụ [(template, (x1,y1,x2,y2), name), ...].
        """
        self._roisData = data

    def get_rois_data(self):
        """
        Lấy danh sách ROIs đã được lưu.

        Returns:
            list: Danh sách ROIs.
        """
        return self._roisData

    def set_roi_name_list(self, roiNameList):
        self._roiNameList = roiNameList
    def get_roi_name_list(self):
        return self._roiNameList
    def set_tracking_data_list(self, tracking_data_list):
        """
        Thiết lập danh sách trackingDataList.

        :param tracking_data_list: Danh sách chứa các mảng ROI, mỗi mảng ROI chứa các tuple (x, y, confidence, dx, dy, time)
        """
        self._trackingDataList = tracking_data_list

    def get_tracking_data_list(self):
        """
        Trả về danh sách trackingDataList.

        :return: Danh sách trackingDataList
        """
        return self._trackingDataList

    def set_roi_data_list(self, roi_data_list):
        """
        Thiết lập danh sách roiDataList.

        :param roi_data_list: Danh sách chứa các mảng ROI, mỗi mảng chứa (x1, y1, x2, y2)
        """
        self._roiDataList = roi_data_list
    def get_roi_data_list(self):
        """
        Trả về danh sách roiDataList.

        :return: Danh sách roiDataList
        """
        return self._roiDataList

global_data = GlobalData()