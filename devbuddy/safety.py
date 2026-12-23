import re
PATTERNS=[r'\bsk-[A-Za-z0-9_-]{16,}\b',r'(?i)\b(?:api[_-]?key|password|secret|token)\s*[:=]\s*["\']?[^\s"\']{8,}']
def redact(text):
    for p in PATTERNS:text=re.sub(p,'[REDACTED]',text)
    return text
def validate(text):
    if not text.strip():raise ValueError('Enter a question.')
    if len(text)>20000:raise ValueError('Question too long (20,000 character maximum).')
