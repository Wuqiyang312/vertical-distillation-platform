from __future__ import annotations


def build_auth_header(api_key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {api_key}"}
