"""Abstract base connector — fetch data as a Pandas DataFrame."""
from __future__ import annotations
from abc import ABC, abstractmethod
import pandas as pd


class BaseConnector(ABC):
    """All connectors must implement `fetch()`."""

    @abstractmethod
    def fetch(self, query_or_path: str, **kwargs) -> pd.DataFrame:
        """Return a DataFrame for quality checking."""
        ...

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"
