"""
Helper utilities.
"""

import re
import uuid
from datetime import datetime
from typing import Optional
from transliterate import translit, get_available_language_codes


def generate_slug(text: str, max_length: int = 100) -> str:
    """
    Generate URL-friendly slug from text.

    Args:
        text: Input text (Russian or Kazakh)
        max_length: Maximum slug length

    Returns:
        URL-friendly slug
    """
    # Try to transliterate from Russian
    try:
        if any('\u0400' <= char <= '\u04FF' for char in text):
            slug = translit(text, 'ru', reversed=True)
        else:
            slug = text
    except Exception:
        slug = text

    # Convert to lowercase
    slug = slug.lower()

    # Replace spaces and special chars with hyphens
    slug = re.sub(r'[^\w\s-]', '', slug)
    slug = re.sub(r'[-\s]+', '-', slug)

    # Remove leading/trailing hyphens
    slug = slug.strip('-')

    # Truncate to max length
    if len(slug) > max_length:
        slug = slug[:max_length].rsplit('-', 1)[0]

    return slug


def generate_unique_slug(text: str, existing_slugs: list[str], max_length: int = 100) -> str:
    """
    Generate unique slug by adding suffix if needed.

    Args:
        text: Input text
        existing_slugs: List of existing slugs to check against
        max_length: Maximum slug length

    Returns:
        Unique slug
    """
    base_slug = generate_slug(text, max_length - 10)  # Leave room for suffix
    slug = base_slug
    counter = 1

    while slug in existing_slugs:
        slug = f"{base_slug}-{counter}"
        counter += 1

    return slug


def generate_unique_filename(original_filename: str) -> str:
    """
    Generate unique filename preserving extension.

    Args:
        original_filename: Original file name

    Returns:
        Unique filename with UUID prefix
    """
    # Extract extension
    parts = original_filename.rsplit('.', 1)
    extension = parts[1].lower() if len(parts) > 1 else ''

    # Generate unique name
    unique_id = uuid.uuid4().hex[:12]
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    if extension:
        return f"{timestamp}_{unique_id}.{extension}"
    return f"{timestamp}_{unique_id}"


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.

    Args:
        size_bytes: Size in bytes

    Returns:
        Formatted size string (e.g., "1.5 MB")
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def format_duration(seconds: int) -> str:
    """
    Format duration in human-readable format.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted duration string (e.g., "1:23:45" or "23:45")
    """
    if seconds < 0:
        return "0:00"

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60

    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


def truncate_text(text: str, max_length: int = 200, suffix: str = "...") -> str:
    """
    Truncate text to max length with suffix.

    Args:
        text: Input text
        max_length: Maximum length
        suffix: Suffix to add when truncating

    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text

    truncated = text[:max_length - len(suffix)]
    # Try to break at word boundary
    last_space = truncated.rfind(' ')
    if last_space > max_length * 0.7:
        truncated = truncated[:last_space]

    return truncated + suffix


def extract_video_id(url: str) -> Optional[tuple[str, str]]:
    """
    Extract video ID and platform from URL.

    Args:
        url: Video URL

    Returns:
        Tuple of (platform, video_id) or None
    """
    # YouTube patterns
    youtube_patterns = [
        r'(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/)([a-zA-Z0-9_-]{11})',
        r'youtube\.com/v/([a-zA-Z0-9_-]{11})',
    ]

    for pattern in youtube_patterns:
        match = re.search(pattern, url)
        if match:
            return ('youtube', match.group(1))

    # Vimeo patterns
    vimeo_patterns = [
        r'vimeo\.com/(\d+)',
        r'player\.vimeo\.com/video/(\d+)',
    ]

    for pattern in vimeo_patterns:
        match = re.search(pattern, url)
        if match:
            return ('vimeo', match.group(1))

    return None


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing dangerous characters.

    Args:
        filename: Original filename

    Returns:
        Sanitized filename
    """
    # Remove path separators and null bytes
    filename = filename.replace('/', '_').replace('\\', '_').replace('\x00', '')

    # Remove other dangerous characters
    filename = re.sub(r'[<>:"|?*]', '_', filename)

    # Limit length
    if len(filename) > 255:
        name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
        filename = name[:255 - len(ext) - 1] + '.' + ext if ext else name[:255]

    return filename


def get_language_name(code: str, in_language: str = 'ru') -> str:
    """
    Get language name from code.

    Args:
        code: Language code (ru, kk, en)
        in_language: Language for the name

    Returns:
        Language name
    """
    names = {
        'ru': {'ru': 'Русский', 'kk': 'Орысша', 'en': 'Russian'},
        'kk': {'ru': 'Казахский', 'kk': 'Қазақша', 'en': 'Kazakh'},
        'en': {'ru': 'Английский', 'kk': 'Ағылшынша', 'en': 'English'},
    }

    return names.get(code, {}).get(in_language, code)
