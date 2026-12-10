"""Batch sources not exposed by gnani-vachana's standard job lifecycle."""

from collections.abc import AsyncIterable, Mapping

import httpx

from .prisma import resolve_api_key


async def create_cloud_job(
    paths: list[str],
    *,
    config: Mapping[str, object],
    base_url: str = "https://api.vachana.ai",
    api_key: str | None = None,
) -> str:
    """Create (without starting) a batch job from public HTTPS or S3 paths."""
    if not paths or any(not p.startswith(("https://", "s3://")) for p in paths):
        raise ValueError("Supply public HTTPS or S3 paths")
    async with httpx.AsyncClient(base_url=base_url, timeout=60) as client:
        response = await client.post(
            "/stt/v3/batch/jobs",
            headers={"X-API-Key-ID": resolve_api_key(api_key)},
            json={
                "config": dict(config),
                "source": {
                    "type": "cloud_storage",
                    "auth": {"mode": "public"},
                    "paths": paths,
                },
            },
        )
        response.raise_for_status()
        return str(response.json()["job_id"])


async def upload_batch_file(
    filename: str,
    audio: bytes | AsyncIterable[bytes],
    *,
    config: Mapping[str, object],
    base_url: str = "https://api.vachana.ai",
    api_key: str | None = None,
) -> str:
    """Create a presigned job, upload one file, and return its unstarted job ID."""
    async with httpx.AsyncClient(base_url=base_url, timeout=60) as client:
        response = await client.post(
            "/stt/v3/batch/v2/jobs",
            headers={"X-API-Key-ID": resolve_api_key(api_key)},
            json={
                "config": dict(config),
                "source": {
                    "type": "direct_upload_url",
                    "files": [{"filename": filename}],
                },
            },
        )
        response.raise_for_status()
        job = response.json()
    url = httpx.URL(job["uploads"][0]["url"])
    if url.scheme != "https" or not url.host or url.username or url.password:
        raise ValueError("Gnani returned an invalid upload URL")
    # Storage is a different service. Keep the API key and provider cookies out.
    async with httpx.AsyncClient(timeout=600, follow_redirects=False) as storage:
        try:
            upload = await storage.put(url, content=audio)
            upload.raise_for_status()
        except httpx.HTTPError:
            raise RuntimeError(
                f"Storage upload failed for batch job {job['job_id']}"
            ) from None
    return str(job["job_id"])
