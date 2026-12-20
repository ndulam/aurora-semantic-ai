
from openai import OpenAI

from config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    validate_openai_config,
)

from services.openai_agent import OpenAIAgent

from services.assistant_adapter import (
    create_agent_runner,
)

from services.ai_comparison_service import (
    AIComparisonService,
)


class LiveComparisonFactory:

    def __init__(
            self,
            client=None,
            model=None,
    ):

        if client is None:

            validate_openai_config()

            client = OpenAI(
                api_key=OPENAI_API_KEY,
                timeout=60.0,
                max_retries=0,
            )

        self.client = client

        self.model = model or OPENAI_MODEL

        if (
                not isinstance(self.model, str)
                or not self.model.strip()
        ):

            raise ValueError(
                "A valid OpenAI model is required."
            )

    def __call__(self, knowledge_service):

        agent = OpenAIAgent(
            knowledge_service=knowledge_service,
            client=self.client,
            model=self.model,
        )

        runner = create_agent_runner(
            agent
        )

        return AIComparisonService(
            knowledge_service=knowledge_service,
            agent_runner=runner,
            client=self.client,
            model=self.model,
        )
