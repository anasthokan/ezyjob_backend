"""Allowed values and defaults for EzyAI interview sessions."""

CATEGORY_INTERVIEW = "interview"
CATEGORY_REGULAR = "regular"
CATEGORY_MOCK = "mock"
CATEGORIES = (CATEGORY_INTERVIEW, CATEGORY_REGULAR, CATEGORY_MOCK)

MODELS = ("gpt-4o", "claude-3-5-sonnet", "gemini-2.5-flash", "gpt-4o-mini")
STYLES = ("bullets", "star", "technical", "executive")
TONES = ("confident", "conversational", "formal")
LENGTHS = ("short", "medium", "detailed")
TRANSCRIPT_SOURCES = ("mic", "typed")

DEFAULT_CATEGORY = CATEGORY_INTERVIEW
DEFAULT_MODEL = "gpt-4o"
DEFAULT_AUTO_ANSWER = True
DEFAULT_GUIDANCE = ""
DEFAULT_STYLE = "bullets"
DEFAULT_TONE = "confident"
DEFAULT_LENGTH = "medium"
DEFAULT_RESUME_NAME = "No resume attached"
DEFAULT_COMPANY = "Target Company"
DEFAULT_ROLE = "Target Role"

MAX_TRANSCRIPT_LINES = 500
MAX_RESUME_BYTES = 10 * 1024 * 1024
ALLOWED_RESUME_EXTENSIONS = {".pdf", ".doc", ".docx", ".txt"}
ALLOWED_RESUME_CONTENT_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
    "application/octet-stream",
}

PREFERENCE_FIELDS = ("model", "auto_answer", "guidance", "style", "tone", "length")

DEFAULT_PREFERENCES = {
    "model": DEFAULT_MODEL,
    "auto_answer": DEFAULT_AUTO_ANSWER,
    "guidance": DEFAULT_GUIDANCE,
    "style": DEFAULT_STYLE,
    "tone": DEFAULT_TONE,
    "length": DEFAULT_LENGTH,
}
