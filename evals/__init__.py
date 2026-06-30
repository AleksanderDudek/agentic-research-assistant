"""Evaluation suite for the research assistant.

Reference-free evaluation: because live web results change daily, we don't
assert exact golden answers. Instead we measure the qualities that actually
matter -- structural contract adherence, on-topic relevance, and faithfulness
(no hallucinated claims). See ``evaluators.py`` and ``run_eval.py``.
"""
