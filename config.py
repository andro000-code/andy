DEFAULT_HOST = "192.168.30.13"
DEFAULT_PORT = 22
DEFAULT_USERNAME = "kali"
DEFAULT_PASSWORD = "kali"
DEFAULT_BASE_DIR = "/home/kali/Desktop/CombatSkill"

PLATFORM_ORDER = [
    "aix7.2",
    "redhat7.2",
    "network",
    "win10",
]

PLATFORM_DISPLAY_NAMES = {
    "aix7.2": "Aix7.2",
    "redhat7.2": "redhat7.2",
    "network": "network",
    "win10": "win10",
}

# Backward-compatible fallback paths. The loader first scans Base Dir directly
# for *_script/Result or *_src/Result directories, then falls back to these.
TARGETS = {
    "aix7.2": "aix7.2_src/Result",
    "redhat7.2": "redhat7.2_src/Result",
    "network": "network_src/Result",
    "win10": "win10_src/Result",
}

SSH_HOST = DEFAULT_HOST
SSH_PORT = DEFAULT_PORT
SSH_USERNAME = DEFAULT_USERNAME
SSH_PASSWORD = DEFAULT_PASSWORD
REMOTE_BASE_PATH = DEFAULT_BASE_DIR
PLATFORM_PATHS = TARGETS.copy()
