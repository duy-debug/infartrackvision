import os
import queue
import sqlite3
import threading
from datetime import datetime, timedelta


class SQLiteTrackingLogger:
    def __init__(
        self,
        export_dir="data_exports",
        batch_size=200,
        flush_interval=0.25,
        rotate_interval_seconds=900,
        scale_factors=None,
    ):
        os.makedirs(export_dir, exist_ok=True)

        self.export_dir = export_dir
        self.started_at = datetime.now()
        self.session_id = self.started_at.strftime("%Y%m%d_%H%M%S")
        self.rotate_interval_seconds = max(60.0, float(rotate_interval_seconds))
        self.scale_factors = list(scale_factors) if scale_factors else []
        self.db_paths = []
        self.db_path = None
        self.connection = None
        self.current_segment_index = None

        # Per-segment origins so dx/dy in each part starts at (0, 0) for each ROI.
        # Keyed by (segment_index, source_key, roi_index) -> (dx0, dy0)
        self._segment_origin_by_roi = {}

        self.batch_size = max(1, int(batch_size))
        self.flush_interval = max(0.05, float(flush_interval))
        self.queue = queue.Queue(maxsize=50000)
        self.stop_event = threading.Event()
        self.dropped_rows = 0

        self._open_segment(0)

        self.worker = threading.Thread(target=self._worker, name="sqlite-tracking-writer", daemon=True)
        self.worker.start()

    def _build_db_path(self, segment_index):
        return os.path.join(
            self.export_dir,
            f"realtime_tracking_{self.session_id}_part{segment_index + 1:03d}.sqlite3",
        )

    def _open_segment(self, segment_index):
        if self.current_segment_index == segment_index and self.connection is not None:
            return

        if self.connection is not None:
            self.connection.commit()
            self.connection.close()

        self.current_segment_index = segment_index
        self.db_path = self._build_db_path(segment_index)
        if self.db_path not in self.db_paths:
            self.db_paths.append(self.db_path)

        self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("PRAGMA synchronous=NORMAL")
        self.connection.execute("PRAGMA temp_store=MEMORY")

        self._create_schema()
        self._insert_session()
        self._insert_scale_factors()

    def _create_schema(self):
        self.connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS tracking_sessions (
                session_id TEXT PRIMARY KEY,
                started_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS tracking_samples (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                elapsed_seconds REAL NOT NULL,
                source_key TEXT NOT NULL,
                source_name TEXT NOT NULL,
                roi_index INTEGER NOT NULL,
                roi_name TEXT NOT NULL,
                dx REAL,
                dy REAL,
                tracker_time_seconds REAL
            );

            CREATE INDEX IF NOT EXISTS idx_tracking_samples_session_time
            ON tracking_samples(session_id, elapsed_seconds);

            CREATE INDEX IF NOT EXISTS idx_tracking_samples_source_roi_time
            ON tracking_samples(source_key, roi_index, elapsed_seconds);

            CREATE TABLE IF NOT EXISTS roi_scale_factors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                source_key TEXT NOT NULL,
                source_name TEXT NOT NULL,
                roi_name TEXT NOT NULL,
                qr_side_mm REAL NOT NULL,
                roi_width_px INTEGER NOT NULL,
                roi_height_px INTEGER NOT NULL,
                sfx REAL NOT NULL,
                sfy REAL NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_roi_scale_factors_session_source_roi
            ON roi_scale_factors(session_id, source_key, roi_name);
            """
        )
        self.connection.commit()

    def _insert_session(self):
        self.connection.execute(
            "INSERT OR REPLACE INTO tracking_sessions(session_id, started_at) VALUES(?, ?)",
            (self.session_id, self.started_at.isoformat(timespec="milliseconds")),
        )
        self.connection.commit()

    def _insert_scale_factors(self):
        if not self.scale_factors:
            return

        rows = []
        for item in self.scale_factors:
            if isinstance(item, dict):
                row = (
                    self.session_id,
                    str(item.get("source_key", "")),
                    str(item.get("source_name", "")),
                    str(item.get("roi_name", "")),
                    float(item.get("qr_side_mm", 0.0) or 0.0),
                    int(item.get("roi_width_px", 0) or 0),
                    int(item.get("roi_height_px", 0) or 0),
                    float(item.get("sfx", 0.0) or 0.0),
                    float(item.get("sfy", 0.0) or 0.0),
                )
            else:
                row = None

            if row is None:
                continue

            # Require at least source_key and roi_name to be meaningful.
            if not row[1] or not row[3]:
                continue

            rows.append(row)

        if not rows:
            return

        self.connection.executemany(
            """
            INSERT INTO roi_scale_factors(
                session_id,
                source_key,
                source_name,
                roi_name,
                qr_side_mm,
                roi_width_px,
                roi_height_px,
                sfx,
                sfy
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            rows,
        )
        self.connection.commit()

    def enqueue_sample(self, source_key, source_name, roi_index, roi_name, sample):
        tracker_time_seconds = sample[5]
        if tracker_time_seconds is None:
            return

        elapsed_seconds = float(tracker_time_seconds)
        segment_index = int(elapsed_seconds // self.rotate_interval_seconds)
        recorded_at = self.started_at + timedelta(seconds=elapsed_seconds)

        dx_raw = None if sample[3] is None else float(sample[3])
        dy_raw = None if sample[4] is None else float(sample[4])

        origin_key = (segment_index, str(source_key), int(roi_index))
        if origin_key not in self._segment_origin_by_roi:
            self._segment_origin_by_roi[origin_key] = (
                0.0 if dx_raw is None else dx_raw,
                0.0 if dy_raw is None else dy_raw,
            )

        origin_dx, origin_dy = self._segment_origin_by_roi[origin_key]
        dx = None if dx_raw is None else (dx_raw - origin_dx)
        dy = None if dy_raw is None else (dy_raw - origin_dy)

        row = (
            segment_index,
            self.session_id,
            recorded_at.isoformat(timespec="milliseconds"),
            elapsed_seconds,
            source_key,
            source_name,
            int(roi_index),
            roi_name,
            dx,
            dy,
            elapsed_seconds,
        )

        try:
            self.queue.put_nowait(row)
        except queue.Full:
            self.dropped_rows += 1

    def _flush_rows(self, rows):
        if not rows:
            return

        rows_by_segment = {}
        for row in rows:
            segment_index = row[0]
            rows_by_segment.setdefault(segment_index, []).append(row[1:])

        for segment_index in sorted(rows_by_segment):
            self._open_segment(segment_index)
            self.connection.executemany(
                """
                INSERT INTO tracking_samples(
                    session_id,
                    recorded_at,
                    elapsed_seconds,
                    source_key,
                    source_name,
                    roi_index,
                    roi_name,
                    dx,
                    dy,
                    tracker_time_seconds
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows_by_segment[segment_index],
            )
            self.connection.commit()

    def _worker(self):
        pending_rows = []

        while not self.stop_event.is_set() or not self.queue.empty():
            try:
                pending_rows.append(self.queue.get(timeout=self.flush_interval))
            except queue.Empty:
                pass

            while len(pending_rows) < self.batch_size:
                try:
                    pending_rows.append(self.queue.get_nowait())
                except queue.Empty:
                    break

            if pending_rows:
                self._flush_rows(pending_rows)
                pending_rows.clear()

        if pending_rows:
            self._flush_rows(pending_rows)

    def close(self):
        if getattr(self, "worker", None):
            self.stop_event.set()
            self.worker.join(timeout=5.0)
            self.worker = None

        if getattr(self, "connection", None):
            self.connection.commit()
            self.connection.close()
            self.connection = None

    def get_db_paths(self):
        return list(self.db_paths)
