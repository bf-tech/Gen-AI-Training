from pathlib import Path

from fastembed import TextEmbedding
from qdrant_client import QdrantClient, models

LAB_DIR = Path(__file__).resolve().parents[1]
BOOKS_FILE = LAB_DIR / "books.txt"
MODEL = "BAAI/bge-small-en-v1.5"
COLLECTION = "books"


def load_titles(source: bytes) -> list[str]:
    lines = (line.strip() for line in source.decode("utf-8-sig").splitlines())
    return [line for line in lines if line and line != "Book-Title"]


class BookIndex:
    def __init__(self, client: QdrantClient, titles: list[str]) -> None:
        self.client = client
        self.embedder = TextEmbedding(model_name=MODEL, cache_dir=str(LAB_DIR / ".cache"))
        vectors = list(self.embedder.passage_embed(titles, batch_size=64))
        self.dimensions = len(vectors[0])
        client.create_collection(
            collection_name=COLLECTION,
            vectors_config=models.VectorParams(size=self.dimensions, distance=models.Distance.COSINE),
        )
        client.upsert(
            collection_name=COLLECTION,
            points=[
                models.PointStruct(id=book_id, vector=vector.tolist(), payload={"title": title})
                for book_id, (title, vector) in enumerate(zip(titles, vectors, strict=True))
            ],
        )

    def count(self) -> int:
        return self.client.count(collection_name=COLLECTION, exact=True).count

    def search(self, query: str, limit: int) -> list[dict[str, str | float]]:
        query_vector = next(self.embedder.query_embed(query))
        matches = self.client.query_points(
            collection_name=COLLECTION,
            query=query_vector.tolist(),
            limit=limit,
            with_payload=["title"],
        ).points
        return [
            {"title": match.payload["title"], "cosine_similarity": round(float(match.score), 4)}
            for match in matches
        ]
