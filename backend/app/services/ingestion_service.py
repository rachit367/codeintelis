"""Code Ingestion Service — ZIP extraction, language/framework detection, dependency parsing."""

import io
import os
import zipfile
import logging
from collections import Counter
from typing import Any

from app.core.exceptions import IngestionError

logger = logging.getLogger("codeintelis")

EXTENSION_TO_LANGUAGE: dict[str, str] = {
    ".py": "Python", ".pyw": "Python",
    ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript",
    ".jsx": "JavaScript (React)",
    ".java": "Java",
    ".cs": "C#",
    ".cpp": "C++", ".cc": "C++", ".cxx": "C++", ".h": "C/C++ Header", ".hpp": "C++ Header",
    ".c": "C",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".php": "PHP",
    ".swift": "Swift",
    ".kt": "Kotlin", ".kts": "Kotlin",
    ".scala": "Scala",
    ".r": "R", ".R": "R",
    ".sql": "SQL",
    ".html": "HTML", ".htm": "HTML",
    ".css": "CSS", ".scss": "SCSS", ".sass": "SASS", ".less": "LESS",
    ".xml": "XML",
    ".json": "JSON",
    ".yaml": "YAML", ".yml": "YAML",
    ".md": "Markdown",
    ".sh": "Shell", ".bash": "Shell",
    ".ps1": "PowerShell",
    ".dockerfile": "Docker", ".Dockerfile": "Docker",
}

FRAMEWORK_MARKERS: dict[str, list[dict[str, str]]] = {
    "Django": [
        {"file": "settings.py", "content": "INSTALLED_APPS"},
        {"file": "manage.py", "content": "django"},
    ],
    "Flask": [
        {"file": "*.py", "content": "from flask"},
    ],
    "FastAPI": [
        {"file": "*.py", "content": "from fastapi"},
    ],
    "Express.js": [
        {"file": "*.js", "content": "require('express')"},
        {"file": "*.ts", "content": "from 'express'"},
    ],
    "React": [
        {"file": "package.json", "content": '"react"'},
    ],
    "Angular": [
        {"file": "angular.json", "content": ""},
        {"file": "package.json", "content": '"@angular/core"'},
    ],
    "Vue.js": [
        {"file": "package.json", "content": '"vue"'},
    ],
    "Spring Boot": [
        {"file": "pom.xml", "content": "spring-boot"},
        {"file": "*.java", "content": "@SpringBootApplication"},
    ],
    ".NET / ASP.NET": [
        {"file": "*.csproj", "content": "Microsoft.AspNetCore"},
        {"file": "*.cs", "content": "Microsoft.AspNetCore"},
    ],
    "Ruby on Rails": [
        {"file": "Gemfile", "content": "rails"},
    ],
    "Laravel": [
        {"file": "composer.json", "content": "laravel"},
    ],
    "Next.js": [
        {"file": "package.json", "content": '"next"'},
        {"file": "next.config.js", "content": ""},
    ],
}

ENTRY_POINT_PATTERNS = [
    "main.py", "__main__.py", "app.py", "wsgi.py", "asgi.py",
    "manage.py", "server.py", "index.py",
    "index.js", "index.ts", "server.js", "server.ts", "app.js", "app.ts",
    "Main.java", "Application.java",
    "Program.cs", "Startup.cs",
    "main.go",
    "main.rs",
    "Dockerfile", "docker-compose.yml",
]

DEPENDENCY_FILES = [
    "requirements.txt", "Pipfile", "pyproject.toml", "setup.py", "setup.cfg",
    "package.json", "yarn.lock", "pnpm-lock.yaml",
    "pom.xml", "build.gradle", "build.gradle.kts",
    "Gemfile",
    "composer.json",
    "go.mod", "go.sum",
    "Cargo.toml",
    "*.csproj", "*.sln",
]

