"""Prepare QuantMind project files for GitHub upload."""
import fnmatch
import json
import os
from pathlib import Path

ROOT = Path("z:/data/home/achess/app/ai/trae/stock")
BATCH_SIZE = 40
OUTPUT_DIR = ROOT / ".upload_batches"

GITIGNORE_PATTERNS = [
    "__pycache__/",
    ".upload_batches/",
    "prepare_upload_batches.py",
    "*.py[cod]",
    "*$py.class",
    "*.so",
    ".Python",
    "build/",
    "develop-eggs/",
    "dist/",
    "downloads/",
    "eggs/",
    ".eggs/",
    "lib/",
    "lib64/",
    "parts/",
    "sdist/",
    "var/",
    "wheels/",
    "*.egg-info/",
    ".installed.cfg",
    "*.egg",
    ".venv/",
    "venv/",
    "env/",
    "ENV/",
    "env.bak/",
    "venv.bak/",
    ".pytest_cache/",
    ".coverage",
    "htmlcov/",
    ".tox/",
    ".mypy_cache/",
    ".dmypy.json",
    "dmypy.json",
    "node_modules/",
    "frontend/dist/",
    "logs/",
    "*.log",
    "backups/",
    ".env",
    ".env.local",
    ".env.*.local",
    "backend/.env",
    "worker/.env",
    ".idea/",
    ".vscode/",
    "*.swp",
    "docker-compose.override.yml",
    "test_output.txt",
    ".DS_Store",
    "Thumbs.db",
]


def is_excluded(rel_path: str) -> bool:
    """Check if a relative path matches any gitignore pattern."""
    rel_posix = rel_path.replace("\\", "/")
    parts = rel_posix.split("/")

    for pattern in GITIGNORE_PATTERNS:
        # Directory patterns: exclude if any path component matches
        if pattern.endswith("/"):
            dir_name = pattern[:-1]
            if dir_name in parts:
                return True
            # Also handle patterns like frontend/dist/
            prefix = dir_name + "/"
            if rel_posix.startswith(prefix) or "/" + prefix in "/" + rel_posix:
                return True
            continue

        # Exact match or basename match for file patterns
        if pattern == rel_posix:
            return True
        if "/" not in pattern and fnmatch.fnmatch(parts[-1], pattern):
            return True
        if fnmatch.fnmatch(rel_posix, pattern):
            return True

    return False


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)
    files_to_upload = []
    skipped_files = []

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        rel_path = path.relative_to(ROOT).as_posix()
        if is_excluded(rel_path):
            skipped_files.append(rel_path)
            continue
        try:
            content = path.read_bytes().decode("utf-8", errors="replace")
        except Exception as e:
            skipped_files.append(f"{rel_path} (read error: {e})")
            continue
        files_to_upload.append({"path": rel_path, "content": content})

    # Write batches
    batch_paths = []
    for i in range(0, len(files_to_upload), BATCH_SIZE):
        batch = files_to_upload[i : i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        batch_file = OUTPUT_DIR / f"batch_{batch_num:03d}.json"
        batch_file.write_text(json.dumps(batch, ensure_ascii=False), encoding="utf-8")
        batch_paths.append(str(batch_file))

    summary = {
        "total_files": len(files_to_upload),
        "batches": len(batch_paths),
        "batch_files": batch_paths,
        "skipped_files": skipped_files,
    }
    summary_file = OUTPUT_DIR / "summary.json"
    summary_file.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Total files to upload: {len(files_to_upload)}")
    print(f"Number of batches: {len(batch_paths)}")
    print(f"Skipped files: {len(skipped_files)}")
    print(f"Summary saved to: {summary_file}")


if __name__ == "__main__":
    main()
