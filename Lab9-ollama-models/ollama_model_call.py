import argparse

from ollama import Client, ResponseError

from ollama_agent.config import API_BASE, MODEL


def main() -> None:
    parser = argparse.ArgumentParser(description="Send one prompt to Ollama.")
    parser.add_argument("prompt", nargs="?", default="Hello, Ollama!")
    args = parser.parse_args()

    try:
        response = Client(host=API_BASE, timeout=120).chat(
            model=MODEL,
            messages=[{"role": "user", "content": args.prompt}],
        )
    except ConnectionError:
        parser.exit(1, f"Cannot reach Ollama at {API_BASE}. Start the Ollama server and try again.\n")
    except ResponseError as error:
        parser.exit(1, f"Ollama returned an error for {MODEL}: {error.error}\n")

    print(response.message.content)


if __name__ == "__main__":
    main()
