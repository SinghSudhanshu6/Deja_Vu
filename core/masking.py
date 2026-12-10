import re
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE = re.compile(r"\+?\d[\d\s().-]{8,}\d")
def mask_pii(text: str) -> str:
    """Mask emails and phone numbers before storage/embedding. IPs stay (they are indicators)."""
    text = EMAIL.sub("[EMAIL]", text or "")
    return PHONE.sub("[PHONE]", text)
