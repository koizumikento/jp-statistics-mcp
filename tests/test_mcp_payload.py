"""Exercise the combined MCP server with non-empty, empty and invalid responses."""

import json

import httpx
import pytest
import respx
from mcp import Client
from mcp.types import TextContent

from boj_stats_mcp.client import BASE_URL
from jp_statistics_mcp import create_server


@pytest.mark.asyncio
@respx.mock
async def test_combined_boj_tool_payload_and_errors() -> None:
    route = respx.get(BASE_URL + "getDataCode").mock(
        side_effect=[
            httpx.Response(200, json={"STATUS": 200, "RESULTSET": [{"VALUES": {"VALUES": [1]}}]}),
            httpx.Response(200, json={"STATUS": 200, "RESULTSET": []}),
        ]
    )
    params = {
        "database": "FM08",
        "series_code": "FXERD04",
        "start_period": "202501",
        "end_period": "202501",
    }
    async with Client(create_server()) as client:
        found = await client.call_tool("get_series_data", params)
        missing = await client.call_tool("get_series_data", params)
        failed = await client.call_tool("get_series_data", {**params, "start_period": "invalid"})

    for result in (found, missing):
        assert not result.is_error
        assert isinstance(result.content[0], TextContent)
        payload = json.loads(result.content[0].text)
        assert payload == result.structured_content
    assert found.structured_content is not None
    assert found.structured_content["RESULTSET"][0]["VALUES"]["VALUES"] == [1]
    assert missing.structured_content is not None
    assert missing.structured_content["RESULTSET"] == []
    assert failed.is_error
    assert isinstance(failed.content[0], TextContent)
    assert route.call_count == 2
