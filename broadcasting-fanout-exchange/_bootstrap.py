import sys
from pathlib import Path


def setup_package() -> str:
    """Allow direct scripts to import rabbitmq_config and their own package."""
    package_dir = Path(__file__).resolve().parent
    sys.path.insert(0, str(package_dir.parent))
    return package_dir.name
