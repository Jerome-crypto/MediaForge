"""MinIO / S3 client and signed-URL helpers.

The architecture doc requires that clients never see raw file URLs. All
downloads and previews go through `signed_url()` which delegates to
boto3's `generate_presigned_url`.
"""
from __future__ import annotations

from functools import lru_cache

import boto3
from botocore.client import Config

from app.core.config import Settings, get_settings


# Buckets defined by `docs/archtecture.md` section 9.
GENERATED_BUCKET = "generated"
UPLOADS_BUCKET = "uploads"
TRANSCRIPTS_BUCKET = "transcripts"
OUTPUTS_BUCKET = "outputs"
EXPORTS_BUCKET = "exports"
VOICES_BUCKET = "voices"
NARRATIONS_BUCKET = "narrations"
AUDIO_PREVIEWS_BUCKET = "audio-previews"
VIDEOS_BUCKET = "videos"
RENDERS_BUCKET = "renders"
PREVIEWS_BUCKET = "previews"
SUBTITLES_BUCKET = "subtitles"
MUSIC_BUCKET = "music"
MEDIA_FRAMES_BUCKET = "media-frames"
TEMPLATES_BUCKET = "templates"

BUCKETS: tuple[str, ...] = (
    UPLOADS_BUCKET,
    TRANSCRIPTS_BUCKET,
    GENERATED_BUCKET,
    OUTPUTS_BUCKET,
    EXPORTS_BUCKET,
    VOICES_BUCKET,
    NARRATIONS_BUCKET,
    AUDIO_PREVIEWS_BUCKET,
    VIDEOS_BUCKET,
    RENDERS_BUCKET,
    PREVIEWS_BUCKET,
    SUBTITLES_BUCKET,
    MUSIC_BUCKET,
    MEDIA_FRAMES_BUCKET,
    TEMPLATES_BUCKET,
)


@lru_cache(maxsize=8)
def _client_for(endpoint: str, access_key: str, secret_key: str, region: str, secure: bool):
    ep = endpoint.strip()
    if not (ep.startswith("http://") or ep.startswith("https://")):
        ep = f"https://{ep}" if secure else f"http://{ep}"

    return boto3.client(
        "s3",
        endpoint_url=ep,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=region,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def get_s3_client(settings: Settings | None = None):
    s = settings or get_settings()
    # include port in endpoint if present (e.g. localhost:9000)
    return _client_for(
        s.minio_endpoint,
        s.minio_access_key,
        s.minio_secret_key,
        s.minio_region,
        s.minio_secure,
    )


def ensure_buckets(settings: Settings | None = None) -> None:
    s = settings or get_settings()
    client = get_s3_client(s)
    cors_configuration = {
        "CORSRules": [
            {
                "AllowedHeaders": ["*"],
                "AllowedMethods": ["GET", "PUT", "POST", "HEAD", "DELETE"],
                "AllowedOrigins": ["*"],
                "ExposeHeaders": ["ETag"],
                "MaxAgeSeconds": 3600,
            }
        ]
    }
    existing = {b["Name"] for b in client.list_buckets().get("Buckets", [])}
    for b in BUCKETS:
        if b not in existing:
            client.create_bucket(Bucket=b)
        try:
            client.put_bucket_cors(Bucket=b, CORSConfiguration=cors_configuration)
        except Exception:
            pass


def signed_url(
    bucket: str,
    key: str,
    *,
    expires_seconds: int = 900,
    method: str = "get_object",
    settings: Settings | None = None,
) -> str:
    s = settings or get_settings()
    # Use the public endpoint for browser-facing presigned URLs so the
    # signature matches the host the client will actually hit.
    client = _client_for(
        s.minio_public_endpoint,
        s.minio_access_key,
        s.minio_secret_key,
        s.minio_region,
        s.minio_secure,
    )
    return client.generate_presigned_url(
        ClientMethod=method,
        Params={"Bucket": bucket, "Key": key},
        ExpiresIn=expires_seconds,
    )


def put_object(bucket: str, key: str, body: bytes, content_type: str | None = None) -> None:
    client = get_s3_client()
    kwargs: dict = {"Bucket": bucket, "Key": key, "Body": body}
    if content_type:
        kwargs["ContentType"] = content_type
    client.put_object(**kwargs)


def get_object(bucket: str, key: str) -> bytes:
    client = get_s3_client()
    response = client.get_object(Bucket=bucket, Key=key)
    return response["Body"].read()


def download_file(bucket: str, key: str, local_path: str | Path) -> None:
    """Stream download an object from storage directly to a local disk file."""
    client = get_s3_client()
    client.download_file(bucket, key, str(local_path))


def upload_file(local_path: str | Path, bucket: str, key: str, content_type: str | None = None) -> None:
    """Stream upload a local disk file directly to storage."""
    client = get_s3_client()
    extra_args = {"ContentType": content_type} if content_type else None
    client.upload_file(str(local_path), bucket, key, ExtraArgs=extra_args)


def presigned_put_url(
    bucket: str,
    key: str,
    content_type: str = "application/octet-stream",
    expires_seconds: int = 3600,
    settings: Settings | None = None,
) -> str:
    """Generate a presigned PUT URL allowing clients to upload directly to storage."""
    s = settings or get_settings()
    client = _client_for(
        s.minio_public_endpoint,
        s.minio_access_key,
        s.minio_secret_key,
        s.minio_region,
        s.minio_secure,
    )
    return client.generate_presigned_url(
        ClientMethod="put_object",
        Params={"Bucket": bucket, "Key": key, "ContentType": content_type},
        ExpiresIn=expires_seconds,
    )