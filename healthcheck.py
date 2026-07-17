#!/Users/iceking/.openclaw/venv/bin/python
"""Hyperliquid bot health check - silent on success, reports on failure."""

import json
import subprocess
import sys
from pathlib import Path

RISK_STATE_PATH = Path(__file__).parent / "risk_state.json"


def check_risk_state():
    """Check risk_state.json for stopped/paused flags."""
    if not RISK_STATE_PATH.exists():
        return "risk_state.json not found"
    
    try:
        with open(RISK_STATE_PATH) as f:
            state = json.load(f)
    except (json.JSONDecodeError, IOError) as e:
        return f"Failed to parse risk_state.json: {e}"
    
    if state.get("is_stopped"):
        return "Bot is stopped (is_stopped=true)"
    
    if state.get("is_paused"):
        return "Bot is paused (is_paused=true)"
    
    return None


def check_bot_process():
    """Check if bot process is running."""
    try:
        result = subprocess.run(
            ["ps", "aux"],
            capture_output=True,
            text=True,
            timeout=5
        )
        lines = [
            line for line in result.stdout.splitlines()
            if "python" in line and "main.py" in line and "grep" not in line
        ]
        if not lines:
            return "Bot process not running"
        return None
    except Exception as e:
        return f"Failed to check process: {e}"


def main():
    error = check_risk_state() or check_bot_process()
    if error:
        print(error)
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()
