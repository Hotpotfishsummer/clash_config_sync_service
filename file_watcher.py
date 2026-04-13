"""File watcher module for detecting config changes and auto-pushing."""

import os
import time
import logging
from threading import Lock

from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

logger = logging.getLogger(__name__)


class ConfigChangeHandler(FileSystemEventHandler):
    """Handles file system events for config file changes."""

    def __init__(self, config_path: str, push_callback, debounce_seconds: int = 5):
        self.config_path = os.path.abspath(config_path)
        self.push_callback = push_callback
        self.debounce_seconds = debounce_seconds
        self._last_push_time = 0
        self._lock = Lock()

    def on_modified(self, event):
        if not event.is_directory and os.path.abspath(event.src_path) == self.config_path:
            self._handle_config_change()

    def on_created(self, event):
        if not event.is_directory and os.path.abspath(event.src_path) == self.config_path:
            self._handle_config_change()

    def on_moved(self, event):
        if not event.is_directory and os.path.abspath(event.dest_path) == self.config_path:
            self._handle_config_change()

    def _handle_config_change(self):
        with self._lock:
            now = time.time()
            if now - self._last_push_time < self.debounce_seconds:
                logger.debug("Config change detected, but debouncing (within 5s window)")
                return

            logger.info(f"Config file change detected: {self.config_path}")
            logger.info("Auto-pushing config to remote targets...")
            self._last_push_time = now

        try:
            self.push_callback()
        except Exception as e:
            logger.error(f"Error during auto-push: {e}")


def start_file_watcher(config_path: str, push_callback, debounce_seconds: int = 5) -> Observer:
    """Start watching config file for changes.

    Args:
        config_path: Path to the config file to watch
        push_callback: Function to call when config changes
        debounce_seconds: Minimum seconds between pushes (default: 5)

    Returns:
        Observer instance (call .stop() to stop watching)
    """
    if not os.path.exists(config_path):
        logger.warning(f"Config file does not exist yet, will watch for creation: {config_path}")

    handler = ConfigChangeHandler(config_path, push_callback, debounce_seconds)
    observer = Observer()

    # Watch the directory containing the config file
    watch_dir = os.path.dirname(config_path) or "."
    observer.schedule(handler, watch_dir, recursive=False)
    observer.start()

    logger.info(f"File watcher started for: {config_path}")
    logger.info(f"Watching directory: {watch_dir}")
    logger.info(f"Debounce interval: {debounce_seconds}s")

    return observer
