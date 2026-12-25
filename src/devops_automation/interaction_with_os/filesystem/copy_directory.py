import os
import shutil
import tempfile
from pathlib import Path


class CopyDirectory:
    def __init__(self, allowed_root: Path) -> None:
        if allowed_root.is_symlink():
            raise ValueError("Allowed root must not be a symlink")
        self.allowed_root = allowed_root.resolve(strict=True)
        if not self.allowed_root.is_dir():
            raise NotADirectoryError(
                f"Allowed root is not a directory: {self.allowed_root}"
            )

    def copy_directory(self, src: Path, dst: Path) -> None:
        if src.is_symlink():
            raise ValueError("Source must not be a symlink")
        if dst.is_symlink():
            raise ValueError("Destination must not be a symlink")

        source = src.resolve(strict=True)
        destination = dst.resolve(strict=False)

        self._require_regular_directory(source, "source")
        if destination.exists():
            self._require_regular_directory(destination, "destination")
        self._require_contained(source, "source")
        self._require_contained(destination, "destination")

        if destination == self.allowed_root:
            raise ValueError("Destination cannot be the allowed root")
        if not destination.parent.is_dir():
            raise NotADirectoryError(
                f"Destination parent is not a directory: {destination.parent}"
            )
        self._require_no_symlinks(source)

        staging = Path(
            tempfile.mkdtemp(prefix=f".{destination.name}-", dir=destination.parent)
        )
        try:
            shutil.copytree(source, staging, dirs_exist_ok=True)
            if destination.exists():
                shutil.rmtree(destination)
            staging.rename(destination)
        except Exception:
            if staging.exists():
                shutil.rmtree(staging)
            raise

    def _require_regular_directory(self, path: Path, label: str) -> None:
        if path.is_symlink():
            raise ValueError(f"{label.capitalize()} must not be a symlink")
        if not path.is_dir():
            raise NotADirectoryError(f"{label.capitalize()} is not a directory: {path}")

    def _require_contained(self, path: Path, label: str) -> None:
        try:
            path.relative_to(self.allowed_root)
        except ValueError as exc:
            raise ValueError(
                f"{label.capitalize()} must be inside allowed root: {self.allowed_root}"
            ) from exc

    def _require_no_symlinks(self, source: Path) -> None:
        for root, directories, files in os.walk(source, followlinks=False):
            for name in directories:
                path = Path(root) / name
                if path.is_symlink():
                    raise ValueError(f"Source contains a symlink: {path}")
            for name in files:
                path = Path(root) / name
                if path.is_symlink():
                    raise ValueError(f"Source contains a symlink: {path}")
