from pathlib import Path


class RemoveDirectory:
    def remove_directory(self, dir_name: str) -> Path | None:
        cwd: Path = Path.cwd()
        current_dir_path: Path = cwd / f"{dir_name}"

        if not current_dir_path.exists():
            return None

        # Path.rmdir removes empty directories only and raises for non-empty ones.
        current_dir_path.rmdir()
        return cwd
