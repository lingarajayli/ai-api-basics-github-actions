import urllib.error
import urllib.parse
import urllib.request
import json
import os

from dotenv import load_dotenv
from openai import APIConnectionError, APIStatusError, OpenAI


def load_api_key() -> str:
    load_dotenv()

    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise ValueError("OPENROUTER_API_KEY was not found in the .env file")

    return api_key


def load_model() -> str:
    return os.getenv("OPENROUTER_MODEL", "openrouter/free")


def create_client(api_key: str) -> OpenAI:
    return OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )


def send_prompt(client: OpenAI, model: str, user_prompt: str) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "You are a DevOps error analyser. "
                "Return only valid JSON. Do not use Markdown code blocks. "
                "Use exactly these fields: error_type, likely_cause, severity, "
                "recommended_action, needs_human_review. "
                "severity must be one of: low, medium, high, critical. "
                "needs_human_review must be true or false."
                "When severity is high or critical, needs_human_review must be true. "
            ),
        },
        {
            "role": "user",
            "content": user_prompt,
        },
    ]

    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
        )

        assistant_message = response.choices[0].message.content

        if not assistant_message:
            raise ValueError("The model returned an empty response")

        return assistant_message

    except APIConnectionError:
        raise RuntimeError(
            "Unable to connect to OpenRouter. Check your internet connection."
        )

    except APIStatusError as error:
        raise RuntimeError(
            f"OpenRouter returned status code {error.status_code}."
        )


def validate_response(response_text: str) -> dict:
    try:
        response_data = json.loads(response_text)

    except json.JSONDecodeError as error:
        raise ValueError("The model did not return valid JSON") from error

    required_fields = {
        "error_type",
        "likely_cause",
        "severity",
        "recommended_action",
        "needs_human_review",
    }

    missing_fields = required_fields - response_data.keys()

    unexpected_fields = response_data.keys() - required_fields
    
    if unexpected_fields:
        raise ValueError(
            f"Unexpected fields: {', '.join(sorted(unexpected_fields))}"
        )

    if missing_fields:
        raise ValueError(
            f"Missing required fields: {', '.join(sorted(missing_fields))}"
        )

    if not isinstance(response_data["error_type"], str):
        raise ValueError("error_type must be a string")

    if not isinstance(response_data["likely_cause"], str):
        raise ValueError("likely_cause must be a string")

    if not isinstance(response_data["recommended_action"], str):
        raise ValueError("recommended_action must be a string")

    allowed_severities = {"low", "medium", "high", "critical"}

    if response_data["severity"] not in allowed_severities:
        raise ValueError(
            "severity must be one of: low, medium, high, critical"
        )

    if not isinstance(response_data["needs_human_review"], bool):
        raise ValueError("needs_human_review must be true or false")

    return response_data

def read_log_file(file_path: str) -> str:
    try:
        with open(file_path, "r", encoding="utf-8") as log_file:
            log_content = log_file.read().strip()

    except FileNotFoundError:
        raise ValueError(f"Log file was not found: {file_path}")

    except PermissionError:
        raise ValueError(f"Permission denied while reading: {file_path}")

    if not log_content:
        raise ValueError("The log file is empty")

    return log_content

def send_telegram_message(message: str) -> None:
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN was not found in the .env file")

    if not chat_id:
        raise ValueError("TELEGRAM_CHAT_ID was not found in the .env file")

    api_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"

    request_data = urllib.parse.urlencode(
        {
            "chat_id": chat_id,
            "text": message,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        api_url,
        data=request_data,
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            if response.status != 200:
                raise RuntimeError(
                    f"Telegram returned status code {response.status}"
                )

    except urllib.error.HTTPError as error:
        raise RuntimeError(
            f"Telegram returned status code {error.code}"
        ) from error

    except urllib.error.URLError as error:
        raise RuntimeError(
            "Unable to connect to Telegram"
        ) from error

def format_telegram_message(response_data: dict) -> str:
    return (
        "🚨 AI DevOps Error Analysis\n\n"
        f"Error Type: {response_data['error_type']}\n"
        f"Severity: {response_data['severity'].upper()}\n"
        f"Likely Cause: {response_data['likely_cause']}\n"
        f"Recommended Action: {response_data['recommended_action']}\n"
        f"Human Review: {response_data['needs_human_review']}"
    )

def main() -> None:
    api_key = load_api_key()
    model = load_model()
    client = create_client(api_key)

    file_path = input("Enter log file path: ").strip()

    try:
        user_prompt = read_log_file(file_path)

    except ValueError as error:
        print(f"\nError: {error}")
        raise SystemExit(1)

    print("\nLog loaded successfully.")

    try:
        response_text = send_prompt(
            client=client,
            model=model,
            user_prompt=user_prompt,
        )

        response_data = validate_response(response_text)

        print("\nValidated AI response:")
        print(json.dumps(response_data, indent=2))

        telegram_message = format_telegram_message(response_data)

        send_telegram_message(telegram_message)

        print("\nTelegram alert sent successfully.")

    except (RuntimeError, ValueError) as error:
        print(f"\nError: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()