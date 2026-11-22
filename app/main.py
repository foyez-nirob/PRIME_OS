"""Main executable entrypoint for PRIME OS.

Run from the project root using:
    python -m app.main
"""

import sys
from app.application import launch_app


def main() -> None:
    """Main entrypoint function."""
    sys.exit(launch_app())


if __name__ == "__main__":
    main()
