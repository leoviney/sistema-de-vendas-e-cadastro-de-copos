import streamlit as st

from catalogo_db import (
    CatalogoDBError,
    admin_is_configured,
    authenticate_admin,
    create_product,
    get_products_for_admin,
    get_recent_orders,
    update_order_status,
    update_product,
)


STATUS_PEDIDOS = [
    "Novo",
    "Confirmado",
    "Em produção",
    "Pronto",
    "Entregue",
    "Cancelado",
]


def _parse_colors(value: str) -> list[str]:
    return list(dict.fromkeys(color.strip() for color in value.split(",") if color.strip()))


def _parse_capacities(value: str) -> list[int]:
    capacities = []
    for item in value.split(","):
        item = item.strip()
        if item:
            capacity = int(item)
            if capacity <= 0:
                raise ValueError("As capacidades precisam ser maiores que zero.")
            if capacity not in capacities:
                capacities.append(capacity)
    return capacities


st.title("Painel da loja")

if not admin_is_configured():
    st.error(
        "O painel não está configurado. Confira as credenciais administrativas "
        "do Supabase em CONFIGURACAO.md."
    )
    st.stop()

if not st.session_state.get("admin_authenticated", False):
    with st.form("admin_login"):
        username = st.text_input("Usuário")
        password = st.text_input("Senha", type="password")
        login_submitted = st.form_submit_button("Entrar", type="primary")

    if login_submitted:
        if authenticate_admin(username, password):
            st.session_state["admin_authenticated"] = True
            st.session_state["admin_login_failed"] = False
            st.rerun()
        st.session_state["admin_login_failed"] = True

    if st.session_state.get("admin_login_failed", False):
        st.error("Usuário ou senha incorretos.")
    st.stop()

if st.button("Sair", key="admin_logout"):
    st.session_state["admin_authenticated"] = False
    st.rerun()

try:
    products = get_products_for_admin()
    orders = get_recent_orders(limit=100)
except CatalogoDBError as error:
    st.error(f"Não foi possível carregar os dados da loja. {error}")
    st.stop()

st.subheader("Pedidos")
if not orders:
    st.info("Ainda não há pedidos.")
else:
    orders_table = [
        {
            "Data": order.get("created_at", ""),
            "Cliente": order.get("customer_name", ""),
            "Produto": order.get("product_name", ""),
            "Quantidade": order.get("quantity", 0),
            "Status": order.get("status", ""),
        }
        for order in orders
    ]
    st.dataframe(
        orders_table,
        hide_index=True,
        alt="Pedidos recentes com cliente, produto, quantidade e status.",
    )

    orders_by_id = {str(order["id"]): order for order in orders}
    selected_order_id = st.selectbox(
        "Pedido para atualizar",
        list(orders_by_id),
        format_func=lambda order_id: (
            f"{orders_by_id[order_id].get('customer_name', 'Cliente')} — "
            f"{orders_by_id[order_id].get('product_name', 'Produto')} "
            f"({order_id[:8]})"
        ),
    )
    selected_order = orders_by_id[selected_order_id]
    current_status = selected_order.get("status")
    status_index = (
        STATUS_PEDIDOS.index(current_status)
        if current_status in STATUS_PEDIDOS
        else 0
    )
    new_status = st.selectbox(
        "Status do pedido",
        STATUS_PEDIDOS,
        index=status_index,
        key=f"order_status_{selected_order_id}",
    )
    if st.button("Atualizar status", key="update_order_status"):
        try:
            update_order_status(selected_order_id, new_status)
        except CatalogoDBError as error:
            st.error(f"Não foi possível atualizar o pedido. {error}")
        else:
            st.success("Status do pedido atualizado.")
            st.rerun()

st.subheader("Catálogo de produtos")
product_ids = [str(product["id"]) for product in products]
product_by_id = {str(product["id"]): product for product in products}
selected_product_id = st.selectbox(
    "Produto",
    ["__new__", *product_ids],
    format_func=lambda product_id: (
        "Adicionar produto"
        if product_id == "__new__"
        else product_by_id[product_id]["name"]
    ),
)
selected_product = product_by_id.get(selected_product_id)
form_suffix = selected_product_id

with st.form("product_form"):
    name = st.text_input(
        "Nome do produto",
        value=selected_product.get("name", "") if selected_product else "",
        key=f"product_name_{form_suffix}",
    )
    description = st.text_area(
        "Descrição",
        value=selected_product.get("description", "") if selected_product else "",
        key=f"product_description_{form_suffix}",
    )
    colors = st.text_input(
        "Cores (separadas por vírgula)",
        value=", ".join(selected_product.get("colors", []))
        if selected_product
        else "",
        key=f"product_colors_{form_suffix}",
    )
    capacities = st.text_input(
        "Capacidades em ml (separadas por vírgula)",
        value=", ".join(
            str(capacity)
            for capacity in selected_product.get("capacities_ml", [])
        )
        if selected_product
        else "",
        key=f"product_capacities_{form_suffix}",
    )
    acetate_available = st.checkbox(
        "Disponibiliza caixa de acetato",
        value=selected_product.get("acetate_available", False)
        if selected_product
        else False,
        key=f"product_acetate_{form_suffix}",
    )
    active = st.checkbox(
        "Produto ativo no catálogo público",
        value=selected_product.get("active", True) if selected_product else True,
        key=f"product_active_{form_suffix}",
    )
    product_submitted = st.form_submit_button(
        "Salvar produto" if selected_product else "Adicionar produto",
        type="primary",
    )

if product_submitted:
    if not name.strip():
        st.error("Informe o nome do produto.")
    else:
        try:
            product = {
                "name": name.strip(),
                "description": description.strip(),
                "colors": _parse_colors(colors),
                "capacities_ml": _parse_capacities(capacities),
                "acetate_available": acetate_available,
                "active": active,
            }
        except ValueError as error:
            st.error(f"Capacidades inválidas. {error}")
        else:
            try:
                if selected_product:
                    update_product(selected_product_id, product)
                else:
                    create_product(product)
            except CatalogoDBError as error:
                st.error(f"Não foi possível salvar o produto. {error}")
            else:
                st.success("Produto salvo.")
                st.rerun()
