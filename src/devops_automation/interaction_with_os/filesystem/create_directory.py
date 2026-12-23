import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class CreateDirectory:
    def create_directory(self, dir_name: str) -> Path:
        cwd: Path = Path.cwd()
        created_directories_dir_path: Path = cwd / f"{dir_name}"

        if not created_directories_dir_path.exists():
            created_directories_dir_path.mkdir(exist_ok=True)
            logger.info("Directory successfully created")

        # Return the working directory, not the newly created child directory.
        return cwd
