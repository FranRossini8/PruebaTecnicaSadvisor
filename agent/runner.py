import json
from pathlib import Path

from agent.config import RUNBOOKS_DIR, LLMSettings
from agent.knowledge_base import KnowledgeBase
from agent.llm import OpenAICompatibleLLM
from agent.support_agent import SupportAgent


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(data, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_agent() -> SupportAgent:
    knowledge_base = KnowledgeBase.from_directory(RUNBOOKS_DIR)
    llm = OpenAICompatibleLLM(LLMSettings.from_env())
    return SupportAgent(knowledge_base, llm)


def run_questions(agent: SupportAgent, questions: list[dict]) -> tuple[dict, dict]:
    results, traces = {}, {}
    for item in questions:
        response, trace = agent.answer(item["question"])
        results[item["id"]] = response.model_dump()
        traces[item["id"]] = trace
        print(f"[{item['id']}] ruta={trace['route']} escalate={response.escalate} sources={response.sources}")
    return results, traces
