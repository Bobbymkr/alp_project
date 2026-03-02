"""
Documents API Router
Document management endpoints.
"""

import os
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile

from api.models.documents import (
    UploadResponse,
    DocumentsResponse,
    DocumentStatsResponse,
    FailedDocumentsResponse,
)
from api.models.common import APIKeyModel
from api.core.dependencies import get_api_key, get_config, get_logger

router = APIRouter(tags=["Documents"])


@router.post(
    "/upload",
    response_model=UploadResponse,
    summary="Upload PDF Document",
    description="Upload a PDF document to the server for later ingestion.",
    responses={
        200: {"description": "File uploaded successfully"},
        400: {"description": "Invalid file type or upload error"},
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Server error during upload"},
    },
    dependencies=[Depends(get_api_key)],
)
async def upload_file_endpoint(
    file: UploadFile = File(...), api_key: APIKeyModel = Depends(get_api_key)
) -> UploadResponse:
    """
    Upload a PDF document to the server.
    """
    config = get_config()
    logger = get_logger()
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    try:
        if not file.filename or not file.filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400,
                detail="Invalid file type. Only PDF files are accepted.",
            )

        docs_dir = config.get("documents", {}).get("directory", "documents/pdfs")
        upload_dir = Path(project_root) / docs_dir
        upload_dir.mkdir(parents=True, exist_ok=True)

        safe_filename = file.filename.replace("..", "").replace("/", "_")
        file_path = upload_dir / safe_filename

        if file_path.exists():
            import time as time_module

            timestamp = int(time_module.time())
            name_parts = safe_filename.rsplit(".", 1)
            safe_filename = f"{name_parts[0]}_{timestamp}.{name_parts[1]}"
            file_path = upload_dir / safe_filename

        content = await file.read()
        file_size = len(content)

        with open(file_path, "wb") as f:
            f.write(content)

        if logger:
            logger.info(
                f"File uploaded: {safe_filename} ({file_size} bytes) to {file_path}"
            )

        return UploadResponse(
            status="success",
            filename=safe_filename,
            file_path=str(file_path),
            size_bytes=file_size,
            message="File uploaded successfully. Run ingestion to process it.",
        )

    except HTTPException:
        raise
    except Exception as e:
        if logger:
            logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}") from e


@router.get(
    "/documents",
    response_model=DocumentsResponse,
    summary="List Documents",
    description="Retrieve a list of all ingested documents with metadata.",
    responses={
        200: {"description": "Documents list retrieved successfully"},
        401: {"description": "Invalid or missing API key"},
        500: {"description": "Error retrieving documents"},
    },
    dependencies=[Depends(get_api_key)],
)
async def list_documents_endpoint(api_key: APIKeyModel = Depends(get_api_key)) -> DocumentsResponse:
    """
    Retrieve all processed documents from the system with metadata.
    """
    config = get_config()
    logger = get_logger()

    documents = []
    total_count = 0

    try:
        chroma_config = config.get("chromadb", {})
        collection_name = chroma_config.get("collection_name", "alp_knowledge_base")
        persist_dir = chroma_config.get("persist_directory", "data/chroma_db")

        if not os.path.exists(persist_dir):
            if logger:
                logger.warning(f"ChromaDB directory not found: {persist_dir}")
            return DocumentsResponse(documents=[], total_count=0)

        try:
            import chromadb
        except ImportError:
            if logger:
                logger.error("ChromaDB not available")
            raise HTTPException(status_code=500, detail="ChromaDB not available")

        try:
            client = chromadb.PersistentClient(path=persist_dir)
        except Exception as e:
            if logger:
                logger.error(f"Failed to connect to ChromaDB: {e}")
            raise HTTPException(
                status_code=500,
                detail=f"ChromaDB connection failed: {str(e)}",
            ) from e

        try:
            collection = client.get_collection(name=collection_name)
        except Exception as e:
            if logger:
                logger.warning(f"Collection '{collection_name}' not found: {e}")
            return DocumentsResponse(documents=[], total_count=0)

        results = collection.get(limit=10000, include=["metadatas"])

        seen_files = set()
        documents_dict: dict[str, dict] = {}

        raw_metadatas = results.get("metadatas")
        metadatas = raw_metadatas if raw_metadatas else [] # type: ignore

        for idx, metadata in enumerate(metadatas): # type: ignore
            if metadata and "file_path" in metadata:
                file_path = str(metadata.get("file_path", ""))

                if file_path in seen_files:
                    continue

                seen_files.add(file_path)

                doc_info = {
                    "file_path": file_path,
                    "file_name": os.path.basename(file_path),
                    "file_hash": metadata.get("file_hash", ""),
                    "pages": metadata.get("pages", 0),
                    "title": metadata.get("title", ""),
                    "author": metadata.get("author", ""),
                    "chunk_count": 0,
                }

                documents_dict[file_path] = doc_info

        for metadata in metadatas:
            if metadata and "file_path" in metadata:
                file_path = str(metadata.get("file_path", ""))
                if file_path in documents_dict:
                    documents_dict[file_path]["chunk_count"] = int(documents_dict[file_path].get("chunk_count", 0)) + 1

        documents = list(documents_dict.values())
        total_count = len(documents)

        if logger:
            logger.info(f"Retrieved {total_count} documents from collection")

    except Exception as e:
        if logger:
            logger.error(f"Error listing documents: {e}")
        raise HTTPException(
            status_code=500, detail=f"Error listing documents: {str(e)}"
        ) from e

    return DocumentsResponse(documents=documents, total_count=total_count)
