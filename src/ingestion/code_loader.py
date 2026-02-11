"""
Code Loader Module for ALP - "Universal Input" Upgrade
Version: 1.0
Description: Loads and processes code files for ingestion into the knowledge base.

Supports:
- Python (.py)
- JavaScript (.js)
- TypeScript (.ts)
- Java (.java)
- Markdown documentation (.md)

Principles:
- Data Sovereignty: All processing is local/offline
- Smart Extraction: Extracts docstrings and comments (not raw code) for cleaner RAG
- Universal Input: Treats every file in a repo as a "Document"

Example:
    >>> loader = CodeLoader(config, logger)
    >>> content = loader.load_file("src/auth.py")
    >>> print(f"Extracted {len(content)} characters")
"""

import logging
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple


@dataclass
class CodeFileResult:
    """Result of loading a code file."""

    success: bool
    file_path: str
    content: str
    content_type: str  # 'docstrings', 'comments', 'full', 'readme'
    line_count: int
    error_message: Optional[str] = None


class CodeLoader:
    """
    Loads and processes code files for ingestion.

    This loader follows the "Universal Input" vision by treating code repositories
    as documents that can be searched and queried.

    Smart Extraction Strategy:
    - README.md: Full content (documentation is valuable)
    - Code files (.py, .js, etc.): Docstrings and comments only
    - This avoids noise from implementation details while preserving intent

    Attributes:
        config: Configuration dictionary
        logger: Logger instance
        include_code_body: Whether to include full code (default: False)
        ignored_directories: Set of directories to skip
        supported_extensions: Set of file extensions to process

    Example:
        >>> loader = CodeLoader(config, logger)
        >>>
        >>> # Load single file
        >>> result = loader.load_file("src/utils.py")
        >>>
        >>> # Load entire repository
        >>> files = loader.load_repository("/path/to/repo")
    """

    # File extensions we can process
    SUPPORTED_EXTENSIONS: Set[str] = {".py", ".js", ".ts", ".java", ".md"}

    # Directories to always ignore
    DEFAULT_IGNORED_DIRS: Set[str] = {
        ".git",
        "__pycache__",
        "venv",
        ".venv",
        "node_modules",
        ".idea",
        ".vscode",
        "dist",
        "build",
        ".pytest_cache",
        ".mypy_cache",
        ".tox",
        "egg-info",
        ".eggs",
    }

    def __init__(self, config: Dict[str, Any], logger: logging.Logger):
        """
        Initialize the code loader.

        Args:
            config: Configuration dictionary with code_loader settings
            logger: Logger instance for logging
        """
        self.config = config
        self.logger = logger

        # Load configuration
        code_config = config.get("code_loader", {})
        self.include_code_body = code_config.get("include_code_body", False)

        # Merge user-specified ignored directories with defaults
        user_ignored = set(code_config.get("ignored_directories", []))
        self.ignored_directories = self.DEFAULT_IGNORED_DIRS | user_ignored

        # Supported extensions (could be configurable in future)
        self.supported_extensions = self.SUPPORTED_EXTENSIONS

        self.logger.info(
            f"CodeLoader initialized: include_code_body={self.include_code_body}, "
            f"ignored_dirs={len(self.ignored_directories)}"
        )

    def load_file(self, file_path: str) -> CodeFileResult:
        """
        Load and process a single code file.

        Extracts content based on file type:
        - .md files: Full content (README, documentation)
        - Code files: Docstrings and comments (or full code if configured)

        Args:
            file_path: Path to the code file

        Returns:
            CodeFileResult with extracted content and metadata

        Example:
            >>> result = loader.load_file("src/auth.py")
            >>> if result.success:
            ...     print(f"Loaded {result.line_count} lines")
        """
        if not os.path.exists(file_path):
            return CodeFileResult(
                success=False,
                file_path=file_path,
                content="",
                content_type="error",
                line_count=0,
                error_message="File does not exist",
            )

        if not os.path.isfile(file_path):
            return CodeFileResult(
                success=False,
                file_path=file_path,
                content="",
                content_type="error",
                line_count=0,
                error_message="Path is not a file",
            )

        # Check extension
        ext = os.path.splitext(file_path)[1].lower()
        if ext not in self.supported_extensions:
            return CodeFileResult(
                success=False,
                file_path=file_path,
                content="",
                content_type="error",
                line_count=0,
                error_message=f"Unsupported file extension: {ext}",
            )

        try:
            # Read file content
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                raw_content = f.read()

            if not raw_content.strip():
                return CodeFileResult(
                    success=False,
                    file_path=file_path,
                    content="",
                    content_type="empty",
                    line_count=0,
                    error_message="File is empty",
                )

            lines = raw_content.split("\n")
            line_count = len(lines)

            # Process based on file type
            if ext == ".md":
                # Markdown files: use full content (it's documentation)
                content = raw_content
                content_type = "readme"
            elif self.include_code_body:
                # User wants full code
                content = raw_content
                content_type = "full"
            else:
                # Extract only docstrings and comments
                content = self._extract_documentation(raw_content, ext)
                content_type = "docstrings" if content else "full"

                # If no documentation found, fall back to full code
                if not content.strip():
                    content = raw_content
                    content_type = "full"
                    self.logger.debug(
                        f"No docstrings found in {file_path}, using full code"
                    )

            self.logger.debug(
                f"Loaded {file_path}: {line_count} lines, type={content_type}"
            )

            return CodeFileResult(
                success=True,
                file_path=file_path,
                content=content,
                content_type=content_type,
                line_count=line_count,
            )

        except Exception as e:
            error_msg = f"Error reading file: {str(e)}"
            self.logger.error(f"{error_msg}: {file_path}")
            return CodeFileResult(
                success=False,
                file_path=file_path,
                content="",
                content_type="error",
                line_count=0,
                error_message=error_msg,
            )

    def load_repository(
        self, repo_path: str, recursive: bool = True
    ) -> List[CodeFileResult]:
        """
        Load all supported files from a repository directory.

        Walks the directory tree and processes all supported code files,
        skipping ignored directories.

        Args:
            repo_path: Path to the repository root
            recursive: Whether to search subdirectories (default: True)

        Returns:
            List of CodeFileResult objects for successfully loaded files

        Example:
            >>> results = loader.load_repository("/path/to/project")
            >>> successful = [r for r in results if r.success]
            >>> print(f"Loaded {len(successful)} files")
        """
        if not os.path.exists(repo_path):
            self.logger.error(f"Repository path does not exist: {repo_path}")
            return []

        if not os.path.isdir(repo_path):
            self.logger.error(f"Repository path is not a directory: {repo_path}")
            return []

        results = []
        files_processed = 0
        files_skipped = 0

        self.logger.info(f"Scanning repository: {repo_path}")

        if recursive:
            # Walk directory tree
            for root, dirs, files in os.walk(repo_path):
                # Filter out ignored directories (modify dirs in-place)
                dirs[:] = [d for d in dirs if d not in self.ignored_directories]

                for filename in files:
                    ext = os.path.splitext(filename)[1].lower()
                    if ext in self.supported_extensions:
                        file_path = os.path.join(root, filename)
                        result = self.load_file(file_path)
                        results.append(result)

                        if result.success:
                            files_processed += 1
                        else:
                            files_skipped += 1
        else:
            # Only process files in root directory
            for filename in os.listdir(repo_path):
                file_path = os.path.join(repo_path, filename)
                if os.path.isfile(file_path):
                    ext = os.path.splitext(filename)[1].lower()
                    if ext in self.supported_extensions:
                        result = self.load_file(file_path)
                        results.append(result)

                        if result.success:
                            files_processed += 1
                        else:
                            files_skipped += 1

        self.logger.info(
            f"Repository scan complete: {files_processed} files processed, "
            f"{files_skipped} skipped"
        )

        return results

    def _extract_documentation(self, content: str, extension: str) -> str:
        """
        Extract docstrings and comments from code.

        Different strategies for different languages:
        - Python: Triple-quoted strings and # comments
        - JavaScript/TypeScript: /* */ and // comments
        - Java: /* */ and // comments, /** */ Javadoc

        Args:
            content: Raw file content
            extension: File extension to determine language

        Returns:
            Extracted documentation text
        """
        if extension == ".py":
            return self._extract_python_docs(content)
        elif extension in {".js", ".ts", ".java"}:
            return self._extract_c_style_docs(content)
        else:
            # For unknown types, return full content
            return content

    def _extract_python_docs(self, content: str) -> str:
        """Extract Python docstrings and comments."""
        # Match triple-quoted strings (docstrings)
        docstring_pattern = r'"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\''
        docstrings = re.findall(docstring_pattern, content)

        # Match single-line comments
        comment_pattern = r"#.*$"
        comments = re.findall(comment_pattern, content, re.MULTILINE)

        # Combine and clean
        all_docs = docstrings + comments
        cleaned = [self._clean_docstring(d) for d in all_docs]

        return "\n".join(cleaned)

    def _extract_c_style_docs(self, content: str) -> str:
        """Extract C-style documentation (JavaScript, TypeScript, Java)."""
        # Match block comments /* */ (including /** */ Javadoc)
        block_pattern = r"/\*\*[\s\S]*?\*/|/\*[\s\S]*?\*/"
        block_comments = re.findall(block_pattern, content)

        # Match single-line comments
        line_pattern = r"//.*$"
        line_comments = re.findall(line_pattern, content, re.MULTILINE)

        # Combine and clean
        all_docs = block_comments + line_comments
        cleaned = [self._clean_docstring(d) for d in all_docs]

        return "\n".join(cleaned)

    def _clean_docstring(self, docstring: str) -> str:
        """Clean up extracted docstring/comment."""
        # Remove comment markers
        cleaned = docstring.strip()

        # Remove Python triple quotes
        cleaned = re.sub(r'^"""|"""$', "", cleaned)
        cleaned = re.sub(r"^'''|'''$", "", cleaned)

        # Remove C-style comment markers
        cleaned = re.sub(r"^/\*\*|\*/$", "", cleaned)
        cleaned = re.sub(r"^/\*|\*/$", "", cleaned)
        cleaned = re.sub(r"^//", "", cleaned)
        cleaned = re.sub(r"^#", "", cleaned)

        # Remove leading asterisks (Javadoc style)
        lines = cleaned.split("\n")
        cleaned_lines = []
        for line in lines:
            line = re.sub(r"^\s*\*", "", line)
            cleaned_lines.append(line.strip())

        return "\n".join(cleaned_lines).strip()

    def is_code_file(self, file_path: str) -> bool:
        """
        Check if a file is a supported code file.

        Args:
            file_path: Path to check

        Returns:
            True if file extension is supported
        """
        ext = os.path.splitext(file_path)[1].lower()
        return ext in self.supported_extensions

    def get_supported_extensions(self) -> Set[str]:
        """Return set of supported file extensions."""
        return self.supported_extensions.copy()


def create_code_loader(
    config: Dict[str, Any], logger: Optional[logging.Logger] = None
) -> CodeLoader:
    """
    Factory function to create a code loader.

    Args:
        config: Configuration dictionary
        logger: Logger instance (creates default if None)

    Returns:
        Configured CodeLoader instance

    Example:
        >>> from src.utils import load_config, setup_logging_advanced
        >>> config = load_config()
        >>> logger = setup_logging_advanced(config)
        >>> loader = create_code_loader(config, logger)
    """
    if logger is None:
        logger = logging.getLogger(__name__)

    return CodeLoader(config, logger)
