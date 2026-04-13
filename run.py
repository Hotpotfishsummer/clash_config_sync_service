"""Run script for the Clash Config Sync Service."""

import os
import sys
import argparse
import logging
import threading

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import create_app, get_active_config_path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def auto_sync(app):
    """Push config to all REMOTE_TARGETS on startup."""
    from sync_client import push_config

    targets = app.config.get("REMOTE_TARGETS", [])
    if not targets:
        logger.info("No REMOTE_TARGETS configured, skipping auto-sync")
        return

    # Get config from active path
    config_path = get_active_config_path()
    if not config_path:
        logger.error("No active config file found, skipping auto-sync")
        return

    logger.info(f"Auto-syncing config to {len(targets)} target(s)...")
    result = push_config(targets, config_path)

    logger.info(f"Auto-sync complete: {result['success']} succeeded, {result['failed']} failed")
    for target, status in result["targets"].items():
        logger.info(f"  {target}: {status}")


def start_file_watcher_if_enabled(app, watch_config_path):
    """Start file watcher for auto-push on config changes."""
    from file_watcher import start_file_watcher
    from sync_client import push_config

    targets = app.config.get("REMOTE_TARGETS", [])
    if not targets:
        logger.info("No REMOTE_TARGETS configured, file watcher disabled")
        return None

    def push_on_change():
        result = push_config(targets, watch_config_path)
        logger.info(
            f"Auto-push result: {result['success']} succeeded, {result['failed']} failed"
        )

    observer = start_file_watcher(watch_config_path, push_on_change)
    return observer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clash Config Sync Service")
    parser.add_argument(
        "--sync",
        action="store_true",
        help="Push config to REMOTE_TARGETS on startup",
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Watch config file for changes and auto-push to REMOTE_TARGETS",
    )
    args = parser.parse_args()

    app = create_app()

    # Auto-sync if requested
    if args.sync:
        auto_sync(app)

    # Start file watcher if enabled
    if args.watch:
        config_path = get_active_config_path()
        if config_path:
            observer = start_file_watcher_if_enabled(app, config_path)
            if observer:
                logger.info("File watcher enabled. Will auto-push on config changes.")
                logger.info("Press Ctrl+C to stop.")
        else:
            logger.warning("No config file found, file watcher disabled")

    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
    )
