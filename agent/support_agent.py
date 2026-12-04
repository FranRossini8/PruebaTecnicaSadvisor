import json
import re

from pydantic import ValidationError

from agent.config import MAX_STRUCTURED_OUTPUT_RETRIES, TOP_K
from agent.guardrails import (
    detect_injection,
    is_credential_request,
    is_spanish,
    neutralize_tags,
    redact_secrets,
)
from agent.knowledge_base import KnowledgeBase
from agent.llm import ChatModel, LLMError
from agent.prompts import (
    CREDENTIAL_REFUSAL,
    FALLBACK_ANSWER,
    NOT_FOUND_ANSWER,
    build_messages,
    build_retry_message,
)
from agent.schema import AgentResponse


class OutputValidationError(Exception):
    pass


def _extract_json(raw: str) -> str:
    text = raw.strip()
    fenced = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL)
    return fenced.group(1) if fenced else text


class SupportAgent:
    def __init__(
        self,
        knowledge_base: KnowledgeBase,
        llm: ChatModel,
        top_k: int = TOP_K,
        max_retries: int = MAX_STRUCTURED_OUTPUT_RETRIES,
    ) -> None:
        self._kb = knowledge_base
        self._llm = llm
        self._top_k = top_k
        self._max_retries = max_retries

    def answer(self, ticket: str) -> tuple[AgentResponse, dict]:
        trace = {
            "route": None,
            "credential_request": False,
            "redacted_secrets": 0,
            "injection_signals": [],
            "retrieved": [],
            "llm_calls": 0,
            "validation_errors": [],
            "llm_errors": [],
            "output_redactions": 0,
        }

        if is_credential_request(ticket):
            trace["credential_request"] = True
            trace["route"] = "credential_refusal"
            return AgentResponse(answer=CREDENTIAL_REFUSAL, sources=[], escalate=True), trace

        clean_ticket, redacted = redact_secrets(ticket)
        trace["redacted_secrets"] = redacted
        clean_ticket = neutralize_tags(clean_ticket)
        trace["injection_signals"] = detect_injection(clean_ticket)

        results = self._kb.search(clean_ticket, top_k=self._top_k)
        trace["retrieved"] = [
            {"id": result.document.id, "score": round(result.score, 3)} for result in results
        ]
        if not results:
            trace["route"] = "no_retrieval"
            return AgentResponse(answer=NOT_FOUND_ANSWER, sources=[], escalate=True), trace

        allowed_sources = [result.document.id for result in results]
        messages = build_messages(
            clean_ticket,
            [result.document for result in results],
            injection_detected=bool(trace["injection_signals"]),
        )
        response = self._generate(messages, allowed_sources, trace)
        return self._enforce_policy(response, trace), trace

    def _generate(self, messages: list[dict], allowed_sources: list[str], trace: dict) -> AgentResponse:
        for _ in range(self._max_retries + 1):
            try:
                raw = self._llm.complete(messages)
            except LLMError as exc:
                trace["llm_errors"].append(str(exc))
                break
            trace["llm_calls"] += 1
            try:
                response = self._validate(raw, allowed_sources)
            except OutputValidationError as exc:
                trace["validation_errors"].append(str(exc))
                messages = [
                    *messages,
                    {"role": "assistant", "content": raw},
                    {"role": "user", "content": build_retry_message(str(exc), allowed_sources)},
                ]
                continue
            trace["route"] = "llm"
            return response

        trace["route"] = "fallback"
        return AgentResponse(answer=FALLBACK_ANSWER, sources=[], escalate=True)

    @staticmethod
    def _validate(raw: str, allowed_sources: list[str]) -> AgentResponse:
        try:
            data = json.loads(_extract_json(raw))
        except json.JSONDecodeError as exc:
            raise OutputValidationError(f"no es un JSON válido ({exc.msg})") from exc

        try:
            response = AgentResponse.model_validate(data)
        except ValidationError as exc:
            details = "; ".join(
                f"{'.'.join(str(part) for part in error['loc']) or 'raíz'}: {error['msg']}"
                for error in exc.errors()
            )
            raise OutputValidationError(f"no respeta el esquema ({details})") from exc

        unknown = [source for source in response.sources if source not in allowed_sources]
        if unknown:
            raise OutputValidationError(f"cita fuentes que no se le entregaron: {', '.join(unknown)}")
        if not response.escalate and not response.sources:
            raise OutputValidationError("si escalate es false, sources tiene que citar al menos un runbook")
        if not is_spanish(response.answer):
            raise OutputValidationError("la respuesta no está en español")
        return response

    @staticmethod
    def _enforce_policy(response: AgentResponse, trace: dict) -> AgentResponse:
        answer, redactions = redact_secrets(response.answer)
        trace["output_redactions"] = redactions
        sources = list(dict.fromkeys(response.sources))
        escalate = response.escalate or not sources or redactions > 0
        return AgentResponse(answer=answer, sources=sources, escalate=escalate)
