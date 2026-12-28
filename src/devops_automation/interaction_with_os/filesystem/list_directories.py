"""List immediate child directories of a given path."""

from pathlib import Path


class ListDirectories:
    """Class to list immediate child directories of a given path."""

    def list_directories(self, path: Path) -> list[str]:
        """List immediate child directories of the given path.

        Parameters:
        - path: The directory path to list child directories from.

        Returns:
        - A list of strings representing the immediate child directories.
        """

        directory_path: Path = path.resolve()
        if directory_path.exists():
            # Only immediate child directories are included.
            return [str(e) for e in directory_path.iterdir() if e.is_dir()]
        return []
