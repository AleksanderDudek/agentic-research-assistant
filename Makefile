.PHONY: install dev test lint eval eval-structural eval-langsmith sync-prompts serve

install:        ## Install runtime dependencies
	pip install -r requirements.txt

dev:            ## Install runtime + dev/test dependencies
	pip install -r requirements-dev.txt

test:           ## Run the offline test suite
	pytest -q

lint:           ## Lint with ruff
	ruff check .

eval:           ## Full evaluation (structural + LLM judges), local backend
	python -m evals.run_eval

eval-structural: ## Deterministic structural evaluators only (free, no LLM)
	python -m evals.run_eval --structural-only

eval-langsmith: ## Run evaluation through LangSmith (traced; needs LANGSMITH_API_KEY)
	python -m evals.run_eval --backend langsmith

sync-prompts:   ## Push local prompts to the LangSmith Prompt Hub
	python -m scripts.sync_prompts

serve:          ## Run the HTTP API locally
	uvicorn server:app --host 0.0.0.0 --port 8000 --reload
