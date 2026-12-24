from pathlib import PurePosixPath

IGNORED_DIRECTORIES = {
    "node_modules",
    ".git",
    ".next",
    "dist",
    "build",
    "__pycache__",
    ".venv",
    "venv",
    "coverage",
}

IGNORED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico",
    ".mp4", ".mp3", ".wav",
    ".pdf", ".zip", ".tar", ".gz",
    ".exe", ".dll", ".so", ".dylib",
    ".pyc",
    ".woff", ".woff2", ".ttf", ".otf",
}

IGNORED_FILES = {
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
}

def filter_repository_files(tree:list[dict],max_file_size:int=500_000)->list[dict]:
    filtered_files = []

    for item in tree:
        if item.get("type") != "blob":
            continue

        path = PurePosixPath(item["path"])

        if item.get("mode") == "120000":
            continue

        if any(part in IGNORED_DIRECTORIES for part in path.parts):
            continue

        if path.suffix.lower() in IGNORED_EXTENSIONS:
            continue

        if path.name.lower() in IGNORED_FILES:
            continue

        size = item.get("size")

        if size is not None and size > max_file_size:
            continue

        filtered_files.append(item)

    return filtered_files