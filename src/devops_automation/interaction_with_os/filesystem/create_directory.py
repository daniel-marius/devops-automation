"""Create a directory in the current working directory if it does not exist."""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class CreateDirectory:
    """Class to create a directory in the current working directory if it does not exist."""

    def create_directory(self, dir_name: str) -> Path:
        """Create a directory with the given name in the current working directory if it does not exist.

        Parameters:
        - dir_name: The name of the directory to create.

        Returns:
        - The current working directory as a Path object.
        """

        cwd: Path = Path.cwd()
        created_directories_dir_path: Path = cwd / f"{dir_name}"

        if not created_directories_dir_path.exists():
            created_directories_dir_path.mkdir(exist_ok=True)
            logger.info("Directory successfully created")

        # Return the working directory, not the newly created child directory.
        return cwd
