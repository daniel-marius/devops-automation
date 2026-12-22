from pathlib import Path


class ListDirectories:
    def list_directories(self, path: Path) -> list[str]:
        directory_path: Path = path.resolve()
        if directory_path.exists():
            # Only immediate child directories are included.
            return [str(e) for e in directory_path.iterdir() if e.is_dir()]
        return []
