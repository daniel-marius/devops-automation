import shutil
from pathlib import Path


class CopyDirectory:
    def copy_directory(self, src: Path, dst: Path) -> None:
        # Remove stale destination contents before creating a fresh copy.
        if dst.exists():
            shutil.rmtree(dst)

        shutil.copytree(src, dst)
