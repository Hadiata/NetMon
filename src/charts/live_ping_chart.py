import pyqtgraph as pg
from collections import defaultdict, deque
import numpy as np
from PySide6.QtGui import QColor, QPen

MAX_RTT = 5000
MAX_POINTS = 3000

class LivePingChart(pg.PlotWidget):
    def __init__(self, title: str = "Live Ping (ms)"):
        super().__init__()
        self.setTitle(title)
        self.setLabel('left', 'RTT (ms)')
        self.setLabel('bottom', 'Time (s)')
        self.showGrid(x=True, y=True)
        self.enableAutoRange(axis='x')
        self.setYRange(0, 100)
        self.setLimits(yMin=0, yMax=MAX_RTT)

        self._history = defaultdict(lambda: deque(maxlen=MAX_POINTS))
        self.scatters: dict[int, pg.ScatterPlotItem] = {}
        self.avg_lines: dict[int, pg.PlotDataItem] = {}
        self.loss_regions: dict[int, list[pg.LinearRegionItem]] = {}
        self.stem_lines: dict[int, pg.PlotDataItem] = {}

        self._colors: dict[int, tuple] = {}
        self._global_start = None
        self._latest_abs_time = None
        self._time_window = None

    def set_time_window(self, seconds: float or None):
        self._time_window = seconds
        self._apply_time_window()

    def reset_time(self):
        self._global_start = None
        self._latest_abs_time = None
        self.enableAutoRange(axis='x')

    def _relative_time(self, abs_time: float) -> float:
        if self._global_start is None:
            return 0.0
        return abs_time - self._global_start

    def _apply_time_window(self):
        if self._time_window is None or self._latest_abs_time is None:
            self.enableAutoRange(axis='x')
        else:
            rel_latest = self._relative_time(self._latest_abs_time)
            self.setXRange(rel_latest - self._time_window, rel_latest, padding=0)

    def add_target(self, target_id: int, color: tuple):
        if target_id in self.scatters:
            self.remove_target(target_id)
        self._colors[target_id] = color

        scatter = pg.ScatterPlotItem(symbol='o', size=2, brush=pg.mkBrush(*color), pen=None)
        self.addItem(scatter)
        self.scatters[target_id] = scatter

        avg_pen = pg.mkPen(color=color, width=2)
        avg_line = pg.PlotDataItem(pen=avg_pen)
        self.addItem(avg_line)
        self.avg_lines[target_id] = avg_line

        qcolor = QColor(*color, 80)
        stem_pen = QPen(qcolor, 2)
        stem_pen.setCosmetic(True)
        stem_line = pg.PlotDataItem(pen=stem_pen, connect='finite')
        self.addItem(stem_line)
        self.stem_lines[target_id] = stem_line

        self.loss_regions[target_id] = []
        self._apply_time_window()

    def remove_target(self, target_id: int):
        if target_id in self.scatters:
            self.removeItem(self.scatters.pop(target_id))
        if target_id in self.avg_lines:
            self.removeItem(self.avg_lines.pop(target_id))
        if target_id in self.stem_lines:
            self.removeItem(self.stem_lines.pop(target_id))
        for region in self.loss_regions.pop(target_id, []):
            self.removeItem(region)
        self._history.pop(target_id, None)
        self._colors.pop(target_id, None)
        self._apply_time_window()

    def update_target(self, target_id: int, timestamp: float, rtt: float):
        if target_id not in self.scatters:
            return
        if self._global_start is None:
            self._global_start = timestamp
        self._latest_abs_time = max(self._latest_abs_time or timestamp, timestamp)

        if rtt > MAX_RTT:
            rtt = MAX_RTT

        self._history[target_id].append((timestamp, rtt))

    def redraw_all(self):
        for target_id in list(self.scatters.keys()):
            self._redraw_target(target_id)
        self._adjust_y_range()
        self._apply_time_window()

    def _redraw_target(self, target_id: int):
        data = list(self._history[target_id])
        if not data:
            return

        times = [self._relative_time(t) for t, _ in data]
        rtts = [r for _, r in data]

        valid_times, valid_rtts = [], []
        for t, r in zip(times, rtts):
            if 0 < r <= MAX_RTT:
                valid_times.append(t)
                valid_rtts.append(r)

        self.scatters[target_id].setData(valid_times, valid_rtts)

        if valid_rtts:
            cum_avg = np.cumsum(valid_rtts) / np.arange(1, len(valid_rtts) + 1)
            self.avg_lines[target_id].setData(valid_times, cum_avg.tolist())
        else:
            self.avg_lines[target_id].clear()

        if valid_rtts:
            x_stem = []
            y_stem = []
            for i in range(len(valid_times)):
                x = valid_times[i]
                y_pt = valid_rtts[i]
                y_avg = cum_avg[i]
                x_stem.extend([x, x, x])
                y_stem.extend([y_pt, y_avg, float('nan')])
            self.stem_lines[target_id].setData(x_stem, y_stem)
        else:
            self.stem_lines[target_id].clear()

        for region in self.loss_regions.get(target_id, []):
            self.removeItem(region)
        self.loss_regions[target_id] = []

        color = self._colors.get(target_id, (255, 0, 0))
        in_loss = False
        loss_start = None
        for i, (t, r) in enumerate(zip(times, rtts)):
            if r == 0 and not in_loss:
                if i == 0:
                    start_t = 0
                else:
                    start_t = (times[i - 1] + t) / 2
                in_loss = True
                loss_start = start_t
            elif r > 0 and in_loss:
                end_t = t if i == 0 else (times[i - 1] + t) / 2
                self._add_loss_region(target_id, loss_start, end_t, color)
                in_loss = False
        if in_loss:
            self._add_loss_region(target_id, loss_start, times[-1] + 0.5, color)

    def _add_loss_region(self, target_id: int, start: float, end: float, color: tuple):
        region = pg.LinearRegionItem(
            values=(start, end),
            orientation='vertical',
            brush=pg.mkBrush(*color, 80),
            pen=pg.mkPen(*color, width=1),
            movable=False
        )
        region.setZValue(-1)
        self.addItem(region)
        self.loss_regions[target_id].append(region)

    def _adjust_y_range(self):
        max_val = 100
        for data in self._history.values():
            if data:
                rtts = [r for _, r in data if r > 0]
                if rtts:
                    max_val = max(max_val, max(rtts))
        max_val = min(max_val + 50, MAX_RTT)
        self.setYRange(0, max_val)

    def clear_all(self):
        for scatter in list(self.scatters.values()):
            self.removeItem(scatter)
        self.scatters.clear()
        for line in list(self.avg_lines.values()):
            self.removeItem(line)
        self.avg_lines.clear()
        for stem in list(self.stem_lines.values()):
            self.removeItem(stem)
        self.stem_lines.clear()
        for regions in list(self.loss_regions.values()):
            for region in regions:
                self.removeItem(region)
        self.loss_regions.clear()
        self._history.clear()
        self._colors.clear()
        self.reset_time()
        self.autoRange()