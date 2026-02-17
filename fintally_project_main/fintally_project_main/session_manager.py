import os
import json
import uuid
import platform

BASE_DIR = os.path.dirname(__file__)
SESSION_FILE = os.path.join(BASE_DIR, '.session.json')
DEVICE_FILE = os.path.join(BASE_DIR, '.device_id')


def get_device_id():
    """Return a persistent device id for this machine (create if missing)."""
    try:
        if os.path.exists(DEVICE_FILE):
            with open(DEVICE_FILE, 'r', encoding='utf-8') as f:
                return f.read().strip()
        # create and persist a new device id
        dev = str(uuid.uuid4())
        with open(DEVICE_FILE, 'w', encoding='utf-8') as f:
            f.write(dev)
        return dev
    except Exception:
        # fallback to machine name
        return platform.node() or 'unknown-device'


def save_session(username, session_token, extra=None):
    """Save session information to a local file."""
    try:
        session = {
            'username': username,
            'session_token': session_token,
            'device_id': get_device_id(),
            'machine_name': platform.node()
        }
        if extra and isinstance(extra, dict):
            session.update(extra)
        with open(SESSION_FILE, 'w', encoding='utf-8') as f:
            json.dump(session, f)
        return True
    except Exception as e:
        print(f"Failed to save session: {e}")
        return False


def load_session():
    """Load session information if present."""
    try:
        if not os.path.exists(SESSION_FILE):
            return None
        with open(SESSION_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Failed to load session: {e}")
        return None


def clear_session():
    try:
        if os.path.exists(SESSION_FILE):
            os.remove(SESSION_FILE)
        return True
    except Exception as e:
        print(f"Failed to clear session: {e}")
        return False


def is_same_machine(session):
    """Return True if session device matches this machine's device id."""
    if not session:
        return False
    try:
        return str(session.get('device_id')) == str(get_device_id())
    except Exception:
        return False
