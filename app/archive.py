"""Optional write-only source archive. No SDK import or AWS calls in default mode."""
import base64
import hashlib
import os
import re
from typing import Protocol


class ArchiveUnavailable(RuntimeError):
    """Archive is enabled but cannot safely accept a source."""


class Archive(Protocol):
    def put(self, tenant: str, data: bytes, media_type: str) -> dict | None: ...


class DisabledArchive:
    def put(self, tenant: str, data: bytes, media_type: str) -> None:
        return None


def object_key(tenant: str, data: bytes, media_type: str) -> tuple[str, str]:
    # Only the authenticated, server-selected tenant may define the prefix.
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", tenant):
        raise ValueError("Invalid tenant")
    extensions = {"text/plain": "txt", "application/pdf": "pdf"}
    if media_type not in extensions or not data or len(data) > 10_000_000:
        raise ValueError("Invalid source")
    digest = hashlib.sha256(data).hexdigest()
    return f"policyguard/{tenant}/{digest}.{extensions[media_type]}", digest


class S3Archive:
    def __init__(self, client, bucket: str, owner: str):
        if not bucket or not re.fullmatch(r"[0-9]{12}", owner):
            raise ArchiveUnavailable("Archive configuration incomplete")
        self.client, self.bucket, self.owner = client, bucket, owner

    def put(self, tenant: str, data: bytes, media_type: str) -> dict:
        from botocore.exceptions import BotoCoreError, ClientError
        key, digest = object_key(tenant, data, media_type)
        created = True
        try:
            self.client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=data,
                ContentType=media_type,
                ServerSideEncryption="AES256",
                ChecksumSHA256=base64.b64encode(bytes.fromhex(digest)).decode("ascii"),
                ExpectedBucketOwner=self.owner,
                IfNoneMatch="*",
            )
        except ClientError as exc:
            if (exc.response.get("Error", {}).get("Code") == "PreconditionFailed"
                    and exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode") == 412):
                # Only the service's conditional-write response means an object exists.
                created = False
            else:
                raise ArchiveUnavailable("Source archive unavailable") from exc
        except BotoCoreError as exc:
            raise ArchiveUnavailable("Source archive unavailable") from exc
        return {"key": key, "sha256": digest, "created": created}


def configured_archive() -> Archive:
    mode = os.getenv("POLICYGUARD_ARCHIVE_MODE", "off")
    if mode == "off":
        return DisabledArchive()
    if mode != "s3":
        raise ArchiveUnavailable("Unknown archive mode")
    bucket = os.getenv("POLICYGUARD_S3_BUCKET", "")
    owner = os.getenv("POLICYGUARD_S3_OWNER", "")
    region = os.getenv("AWS_REGION", "")
    if not bucket or not re.fullmatch(r"[0-9]{12}", owner) or not region:
        raise ArchiveUnavailable("Archive configuration incomplete")
    try:
        import boto3
        from botocore.config import Config
        from botocore.exceptions import BotoCoreError
    except ImportError as exc:
        raise ArchiveUnavailable("Install optional AWS dependencies") from exc
    try:
        client = boto3.client("s3", region_name=region, config=Config(
            connect_timeout=3, read_timeout=15,
            retries={"mode": "standard", "total_max_attempts": 2},
        ))
    except BotoCoreError as exc:
        raise ArchiveUnavailable("Source archive unavailable") from exc
    return S3Archive(client, bucket, owner)
