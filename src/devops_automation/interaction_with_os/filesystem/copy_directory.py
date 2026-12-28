import os
import secrets
import stat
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
        staging_name: str = staging.name
        staging_fd: int | None = None
        source_fd: int | None = None
        destination_parent_fd: int | None = None
        try:
            destination_parent_fd = self._open_relative_directory(
                path=destination.parent
            )
            staging_fd = os.open(
                staging_name,
                os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                dir_fd=destination_parent_fd,
            )
            source_fd = self._open_relative_directory(source)
            self._copy_directory_descriptors(source_fd, staging_fd)

            destination_name = destination.name
            try:
                destination_stat = os.stat(
                    destination_name,
                    dir_fd=destination_parent_fd,
                    follow_symlinks=False,
                )
            except FileNotFoundError:
                destination_stat = None

            if destination_stat is not None:
                if stat.S_ISLNK(destination_stat.st_mode):
                    raise ValueError("Destination must not be a symlink")
                if not stat.S_ISDIR(destination_stat.st_mode):
                    raise NotADirectoryError(
                        f"Destination is not a directory: {destination}"
                    )
                self._remove_directory_descriptor(
                    directory_name=destination_name,
                    parent_fd=destination_parent_fd,
                )

            os.rename(
                staging_name,
                destination_name,
                src_dir_fd=destination_parent_fd,
                dst_dir_fd=destination_parent_fd,
            )
            staging_name = ""
        except Exception:
            if staging_name:
                try:
                    if destination_parent_fd is not None:
                        self._remove_directory_descriptor(
                            directory_name=staging_name,
                            parent_fd=destination_parent_fd,
                        )
                except FileNotFoundError, NotADirectoryError, ValueError:
                    pass
            raise
        finally:
            if destination_parent_fd is not None:
                os.close(destination_parent_fd)
            if source_fd is not None:
                os.close(source_fd)
            if staging_fd is not None:
                os.close(staging_fd)

    def _copy_directory_descriptors(self, source_fd: int, destination_fd: int) -> None:
        for name in os.listdir(source_fd):
            source_stat = os.stat(
                name,
                dir_fd=source_fd,
                follow_symlinks=False,
            )
            if stat.S_ISLNK(source_stat.st_mode):
                raise ValueError(f"Source contains a symlink: {name}")

            if stat.S_ISDIR(source_stat.st_mode):
                source_child_fd: int = os.open(
                    name,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=source_fd,
                )
                try:
                    source_child_stat = os.fstat(source_child_fd)
                    if (
                        source_child_stat.st_dev != source_stat.st_dev
                        or source_child_stat.st_ino != source_stat.st_ino
                    ):
                        raise ValueError("Source directory changed during copy")

                    os.mkdir(path=name, mode=0o700, dir_fd=destination_fd)
                    destination_child_fd: int = os.open(
                        name,
                        os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                        dir_fd=destination_fd,
                    )
                    try:
                        self._copy_directory_descriptors(
                            source_fd=source_child_fd,
                            destination_fd=destination_child_fd,
                        )
                    finally:
                        os.close(destination_child_fd)
                finally:
                    os.close(source_child_fd)
                continue

            if not stat.S_ISREG(source_stat.st_mode):
                raise ValueError(f"Source contains an unsupported entry: {name}")

            source_file_fd: int = os.open(
                name,
                os.O_RDONLY | os.O_NOFOLLOW,
                dir_fd=source_fd,
            )
            try:
                source_file_stat = os.fstat(source_file_fd)
                if (
                    source_file_stat.st_dev != source_stat.st_dev
                    or source_file_stat.st_ino != source_stat.st_ino
                ):
                    raise ValueError("Source file changed during copy")

                destination_file_fd: int = os.open(
                    name,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    mode=stat.S_IMODE(source_file_stat.st_mode),
                    dir_fd=destination_fd,
                )
                try:
                    with (
                        os.fdopen(source_file_fd, "rb", closefd=False) as source_file,
                        os.fdopen(
                            destination_file_fd,
                            "wb",
                            closefd=False,
                        ) as destination_file,
                    ):
                        while chunk := source_file.read(1024 * 1024):
                            destination_file.write(chunk)
                finally:
                    os.close(destination_file_fd)
            finally:
                os.close(source_file_fd)

    def _open_relative_directory(self, path: Path) -> int:
        relative_path: Path = path.relative_to(self.allowed_root)
        root_fd = os.open(
            self.allowed_root,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
        )
        current_fd: int = root_fd
        completed: bool = False
        try:
            for part in relative_path.parts:
                next_fd: int = os.open(
                    part,
                    os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                    dir_fd=current_fd,
                )
                if current_fd != root_fd:
                    os.close(current_fd)
                current_fd: int = next_fd
            if current_fd == root_fd:
                result_fd: int = os.dup(root_fd)
            else:
                result_fd: int = current_fd
            completed = True
            return result_fd
        finally:
            os.close(root_fd)
            if not completed and current_fd != root_fd:
                os.close(current_fd)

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

    def _remove_directory_descriptor(
        self,
        directory_name: str,
        parent_fd: int,
    ) -> None:
        directory_stat = os.stat(
            directory_name,
            dir_fd=parent_fd,
            follow_symlinks=False,
        )
        if stat.S_ISLNK(directory_stat.st_mode):
            raise ValueError("Destination must not be a symlink")
        if not stat.S_ISDIR(directory_stat.st_mode):
            raise NotADirectoryError(
                f"Destination is not a directory: {directory_name}"
            )

        directory_fd: int = os.open(
            directory_name,
            os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
            dir_fd=parent_fd,
        )
        try:
            directory_stat_after_open = os.fstat(directory_fd)
            if (
                directory_stat_after_open.st_dev != directory_stat.st_dev
                or directory_stat_after_open.st_ino != directory_stat.st_ino
            ):
                raise ValueError("Destination directory changed during removal")

            for name in os.listdir(directory_fd):
                entry_stat = os.stat(
                    name,
                    dir_fd=directory_fd,
                    follow_symlinks=False,
                )
                if stat.S_ISDIR(entry_stat.st_mode) and not stat.S_ISLNK(
                    entry_stat.st_mode
                ):
                    self._remove_directory_descriptor(name, directory_fd)
                else:
                    os.unlink(name, dir_fd=directory_fd)
        finally:
            os.close(directory_fd)

        os.rmdir(directory_name, dir_fd=parent_fd)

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
