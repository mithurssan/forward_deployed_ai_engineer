# Retrieval Service Contract

## Purpose 

The retrieval service searches the policy vector index and returns relevant chunks with scores and source metadata.

## Python interface

```python
RetrievalService.retrieve(
    query,
    top_k=5,
    document_type=None,
    version=None,
    access_label=None,
    rerank=False,
)
```

## Input

```json
{
    "query": "How quickly must customer complaints be acknowledged?",
    "top_k": 5,
    "document_type": "Policy",
    "version": "3.0",
    "access_label": "Internal",
    "rerank": true
}
```

### Input fields

- `query`: Required search question.
- `top_k`: Number of results to return. Must be at least `1`.
- `document_type`: Optional document-type filter.
- `version`: Optional document-version filter.
- `access_label`: Optional access-label filter.
- `rerank`: Enables deterministic keyword reranking.

Filter values must match the stored metadata values exactly.

## Output

The service returns a list of retrieved chunks:

```json
[
    {
        "chunk_id": "KB-001_structure_006",
        "text": "Acknowledgement records the date, channel and summary.",
        "score": 0.7592,
        "distance": 0.2408,
        "original_score": 0.7592,
        "rerank_score": 2,
        "matched_terms": [
            "customer",
            "complaints"
        ],
        "metadata": {
            "source_id": "KB-001",
            "title": "Enterprise Complaint Management Policy",
            "document_type": "Policy",
            "version": "3.0",
            "effective_date": "2026-01-01",
            "access_label": "Internal",
            "heading": "5. Acknowledgement and Ownership",
            "relative_path": "01_Current_Approved_Policies/KB-001_Enterprise_Complaint_Management_Policy.docx"
        }
    }
]
```

`original_score`, `rerank_score`, and `matched_terms` are returned only when reranking is enabled.

## Behaviour

1. Validate `query` and `top_k`.
2. Create an embedding for the query.
3. Apply any metadata filters.
4. Search the vector index.
5. Optionally rerank the candidates.
6. Return the best `top_k` chunks.

A smaller `distance` and higher `score` represent a closer vector match. Scores are ranking values, not confidence percentages.

## Errors

The service raises an error when:

- The query is empty.
- `top_k` is less than `1`.
- API configuration is missing.
- The vector index is missing or empty.
- The embedding provider fails after retries.

## Limitations

- Metadata filters require exact stored values.
- Reranking uses exact-word overlap only.
- Reranking does not recognise synonyms or word variations.
- The service retrieves evidence but does not generate a final answer.