from typing import Any

from dotenv import load_dotenv
from fastapi.encoders import jsonable_encoder
from mcp.server.fastmcp import FastMCP

from src.dependencies import get_retrieval_service


load_dotenv()


mcp = FastMCP(
    "Policy Search",
    host="127.0.0.1",
    port=8002,
    json_response=True,
    stateless_http=True,
)


def success(data: Any) -> dict[str, Any]:
    return {
        "success": True,
        "data": jsonable_encoder(data),
    }


def failure(error: Exception) -> dict[str, Any]:
    return {
        "success": False,
        "error_type": type(error).__name__,
        "error": str(error),
    }


@mcp.tool()
def search_policies(
    query: str,
    top_k: int = 3,
    document_type: str | None = None,
    version: str | None = None,
    access_label: str | None = None,
    rerank: bool = True,
) -> dict[str, Any]:
    """
    Search the policy knowledge base for evidence relevant to a question.

    Use this tool whenever the user asks about a policy, rule,
    requirement, process, responsibility, eligibility condition,
    escalation procedure or complaint-handling procedure.

    query is the policy question or search phrase.

    top_k controls how many policy chunks are returned.

    document_type, version and access_label are optional metadata
    filters. Do not invent filter values that the user did not provide.

    rerank applies deterministic keyword reranking to the retrieved
    policy chunks.
    """
    service = get_retrieval_service()

    try:
        results = service.retrieve(
            query=query,
            top_k=top_k,
            document_type=document_type,
            version=version,
            access_label=access_label,
            rerank=rerank,
        )

        return success(
            {
                "query": query,
                "top_k": top_k,
                "reranking_enabled": rerank,
                "filters": {
                    "document_type": document_type,
                    "version": version,
                    "access_label": access_label,
                },
                "results": results,
                "result_count": len(results),
            }
        )

    except (
        ValueError,
        FileNotFoundError,
    ) as exc:
        return failure(exc)

    except Exception as exc:
        return failure(exc)


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
    )