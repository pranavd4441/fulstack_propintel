"""
modules/ai/services.py

AI module — future-ready stubs.

Registered actions
------------------
    ai.speech_to_text       — transcribe audio (Marathi / Hindi / English)
    ai.translate            — translate text between Marathi and English
    ai.text_to_speech       — synthesise audio from text
    ai.extract_document     — extract structured data from a scanned document
"""
from __future__ import annotations
import logging
from router.dispatcher import dispatcher

logger = logging.getLogger("propintel.ai.services")


@dispatcher.register("ai", "speech_to_text")
def handle_speech_to_text(params: dict) -> dict:
    """
    Transcribe audio to text.
    Expected params: audio_file_path (str), language (str, default 'mr' for Marathi)
    """
    logger.info("ai.speech_to_text: STUB called")
    # TODO: Integrate Whisper / Azure Speech / Google STT
    return {"status": "not_implemented", "transcript": None}


@dispatcher.register("ai", "translate")
def handle_translate(params: dict) -> dict:
    """
    Translate text between Marathi ↔ English.
    Expected params: text (str), source_lang (str), target_lang (str)
    """
    logger.info("ai.translate: STUB called")
    # TODO: Integrate IndicTrans / Google Translate / Azure Translator
    return {"status": "not_implemented", "translated_text": None}


@dispatcher.register("ai", "text_to_speech")
def handle_text_to_speech(params: dict) -> dict:
    """
    Synthesise speech from text.
    Expected params: text (str), language (str), voice (str, optional)
    """
    logger.info("ai.text_to_speech: STUB called")
    # TODO: Integrate Azure TTS / gTTS
    return {"status": "not_implemented", "audio_url": None}


@dispatcher.register("ai", "extract_document")
def handle_extract_document(params: dict) -> dict:
    """
    Extract structured data from a scanned land/property document.
    Expected params: file_path (str), document_type (str)
    """
    logger.info("ai.extract_document: STUB called")
    # TODO: Integrate Azure Form Recognizer / Tesseract + GPT-4V
    return {"status": "not_implemented", "extracted_data": None}
