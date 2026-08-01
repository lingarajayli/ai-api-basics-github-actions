# AI API Basics

A beginner-friendly Python project that calls an AI model through the OpenRouter API.

The project started as a single-prompt script and now supports a multi-turn terminal chatbot with conversation history.

## Current Features

- Loads secrets from a local `.env` file
- Uses OpenRouter through the OpenAI Python SDK
- Uses a configurable model
- Accepts multiple prompts in one terminal session
- Preserves conversation history
- Uses a system message to guide the assistant
- Rejects empty prompts
- Supports `exit` and `quit`
- Handles API connection and status errors
- Keeps configuration, input, client creation, API calls, and application flow in separate functions

## Application Flow

```text
Start
  |
  v
Load environment variables
  |
  v
Validate API key
  |
  v
Load model name
  |
  v
Create OpenRouter client
  |
  v
Create system message
  |
  v
Read user prompt
  |
  v
Add prompt to conversation history
  |
  v
Send complete message history to the model
  |
  v
Print and store the assistant response
  |
  v
Repeat until exit or quit
```

## Project Structure

```text
ai-api-basics/
├── src/
│   └── main.py
├── .env
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

> `.env` contains the real API key and must never be committed.

## Requirements

- Python 3
- An OpenRouter account
- An OpenRouter API key
- Internet access

## Setup

### 1. Clone the repository

```bash
git clone git@gitlab.com:ai-devops-automation-lab/ai-api-basics.git
cd ai-api-basics
```

### 2. Create a virtual environment

```bash
python3 -m venv .venv
```

A virtual environment keeps this project's Python packages separate from the operating system and other Python projects.

### 3. Activate the virtual environment

```bash
source .venv/bin/activate
```

After activation, the terminal prompt should begin with:

```text
(.venv)
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

The project uses:

- `openai` to call the OpenRouter-compatible API
- `python-dotenv` to load local environment variables

### 5. Create the local environment file

```bash
cp .env.example .env
```

Edit `.env`:

```env
OPENROUTER_API_KEY=your_real_api_key_here
OPENROUTER_MODEL=openrouter/free
```

Never paste the real key into source code, screenshots, documentation, commits, or public AI chats.

## Environment Variables

### `OPENROUTER_API_KEY`

The secret used to authenticate with OpenRouter.

### `OPENROUTER_MODEL`

The model name sent to OpenRouter.

The default value is:

```env
OPENROUTER_MODEL=openrouter/free
```

If this variable is missing, the application also uses `openrouter/free`.

## Run the Chatbot

```bash
python src/main.py
```

Example:

```text
AI Chat started.
Model: openrouter/free
Type 'exit' or 'quit' to stop.

You: What is Docker?

Assistant: Docker is a platform for packaging and running applications in containers.

You: How is it different from Kubernetes?

Assistant: Docker builds and runs containers, while Kubernetes manages containers across multiple systems.

You: Which one did I ask about first?

Assistant: You asked about Docker first.

You: exit
Chat ended.
```

The final question proves that conversation history is working.

## Complete Python Code

```python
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


def send_messages(
    client: OpenAI,
    model: str,
    messages: list[dict[str, str]],
) -> str:
    try:
        response = client.chat.completions.create(
            model=model,
            messages=messages,
        )

        assistant_message = response.choices[0].message.content

        if not assistant_message:
            return "Error: The model returned an empty response."

        return assistant_message

    except APIConnectionError:
        return "Error: Unable to connect to OpenRouter. Check your internet connection."

    except APIStatusError as error:
        return f"Error: OpenRouter returned status code {error.status_code}."


def main() -> None:
    api_key = load_api_key()
    model = load_model()
    client = create_client(api_key)

    messages = [
        {
            "role": "system",
            "content": (
                "You are a helpful AI learning assistant. "
                "Use simple English and concise explanations."
            ),
        }
    ]

    print("AI Chat started.")
    print(f"Model: {model}")
    print("Type 'exit' or 'quit' to stop.\n")

    while True:
        user_prompt = input("You: ").strip()

        if user_prompt.lower() in {"exit", "quit"}:
            print("Chat ended.")
            break

        if not user_prompt:
            print("Error: Prompt cannot be empty.\n")
            continue

        messages.append(
            {
                "role": "user",
                "content": user_prompt,
            }
        )

        assistant_response = send_messages(
            client=client,
            model=model,
            messages=messages,
        )

        print(f"\nAssistant: {assistant_response}\n")

        if not assistant_response.startswith("Error:"):
            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_response,
                }
            )


if __name__ == "__main__":
    main()
```

## Function Responsibilities

### `load_api_key()`

```text
Load .env
→ Read OPENROUTER_API_KEY
→ Validate it
→ Return it
```

This function raises an error when the API key is missing.

### `load_model()`

```text
Read OPENROUTER_MODEL
→ Use openrouter/free when it is missing
```

This prevents the model name from being hard-coded throughout the application.

### `create_client()`

```text
Receive API key
→ Configure the OpenRouter base URL
→ Return an OpenAI client
```

