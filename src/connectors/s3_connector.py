"""S3 connector — reads Parquet, CSV, or JSON files into Pandas."""
from __future__ import annotations
import pandas as pd
import boto3
from io import BytesIO
from src.connectors.base import BaseConnector


class S3Connector(BaseConnector):
    """
    Fetch a file from S3 as a DataFrame.

    Args:
        region: AWS region (default us-east-1).
    """

    def __init__(self, region: str = "us-east-1"):
        self.s3 = boto3.client("s3", region_name=region)

    def fetch(self, s3_path: str, file_format: str = "parquet", **kwargs) -> pd.DataFrame:
        """
        Args:
            s3_path:     Full S3 URI, e.g. "s3://my-bucket/path/to/file.parquet"
            file_format: "parquet" | "csv" | "json"
        """
        if not s3_path.startswith("s3://"):
            raise ValueError(f"Expected s3:// URI, got: {s3_path}")

        _, _, rest = s3_path.partition("s3://")
        bucket, _, key = rest.partition("/")

        obj = self.s3.get_object(Bucket=bucket, Key=key)
        data = BytesIO(obj["Body"].read())

        if file_format == "parquet":
            return pd.read_parquet(data, **kwargs)
        elif file_format == "csv":
            return pd.read_csv(data, **kwargs)
        elif file_format == "json":
            return pd.read_json(data, **kwargs)
        else:
            raise ValueError(f"Unsupported format: {file_format}")
