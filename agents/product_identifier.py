from textwrap import dedent

from agno.agent import Agent
from agno.models.anthropic import Claude


def get_product_identifier_agent(
    model_id: str = "claude-sonnet-4-5-20250929",
    debug_mode: bool = False,
) -> Agent:
