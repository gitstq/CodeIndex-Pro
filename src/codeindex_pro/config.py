"""
Configuration management for CodeIndex-Pro
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional, Any


class Config:
    """Configuration manager for CodeIndex-Pro"""

    DEFAULT_CONFIG = {
        # Indexing settings
        "index_dir": ".codeindex",
        "cache_dir": ".codeindex/cache",
        "max_file_size_mb": 5,
        "exclude_patterns": [
            "node_modules", "__pycache__", ".git", ".svn", ".hg",
            "*.min.js", "*.min.css", "*.map", "dist", "build",
            ".venv", "venv", ".env", "env",
            "*.pyc", "*.pyo", "*.pyd", "*.so", "*.dll", "*.dylib",
            "*.exe", "*.bin", "*.obj", "*.o",
            "*.jpg", "*.jpeg", "*.png", "*.gif", "*.ico", "*.svg",
            "*.mp4", "*.mp3", "*.avi", "*.mov",
            "*.zip", "*.tar", "*.gz", "*.rar", "*.7z",
            "*.pdf", "*.doc", "*.docx", "*.xls", "*.xlsx",
        ],
        "include_patterns": [
            "*.py", "*.js", "*.ts", "*.jsx", "*.tsx",
            "*.java", "*.kt", "*.scala",
            "*.go", "*.rs", "*.c", "*.cpp", "*.h", "*.hpp",
            "*.rb", "*.php", "*.swift", "*.m", "*.mm",
            "*.html", "*.htm", "*.css", "*.scss", "*.sass", "*.less",
            "*.json", "*.yaml", "*.yml", "*.toml", "*.ini", "*.cfg",
            "*.md", "*.rst", "*.txt",
            "*.sql", "*.sh", "*.bash", "*.zsh", "*.fish",
            "Dockerfile", "Makefile", "CMakeLists.txt",
        ],

        # Knowledge graph settings
        "max_depth": 3,
        "min_importance_score": 0.3,
        "enable_semantic_search": True,
        "semantic_chunk_size": 1000,
        "semantic_chunk_overlap": 200,

        # Query settings
        "max_results": 10,
        "context_window_size": 4000,
        "enable_fuzzy_matching": True,

        # AI Assistant compatibility
        "supported_assistants": [
            "claude-code",
            "cursor",
            "windsurf",
            "copilot",
            "codex",
            "openclaw",
            "generic",
        ],

        # Performance settings
        "parallel_workers": 4,
        "batch_size": 100,
        "enable_incremental_indexing": True,
        "file_hash_algorithm": "xxhash",

        # Output settings
        "output_format": "json",
        "pretty_print": True,
        "include_source_snippets": True,
        "max_snippet_lines": 50,
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration

        Args:
            config_path: Path to custom config file (JSON)
        """
        self.config = self.DEFAULT_CONFIG.copy()
        self.config_path = config_path or self._find_config_file()

        if self.config_path and os.path.exists(self.config_path):
            self._load_config()

    def _find_config_file(self) -> Optional[str]:
        """Find configuration file in standard locations"""
        possible_paths = [
            os.path.expanduser("~/.codeindex/config.json"),
            ".codeindex.json",
            "codeindex.config.json",
        ]

        for path in possible_paths:
            if os.path.exists(path):
                return path

        return None

    def _load_config(self):
        """Load configuration from file"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                self.config.update(user_config)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Failed to load config from {self.config_path}: {e}")

    def save(self, path: Optional[str] = None):
        """
        Save configuration to file

        Args:
            path: Path to save config (defaults to current config_path)
        """
        save_path = path or self.config_path or ".codeindex.json"

        # Ensure directory exists
        os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)

        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        return self.config.get(key, default)

    def set(self, key: str, value: Any):
        """Set configuration value"""
        self.config[key] = value

    def get_index_dir(self, project_path: str) -> Path:
        """Get index directory for a project"""
        return Path(project_path) / self.config["index_dir"]

    def get_cache_dir(self, project_path: str) -> Path:
        """Get cache directory for a project"""
        return Path(project_path) / self.config["cache_dir"]

    def should_include_file(self, file_path: str) -> bool:
        """
        Check if a file should be included in indexing

        Args:
            file_path: Path to the file

        Returns:
            True if file should be included
        """
        from fnmatch import fnmatch

        basename = os.path.basename(file_path)

        # Check exclude patterns first
        for pattern in self.config["exclude_patterns"]:
            if fnmatch(file_path, pattern) or fnmatch(basename, pattern):
                return False

        # Check include patterns
        for pattern in self.config["include_patterns"]:
            if fnmatch(file_path, pattern) or fnmatch(basename, pattern):
                return True

        return False

    def get_file_max_size(self) -> int:
        """Get maximum file size in bytes"""
        return self.config["max_file_size_mb"] * 1024 * 1024