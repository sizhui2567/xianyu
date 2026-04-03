#!/usr/bin/env python3
"""
File-based real-time log collector.

Behavior:
- Ensure all runtime logs are under `logs/`
- Migrate old root log files into `logs/`
- Tail a realtime log file for frontend display
"""

from __future__ import annotations

import os
import re
import threading
import time
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Dict, List


class FileLogCollector:
    """Collect log lines from a file and keep an in-memory ring buffer."""

    ROOT_LOG_FILES = (
        "local_login_stdout.log",
        "local_login_stderr.log",
        "local_start_stdout.log",
        "local_start_stderr.log",
        "xianyu.log",
        "app.log",
        "system.log",
        "realtime.log",
    )

    ROOT_LOG_GLOBS = (
        "realtime.*.log",
        "realtime.*.log.zip",
    )

    def __init__(self, max_logs: int = 2000):
        self.max_logs = max_logs
        self.logs = deque(maxlen=max_logs)
        self.lock = threading.Lock()
        self.log_file: str | None = None
        self.last_position = 0
        self.setup_file_monitoring()

    def setup_file_monitoring(self) -> None:
        """Initialize logs dir, migrate legacy logs and start tailing thread."""
        logs_dir = Path("logs")
        logs_dir.mkdir(parents=True, exist_ok=True)
        self._migrate_root_logs(logs_dir)

        possible_files = (
            logs_dir / "realtime.log",
            logs_dir / "xianyu.log",
            logs_dir / "app.log",
            logs_dir / "system.log",
        )

        for file_path in possible_files:
            if file_path.exists():
                self.log_file = str(file_path)
                break

        if not self.log_file:
            self.log_file = str(logs_dir / "realtime.log")

        self.setup_loguru_file_output()

        self.monitor_thread = threading.Thread(target=self.monitor_file, daemon=True)
        self.monitor_thread.start()

    def _migrate_root_logs(self, logs_dir: Path) -> None:
        """Move legacy log files from project root into `logs/`."""
        root = Path(".")
        candidates: List[Path] = []

        for name in self.ROOT_LOG_FILES:
            p = root / name
            if p.exists() and p.is_file():
                candidates.append(p)

        for pattern in self.ROOT_LOG_GLOBS:
            for p in root.glob(pattern):
                if p.is_file():
                    candidates.append(p)

        # De-duplicate while preserving order
        seen = set()
        unique_candidates = []
        for p in candidates:
            key = str(p.resolve())
            if key not in seen:
                seen.add(key)
                unique_candidates.append(p)

        for src in unique_candidates:
            try:
                dst = logs_dir / src.name
                if dst.exists():
                    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    dst = logs_dir / f"{src.stem}_{stamp}{src.suffix}"
                src.replace(dst)
            except Exception:
                # Non-fatal: keep service startup resilient
                continue

    def setup_loguru_file_output(self) -> None:
        """Configure loguru sinks for realtime and daily rotated logs."""
        try:
            from loguru import logger

            logs_dir = Path("logs")
            logs_dir.mkdir(parents=True, exist_ok=True)

            logger.add(
                self.log_file,
                format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level} | {name}:{function}:{line} - {message}",
                level="INFO",
                rotation="10 MB",
                retention="3 days",
                enqueue=False,
                buffering=1,
                encoding="utf-8",
            )

            logger.add(
                str(logs_dir / "xianyu_{time:YYYY-MM-DD}.log"),
                format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
                level="INFO",
                rotation="00:00",
                retention="7 days",
                compression="zip",
                enqueue=False,
                buffering=1,
                encoding="utf-8",
            )

            logger.info("文件日志收集器已启动（实时日志 + 按日期轮转日志）")
        except ImportError:
            pass

    def monitor_file(self) -> None:
        """Tail the realtime log file and parse newly appended lines."""
        while True:
            try:
                if self.log_file and os.path.exists(self.log_file):
                    file_size = os.path.getsize(self.log_file)
                    if file_size > self.last_position:
                        with open(self.log_file, "r", encoding="utf-8", errors="replace") as f:
                            f.seek(self.last_position)
                            new_lines = f.readlines()
                            self.last_position = f.tell()

                        for line in new_lines:
                            self.parse_log_line(line.strip())

                time.sleep(0.5)
            except Exception:
                time.sleep(1)

    def parse_log_line(self, line: str) -> None:
        """Parse a single log line and append into in-memory ring buffer."""
        if not line:
            return

        try:
            pattern = r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}) \| (\w+) \| ([^:]+):([^:]+):(\d+) - (.*)"
            match = re.match(pattern, line)

            if match:
                timestamp_str, level, source, function, line_num, message = match.groups()
                try:
                    timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d %H:%M:%S.%f")
                except Exception:
                    timestamp = datetime.now()

                log_entry = {
                    "timestamp": timestamp.isoformat(),
                    "level": level,
                    "source": source,
                    "function": function,
                    "line": int(line_num),
                    "message": message,
                }
            else:
                log_entry = {
                    "timestamp": datetime.now().isoformat(),
                    "level": "INFO",
                    "source": "system",
                    "function": "unknown",
                    "line": 0,
                    "message": line,
                }

            with self.lock:
                self.logs.append(log_entry)
        except Exception:
            with self.lock:
                self.logs.append(
                    {
                        "timestamp": datetime.now().isoformat(),
                        "level": "INFO",
                        "source": "system",
                        "function": "unknown",
                        "line": 0,
                        "message": line,
                    }
                )

    def get_logs(self, lines: int = 200, level_filter: str | None = None, source_filter: str | None = None) -> List[Dict]:
        """Return recent logs with optional filters."""
        with self.lock:
            logs_list = list(self.logs)

        if level_filter:
            logs_list = [log for log in logs_list if log["level"] == level_filter]

        if source_filter:
            src = source_filter.lower()
            logs_list = [log for log in logs_list if src in log["source"].lower()]

        return logs_list[-lines:] if len(logs_list) > lines else logs_list

    def clear_logs(self) -> None:
        """Clear in-memory log buffer."""
        with self.lock:
            self.logs.clear()

    def get_stats(self) -> Dict:
        """Return log buffer stats."""
        with self.lock:
            total_logs = len(self.logs)
            level_counts: Dict[str, int] = {}
            source_counts: Dict[str, int] = {}

            for log in self.logs:
                level = log["level"]
                source = log["source"]
                level_counts[level] = level_counts.get(level, 0) + 1
                source_counts[source] = source_counts.get(source, 0) + 1

            return {
                "total_logs": total_logs,
                "level_counts": level_counts,
                "source_counts": source_counts,
                "max_capacity": self.max_logs,
                "log_file": self.log_file,
            }


_file_collector = None
_file_collector_lock = threading.Lock()


def get_file_log_collector() -> FileLogCollector:
    """Get singleton file log collector."""
    global _file_collector
    if _file_collector is None:
        with _file_collector_lock:
            if _file_collector is None:
                _file_collector = FileLogCollector(max_logs=2000)
    return _file_collector


def setup_file_logging() -> FileLogCollector:
    """Setup and return file logging collector."""
    return get_file_log_collector()


if __name__ == "__main__":
    collector = setup_file_logging()
    from loguru import logger

    logger.info("file_log_collector smoke test start")
    logger.debug("debug message")
    logger.warning("warning message")
    logger.error("error message")
    logger.info("file_log_collector smoke test end")

    time.sleep(1)
    logs = collector.get_logs(10)
    print(f"collected logs: {len(logs)}")
    for log in logs:
        print(f"[{log['level']}] {log['source']}: {log['message']}")