SKIP_DIRS = {
    "__pycache__", "node_modules", ".git", ".svn", ".hg",
    "venv", ".venv", "env", ".env",
    "dist", "build", "target", "bin", "obj",
    ".idea", ".vscode", ".vs",
    "vendor", "Pods",
}
SKIP_EXTENSIONS = {
    ".pyc", ".pyo", ".class", ".o", ".so", ".dll", ".exe",
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".svg",
    ".woff", ".woff2", ".ttf", ".eot",
    ".mp3", ".mp4", ".wav", ".avi",
    ".zip", ".tar", ".gz", ".rar",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".sqlite", ".db",
}
MAX_FILE_SIZE_BYTES = 1_000_000
MAX_TOTAL_UNCOMPRESSED_BYTES = 500_000_000
MAX_FILE_COUNT = 5_000
ZIP_BOMB_RATIO = 50


class IngestionService:
    """Handles ZIP extraction and codebase metadata detection."""

    async def quick_scan(self, zip_bytes: bytes) -> dict[str, Any]:
        """Perform a fast scan of the ZIP to extract metadata without full AI analysis."""
        try:
            return self._scan_zip(zip_bytes)
        except zipfile.BadZipFile:
            raise IngestionError("Invalid or corrupted ZIP file")
        except Exception as e:
            raise IngestionError(f"Failed to scan ZIP: {str(e)}")

    def _scan_zip(self, zip_bytes: bytes) -> dict[str, Any]:
        """Synchronous ZIP scanning."""
        buf = io.BytesIO(zip_bytes)

        with zipfile.ZipFile(buf, "r") as zf:
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            compressed_size = len(zip_bytes)
            if compressed_size > 0 and total_uncompressed / compressed_size > ZIP_BOMB_RATIO:
                raise IngestionError(
                    "Suspicious compression ratio detected (possible zip bomb)"
                )
            if total_uncompressed > MAX_TOTAL_UNCOMPRESSED_BYTES:
                raise IngestionError(
                    f"ZIP uncompressed size exceeds {MAX_TOTAL_UNCOMPRESSED_BYTES // (1024*1024)}MB limit"
                )

            language_counter: Counter = Counter()
            frameworks_detected: list[str] = []
            entry_points: list[str] = []
            dependency_files: dict[str, str] = {}
            file_tree: dict[str, Any] = {"name": "/", "type": "directory", "children": []}
            file_count = 0
            all_file_contents: dict[str, str] = {}

            for info in zf.infolist():
                if info.is_dir():
                    continue

                if (info.external_attr >> 16) & 0o120000 == 0o120000:
                    logger.warning(f"Skipping symlink: {info.filename}")
                    continue

                if file_count >= MAX_FILE_COUNT:
                    logger.warning(f"File count limit reached ({MAX_FILE_COUNT})")
                    break

                normalized = info.filename.replace("\\", "/")
                from pathlib import PurePosixPath
                resolved = PurePosixPath(normalized)
                if ".." in resolved.parts or resolved.is_absolute():
                    logger.warning(f"Skipping path traversal attempt: {info.filename}")
                    continue

                parts = list(resolved.parts)
                if any(p in SKIP_DIRS for p in parts):
                    continue

                _, ext = os.path.splitext(info.filename.lower())
                if ext in SKIP_EXTENSIONS:
                    continue

                if info.file_size > MAX_FILE_SIZE_BYTES:
                    continue

                if ext in EXTENSION_TO_LANGUAGE:
                    language_counter[EXTENSION_TO_LANGUAGE[ext]] += 1
                    file_count += 1

                self._add_to_file_tree(file_tree, normalized, info.file_size)

                try:
                    content = zf.read(info.filename).decode("utf-8", errors="ignore")
                    basename = os.path.basename(info.filename)
                    all_file_contents[normalized] = content

                    if basename in ENTRY_POINT_PATTERNS:
                        entry_points.append(normalized)

                    if basename in DEPENDENCY_FILES:
                        dependency_files[basename] = content

                except Exception:
                    pass

            for framework, markers in FRAMEWORK_MARKERS.items():
                for marker in markers:
                    for filepath, content in all_file_contents.items():
                        basename = os.path.basename(filepath)
                        if marker["file"] == basename or (
                            marker["file"].startswith("*")
                            and filepath.endswith(marker["file"][1:])
                        ):
                            if not marker["content"] or marker["content"] in content:
                                if framework not in frameworks_detected:
                                    frameworks_detected.append(framework)
                                break

            dependency_summary = self._parse_dependencies(dependency_files)

            return {
                "languages": dict(language_counter.most_common()),
                "frameworks": {"detected": frameworks_detected},
                "entry_points": entry_points,
                "dependency_summary": dependency_summary,
                "file_tree": file_tree,
                "file_count": file_count,
            }

    def _add_to_file_tree(
        self, tree: dict, filepath: str, size: int
    ) -> None:
        """Build a nested dict file tree from a flat path."""
        parts = filepath.replace("\\", "/").split("/")
        current = tree

        for i, part in enumerate(parts):
            is_file = i == len(parts) - 1
            found = False
            for child in current.get("children", []):
                if child["name"] == part:
                    current = child
                    found = True
                    break

            if not found:
                node = {
                    "name": part,
                    "type": "file" if is_file else "directory",
                }
                if is_file:
                    node["size"] = size
                else:
                    node["children"] = []
                current.setdefault("children", []).append(node)
                current = node

    def _parse_dependencies(self, dep_files: dict[str, str]) -> dict:
        """Parse dependency files into a summary."""
        summary: dict[str, Any] = {}

        if "requirements.txt" in dep_files:
            deps = []
            for line in dep_files["requirements.txt"].splitlines():
                line = line.strip()
                if line and not line.startswith("#") and not line.startswith("-"):
                    deps.append(line.split("==")[0].split(">=")[0].split("<=")[0].strip())
            summary["python"] = deps

        if "package.json" in dep_files:
            import json
            try:
                pkg = json.loads(dep_files["package.json"])
                summary["node_dependencies"] = list(
                    pkg.get("dependencies", {}).keys()
                )
                summary["node_dev_dependencies"] = list(
                    pkg.get("devDependencies", {}).keys()
                )
            except json.JSONDecodeError:
                pass

        if "pom.xml" in dep_files:
            import re
            artifacts = re.findall(
                r"<artifactId>(.*?)</artifactId>", dep_files["pom.xml"]
            )
            summary["java_maven"] = artifacts

        if "go.mod" in dep_files:
            deps = []
            for line in dep_files["go.mod"].splitlines():
                line = line.strip()
                if line and not line.startswith("module") and not line.startswith("go "):
                    if line != "require (" and line != ")":
                        deps.append(line.split(" ")[0])
            summary["go"] = deps

        return summary

    def extract_files_for_analysis(
        self, zip_bytes: bytes
    ) -> list[dict[str, str]]:
        """Extract all analyzable source files from the ZIP.

        Returns a list of dicts: {path, content, language, size}.
        """
        buf = io.BytesIO(zip_bytes)
        files = []

        with zipfile.ZipFile(buf, "r") as zf:
            extracted_count = 0
            for info in zf.infolist():
                if info.is_dir():
                    continue

                if (info.external_attr >> 16) & 0o120000 == 0o120000:
                    continue

                if extracted_count >= MAX_FILE_COUNT:
                    break

                normalized = info.filename.replace("\\", "/")
                from pathlib import PurePosixPath
                resolved = PurePosixPath(normalized)
                if ".." in resolved.parts or resolved.is_absolute():
                    continue

                parts = list(resolved.parts)
                if any(p in SKIP_DIRS for p in parts):
                    continue

                _, ext = os.path.splitext(info.filename.lower())
                if ext in SKIP_EXTENSIONS:
                    continue

                if info.file_size > MAX_FILE_SIZE_BYTES:
                    continue

                language = EXTENSION_TO_LANGUAGE.get(ext)
                if not language:
                    continue

                try:
                    content = zf.read(info.filename).decode("utf-8", errors="ignore")
                    files.append({
                        "path": str(resolved),
                        "content": content,
                        "language": language,
                        "size": info.file_size,
                    })
                    extracted_count += 1
                except Exception:
                    pass

        return files
