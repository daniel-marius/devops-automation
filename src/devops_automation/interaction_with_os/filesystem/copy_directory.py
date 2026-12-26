import os
import secrets
import shutil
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

        source: Path = src.resolve(strict=True)
        destination: Path = dst.resolve(strict=False)

        self._require_regular_directory(path=source, label="source")

        if destination.exists():
            self._require_regular_directory(path=destination, label="destination")

        self._require_contained(path=source, label="source")
        self._require_contained(path=destination, label="destination")

        if destination == self.allowed_root:
            raise ValueError("Destination cannot be the allowed root")
        if not destination.parent.is_dir():
            raise NotADirectoryError(
                f"Destination parent is not a directory: {destination.parent}"
            )
        self._require_no_symlinks(source=source)

        staging: Path = self._secure_mkdtemp(
            destination_parent=destination.parent,
            destination_name=destination.name,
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

    def _secure_mkdtemp(
        self,
        destination_parent: Path,
        destination_name: str,
    ) -> Path:
        """
        CWE-367 - Time-of-check Time-of-use (TOCTOU) Race Condition
        Securely create a temporary staging directory inside the destination parent directory.
        Ensures that the directory is created with POSIX protections and avoids symlink attacks.

        Args:
            destination_parent (Path): The parent directory where the staging directory will be created.
            destination_name (str): The name of the destination directory.

        Returns:
            Path: The path to the newly created staging directory.
        """

        if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
            raise NotImplementedError("POSIX directory protections are required")

        root_fd: int = os.open(
            self.allowed_root,
            os.O_RDONLY | os.O_DIRECTORY,
        )

        parent_fd: int = os.dup(root_fd)

        try:
            relative_parent: Path = destination_parent.resolve(strict=True).relative_to(
                self.allowed_root
            )

            for part in relative_parent.parts:
                next_fd: int = os.open(
                    part,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=parent_fd,
                )
                os.close(parent_fd)
                parent_fd: int = next_fd

            for _ in range(100):
                staging_name: str = f".{destination_name}-{secrets.token_hex(8)}"

                try:
                    os.mkdir(
                        path=staging_name,
                        mode=0o700,
                        dir_fd=parent_fd,
                    )
                    return destination_parent / staging_name

                except FileExistsError:
                    continue

            raise FileExistsError("Could not create a unique staging directory")

        finally:
            os.close(fd=parent_fd)
            os.close(fd=root_fd)
