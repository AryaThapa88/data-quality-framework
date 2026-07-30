"""PostgreSQL connector using SQLAlchemy."""
from __future__ import annotations
import pandas as pd
from sqlalchemy import create_engine, text
from src.connectors.base import BaseConnector


class PostgresConnector(BaseConnector):
    """
    Fetch data from PostgreSQL.

    Args:
        connection_string: SQLAlchemy connection string,
            e.g. "postgresql+psycopg2://user:pass@host:5432/db"
    """

    def __init__(self, connection_string: str):
        self.engine = create_engine(connection_string)

    def fetch(self, query: str, **kwargs) -> pd.DataFrame:
        with self.engine.connect() as conn:
            return pd.read_sql(text(query), conn)
