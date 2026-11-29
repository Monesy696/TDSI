"""Atomic, checksummed JSON research checkpoints (no executable deserialization)."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path
import tempfile
from typing import Any


SCHEMA_VERSION = 1


class CheckpointError(ValueError):
    """Malformed, unsupported, or corrupted checkpoint."""


def _canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError) as error:
        raise CheckpointError("checkpoint state must be finite JSON data") from error


def save_checkpoint(path: str | Path, state: Any) -> str:
    """Atomically replace a checkpoint, returning its SHA-256 state digest.

    A digest detects accidental corruption; it is not a signature/authenticity
    guarantee. Schema and interpretation of the inner state belong to callers.
    """
    target = Path(path)
    payload = _canonical(state)
    digest = hashlib.sha256(payload).hexdigest()
    envelope = {"format": "tdsi-core-checkpoint", "schema_version": SCHEMA_VERSION,
                "sha256": digest, "state": json.loads(payload)}
    encoded = _canonical(envelope) + b"\n"
    target.parent.mkdir(parents=True, exist_ok=True)
    temp_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=target.parent,
                                         prefix=f".{target.name}.", delete=False) as stream:
            temp_path = stream.name
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_path, target)
        temp_path = None
    finally:
        if temp_path is not None:
            try:
                os.unlink(temp_path)
            except FileNotFoundError:
                pass
    return digest


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CheckpointError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise CheckpointError(f"non-finite JSON constant: {value}")


def load_checkpoint(path: str | Path) -> Any:
    try:
        envelope = json.loads(Path(path).read_text(encoding="utf-8"),
                              object_pairs_hook=_unique_object,
                              parse_constant=_reject_constant)
    except (UnicodeError, json.JSONDecodeError) as error:
        raise CheckpointError("checkpoint is not valid UTF-8 JSON") from error
    if not isinstance(envelope, dict) or envelope.get("format") != "tdsi-core-checkpoint":
        raise CheckpointError("unrecognized checkpoint format")
    if (type(envelope.get("schema_version")) is not int
            or envelope["schema_version"] != SCHEMA_VERSION):
        raise CheckpointError("unsupported checkpoint schema")
    if "state" not in envelope or not isinstance(envelope.get("sha256"), str):
        raise CheckpointError("checkpoint is missing state or digest")
    if len(envelope["sha256"]) != 64 or any(c not in "0123456789abcdef" for c in envelope["sha256"]):
        raise CheckpointError("checkpoint digest is not a lowercase SHA-256 hex string")
    expected = hashlib.sha256(_canonical(envelope["state"])).hexdigest()
    if not hmac.compare_digest(expected, envelope["sha256"]):
        raise CheckpointError("checkpoint digest mismatch")
    return envelope["state"]
