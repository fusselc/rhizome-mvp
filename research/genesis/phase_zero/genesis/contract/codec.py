"""Canonical, integer-only JSON so equal content always means equal bytes."""

import hashlib
import json


class ContractError(ValueError):
    """A packet or answer does not satisfy the published contract."""


def dumps(obj):
    text = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)
    return (text + "\n").encode("ascii")


def _unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ContractError(f"duplicate JSON key {key!r}")
        out[key] = value
    return out


def _reject(token):
    raise ContractError(f"non-integer number {token!r}")


def loads(data):
    try:
        return json.loads(
            data, object_pairs_hook=_unique, parse_float=_reject, parse_constant=_reject
        )
    except ContractError:
        raise
    except (ValueError, RecursionError) as exc:
        raise ContractError(f"invalid JSON: {exc}") from exc


def sha256(data):
    return hashlib.sha256(data).hexdigest()
