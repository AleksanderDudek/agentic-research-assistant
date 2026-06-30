"""Way 2 (Option B) - native Langflow custom component.

Imports the same reusable core. Load it in Langflow by pointing
LANGFLOW_COMPONENTS_PATH at this folder and launching Langflow from a venv
that can import `core.agent`, e.g.:

    PYTHONPATH=. LANGFLOW_COMPONENTS_PATH=. langflow run
"""
from langflow.custom import Component
from langflow.io import MessageTextInput, Output
from langflow.schema import Data

from core.agent import run_research  # same reusable core


class ResearchAssistantComponent(Component):
    display_name = "Research Assistant"
    description = "3-agent research pipeline (Researcher -> Analyst -> Writer)."
    icon = "search"
    name = "ResearchAssistant"

    inputs = [
        MessageTextInput(
            name="topic",
            display_name="Topic",
            info="The subject to research.",
        ),
    ]
    outputs = [
        Output(display_name="Result", name="result", method="build_result"),
    ]

    def build_result(self) -> Data:
        out = run_research(self.topic)
        return Data(data=out)
