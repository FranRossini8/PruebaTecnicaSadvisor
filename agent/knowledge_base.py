import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from agent.config import TOP_K

STOPWORDS = {
    "a", "al", "algo", "algun", "alguna", "algunas", "alguno", "algunos", "ante", "antes", "aun",
    "cada", "como", "con", "contra", "cual", "cuales", "cuando", "de", "del", "desde", "donde",
    "dos", "durante", "e", "el", "ella", "ellos", "en", "entre", "era", "es", "esa", "ese", "eso",
    "esta", "estas", "este", "esto", "estos", "estoy", "fue", "ha", "hace", "hacer", "hago", "han",
    "hasta", "hay", "la", "las", "le", "les", "lo", "los", "me", "mi", "mis", "muy", "nada", "ni",
    "no", "nos", "nuestro", "nuestra", "o", "otra", "otro", "para", "pero", "poco", "por", "porque",
    "puedo", "puede", "que", "se", "ser", "si", "sin", "sobre", "solo", "son", "su", "sus",
    "tambien", "te", "tengo", "tiene", "toda", "todo", "todos", "tu", "tus", "un", "una", "uno",
    "unos", "unas", "y", "ya", "yo",
}


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _stem(token: str) -> str:
    if len(token) > 4 and token.endswith("s"):
        token = token[:-1]
    if len(token) > 4 and token[-1] in "aeiou":
        token = token[:-1]
    return token


def tokenize(text: str) -> list[str]:
    raw_tokens = re.findall(r"[a-z0-9]+", normalize(text))
    return [_stem(token) for token in raw_tokens if token not in STOPWORDS and len(token) > 1]


@dataclass(frozen=True)
class Document:
    id: str
    title: str
    text: str
    tokens: tuple[str, ...] = field(repr=False)


@dataclass(frozen=True)
class SearchResult:
    document: Document
    score: float


class KnowledgeBase:
    def __init__(self, documents: list[Document], k1: float = 1.5, b: float = 0.75) -> None:
        if not documents:
            raise ValueError("La base de conocimiento está vacía.")
        self.documents = documents
        self._k1 = k1
        self._b = b
        self._term_frequencies = [Counter(document.tokens) for document in documents]
        self._document_frequency = Counter(
            term for document in documents for term in set(document.tokens)
        )
        self._average_length = sum(len(document.tokens) for document in documents) / len(documents)

    @classmethod
    def from_directory(cls, directory: Path) -> "KnowledgeBase":
        documents = []
        for path in sorted(directory.glob("*.md")):
            text = path.read_text(encoding="utf-8").strip()
            title_match = re.search(r"^#\s+(.+)$", text, flags=re.MULTILINE)
            title = title_match.group(1).strip() if title_match else path.stem
            tokens = tuple(tokenize(title) * 2 + tokenize(text))
            documents.append(Document(id=path.name, title=title, text=text, tokens=tokens))
        return cls(documents)

    @property
    def ids(self) -> list[str]:
        return [document.id for document in self.documents]

    def _idf(self, term: str) -> float:
        total = len(self.documents)
        frequency = self._document_frequency.get(term, 0)
        return math.log(1 + (total - frequency + 0.5) / (frequency + 0.5))

    def _score(self, query_terms: list[str], index: int) -> float:
        frequencies = self._term_frequencies[index]
        length = len(self.documents[index].tokens)
        score = 0.0
        for term in query_terms:
            term_frequency = frequencies.get(term, 0)
            if term_frequency == 0:
                continue
            normalization = self._k1 * (1 - self._b + self._b * length / self._average_length)
            score += self._idf(term) * term_frequency * (self._k1 + 1) / (term_frequency + normalization)
        return score

    def search(self, query: str, top_k: int = TOP_K) -> list[SearchResult]:
        query_terms = list(dict.fromkeys(tokenize(query)))
        scored = [
            SearchResult(document=document, score=self._score(query_terms, index))
            for index, document in enumerate(self.documents)
        ]
        relevant = [result for result in scored if result.score > 0]
        relevant.sort(key=lambda result: result.score, reverse=True)
        return relevant[:top_k]
