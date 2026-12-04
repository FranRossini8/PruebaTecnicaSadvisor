import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).resolve().parent.parent
RUNBOOKS_DIR = ROOT_DIR / "data" / "runbooks"
QUESTIONS_PATH = ROOT_DIR / "data" / "questions.json"
EXPECTED_PATH = ROOT_DIR / "data" / "expected.json"
OUTPUTS_DIR = ROOT_DIR / "outputs"
RESULTS_PATH = OUTPUTS_DIR / "results.json"
TRACE_PATH = OUTPUTS_DIR / "trace.json"

MAX_STRUCTURED_OUTPUT_RETRIES = 1
TOP_K = 3


@dataclass(frozen=True)
class LLMSettings:
    api_key: str
    model: str
    base_url: str | None = None
    temperature: float | None = 0.0
    timeout_seconds: float = 60.0
    network_retries: int = 2

    @classmethod
    def from_env(cls) -> "LLMSettings":
        api_key = os.getenv("LLM_API_KEY", "").strip()
        model = os.getenv("LLM_MODEL", "").strip()
        if not api_key or not model:
            raise RuntimeError(
                "Faltan LLM_API_KEY y/o LLM_MODEL. Copiá .env.example a .env y completalo."
            )
        raw_temperature = os.getenv("LLM_TEMPERATURE", "0").strip()
        return cls(
            api_key=api_key,
            model=model,
            base_url=os.getenv("LLM_BASE_URL", "").strip() or None,
            temperature=float(raw_temperature) if raw_temperature else None,
        )
