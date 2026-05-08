from __future__ import annotations

import asyncio
from typing import Any

from fastmcp import Client

from mcp_server import mcp


def _content_to_python(result: Any) -> Any:
    if not result:
        return None

    if getattr(result, "is_error", False):
        raise RuntimeError(str(result))
    if hasattr(result, "data"):
        return result.data
    if hasattr(result, "structured_content") and result.structured_content is not None:
        structured = result.structured_content
        if isinstance(structured, dict) and set(structured) == {"result"}:
            return structured["result"]
        return structured

    content = result.content[0] if hasattr(result, "content") else result[0]
    if hasattr(content, "structured_content") and content.structured_content is not None:
        return content.structured_content
    if hasattr(content, "text"):
        return content.text
    return content


async def _call_tool(name: str, arguments: dict[str, Any] | None = None) -> Any:
    async with Client(mcp) as client:
        result = await client.call_tool(name, arguments or {})
    return _content_to_python(result)


def _run_async(coro: Any) -> Any:
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)

    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


def list_tax_documents() -> list[str]:
    documents = _run_async(_call_tool("list_tax_documents"))
    return documents if isinstance(documents, list) else []


def read_fbr_rules() -> str:
    rules = _run_async(_call_tool("get_fbr_rules"))
    return str(rules or "")


def run_tax_calculation(sale_amount: float, is_registered: bool) -> dict[str, Any]:
    result = _run_async(
        _call_tool(
            "calculate_sales_tax",
            {"sale_amount": float(sale_amount), "buyer_registered": bool(is_registered)},
        )
    )
    if not isinstance(result, dict):
        raise RuntimeError("MCP server returned an unexpected tax calculation response.")
    return result
