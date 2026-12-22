import os
import shutil
import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class FileSystemsOps:

    @staticmethod
    def create_directories(path: Path) -> None:
        try:
            path.mkdir(exist_ok=True)
            print(f"Created {path}: {path.exists()}")
        finally:
            if path.exists():
                path.rmdir()

        nested = Path("parent/child/grandchild")
        nested.mkdir(parents=True, exist_ok=True)
        print(f"Created nested path {nested}: {nested.exists()}")

        shutil.rmtree("parent")

    @staticmethod
    def list_directory_contents(path: Path) -> None:
        print(f"--- os.listdir(\"{path}\") ---")
        for name in os.listdir(path):
            print(name)

        print(f"--- Path(\"{path}\").iterdir() ---")
        for entry in path.iterdir():
            print(entry)

        shutil.rmtree(path)