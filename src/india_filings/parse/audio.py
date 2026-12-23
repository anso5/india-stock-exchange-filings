def transcribe(path):
    """Speech-to-text for call recordings. Optional and heavy; most calls are
    also filed as a transcript PDF, so prefer that where it exists."""
    try:
        import whisper
    except ImportError as e:
        raise RuntimeError("audio transcription needs the optional whisper package") from e
    return whisper.load_model("base").transcribe(str(path))["text"], None
