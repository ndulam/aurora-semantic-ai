
import sys

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(BASE_DIR))

from openai import OpenAI, OpenAIError

from config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    validate_openai_config,
)


def main():

    print("=" * 60)
    print("OPENAI CONNECTION DIAGNOSTICS")
    print("=" * 60)

    validate_openai_config()

    print("API key configured:", bool(OPENAI_API_KEY))
    print("Configured model:", OPENAI_MODEL)

    client = OpenAI(
        api_key=OPENAI_API_KEY,
        timeout=30.0,
        max_retries=0,
    )

    try:

        models = client.models.list()

        print("\nAuthentication: SUCCESS")

        available_models = {
            model.id
            for model in models
        }

        print(
            "Configured model listed:",
            OPENAI_MODEL in available_models,
            )

        print("\nAvailable GPT models:")

        for model in sorted(available_models):

            if model.startswith("gpt-"):
                print(" ", model)

    except OpenAIError as error:

        print("\nConnection: FAILED")

        print(
            "Error type:",
            type(error).__name__,
        )

        print(
            "HTTP status:",
            getattr(error, "status_code", None),
        )

        print(
            "Error code:",
            getattr(error, "code", None),
        )

        sys.exit(1)

    print("\nConnection diagnostics completed.")
    print("No text generation requests performed.")


if __name__ == "__main__":

    main()
