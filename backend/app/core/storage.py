"""Azure Blob Storage async wrapper for file uploads and downloads."""

import logging
from typing import Optional

from azure.storage.blob.aio import BlobServiceClient, ContainerClient
from azure.storage.blob import ContentSettings

from app.config import settings

logger = logging.getLogger("codeintelis")


class AzureBlobStorage:
    """Async wrapper around Azure Blob Storage SDK."""

    def __init__(self):
        self._client: Optional[BlobServiceClient] = None
        self._container: Optional[ContainerClient] = None

    async def initialize(self) -> None:
        """Create the client and ensure the container exists."""
        if not settings.AZURE_STORAGE_CONNECTION_STRING:
            logger.warning("Azure Storage not configured — using local fallback")
            return
        self._client = BlobServiceClient.from_connection_string(
            settings.AZURE_STORAGE_CONNECTION_STRING
        )
        self._container = self._client.get_container_client(
            settings.AZURE_STORAGE_CONTAINER
        )
        try:
            await self._container.create_container()
            logger.info(f"Created container '{settings.AZURE_STORAGE_CONTAINER}'")
        except Exception:
            pass

    async def upload(
        self,
        blob_name: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Upload bytes to a blob. Returns the blob URL."""
        if self._container is None:
            import os, aiofiles

            local_path = os.path.join("uploads", blob_name)
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            async with aiofiles.open(local_path, "wb") as f:
                await f.write(data)
            logger.info(f"Saved locally: {local_path}")
            return f"local://{local_path}"

        blob_client = self._container.get_blob_client(blob_name)
        await blob_client.upload_blob(
            data,
            overwrite=True,
            content_settings=ContentSettings(content_type=content_type),
        )
        return blob_client.url

    async def download(self, blob_name: str) -> bytes:
        """Download a blob as bytes."""
        if self._container is None:
            import aiofiles, os

            local_path = os.path.join("uploads", blob_name)
            async with aiofiles.open(local_path, "rb") as f:
                return await f.read()

        blob_client = self._container.get_blob_client(blob_name)
        stream = await blob_client.download_blob()
        return await stream.readall()

    async def delete(self, blob_name: str) -> None:
        """Delete a blob."""
        if self._container is None:
            import os

            local_path = os.path.join("uploads", blob_name)
            if os.path.exists(local_path):
                os.remove(local_path)
            return

        blob_client = self._container.get_blob_client(blob_name)
        await blob_client.delete_blob()

    async def close(self) -> None:
        """Close the client connection."""
        if self._client:
            await self._client.close()


blob_storage = AzureBlobStorage()
