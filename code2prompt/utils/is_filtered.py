"""
This module contains utility functions for filtering files based on include and exclude patterns.
"""

from fnmatch import fnmatchcase
from pathlib import Path
from typing import Optional


def is_filtered(
    file_path: Path,
    include_pattern: str = "",
    exclude_pattern: str = "",
    case_sensitive: bool = False,
    root_path: Optional[Path] = None,
) -> bool:
    """
    Determine if a file should be filtered based on include and exclude patterns.

    Parameters:
    - file_path (Path): Path to the file to check
    - include_pattern (str): Comma-separated list of patterns to include files
    - exclude_pattern (str): Comma-separated list of patterns to exclude files
    - case_sensitive (bool): Whether to perform case-sensitive pattern matching
    - root_path (Path): Base directory for relative path patterns

    Returns:
    - bool: True if the file should be included, False if it should be filtered out
    """

    def normalize(value: str) -> str:
        return value if case_sensitive else value.lower()

    file_path = Path(file_path)
    relative_path = (
        file_path.relative_to(root_path) if root_path is not None else file_path
    )
    path = normalize(relative_path.as_posix())
    name = normalize(file_path.name)

    def matches(pattern: str) -> bool:
        pattern = normalize(pattern.replace("\\", "/"))
        if "/" not in pattern:
            return fnmatchcase(name, pattern)
        if Path(pattern).is_absolute():
            return fnmatchcase(normalize(file_path.as_posix()), pattern)
        # A leading **/ also matches files directly in the selected folder.
        if pattern.startswith("**/") and fnmatchcase(path, pattern[3:]):
            return True
        return fnmatchcase(path, pattern)

    def prepare_patterns(patterns):
        if isinstance(patterns, str):
            patterns = patterns.split(",")
        return [str(p).strip() for p in patterns or () if str(p).strip()]

    # Exclusions take precedence over the include list.
    if any(matches(p) for p in prepare_patterns(exclude_pattern)):
        return False
    includes = prepare_patterns(include_pattern)
    return not includes or any(matches(p) for p in includes)
