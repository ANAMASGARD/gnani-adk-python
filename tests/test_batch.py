import httpx
import pytest

from gnani_adk import batch


async def test_storage_upload_is_separate_and_has_no_credentials(monkeypatch):
    seen = []

    async def handle(req):
        seen.append(req)
        if req.method == "POST":
            return httpx.Response(
                201,
                headers={"Set-Cookie": "gnani=private"},
                json={
                    "job_id": "example",
                    "uploads": [{"url": "https://storage.example/upload?sig=test"}],
                },
            )
        assert req.headers.get("x-api-key-id") is None
        assert req.headers.get("authorization") is None
        assert req.headers.get("cookie") is None
        return httpx.Response(200)

    real = httpx.AsyncClient
    monkeypatch.setattr(
        batch.httpx,
        "AsyncClient",
        lambda **kwargs: real(transport=httpx.MockTransport(handle), **kwargs),
    )
    assert (
        await batch.upload_batch_file(
            "input.wav",
            b"audio",
            config={"model": "prisma-v3.0"},
            base_url="https://gnani.example",
            api_key="test",
        )
        == "example"
    )
    assert len(seen) == 2 and seen[0].headers["x-api-key-id"] == "test"
    assert seen[1].content == b"audio"


async def test_presigned_failure_does_not_retry_or_upload(monkeypatch):
    urls = []

    def reject(req):
        urls.append(str(req.url))
        return httpx.Response(404)

    real = httpx.AsyncClient
    monkeypatch.setattr(
        batch.httpx,
        "AsyncClient",
        lambda **kw: real(transport=httpx.MockTransport(reject), **kw),
    )
    with pytest.raises(httpx.HTTPStatusError) as exc:
        await batch.upload_batch_file("input.wav", b"audio", config={}, api_key="test")
    assert exc.value.response.status_code == 404 and len(urls) == 1
