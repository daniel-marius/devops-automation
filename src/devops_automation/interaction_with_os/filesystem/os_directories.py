import logging
import os
from collections.abc import Callable
from enum import Enum
from pathlib import Path

logger: logging.Logger = logging.getLogger(__name__)


class Action(str, Enum):
    CREATE = "create"
    CHANGE = "change"
    DELETE = "delete"
    RENAME = "rename"


class OsDirectories:
    def __init__(self, allowed_root: Path | None = None) -> None:
        root = allowed_root if allowed_root is not None else Path.cwd()
        if root.is_symlink():
            raise ValueError("Allowed root must not be a symlink")
        self.allowed_root = root.resolve(strict=True)
        if not self.allowed_root.is_dir():
            raise NotADirectoryError(
                f"Allowed root is not a directory: {self.allowed_root}"
            )
        self.path_parent_0: Callable[[], str] = os.getcwd
        self.file_path: str = os.path.realpath(__file__)
        self.pr: str = os.path.dirname(self.file_path)

    def _contained_file(self, file_path: str | os.PathLike[str]) -> Path:
        path = Path(file_path)
        if path.is_symlink():
            raise ValueError("File path must not be a symlink")

        resolved = path.resolve(strict=True)
        if not resolved.is_file():
            raise ValueError("Path must be a regular file")

        try:
            resolved.relative_to(self.allowed_root)
        except ValueError as exc:
            raise ValueError(
                f"File path must be inside allowed root: {self.allowed_root}"
            ) from exc
        return resolved

    def create_ch_dir(
        self,
        dir_path: str | os.PathLike[str],
        action: Action = Action.CREATE,
    ) -> None:
        if action == Action.CREATE:
            logger.info("\nBefore creation: ")
            self.traverse(path=os.path.dirname(dir_path))
            if not os.path.exists(dir_path):
                os.mkdir(dir_path)
            logger.info("\nAfter creation: ")
            self.traverse(path=os.path.dirname(dir_path))
        elif action == Action.CHANGE:
            logger.info("\nBefore changing: ")
            logger.info(os.getcwd())
            os.chdir(dir_path)
            logger.info("\nAfter changing: ")
            logger.info(os.getcwd())
        else:
            logger.info("Invalid action")

    def rename_delete_files(
        self,
        file_path: str | os.PathLike[str],
        action: Action = Action.DELETE,
        new_name: str = "rename.txt",
    ) -> None:
        try:
            source = self._contained_file(file_path)
        except FileNotFoundError:
            logger.info("File does not exist; cannot delete or rename")
            return

        if action == Action.DELETE:
            logger.info("\nBefore Removal :")
            self.traverse(path=source.parent)
            os.remove(source)
            logger.info("\n\nAfter Removal")
            self.traverse(path=source.parent)
        elif action == Action.RENAME:
            if Path(new_name).name != new_name or new_name in {"", ".", ".."}:
                raise ValueError("New name must be a plain filename")

            destination = source.parent / new_name
            if destination.is_symlink():
                raise ValueError("Destination must not be a symlink")
            destination = destination.resolve(strict=False)
            try:
                destination.relative_to(self.allowed_root)
            except ValueError as exc:
                raise ValueError(
                    f"Destination must be inside allowed root: {self.allowed_root}"
                ) from exc

            logger.info("\nBefore Rename :")
            self.traverse(path=source.parent)
            os.rename(source, destination)
            logger.info("\n\nAfter Rename :")
            self.traverse(path=source.parent)
        else:
            logger.info("Invalid action")

    def traverse(
        self,
        path: str | os.PathLike[str],
        tr_all: bool = False,
    ) -> None:
        # The default branch recurses manually; os.walk visits files at every depth.
        if not tr_all:
            files: list[str] = os.listdir(path)
            for file in files:
                if os.path.isdir(os.path.join(path, file)):
                    logger.info("Dir: %s", os.path.join(path, file))
                    self.traverse(path=os.path.join(path, file))
                else:
                    logger.info(os.path.join(path, file))
        else:
            for _, _, files in os.walk(path):
                for file in files:
                    logger.info("File %s", file)
