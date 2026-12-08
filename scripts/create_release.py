"""Create a clean source release zip.

The release is built by walking an allowlist of source directories and root
files, skipping caches, secrets, databases and build output. It fails loudly if
a required file is missing or if any file in the archive is empty.
"""

import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ROOT_FILES = (
    ".env.example",
    ".editorconfig",
    ".gitattributes",
    ".gitignore",
    "Dockerfile",
    "docker-compose.yml",
    "LICENSE",
    "README.md",
    "docs/campaign-dashboard.png",
    "requirements.txt",
    "requirements-dev.txt",
)

SOURCE_DIRS = (
    ".github",
    "backend",
    "docs",
    "evals",
    "frontend/public",
    "frontend/src",
    "scripts",
    "tests",
)

FRONTEND_FILES = (
    "frontend/.env.example",
    "frontend/index.html",
    "frontend/package.json",
    "frontend/package-lock.json",
    "frontend/vite.config.js",
)

REQUIRED_FILES = (
    "README.md",
    "requirements.txt",
    "backend/main.py",
    "backend/__init__.py",
    "frontend/package.json",
    "frontend/src/App.jsx",
    "tests/test_neuromarket.py",
)

BANNED_PARTS = {
    ".env",
    ".git",
    ".pytest_cache",
    ".mypy_cache",
    ".cache",
    ".aws",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "build",
    "chroma_db",
    "data",
    "dist",
    "node_modules",
    "venv",
    "vector_store",
    "vector_stores",
}
BANNED_SUFFIXES = {
    ".db", ".sqlite", ".sqlite3", ".pyc", ".zip", ".log",
    ".pem", ".key", ".pfx", ".p12", ".bin", ".pkl", ".pickle",
}


def is_allowed(relative: Path) -> bool:
    if any(part.lower() in BANNED_PARTS for part in relative.parts):
        return False
    name = relative.name.lower()
    if name.startswith(".env") and name != ".env.example":
        return False
    if name.startswith(("credential", "service-account", "service_account")) or name in {"secrets", "secrets.json"}:
        return False
    if name.endswith(("-wal", "-shm", "-journal")):
        return False
    return relative.suffix.lower() not in BANNED_SUFFIXES


def collect_files() -> list[Path]:
    files: list[Path] = []
    for name in (*ROOT_FILES, *FRONTEND_FILES):
        path = ROOT / name
        if path.is_file():
            files.append(Path(name))
    for directory in SOURCE_DIRS:
        base = ROOT / directory
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            relative = path.relative_to(ROOT)
            if path.is_file() and not path.is_symlink() and is_allowed(relative):
                files.append(relative)
    return sorted(set(files), key=lambda item: item.as_posix())


def build_release(output: Path) -> None:
    missing = [name for name in REQUIRED_FILES if not (ROOT / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Required release files are missing: {missing}")

    files = collect_files()
    empty = [path.as_posix() for path in files if (ROOT / path).stat().st_size == 0]
    if empty:
        raise ValueError(f"Refusing to release empty files: {empty}")

    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for relative in files:
            archive.write(ROOT / relative, relative.as_posix())

    with zipfile.ZipFile(output) as archive:
        for name in archive.namelist():
            path = Path(name)
            if not is_allowed(path):
                raise ValueError(f"Release contains a prohibited path: {name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create a clean source release")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "neuromarket-release.zip",
        help="Output zip path",
    )
    args = parser.parse_args()
    target = args.output.resolve()
    build_release(target)
    print(f"Created {target} ({target.stat().st_size} bytes)")
