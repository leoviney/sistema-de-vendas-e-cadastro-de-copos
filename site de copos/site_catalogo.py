import urllib.parse
from uuid import uuid4

import streamlit as st

from catalogo_db import (
    CatalogoDBError,
    get_active_products,
    public_database_is_configured,
    submit_order,
)


WHATSAPP_NUMERO = "5571984649947"
ORIENTACOES = ["A definir", "Horizontal", "Vertical", "Transversal"]


def _formatar_capacidade(capacidade_ml: int) -> str:
    if capacidade_ml >= 1000:
        litros = f"{capacidade_ml / 1000:g}".replace(".", ",")
        capacidade_formatada = f"{capacidade_ml:,}".replace(",", ".")
        return f"{litros} L ({capacidade_formatada} ml)"
    return f"{capacidade_ml} ml"


def _link_whatsapp(resumo: str) -> str:
    texto_codificado = urllib.parse.quote(resumo, safe="")
    return f"https://wa.me/{WHATSAPP_NUMERO}?text={texto_codificado}"


def main() -> None:
    st.set_page_config(
        page_title="Personalize seu copo",
        page_icon="🥤",
        layout="centered",
        initial_sidebar_state="collapsed",
    )
    st.markdown(
        """
        <style>
        .stApp {
            background: linear-gradient(160deg, #f7f9fc 0%, #eef3f8 100%);
        }
        .block-container {
            max-width: 900px;
            padding-top: 2.5rem;
            padding-bottom: 3rem;
        }
        h1, h2, h3 {
            color: #172b4d;
        }
        [data-testid="stVerticalBlockBorderWrapper"] {
            background: rgba(255, 255, 255, 0.88);
            border-color: #e1e8f0;
            border-radius: 14px;
        }
        [data-testid="stBaseButton-primary"] {
            background: #176b59;
            border-color: #176b59;
        }
        [data-testid="stBaseButton-primary"]:hover {
            background: #125746;
            border-color: #125746;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.title("🥤 Personalize seu copo")
    st.caption(
        "Monte sua solicitação e receba um orçamento. Você pode registrar o "
        "pedido por aqui ou continuar a conversa pelo WhatsApp."
    )
    if not public_database_is_configured():
        st.warning(
            "O recebimento de pedidos pelo site ainda não está conectado ao banco."
        )
        st.info("A configuração do Supabase está explicada em CONFIGURACAO.md.")
        st.link_button(
            "Falar com a loja pelo WhatsApp",
            _link_whatsapp("Olá! Gostaria de fazer um orçamento de copos personalizados."),
            use_container_width=True,
        )
        return

    try:
        produtos = get_active_products()
    except CatalogoDBError as error:
        st.error(f"Não foi possível carregar o catálogo. {error}")
        return

    if not produtos:
        st.info(
            "Ainda não há produtos disponíveis para pedido. Fale com a loja pelo WhatsApp."
        )
        st.link_button(
            "Falar com a loja pelo WhatsApp",
            _link_whatsapp("Olá! Gostaria de consultar os copos disponíveis."),
            use_container_width=True,
        )
        return

    st.subheader("01 · Produto")
    with st.container(border=True):
        produtos_por_nome = {produto["name"]: produto for produto in produtos}
        nome_produto = st.selectbox("Modelo do copo", list(produtos_por_nome))
        produto = produtos_por_nome[nome_produto]
        if produto.get("description"):
            st.caption(produto["description"])

        coluna_capacidade, coluna_quantidade = st.columns(2)
        capacidades = sorted(
            {int(valor) for valor in produto.get("capacities_ml", []) if int(valor) > 0}
        )
        capacidade_ml: int | None
        with coluna_capacidade:
            if capacidades:
                capacidade_opcoes = [
                    "A definir",
                    *[_formatar_capacidade(valor) for valor in capacidades],
                    "Outra capacidade",
                ]
                capacidade_escolhida = st.selectbox(
                    "Capacidade",
                    capacidade_opcoes,
                )
                if capacidade_escolhida == "Outra capacidade":
                    capacidade_digitada = st.number_input(
                        "Informe a capacidade (ml)",
                        min_value=0,
                        max_value=10000,
                        value=0,
                        step=50,
                    )
                    capacidade_ml = int(capacidade_digitada) or None
                elif capacidade_escolhida == "A definir":
                    capacidade_ml = None
                else:
                    capacidade_ml = next(
                        valor
                        for valor in capacidades
                        if _formatar_capacidade(valor) == capacidade_escolhida
                    )
            else:
                capacidade_digitada = st.number_input(
                    "Capacidade aproximada (ml)",
                    min_value=0,
                    max_value=10000,
                    value=0,
                    step=50,
                    help="Exemplos: 470 ml, 1.000 ml (1 L) ou 2.000 ml (2 L).",
                )
                capacidade_ml = int(capacidade_digitada) or None
        with coluna_quantidade:
            quantidade = st.number_input(
                "Quantidade de peças",
                min_value=1,
                max_value=500,
                value=1,
                step=1,
            )

    st.subheader("02 · Personalização")
    with st.container(border=True):
        coluna_cor, coluna_orientacao = st.columns(2)
        cores_disponiveis = [
            str(cor).strip()
            for cor in produto.get("colors", [])
            if str(cor).strip()
            and str(cor).strip().casefold() not in {"a definir", "outra cor"}
        ]
        cor_personalizada = ""
        outra_cor_selecionada = False
        with coluna_cor:
            if cores_disponiveis:
                opcoes_cor = ["A definir", *cores_disponiveis, "Outra cor"]
                cor_escolhida = st.selectbox(
                    "Cor desejada",
                    opcoes_cor,
                    help="A disponibilidade da cor será confirmada pela loja.",
                )
                if cor_escolhida == "Outra cor":
                    outra_cor_selecionada = True
                    cor_personalizada = st.text_input(
                        "Informe outra cor", placeholder="Ex.: lilás"
                    )
                    cor_final = cor_personalizada.strip()
                elif cor_escolhida == "A definir":
                    cor_final = ""
                else:
                    cor_final = cor_escolhida
            else:
                cor_final = st.text_input(
                    "Cor desejada",
                    placeholder="Informe a cor ou deixe para definir com a loja",
                ).strip()
        with coluna_orientacao:
            orientacao = st.selectbox(
                "Orientação da gravação",
                ORIENTACOES,
            )

        st.markdown("**Tamanho da arte (em centímetros)**")
        coluna_largura, coluna_altura = st.columns(2)
        with coluna_largura:
            largura_cm = st.number_input(
                "Largura (cm)",
                min_value=0.0,
                max_value=200.0,
                value=0.0,
                step=0.5,
                help="Use 0 se a medida ainda não estiver definida.",
            )
        with coluna_altura:
            altura_cm = st.number_input(
                "Altura (cm)",
                min_value=0.0,
                max_value=200.0,
                value=0.0,
                step=0.5,
                help="Use 0 se a medida ainda não estiver definida.",
            )

        caixa_acetato = False
        if produto.get("acetate_available", False):
            caixa_acetato = st.checkbox("Incluir caixa de acetato")
        observacao = st.text_area(
            "Detalhes adicionais (opcional)",
            placeholder="Ex.: nome para gravar, referência da arte ou outra preferência.",
        )

    st.subheader("03 · Seus dados")
    with st.container(border=True):
        coluna_nome, coluna_telefone = st.columns(2)
        with coluna_nome:
            nome_cliente = st.text_input("Nome")
        with coluna_telefone:
            telefone_cliente = st.text_input(
                "Seu WhatsApp / telefone",
                placeholder="Ex.: (71) 99999-9999",
            )

    st.divider()
    if st.button("Enviar pedido", type="primary", use_container_width=True):
        if not nome_cliente.strip():
            st.warning("Informe seu nome para registrar o pedido.")
        elif outra_cor_selecionada and not cor_personalizada.strip():
            st.warning("Informe a cor desejada.")
        elif (largura_cm > 0) != (altura_cm > 0):
            st.warning("Informe as duas medidas da arte ou deixe ambas como 0.")
        else:
            order_id = str(uuid4())
            pedido = {
                "id": order_id,
                "customer_name": nome_cliente.strip(),
                "customer_phone": telefone_cliente.strip(),
                "product_id": produto["id"],
                "product_name": produto["name"],
                "capacity_ml": capacidade_ml,
                "color": cor_final,
                "art_width_cm": largura_cm or None,
                "art_height_cm": altura_cm or None,
                "orientation": orientacao,
                "quantity": int(quantidade),
                "acetate_box": caixa_acetato,
                "notes": observacao.strip(),
                "status": "Novo",
            }
            tamanho_arte = (
                f"{largura_cm:g} cm (largura) x {altura_cm:g} cm (altura)"
                if largura_cm > 0 and altura_cm > 0
                else "A definir"
            )
            detalhes_pedido = (
                f"- *Cliente:* {nome_cliente.strip()}\n"
                f"- *Contato:* {telefone_cliente.strip() or 'Não informado'}\n"
                f"- *Modelo:* {produto['name']}\n"
                f"- *Capacidade:* {_formatar_capacidade(capacidade_ml) if capacidade_ml else 'A definir'}\n"
                f"- *Cor desejada:* {cor_final or 'A definir'}\n"
                f"- *Tamanho da arte:* {tamanho_arte}\n"
                f"- *Orientação da gravação:* {orientacao}\n"
                f"- *Quantidade:* {quantidade}\n"
                f"- *Caixa de acetato:* {'Sim' if caixa_acetato else 'Não'}\n"
                f"- *Detalhes adicionais:* {observacao.strip() or 'Nenhum'}"
            )
            try:
                submit_order(pedido)
            except CatalogoDBError as error:
                st.error(f"O pedido não foi salvo. {error}")
                st.link_button(
                    "Enviar os detalhes pelo WhatsApp",
                    _link_whatsapp(
                        "*SOLICITAÇÃO DE ORÇAMENTO — COPOS PERSONALIZADOS*\n"
                        + detalhes_pedido
                    ),
                    use_container_width=True,
                )
            else:
                resumo = (
                    "*SOLICITAÇÃO DE ORÇAMENTO — COPOS PERSONALIZADOS*\n"
                    f"- *Pedido:* {order_id[:8].upper()}\n"
                    + detalhes_pedido
                )
                st.success(
                    f"Pedido {order_id[:8].upper()} recebido pela loja!"
                )
                st.caption(
                    "Se preferir, você também pode continuar a conversa pelo WhatsApp."
                )
                st.link_button(
                    "Enviar os detalhes pelo WhatsApp",
                    _link_whatsapp(resumo),
                    use_container_width=True,
                )


if __name__ == "__main__":
    main()
