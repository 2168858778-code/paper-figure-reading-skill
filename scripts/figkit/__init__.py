"""figkit -- read a scientific figure into structured data and check the reading."""
from . import model, verify_fig, render_fig  # noqa: F401

__all__ = ["model", "verify_fig", "render_fig"]
__version__ = "1.0.0"