OpenRouter supports an API format compatible with the OpenAI SDK.

### `send_messages()`

```text
Receive client, model, and message history
→ Send API request
→ Validate response
→ Handle common API errors
→ Return text
```

### `main()`

```text
Load configuration
→ Create client
→ Initialize history
→ Run chat loop
→ Coordinate all other functions
```

## Messages and Roles

The API receives a list of message dictionaries.

Example:

```python
messages = [
    {
        "role": "system",
        "content": "You are a helpful AI learning assistant.",
    },
    {
        "role": "user",
        "content": "What is Docker?",
    },
    {
        "role": "assistant",
        "content": "Docker packages applications into containers.",
    },
]
```

### System role

Defines the assistant's general behaviour.

### User role

Stores what the user asks.

### Assistant role

Stores the model's previous replies.

## Conversation History

The model does not automatically remember earlier terminal requests.

The application provides memory by sending the full `messages` list with every API request.

```text
Request 1:
system + user question 1

Request 2:
system + user question 1 + assistant answer 1 + user question 2
```

This is called conversation context.

The history exists only in memory while the Python process is running. It disappears after the application exits.

## The Chat Loop

```python
while True:
```

This creates a loop with no fixed ending.

The loop stops here:

```python
if user_prompt.lower() in {"exit", "quit"}:
    break
```

The set:

```python
{"exit", "quit"}
```

contains the accepted stop commands.

## Input Validation

The prompt is cleaned with:

```python
user_prompt = input("You: ").strip()
```

`.strip()` removes spaces and newline characters from both ends.

An empty prompt does not stop the program:

```python
if not user_prompt:
    print("Error: Prompt cannot be empty.\n")
    continue
```

`continue` skips the remaining code in the current loop and asks for another prompt.

## Error Handling

### Connection error

```python
except APIConnectionError:
```

Possible causes include:

- No internet connection
- DNS failure
- OpenRouter temporarily unavailable
- Network or firewall problems

### API status error

```python
except APIStatusError as error:
```

Possible causes include:

- Invalid API key
- Rate limit reached
- Model unavailable
- Account or provider restriction
- Invalid request

### Empty model response

```python
if not assistant_message:
```

This prevents the application from treating an empty API response as a valid answer.

## Why Error Messages Are Not Added to History

The program checks:

```python
if not assistant_response.startswith("Error:"):
```

Only successful model responses are stored.

This prevents local error text from becoming part of the AI conversation.

## Type Hints

Examples:

```python
def load_api_key() -> str:
```

This indicates that the function should return a string.

```python
def create_client(api_key: str) -> OpenAI:
```

This indicates:

- `api_key` should be a string
- the function should return an `OpenAI` client

```python
messages: list[dict[str, str]]
```

This means:

- `messages` is a list
- every list item is a dictionary
- dictionary keys and values are strings

Type hints improve readability and editor support. Python does not automatically enforce them at runtime.

## Security

The `.gitignore` file should contain:

```gitignore
.venv/
.env
__pycache__/
*.pyc
```

Verify that `.env` is ignored:

```bash
git check-ignore -v .env
```

Verify that `.env` is not tracked:

```bash
git ls-files .env
```

Expected output:

```text
No output
```

Check staged changes before every commit:

```bash
git diff --cached
```

Never print the API key:

```python
print(api_key)
```

Never commit:

- `.env`
- API keys
- access tokens
- passwords
- credentials
- private configuration

If a real key is accidentally committed or shared, revoke it immediately and create a new one.

## Troubleshooting

### `OPENROUTER_API_KEY was not found`

Check that:

- `.env` exists in the project root
- the variable name is exactly `OPENROUTER_API_KEY`
- there are no unnecessary spaces around the variable name
- the script is run from the project directory

### Authentication or status-code error

Check:

- the key is valid
- the key has not been revoked
- OpenRouter account access
- model availability
- rate limits

Do not paste the key into the terminal output shared for troubleshooting.

### Connection error

Test internet and DNS:

```bash
curl -I https://openrouter.ai
```

### Model gives unrelated answers

Start a new chat session by exiting and running the application again.

The current project does not yet support clearing history during a running session.

## Git Workflow

Check changes:

```bash
git status
git diff
git diff --check
```

Stage:

```bash
git add src/main.py .env.example README.md
```

Commit:

```bash
git commit -m "docs: document multi-turn chatbot"
```

Push:

```bash
git push
```

## What This Project Teaches

- Calling an AI model through an API
- Loading secrets securely
- Environment variables
- Python functions
- Function parameters and return values
- Type hints
- API clients
- System, user, and assistant messages
- Conversation context
- Lists and dictionaries
- Loops
- Input validation
- Exception handling
- Separation of responsibilities

## Current Limitation

Conversation history keeps growing during the session.

Every API request sends the full history again, which can:

- consume more tokens
- increase cost
- increase response time
- eventually exceed the model's context window

A later improvement will limit or summarize old messages.

## Next Improvement

Add structured JSON output and validate it in Python.

This will teach the application to request predictable fields instead of receiving only free-form text.
