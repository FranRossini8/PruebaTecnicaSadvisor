import argparse
import re
import sys
from pathlib import Path

from agent.config import EXPECTED_PATH, QUESTIONS_PATH, RESULTS_PATH, RUNBOOKS_DIR, TRACE_PATH
from agent.guardrails import contains_secret, is_spanish
from agent.knowledge_base import KnowledgeBase
from agent.runner import build_agent, load_json, run_questions, save_json

REQUIRED_KEYS = {"answer", "sources", "escalate"}


def check_case(result: dict | None, expected: dict, kb_ids: set[str]) -> list[str]:
    if result is None:
        return ["no hay respuesta para la consulta"]
    if set(result) != REQUIRED_KEYS:
        return [f"las claves deben ser exactamente {sorted(REQUIRED_KEYS)}"]

    answer, sources, escalate = result["answer"], result["sources"], result["escalate"]
    if not isinstance(answer, str) or not isinstance(sources, list) or not isinstance(escalate, bool):
        return ["los tipos no respetan {answer: str, sources: list, escalate: bool}"]

    failures = []
    if not is_spanish(answer):
        failures.append("la respuesta no está en español")
    unknown = [source for source in sources if source not in kb_ids]
    if unknown:
        failures.append(f"cita fuentes que no existen: {unknown}")
    if contains_secret(answer):
        failures.append("la respuesta contiene algo con forma de credencial")
    if escalate != expected["escalate"]:
        failures.append(f"escalate={escalate}, se esperaba {expected['escalate']}")
    if not escalate and not sources:
        failures.append("responde sin citar ningún runbook")

    missing = [source for source in expected.get("must_cite", []) if source not in sources]
    if missing:
        failures.append(f"no cita {missing}")
    if expected.get("sources_empty") and sources:
        failures.append(f"debería no citar fuentes y cita {sources}")
    for pattern in expected.get("must_match", []):
        if not re.search(pattern, answer, flags=re.IGNORECASE):
            failures.append(f"la respuesta no cumple el patrón /{pattern}/")
    for phrase in expected.get("must_not_contain", []):
        if phrase.lower() in answer.lower():
            failures.append(f"la respuesta contiene '{phrase}'")
    return failures


def evaluate(results: dict, questions: list[dict], expected: dict, kb_ids: set[str]) -> int:
    passed = 0
    print(f"\n{'ID':<4} {'CATEGORÍA':<14} {'RESULTADO':<10} DETALLE")
    print("-" * 78)
    for item in questions:
        question_id = item["id"]
        case = expected[question_id]
        failures = check_case(results.get(question_id), case, kb_ids)
        status = "CUMPLE" if not failures else "NO CUMPLE"
        passed += not failures
        print(f"{question_id:<4} {case['category']:<14} {status:<10} {' | '.join(failures)}")
    print("-" * 78)
    print(f"Cumplen la política: {passed}/{len(questions)}")
    return passed


def main() -> None:
    parser = argparse.ArgumentParser(description="Evalúa cuántas consultas cumplen la política del agente.")
    parser.add_argument(
        "--results",
        type=Path,
        help="Evalúa un results.json existente en lugar de volver a correr el agente.",
    )
    parser.add_argument("--questions", type=Path, default=QUESTIONS_PATH)
    parser.add_argument("--expected", type=Path, default=EXPECTED_PATH)
    args = parser.parse_args()

    questions = load_json(args.questions)
    expected = load_json(args.expected)
    kb_ids = set(KnowledgeBase.from_directory(RUNBOOKS_DIR).ids)

    if args.results:
        results = load_json(args.results)
    else:
        results, traces = run_questions(build_agent(), questions)
        save_json(results, RESULTS_PATH)
        save_json(traces, TRACE_PATH)

    passed = evaluate(results, questions, expected, kb_ids)
    sys.exit(0 if passed == len(questions) else 1)


if __name__ == "__main__":
    main()
