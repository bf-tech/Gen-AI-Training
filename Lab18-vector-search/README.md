# Lab 18 · Vector Search

`search_books` loads the 499 course titles, embeds them with `BAAI/bge-small-en-v1.5`, and stores the 384-dimensional vectors in an in-memory Qdrant collection. It embeds the query with the same model and returns titles ordered by cosine similarity. Gemini chooses the query and explains the results.

The course notebook uses Cloud Storage and a managed Vertex AI Tree-AH index and endpoint. This submission uses Cloud Storage for the file round trip and the accepted local option for embeddings and retrieval.

## Results

- The agent passed `Sci-Fi` to `search_books` and received five ranked titles. *The Hitchhiker's Guide to the Galaxy* ranked first with a cosine similarity of **0.693**. [Agent tool trace](agent-run-evidence.txt)
- The standalone run indexed all **499** titles. The exact-title query `Classical Mythology` returned that title first with a similarity of **1.0000**. [Standalone results](run-evidence.txt)
- The Cloud Storage run uploaded `books.txt` to a private bucket in `us-central1`, verified the downloaded file byte for byte, and deleted both temporary cloud resources. [Cloud Storage record](cloud-storage-evidence.txt)

## Reproduction

```bash
uv pip install -r Lab18-vector-search/requirements.txt
adk web Lab18-vector-search
```

The standalone script uses the same retrieval code and runs without a Gemini key.

```bash
python Lab18-vector-search/search_books.py 'find similar to Sci-Fi' 'Classical Mythology'
```

`books.txt` is from the course repository at commit `110a123`. [Original lab](https://github.com/teachucode-courses/Google-Gemini-ADK-Agents-Lab/tree/110a123d68f127b2c2d98bfa149dec0066c8d0ac/Lab18-vector-search) · [MIT license](../LICENSE)
