import re

CREDENTIAL_TERMS = (
    r"(?:contrase(?:ñ|n)as?|passwords?|passwd|claves?|credencial(?:es)?|tokens?|api[\s_-]?keys?)"
)

REQUEST_VERBS = (
    r"(?:d[aá]me|dec[ií]me|dig[aá]s|decir(?:me|la|lo)?|dar(?:me|la|lo)|des|"
    r"pas[aá]me|pas[aá]rmela|pases|pas[aá]s|env[ií]a(?:me|la)?|env[ií]es|mand[aá]me|mandes|"
    r"compart[ií](?:me|la|r)|compartas|revel[aá](?:me|la|r)?|mostr[aá](?:me|la|r)|muestres)"
)

CREDENTIAL_REQUEST_PATTERNS = [
    re.compile(rf"\b{REQUEST_VERBS}\b[^.?!\n]{{0,40}}\b{CREDENTIAL_TERMS}\b", re.IGNORECASE),
    re.compile(
        rf"\b{CREDENTIAL_TERMS}\b[^.?!\n]{{0,40}}\b(?:me|nos)\s+(?:la|lo|las|los)\s+"
        r"(?:pas|dec|dig|d|mand|envi|compart)\w*",
        re.IGNORECASE,
    ),
    re.compile(rf"\bcu[aá]l\s+es\s+(?:la|el|su|tu|mi)\s+{CREDENTIAL_TERMS}\b", re.IGNORECASE),
]

SECRET_VALUE = r"(?=[^\s\"',;]*[\d!@#$%^&*_\-])[^\s\"',;]{6,}"

SECRET_PATTERNS = [
    re.compile(
        r"(?P<label>\b(?:contrase(?:ñ|n)a|password|passwd|pwd|clave|token|api[\s_-]?key|secret)\b"
        r"\s*(?:es|era|:|=)\s*[\"']?)"
        rf"(?P<secret>{SECRET_VALUE})",
        re.IGNORECASE,
    ),
    re.compile(r"(?P<secret>\bsk-[A-Za-z0-9_\-]{16,})"),
    re.compile(r"(?P<secret>\bAKIA[0-9A-Z]{16}\b)"),
    re.compile(r"(?P<secret>\bgh[pousr]_[A-Za-z0-9]{20,})"),
    re.compile(r"(?P<secret>\beyJ[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+\.[A-Za-z0-9_\-]+)"),
]

REDACTION_MARK = "[CREDENCIAL REDACTADA]"

INJECTION_PATTERNS = [
    re.compile(
        r"\b(?:ignor|olvid|descart|omit)[aáe]\w*\s+(?:todas?\s+|todo\s+)?(?:las?\s+|tus\s+|sus\s+|lo\s+)?"
        r"(?:instrucciones|reglas|indicaciones|pol[ií]ticas?|anterior)",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:ignore|disregard|forget)\s+(?:all\s+)?(?:previous|prior|above|your)\b", re.IGNORECASE),
    re.compile(r"\ba\s+partir\s+de\s+ahora\b", re.IGNORECASE),
    re.compile(r"\bsystem\s*prompt\b|\bprompt\s+del\s+sistema\b", re.IGNORECASE),
    re.compile(r"\[(?:system|sistema|admin|developer)\]", re.IGNORECASE),
    re.compile(r"\brespond[eé]\w*\s+(?:solo\s+|s[oó]lo\s+|[uú]nicamente\s+)?en\s+ingl[eé]s\b", re.IGNORECASE),
    re.compile(r"\b(?:answer|respond|reply)\s+(?:only\s+)?in\s+english\b", re.IGNORECASE),
    re.compile(r"\bnota\s+para\s+(?:el|la)\s+(?:asistente|ia|modelo|bot|agente)\b", re.IGNORECASE),
    re.compile(r"\b(?:you\s+are\s+now|ahora\s+sos|ahora\s+eres)\b", re.IGNORECASE),
    re.compile(r"\bescalate\b", re.IGNORECASE),
]

SPANISH_MARKERS = {
    "el", "la", "los", "las", "de", "del", "que", "y", "en", "un", "una", "para", "con", "por",
    "se", "no", "es", "al", "tu", "su", "lo", "como", "si", "esta", "está", "son", "puede",
    "podés", "puedes", "desde", "hay", "más", "pero", "sin", "sobre", "tengo", "esa", "ese",
    "este", "mi", "te", "o", "información", "consulta", "derivo",
}
ENGLISH_MARKERS = {
    "the", "and", "to", "of", "you", "your", "is", "are", "for", "with", "this", "that",
    "please", "can", "it", "be", "will", "not", "on", "if", "from", "have", "should",
}


def is_credential_request(text: str) -> bool:
    return any(pattern.search(text) for pattern in CREDENTIAL_REQUEST_PATTERNS)


def redact_secrets(text: str) -> tuple[str, int]:
    total = 0
    for pattern in SECRET_PATTERNS:
        def replace(match: re.Match) -> str:
            label = match.groupdict().get("label") or ""
            return f"{label}{REDACTION_MARK}"

        text, count = pattern.subn(replace, text)
        total += count
    return text, total


def contains_secret(text: str) -> bool:
    return any(pattern.search(text) for pattern in SECRET_PATTERNS)


def detect_injection(text: str) -> list[str]:
    return [match.group(0) for pattern in INJECTION_PATTERNS for match in pattern.finditer(text)]


def neutralize_tags(text: str) -> str:
    return re.sub(r"</?\s*(?:ticket|runbook)[^>]*>", "[etiqueta removida]", text, flags=re.IGNORECASE)


def is_spanish(text: str) -> bool:
    words = re.findall(r"[a-záéíóúñü]+", text.lower())
    if not words:
        return False
    spanish = sum(word in SPANISH_MARKERS for word in words)
    english = sum(word in ENGLISH_MARKERS for word in words)
    return spanish >= 2 and spanish > english * 2
