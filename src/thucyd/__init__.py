"""
-------------------------------------------------------------------------------

`thucyd` package top-level import

-------------------------------------------------------------------------------
"""

from importlib.metadata import version

# single version source: [project].version in pyproject.toml
__version__ = version("thucyd")

# load eigen subpackage into thucyd package namespace
from . import eigen

# declare public API subpackages
__all__ = ["eigen"]
