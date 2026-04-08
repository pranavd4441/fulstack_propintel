"""
modules/file_handling/services.py

File Handling module.

Registered actions
------------------
    file_handling.upload        — validate and store an uploaded file
    file_handling.get_info      — return metadata about a stored file
"""
from __future__ import annotations
import logging
import os
from router.dispatcher import dispatcher

logger = logging.getLogger("propintel.file_handling.services")

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".doc", ".docx", ".xlsx"}
MAX_FILE_SIZE_MB   = 20


@dispatcher.register("file_handling", "upload")
def handle_upload(params: dict) -> dict:
    """
    Validate and register an uploaded file.
    Expected params: file_path (str), original_name (str), mime_type (str)
    """
    file_path     = params.get("file_path", "")
    original_name = params.get("original_name", "")
    mime_type     = params.get("mime_type", "")

    if not file_path or not os.path.exists(file_path):
        from core.exceptions import PropIntelBaseException
        raise PropIntelBaseException("File not found at the given path.")

    _, ext = os.path.splitext(original_name.lower())
    if ext not in ALLOWED_EXTENSIONS:
        from core.exceptions import PropIntelBaseException
        raise PropIntelBaseException(
            f"File type '{ext}' is not allowed. Allowed: {ALLOWED_EXTENSIONS}"
        )

    size_mb = os.path.getsize(file_path) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        from core.exceptions import PropIntelBaseException
        raise PropIntelBaseException(
            f"File size {size_mb:.1f} MB exceeds the {MAX_FILE_SIZE_MB} MB limit."
        )

    logger.info(
        "file_handling.upload: name=%s ext=%s size_mb=%.2f",
        original_name, ext, size_mb,
    )

    # TODO: Move file to MEDIA_ROOT, create FileRecord model entry
    return {
        "original_name": original_name,
        "extension":     ext,
        "size_mb":       round(size_mb, 3),
        "mime_type":     mime_type,
        "stored":        False,   # set True once model persistence is wired
        "status":        "validated",
    }


@dispatcher.register("file_handling", "get_info")
def handle_get_info(params: dict) -> dict:
    """
    Return metadata about a previously stored file.
    Expected params: file_id (str or int)
    """
    file_id = params.get("file_id")
    if not file_id:
        from core.exceptions import PropIntelBaseException
        raise PropIntelBaseException("'file_id' is required.")

    # TODO: Query FileRecord model
    return {
        "status": "not_implemented",
        "file_id": file_id,
        "message": "File record retrieval not yet wired to DB.",
    }
