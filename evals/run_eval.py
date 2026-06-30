"""Run the evaluation suite over the golden dataset.

Backends:
  local      (default) -- run the pipeline + evaluators here, print a table.
                          Needs only OPENAI_API_KEY.
  langsmith            -- upload the dataset and run via LangSmith evaluate(),
                          with every run/score traced in the LangSmith UI.
                          Needs LANGSMITH_API_KEY (free tier is fine).

Usage:
    python -m evals.run_eval                       # local, all evaluators
    python -m evals.run_eval --structural-only     # skip LLM judges (free/fast)
    python -m evals.run_eval --backend langsmith
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from dotenv import load_dotenv

from core.agent import run_research
from evals.evaluators import ALL_EVALUATORS, STRUCTURAL_EVALUATORS

DATASET_PATH = Path(__file__).parent / "dataset.jsonl"
LANGSMITH_DATASET_NAME = "research-assistant-eval"


def load_examples() -> list[dict]:
    with DATASET_PATH.open() as f:
        return [json.loads(line) for line in f if line.strip()]


def _target(inputs: dict) -> dict:
    """Adapter: dataset inputs -> pipeline output. Shared by both backends."""
    return run_research(inputs["topic"])


def _mean(scores: list[float]) -> float:
    return sum(scores) / len(scores) if scores else 0.0


def run_local(evaluators: list) -> None:
    examples = load_examples()
    print(f"Running {len(examples)} examples x {len(evaluators)} evaluators (local)\n")

    aggregate: dict[str, list[float]] = {}
    for ex in examples:
        inputs = ex["inputs"]
        outputs = _target(inputs)
        print(f"• {inputs['topic']}")
        for ev in evaluators:
            res = ev(inputs, outputs)
            key, score = res["key"], float(bool(res["score"]))
            aggregate.setdefault(key, []).append(score)
            mark = "✓" if score else "✗"
            comment = f"  ({res['comment']})" if res.get("comment") else ""
            print(f"    {mark} {key}{comment}")
        print()

    print("=== Aggregate pass rates ===")
    for key, scores in aggregate.items():
        print(f"  {key:22} {_mean(scores):.0%}  ({sum(scores):.0f}/{len(scores)})")


def run_langsmith(evaluators: list) -> None:
    from langsmith import Client

    client = Client()
    if not client.has_dataset(dataset_name=LANGSMITH_DATASET_NAME):
        dataset = client.create_dataset(dataset_name=LANGSMITH_DATASET_NAME)
        client.create_examples(dataset_id=dataset.id, examples=load_examples())
        print(f"Created LangSmith dataset '{LANGSMITH_DATASET_NAME}'")

    results = client.evaluate(
        _target,
        data=LANGSMITH_DATASET_NAME,
        evaluators=evaluators,
        experiment_prefix="research-assistant",
    )
    print(results)


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Evaluate the research pipeline.")
    parser.add_argument("--backend", choices=["local", "langsmith"], default="local")
    parser.add_argument(
        "--structural-only",
        action="store_true",
        help="Run only deterministic structural evaluators (no LLM judge calls).",
    )
    args = parser.parse_args()

    evaluators = STRUCTURAL_EVALUATORS if args.structural_only else ALL_EVALUATORS
    if args.backend == "local":
        run_local(evaluators)
    else:
        run_langsmith(evaluators)


if __name__ == "__main__":
    main()
