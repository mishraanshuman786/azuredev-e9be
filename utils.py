import os
from azure.storage.blob import BlobServiceClient, ContentSettings
import requests

def upload_to_blob(file_path: str, container_name: str = "documents", metadata: dict = None) -> str:
    connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    if not connection_string:
        raise ValueError("AZURE_STORAGE_CONNECTION_STRING not found in environment")

    # Infer content type from file extension
    extension = os.path.splitext(file_path)[1].lower()
    content_type_map = {
        ".pdf": "application/pdf",
        ".txt": "text/plain",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation"
    }
    content_type = content_type_map.get(extension, "application/octet-stream")

    blob_service_client = BlobServiceClient.from_connection_string(connection_string)
    blob_client = blob_service_client.get_blob_client(
        container=container_name,
        blob=os.path.basename(file_path)
    )

    with open(file_path, "rb") as data:
        blob_client.upload_blob(
            data,
            overwrite=True,
            metadata=metadata or {},
            content_settings=ContentSettings(content_type=content_type)
        )

    return f"https://{blob_service_client.account_name}.blob.core.windows.net/{container_name}/{os.path.basename(file_path)}"


def run_indexer():
    search_endpoint = os.getenv("AZURE_SEARCH_ENDPOINT")
    search_key = os.getenv("AZURE_SEARCH_KEY")
    indexer_name = os.getenv("AZURE_SEARCH_INDEXER")

    url = f"{search_endpoint}/indexers/{indexer_name}/run?api-version=2023-10-01-Preview"
    headers = {"Content-Type": "application/json", "api-key": search_key}
    resp = requests.post(url, headers=headers)
    return resp.status_code, resp.text
