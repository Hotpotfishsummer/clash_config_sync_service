"""Sync client for pushing clash config to remote machines."""

import os
import sys
import logging
import argparse
import time

import requests
import yaml

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import load_settings, get_active_config_path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)


def push_config_to_target(target_url: str, config_content: str) -> bool:
    """Push config content to a remote machine's /receive_config endpoint."""
    url = target_url.rstrip("/") + "/receive_config"
    try:
        response = requests.post(
            url,
            json={"config": config_content},
            headers={"Content-Type": "application/json"},
            timeout=30,
        )
        if response.status_code == 200:
            logger.info(f"Successfully pushed config to: {target_url}")
            return True
        else:
            logger.error(f"Failed to push config to {target_url}: {response.status_code} - {response.text}")
            return False
    except requests.exceptions.ConnectionError:
        logger.error(f"Connection error: Cannot reach {target_url}")
        return False
    except requests.exceptions.Timeout:
        logger.error(f"Timeout: {target_url} did not respond in 30s")
        return False
    except Exception as e:
        logger.error(f"Error pushing config to {target_url}: {e}")
        return False


def push_config(targets: list[str], config_path: str) -> dict:
    """Push config from local file to all target machines."""
    if not os.path.exists(config_path):
        logger.error(f"Config file not found: {config_path}")
        return {"success": 0, "failed": len(targets), "targets": {t: "file_not_found" for t in targets}}

    with open(config_path, "r", encoding="utf-8") as f:
        config_content = f.read()

    success_count = 0
    failed_count = 0
    results = {}

    for target in targets:
        if push_config_to_target(target, config_content):
            success_count += 1
            results[target] = "success"
        else:
            failed_count += 1
            results[target] = "failed"

    return {"success": success_count, "failed": failed_count, "targets": results}


def main():
    parser = argparse.ArgumentParser(description="Push clash config to remote machines")
    parser.add_argument(
        "--targets",
        nargs="+",
        help="Target URLs to push config to (e.g., http://192.168.1.100:22122)",
    )
    parser.add_argument(
        "--config",
        help="Path to the config file to push (overrides CLASH_CONFIG_PATH from settings)",
    )
    parser.add_argument(
        "--settings",
        help="Use targets from settings.yml REMOTE_TARGETS (default behavior)",
        action="store_true",
    )
    args = parser.parse_args()

    settings = load_settings()

    # Determine config path
    config_path = args.config
    if not config_path:
        # Try CLASH_CONFIG_PATH first, then LOCAL_CONFIG_PATH
        config_path = settings.get("CLASH_CONFIG_PATH", "") or settings.get("LOCAL_CONFIG_PATH", "")
    
    if not config_path:
        logger.error("No config file specified. Set CLASH_CONFIG_PATH or LOCAL_CONFIG_PATH in settings.yml, or use --config")
        sys.exit(1)

    # Determine targets
    targets = args.targets
    if not targets and args.settings:
        targets = settings.get("REMOTE_TARGETS", [])

    if not targets:
        logger.error("No targets specified. Use --targets or set REMOTE_TARGETS in settings.yml")
        sys.exit(1)

    logger.info(f"Config source: {config_path}")
    logger.info(f"Targets: {targets}")

    result = push_config(targets, config_path)

    logger.info(f"Push complete: {result['success']} succeeded, {result['failed']} failed")
    for target, status in result["targets"].items():
        logger.info(f"  {target}: {status}")

    sys.exit(0 if result["failed"] == 0 else 1)


if __name__ == "__main__":
    main()
