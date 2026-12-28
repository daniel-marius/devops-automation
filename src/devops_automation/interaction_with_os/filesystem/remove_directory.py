"""Class for removing directories."""

from pathlib import Path


class RemoveDirectory:
    """Class for removing directories."""

    def remove_directory(self, dir_name: str) -> Path | None:
        """Remove a directory if it exists.

        Parameters:
        - dir_name: The name of the directory to remove.

        Returns:
        - The current working directory if the directory was removed, None if it did not exist.

        Raises:
        - OSError: If the directory is not empty or cannot be removed.
        """

        cwd: Path = Path.cwd()
        current_dir_path: Path = cwd / f"{dir_name}"

        if not current_dir_path.exists():
            return None

        # Path.rmdir removes empty directories only and raises for non-empty ones.
        current_dir_path.rmdir()
        return cwd
