"""BigQuery connector using google-cloud-bigquery."""
from __future__ import annotations
import pandas as pd
from src.connectors.base import BaseConnector


class BigQueryConnector(BaseConnector):
    """
    Fetch data from BigQuery using a SQL query.

    Args:
        project:     GCP project ID.
        credentials: Path to service account JSON (or None for ADC).
    """

    def __init__(self, project: str, credentials: str | None = None):
        from google.cloud import bigquery
        from google.oauth2 import service_account

        if credentials:
            creds = service_account.Credentials.from_service_account_file(credentials)
            self.client = bigquery.Client(project=project, credentials=creds)
        else:
            self.client = bigquery.Client(project=project)

    def fetch(self, query: str, **kwargs) -> pd.DataFrame:
        return self.client.query(query).to_dataframe()
