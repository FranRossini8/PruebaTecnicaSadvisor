import argparse
from pathlib import Path

from agent.config import QUESTIONS_PATH, RESULTS_PATH, TRACE_PATH
from agent.runner import build_agent, load_json, run_questions, save_json


def main() -> None:
    parser = argparse.ArgumentParser(description="Corre el agente de soporte sobre questions.json.")
    parser.add_argument("--questions", type=Path, default=QUESTIONS_PATH)
    parser.add_argument("--output", type=Path, default=RESULTS_PATH)
    args = parser.parse_args()

    results, traces = run_questions(build_agent(), load_json(args.questions))
    save_json(results, args.output)
    save_json(traces, TRACE_PATH)
    print(f"\nRespuestas guardadas en {args.output}")


if __name__ == "__main__":
    main()
