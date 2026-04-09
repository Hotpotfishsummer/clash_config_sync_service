"""Clash Config Sync Service - Main application entry point."""

import os
import logging
from datetime import datetime, timezone

import yaml
from flask import Flask, Response, jsonify, request

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)


def load_settings():
    """Load settings from config file."""
    # Start with fresh defaults each time
    defaults = {
        "HOST": "127.0.0.1",
        "PORT": 22122,
        "DEBUG": False,
        "CLASH_CONFIG_PATH": "",
        "LOCAL_CONFIG_PATH": "",
        "REMOTE_TARGETS": [],
    }
    settings_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "config", "settings.yml"
    )
    if os.path.exists(settings_path):
        with open(settings_path, "r", encoding="utf-8") as f:
            file_settings = yaml.safe_load(f) or {}
            defaults.update(file_settings)
    return defaults


def get_active_config_path():
    """Get the active config path, preferring local saved config over source."""
    local_path = app.config.get("LOCAL_CONFIG_PATH", "")
    source_path = app.config.get("CLASH_CONFIG_PATH", "")
    
    # Prefer locally saved config (received from remote)
    if local_path and os.path.exists(local_path):
        return local_path
    
    # Fall back to source config
    if source_path and os.path.exists(source_path):
        return source_path
    
    return None


def read_clash_config(config_path: str) -> str:
    """Read the clash config file and return its content."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with open(config_path, "r", encoding="utf-8") as f:
        return f.read()


@app.route("/subscribe", methods=["GET"])
def subscribe():
    """Serve the clash config as a subscription."""
    config_path = get_active_config_path()
    if not config_path:
        return jsonify({"error": "No config file found", "message": "Neither CLASH_CONFIG_PATH nor LOCAL_CONFIG_PATH points to an existing file"}), 404
    try:
        content = read_clash_config(config_path)
        return Response(
            content,
            mimetype="text/yaml",
            headers={
                "Content-Disposition": "attachment; filename=config.yaml",
                "Cache-Control": "no-cache",
            },
        )
    except FileNotFoundError as e:
        logger.error(str(e))
        return jsonify({"error": "Config file not found", "message": str(e)}), 404
    except Exception as e:
        logger.error(f"Error reading config: {e}")
        return jsonify({"error": "Internal server error", "message": str(e)}), 500


@app.route("/receive_config", methods=["POST"])
def receive_config():
    """Receive a clash config file from a remote machine and save it locally."""
    local_path = app.config.get("LOCAL_CONFIG_PATH", "")
    if not local_path:
        return jsonify({"error": "LOCAL_CONFIG_PATH not configured", "message": "Please set LOCAL_CONFIG_PATH in settings.yml"}), 400
    
    try:
        # Get the config content from the request
        if request.is_json:
            data = request.get_json()
            content = data.get("config", "")
        else:
            content = request.get_data(as_text=True)
        
        if not content:
            return jsonify({"error": "No config content provided", "message": "Request body is empty"}), 400
        
        # Ensure the directory exists
        save_dir = os.path.dirname(local_path)
        if save_dir and not os.path.exists(save_dir):
            os.makedirs(save_dir, exist_ok=True)
        
        # Save the config
        with open(local_path, "w", encoding="utf-8") as f:
            f.write(content)
        
        logger.info(f"Config received and saved to: {local_path}")
        return jsonify({
            "status": "ok",
            "message": "Config saved successfully",
            "path": local_path,
        })
    except Exception as e:
        logger.error(f"Error saving config: {e}")
        return jsonify({"error": "Failed to save config", "message": str(e)}), 500


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    source_path = app.config.get("CLASH_CONFIG_PATH", "")
    local_path = app.config.get("LOCAL_CONFIG_PATH", "")
    active_path = get_active_config_path()
    
    return jsonify(
        {
            "status": "ok" if active_path else "no_config",
            "active_config_path": active_path,
            "source_config_path": source_path,
            "source_config_exists": os.path.exists(source_path) if source_path else False,
            "local_config_path": local_path,
            "local_config_exists": os.path.exists(local_path) if local_path else False,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


def create_app():
    """Application factory."""
    settings = load_settings()
    app.config.update(settings)

    active_path = get_active_config_path()
    logger.info("Clash Config Sync Service initialized")
    logger.info(f"Source config path: {app.config.get('CLASH_CONFIG_PATH', 'not set')}")
    logger.info(f"Local config path: {app.config.get('LOCAL_CONFIG_PATH', 'not set')}")
    logger.info(f"Active config path: {active_path}")
    logger.info(f"Server: {app.config['HOST']}:{app.config['PORT']}")

    return app


if __name__ == "__main__":
    settings = load_settings()
    app.config.update(settings)

    logger.info("Starting Clash Config Sync Service...")
    logger.info(f"Serving config from: {app.config['CLASH_CONFIG_PATH']}")
    logger.info(f"Subscription URL: http://<your-ip>:{app.config['PORT']}/subscribe")
    logger.info(f"Health check URL: http://<your-ip>:{app.config['PORT']}/health")

    app.run(
        host=app.config["HOST"],
        port=app.config["PORT"],
        debug=app.config["DEBUG"],
    )
