from __future__ import annotations

from enum import Enum


class Modality(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"


class AssetRole(str, Enum):
    PRIMARY = "primary"
    THUMBNAIL = "thumbnail"
    ATTACHMENT = "attachment"
    TRANSCRIPT = "transcript"
    OCR = "ocr"
    COMMENT_THREAD = "comment_thread"


class DocumentKind(str, Enum):
    SOURCE_TEXT = "source_text"
    TRANSCRIPT = "transcript"
    OCR_TEXT = "ocr_text"
    SUMMARY = "summary"
    ANALYSIS = "analysis"
    TRANSLATION = "translation"
    NOTEBOOKLM_NOTE = "notebooklm_note"
    METADATA = "metadata"


class OutputType(str, Enum):
    MARKDOWN = "markdown"
    BILINGUAL_MARKDOWN = "bilingual_markdown"
    JSON = "json"
    NOTEBOOKLM_BUNDLE = "notebooklm_bundle"
    NOTEBOOKLM_PUBLISH = "notebooklm_publish"
