import hmac
import os
from functools import lru_cache
from typing import Any

import httpx
import streamlit as st
from postgrest.exceptions import APIError
from streamlit.errors import StreamlitSecretNotFoundError
from supabase import Client, create_client


class CatalogoDBError(Exception):
    """Erro de configuração ou comunicação com o banco do catálogo."""


def get_setting(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if value:
        return value

    try:
        return str(st.secrets.get(name, "") or "").strip()
    except StreamlitSecretNotFoundError:
        return ""


def public_database_is_configured() -> bool:
    return bool(get_setting("SUPABASE_URL") and get_setting("SUPABASE_ANON_KEY"))


def admin_is_configured() -> bool:
    return all(
        get_setting(name)
        for name in (
            "SUPABASE_URL",
            "SUPABASE_SERVICE_ROLE_KEY",
            "ADMIN_USERNAME",
            "ADMIN_PASSWORD",
        )
    )


def authenticate_admin(username: str, password: str) -> bool:
    configured_username = get_setting("ADMIN_USERNAME")
    configured_password = get_setting("ADMIN_PASSWORD")
    if not configured_username or not configured_password:
        return False
    return hmac.compare_digest(
        username.encode("utf-8"), configured_username.encode("utf-8")
    ) and hmac.compare_digest(
        password.encode("utf-8"), configured_password.encode("utf-8")
    )


@lru_cache(maxsize=2)
def _client(role: str) -> Client:
    if role == "public":
        key_name = "SUPABASE_ANON_KEY"
    elif role == "admin":
        key_name = "SUPABASE_SERVICE_ROLE_KEY"
    else:
        raise ValueError(f"Perfil de banco desconhecido: {role}")

    url = get_setting("SUPABASE_URL")
    key = get_setting(key_name)
    if not url or not key:
        raise CatalogoDBError(
            "Supabase não configurado. Siga as instruções de CONFIGURACAO.md."
        )

    try:
        return create_client(url, key)
    except ValueError as error:
        raise CatalogoDBError(
            "A URL ou a chave do Supabase está inválida. Revise os Secrets."
        ) from error


def _execute(query: Any) -> list[dict[str, Any]]:
    try:
        response = query.execute()
    except APIError as error:
        raise CatalogoDBError(
            f"O Supabase recusou a operação: {error}"
        ) from error
    except httpx.HTTPError as error:
        raise CatalogoDBError(
            "Não foi possível conectar ao Supabase. Verifique a conexão e tente novamente."
        ) from error
    return response.data or []


def get_active_products() -> list[dict[str, Any]]:
    return _execute(
        _client("public")
        .table("products")
        .select("id, name, description, colors, capacities_ml, acetate_available")
        .eq("active", True)
        .order("name")
    )


def submit_order(order: dict[str, Any]) -> dict[str, Any]:
    _execute(
        _client("public")
        .table("orders")
        .insert(order, returning="minimal")
    )
    return {"id": order["id"]}


def get_products_for_admin() -> list[dict[str, Any]]:
    return _execute(
        _client("admin")
        .table("products")
        .select("*")
        .order("name")
    )


def create_product(product: dict[str, Any]) -> dict[str, Any]:
    records = _execute(_client("admin").table("products").insert(product))
    if not records:
        raise CatalogoDBError("O banco não confirmou o cadastro do produto.")
    return records[0]


def update_product(product_id: str, product: dict[str, Any]) -> dict[str, Any]:
    records = _execute(
        _client("admin")
        .table("products")
        .update(product)
        .eq("id", product_id)
    )
    if not records:
        raise CatalogoDBError("O produto não foi encontrado para atualização.")
    return records[0]


def get_recent_orders(limit: int = 500) -> list[dict[str, Any]]:
    return _execute(
        _client("admin")
        .table("orders")
        .select("*")
        .order("created_at", desc=True)
        .limit(limit)
    )


def update_order_status(order_id: str, status: str) -> dict[str, Any]:
    records = _execute(
        _client("admin")
        .table("orders")
        .update({"status": status})
        .eq("id", order_id)
    )
    if not records:
        raise CatalogoDBError("O pedido não foi encontrado para atualização.")
    return records[0]
