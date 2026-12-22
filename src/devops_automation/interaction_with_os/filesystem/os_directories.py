import logging
import os
from collections.abc import Callable
from enum import Enum

logger: logging.Logger = logging.getLogger(__name__)


class Action(str, Enum):
    CREATE = "create"
    CHANGE = "change"
    DELETE = "delete"
    RENAME = "rename"


class OsDirectories:
    def __init__(self) -> None:
        self.path_parent_0: Callable[[], str] = os.getcwd
        self.file_path: str = os.path.realpath(__file__)
        self.pr: str = os.path.dirname(self.file_path)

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
        # Check for regular files before attempting rename or removal.
        if os.path.isfile(file_path):
            if action == Action.DELETE:
                logger.info("\nBefore Removal :")
                self.traverse(path=os.path.dirname(file_path))
                os.remove(file_path)
                logger.info("\n\nAfter Removal")
                self.traverse(path=os.path.dirname(file_path))
            elif action == Action.RENAME:
                logger.info("\nBefore Rename :")
                self.traverse(path=os.path.dirname(file_path))
                parent_dir = os.path.dirname(file_path)
                new_path: str = os.path.join(parent_dir, new_name)
                os.rename(file_path, new_path)
                logger.info("\n\nAfter Rename :")
                self.traverse(path=os.path.dirname(file_path))
            else:
                logger.info("Invalid action")
        else:
            logger.info("File does not exist; cannot delete or rename")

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
