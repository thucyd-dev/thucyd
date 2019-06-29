"""
-------------------------------------------------------------------------------

`thucyd.eigen` package import

-------------------------------------------------------------------------------
"""

# load .impl select functions into eigen namespace
from .impl import *

# freeze API of the eigen subpackage
__all__ = impl.__all__
