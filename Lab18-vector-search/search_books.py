import argparse
import platform
from contextlib import closing
from datetime import datetime
from hashlib import sha256
from importlib.metadata import version

from qdrant_client import QdrantClient

from book_search_agent.retrieval import BOOKS_FILE, MODEL, BookIndex, load_titles


def main() -> None:
    parser = argparse.ArgumentParser(description="Search the Lab 18 book titles by meaning.")
    parser.add_argument("queries", metavar="QUERY", nargs="+", help="One or more quoted queries")
    args = parser.parse_args()
    queries = [query.strip() for query in args.queries]
    if not all(queries):
        parser.error("Queries must contain text.")

    source = BOOKS_FILE.read_bytes()
    titles = load_titles(source)
    print(f"Lab 18 local run | {datetime.now().astimezone().isoformat(timespec='seconds')}")
    print(f"Python {platform.python_version()} | FastEmbed {version('fastembed')} | Qdrant client {version('qdrant-client')}")
    print(f"Dataset: books.txt | SHA-256: {sha256(source).hexdigest()}")
    print(f"Embedding model: {MODEL}", flush=True)

    with closing(QdrantClient(":memory:")) as client:
        index = BookIndex(client, titles)
        print(f"Indexed {index.count()} of {len(titles)} titles with {index.dimensions} dimensions each.")

        for query in queries:
            print(f"\nQuery: {query}")
            for rank, match in enumerate(index.search(query, limit=5), start=1):
                print(f"{rank}. {match['title']} (cosine similarity {match['cosine_similarity']:.4f})")


if __name__ == "__main__":
    main()
