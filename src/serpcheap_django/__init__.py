from .client import get_client
from .version import VERSION


class _ClientProxy:
    """Delegates to the configured client, resolved per call so settings changes apply."""

    def __getattr__(self, name):
        return getattr(get_client(), name)


serpcheap = _ClientProxy()

__version__ = VERSION

__all__ = ["serpcheap", "get_client", "VERSION", "__version__"]
