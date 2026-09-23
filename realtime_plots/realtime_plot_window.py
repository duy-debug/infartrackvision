import time
from itertools import cycle

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QGridLayout, QMainWindow, QMessageBox, QWidget
from matplotlib import rcParams
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

PLOT_REFRESH_SECONDS = 0.30


class DataFetcherThread(QThread):
    data_updated = Signal(list)

    def __init__(self, controller, series_refs, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.series_refs = list(series_refs)
        self.running = True

    def run(self):
        while self.running:
            try:
                if not hasattr(self.controller, "get_active_tracking_sources"):
                    time.sleep(PLOT_REFRESH_SECONDS)
                    continue

                tracking_sources = self.controller.get_active_tracking_sources()
                if not tracking_sources:
                    time.sleep(PLOT_REFRESH_SECONDS)
                    continue

                tracking_source_map = {
                    source["source_key"]: source
                    for source in tracking_sources
                }
                series_data = []
                for source_key, roi_index in self.series_refs:
                    source = tracking_source_map.get(source_key)
                    if not source:
                        series_data.append(None)
                        continue

                    tracking_data_list = source["tracking_manager"].tracking_data_list or []
                    if roi_index >= len(tracking_data_list) or not tracking_data_list[roi_index]:
                        series_data.append(None)
                        continue

                    recent_data = list(tracking_data_list[roi_index])[-180:]
                    series_data.append(
                        {
                            "times": [d[5] for d in recent_data],
                            "dxs": [d[3] for d in recent_data],
                            "dys": [d[4] for d in recent_data],
                        }
                    )

                self.data_updated.emit(series_data)
            except Exception as e:
                print(f"Fetch Error: {e}")

            time.sleep(PLOT_REFRESH_SECONDS)

    def stop(self):
        self.running = False
        self.wait()


class RealtimePlotWindow(QMainWindow):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Biểu đồ Realtime (All ROI)")
        self.controller = controller

        tracking_sources = controller.get_active_tracking_sources() if hasattr(controller, "get_active_tracking_sources") else []
        self.series_refs = [
            (source["source_key"], roi_index)
            for source in tracking_sources
            for roi_index, _ in enumerate(source["roi_names"])
        ]
        self.series_labels = [
            f"{source['display_name']} - {roi_name}"
            for source in tracking_sources
            for roi_name in source["roi_names"]
        ]

        self.num_series = len(self.series_labels)
        if self.num_series == 0:
            QMessageBox.warning(self, "No Data", "Chưa có target nào được track. Đang khởi tạo biểu đồ tạm.")
            self.num_series = 1
            self.series_labels = ["ROI 1"]

        self.setGeometry(100, 100, 1200, 700)

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.plots_layout = QGridLayout(self.central_widget)

        self.figure = Figure(figsize=(12, 7))
        self.canvas = FigureCanvas(self.figure)
        self.axis = self.figure.add_subplot(111)
        self.plots_layout.addWidget(self.canvas, 0, 0)

        self.lines_dx = []
        self.lines_dy = []

        self.init_plot()

        self.fetcher_thread = DataFetcherThread(self.controller, self.series_refs)
        self.fetcher_thread.data_updated.connect(self.update_plot)
        self.fetcher_thread.start()

    def init_plot(self):
        prop_cycle = rcParams.get("axes.prop_cycle")
        colors = cycle(prop_cycle.by_key().get("color", ["#1f77b4"]))

        for label in self.series_labels:
            color = next(colors)
            line_dx, = self.axis.plot([], [], linestyle="-", color=color, label=f"{label} DX")
            line_dy, = self.axis.plot([], [], linestyle="--", color=color, label=f"{label} DY")
            self.lines_dx.append(line_dx)
            self.lines_dy.append(line_dy)

        self.axis.set_title("All ROI - DX & DY (Realtime)", fontsize=11)
        self.axis.set_xlabel("Thời gian (s)", fontsize=9)
        self.axis.set_ylabel("Chuyển vị (pixels)", fontsize=9)
        self.axis.tick_params(axis="both", which="major", labelsize=8)
        self.axis.legend(loc="upper left", fontsize=7, ncol=2)
        self.figure.tight_layout()

    def update_plot(self, data_list):
        if len(data_list) != self.num_series:
            return

        should_draw = False
        for idx, data in enumerate(data_list):
            if data is None or not data["times"]:
                continue

            self.lines_dx[idx].set_data(data["times"], data["dxs"])
            self.lines_dy[idx].set_data(data["times"], data["dys"])
            should_draw = True

        if should_draw:
            self.axis.relim()
            self.axis.autoscale_view()
            self.canvas.draw_idle()

    def closeEvent(self, event):
        self.fetcher_thread.stop()
        event.accept()
