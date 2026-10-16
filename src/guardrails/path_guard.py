"""Filesystem sandbox guard preventing directory traversal."""

from pathlib import Path


class PathGuard:
    """Restricts file operations strictly within the authorized project directory."""

    def __init__(self, allowed_root: Path):
        self.allowed_root = Path(allowed_root).resolve()

    def validate_safe_path(self, target_path: Path) -> Path:
        """Validate that target_path resides inside allowed_root."""
        resolved = Path(target_path).resolve()
        try:
            resolved.relative_to(self.allowed_root)
        except ValueError:
            raise PermissionError(
                f"Path traversal detected: '{target_path}' is outside sandbox '{self.allowed_root}'"
            )
        return resolved

    def is_safe(self, target_path: Path) -> bool:
        """Return True if safe, False otherwise."""
        try:
            self.validate_safe_path(target_path)
            return True
        except PermissionError:
            return False
