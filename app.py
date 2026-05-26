import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import json
from datetime import datetime, date
from pathlib import Path

from data_loader import (
    load_conferencia,
    load_notas_expedidas,
    merge_dados,
    fmt_brl,
    HORARIOS_FILE,
)

# ── PAGE CONFIG ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Romaneios — Lanlimp/Bunzl",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── GLOBAL CSS ─────────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
/* Sidebar */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #0d2137 0%, #1a3a5c 100%); }
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] .stRadio > div,
[data-testid="stSidebar"] span,
[data-testid="stSidebar"] p { color: #e8edf2 !important; }
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 { color: #ffffff !important; }
[data-testid="stSidebar"] hr { border-color: #2d5a8e; }
[data-testid="stSidebar"] .stSelectbox > div > div { color: #333 !important; }

/* Header banner */
.app-header {
    background: linear-gradient(135deg, #0d2137 0%, #1a5276 60%, #117a65 100%);
    border-radius: 12px;
    padding: 18px 28px;
    margin-bottom: 20px;
    display: flex;
    align-items: center;
    justify-content: space-between;
}
.app-header h1 { color: white; margin: 0; font-size: 1.7rem; }
.app-header p  { color: #b3d4f5; margin: 2px 0 0 0; font-size: 0.9rem; }

/* KPI cards */
.kpi-row { display: flex; gap: 14px; flex-wrap: wrap; margin-bottom: 16px; }
.kpi-card {
    flex: 1; min-width: 140px;
    background: white;
    border-radius: 10px;
    padding: 14px 18px;
    border-left: 5px solid #1a5276;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.kpi-card.green  { border-left-color: #1e8449; }
.kpi-card.orange { border-left-color: #e67e22; }
.kpi-card.red    { border-left-color: #c0392b; }
.kpi-card .label { font-size: 0.75rem; color: #6c7a8d; text-transform: uppercase; letter-spacing: .5px; }
.kpi-card .value { font-size: 1.8rem; font-weight: 700; color: #0d2137; }
.kpi-card .sub   { font-size: 0.8rem; color: #95a5a6; }

/* Status badges */
.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 12px;
    font-size: 0.82rem;
    font-weight: 600;
}
.badge-ok      { background: #d5f5e3; color: #1e8449; }
.badge-warn    { background: #fdebd0; color: #d35400; }
.badge-danger  { background: #fadbd8; color: #c0392b; }

/* Section headers */
.sec-header {
    font-size: 1.15rem;
    font-weight: 700;
    color: #0d2137;
    border-bottom: 2px solid #1a5276;
    padding-bottom: 6px;
    margin: 18px 0 12px 0;
}
</style>
""",
    unsafe_allow_html=True,
)

# ── DATA LOAD ──────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner="Carregando dados...")
def carregar_tudo():
    base, notas_ret, presentes, faltaram = load_conferencia()
    notas = load_notas_expedidas()
    merged = merge_dados(base, notas)
    return base, notas_ret, presentes, faltaram, notas, merged


base, notas_ret, presentes, faltaram, notas, merged = carregar_tudo()

# ── HORÁRIOS (persistent JSON) ─────────────────────────────────────────────────
def load_horarios():
    if HORARIOS_FILE.exists():
        with open(HORARIOS_FILE) as f:
            return json.load(f)
    return {}


def save_horarios(h):
    with open(HORARIOS_FILE, "w", encoding="utf-8") as f:
        json.dump(h, f, ensure_ascii=False, indent=2)


# ── SIDEBAR ────────────────────────────────────────────────────────────────────
st.sidebar.markdown(
    """
    <div style='text-align:center; padding: 10px 0 6px 0;'>
        <div style='font-size:1.4rem; font-weight:800; color:#4fc3f7; letter-spacing:1px;'>LANLIMP</div>
        <div style='font-size:0.7rem; color:#90a4b8; margin-top:2px;'>/ BUNZL</div>
    </div>
    """,
    unsafe_allow_html=True,
)
st.sidebar.markdown("---")
st.sidebar.markdown("### 📦 Acompanhamento")

pagina = st.sidebar.radio(
    "Navegação",
    [
        "🏠 Dashboard",
        "📋 Consultar Romaneios",
        "✅ Status de Conferência",
        "⚠️  Pendências",
        "🚛 Veículos e Motoristas",
        "🕐 Hora de Chegada e Saída",
        "👷 Funcionários",
    ],
    label_visibility="collapsed",
)

st.sidebar.markdown("---")
st.sidebar.markdown("**📅 Filtro de Data**")
datas_disp = sorted(base["DATA"].dropna().unique(), reverse=True)
data_sel = st.sidebar.selectbox(
    "Data",
    ["Todas as datas"] + [str(d) for d in datas_disp],
    label_visibility="collapsed",
)

# apply date filter
if data_sel != "Todas as datas":
    d_filtro = date.fromisoformat(data_sel)
    base_f = base[base["DATA"] == d_filtro]
    merged_f = merged[merged["DATA"] == d_filtro]
    notas_ret_f = notas_ret[notas_ret["DATA"] == d_filtro]
    notas_f = notas[notas["DataMovimento"] == d_filtro]
    presentes_f = presentes[presentes["DATA"] == d_filtro]
    faltaram_f = faltaram[faltaram["DATA"] == d_filtro]
else:
    base_f = base
    merged_f = merged
    notas_ret_f = notas_ret
    notas_f = notas
    presentes_f = presentes
    faltaram_f = faltaram

data_label = data_sel if data_sel != "Todas as datas" else "Todas as datas"

# ── HEADER BANNER ─────────────────────────────────────────────────────────────
icon_map = {
    "🏠 Dashboard": ("🏠", "Dashboard Geral"),
    "📋 Consultar Romaneios": ("📋", "Consultar Romaneios"),
    "✅ Status de Conferência": ("✅", "Status de Conferência"),
    "⚠️  Pendências": ("⚠️", "Pendências"),
    "🚛 Veículos e Motoristas": ("🚛", "Veículos e Motoristas"),
    "🕐 Hora de Chegada e Saída": ("🕐", "Hora de Chegada e Saída"),
    "👷 Funcionários": ("👷", "Controle de Funcionários"),
}
icon, titulo = icon_map.get(pagina, ("📦", pagina))

st.markdown(
    f"""
    <div class="app-header">
        <div>
            <h1>{icon} {titulo}</h1>
            <p>📅 {data_label} &nbsp;|&nbsp; Lanlimp / Bunzl — Acompanhamento de Romaneios</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE: DASHBOARD
# ══════════════════════════════════════════════════════════════════════════════
if pagina == "🏠 Dashboard":

    total_rom = len(base_f)
    total_ok = int((base_f["STATUS"] == "OK").sum())
    total_pend = total_rom - total_ok
    total_erro = int((base_f["ERRO_SEPARACAO"] == "SIM").sum())
    total_notas = int(merged_f["QTD_NOTAS"].sum())
    total_entregues = int(merged_f["QTD_ENTREGUES"].fillna(0).sum())
    valor_total = float(merged_f["VALOR_TOTAL"].fillna(0).sum())
    pct_ok = (total_ok / total_rom * 100) if total_rom else 0

    st.markdown(
        f"""
        <div class="kpi-row">
            <div class="kpi-card">
                <div class="label">Total Romaneios</div>
                <div class="value">{total_rom}</div>
                <div class="sub">{data_label}</div>
            </div>
            <div class="kpi-card green">
                <div class="label">Conferidos OK</div>
                <div class="value">{total_ok}</div>
                <div class="sub">{pct_ok:.0f}% do total</div>
            </div>
            <div class="kpi-card orange">
                <div class="label">Pendências</div>
                <div class="value">{total_pend}</div>
                <div class="sub">romaneios não-OK</div>
            </div>
            <div class="kpi-card red">
                <div class="label">Erros de Separação</div>
                <div class="value">{total_erro}</div>
                <div class="sub">flagados como SIM</div>
            </div>
            <div class="kpi-card">
                <div class="label">Total de Notas</div>
                <div class="value">{total_notas:,}</div>
                <div class="sub">{total_entregues:,} entregues</div>
            </div>
            <div class="kpi-card green">
                <div class="label">Valor Total</div>
                <div class="value" style="font-size:1.2rem;">{fmt_brl(valor_total)}</div>
                <div class="sub">em pedidos</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown('<div class="sec-header">Status de Conferência</div>', unsafe_allow_html=True)
        status_counts = base_f["STATUS"].value_counts().reset_index()
        status_counts.columns = ["Status", "Quantidade"]
        colors_status = {
            "OK": "#2ecc71",
            "COM FALTA": "#e74c3c",
            "FALTA DE QUEIMADOS": "#e67e22",
            "NOTA DE RETORNO": "#3498db",
            "SAIU NOTA": "#9b59b6",
            "FALTA DO RIO": "#c0392b",
        }
        fig_status = px.pie(
            status_counts,
            names="Status",
            values="Quantidade",
            color="Status",
            color_discrete_map=colors_status,
            hole=0.4,
        )
        fig_status.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=300)
        st.plotly_chart(fig_status)

    with col2:
        st.markdown('<div class="sec-header">Romaneios por Separador</div>', unsafe_allow_html=True)
        sep_counts = base_f["SEPARADOR"].value_counts().reset_index()
        sep_counts.columns = ["Separador", "Romaneios"]
        fig_sep = px.bar(
            sep_counts,
            x="Romaneios",
            y="Separador",
            orientation="h",
            color="Romaneios",
            color_continuous_scale="Blues",
        )
        fig_sep.update_layout(
            margin=dict(t=10, b=10, l=10, r=10),
            height=300,
            showlegend=False,
            coloraxis_showscale=False,
            yaxis=dict(categoryorder="total ascending"),
        )
        st.plotly_chart(fig_sep)

    col3, col4 = st.columns(2)

    with col3:
        st.markdown('<div class="sec-header">Carga de Trabalho — Conferentes</div>', unsafe_allow_html=True)
        conf_counts = base_f["CONFERENTE"].value_counts().reset_index()
        conf_counts.columns = ["Conferente", "Romaneios"]
        fig_conf = px.bar(
            conf_counts,
            x="Conferente",
            y="Romaneios",
            color="Romaneios",
            color_continuous_scale="Greens",
            text="Romaneios",
        )
        fig_conf.update_layout(
            margin=dict(t=10, b=10, l=10, r=10),
            height=280,
            showlegend=False,
            coloraxis_showscale=False,
        )
        fig_conf.update_traces(textposition="outside")
        st.plotly_chart(fig_conf)

    with col4:
        st.markdown('<div class="sec-header">Erros de Separação por Separador</div>', unsafe_allow_html=True)
        erros = base_f[base_f["ERRO_SEPARACAO"] == "SIM"]
        if not erros.empty:
            erros_sep = erros["SEPARADOR"].value_counts().reset_index()
            erros_sep.columns = ["Separador", "Erros"]
            fig_err = px.bar(
                erros_sep,
                x="Separador",
                y="Erros",
                color="Erros",
                color_continuous_scale="Reds",
                text="Erros",
            )
            fig_err.update_layout(
                margin=dict(t=10, b=10, l=10, r=10),
                height=280,
                showlegend=False,
                coloraxis_showscale=False,
            )
            fig_err.update_traces(textposition="outside")
            st.plotly_chart(fig_err)
        else:
            st.success("✅ Nenhum erro de separação no período!")

    # Timeline por data (if "Todas as datas")
    if data_sel == "Todas as datas" and "DATA" in base.columns:
        st.markdown('<div class="sec-header">Evolução Diária de Romaneios</div>', unsafe_allow_html=True)
        by_date = base.groupby("DATA").size().reset_index(name="Total")
        by_date_ok = base[base["STATUS"] == "OK"].groupby("DATA").size().reset_index(name="OK")
        by_date = by_date.merge(by_date_ok, on="DATA", how="left").fillna(0)
        by_date["DATA"] = by_date["DATA"].astype(str)
        fig_time = go.Figure()
        fig_time.add_trace(go.Bar(name="Total", x=by_date["DATA"], y=by_date["Total"], marker_color="#1a5276"))
        fig_time.add_trace(go.Bar(name="OK", x=by_date["DATA"], y=by_date["OK"], marker_color="#2ecc71"))
        fig_time.update_layout(
            barmode="overlay",
            margin=dict(t=10, b=10, l=10, r=10),
            height=260,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_time)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: CONSULTAR ROMANEIOS
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "📋 Consultar Romaneios":

    col_f1, col_f2, col_f3, col_f4 = st.columns([2, 2, 2, 2])
    with col_f1:
        busca = st.text_input("🔍 Nº do Romaneio", placeholder="Ex: 261090")
    with col_f2:
        seps = ["Todos"] + sorted(base_f["SEPARADOR"].dropna().unique().tolist())
        sep_sel = st.selectbox("Separador", seps)
    with col_f3:
        confs = ["Todos"] + sorted(base_f["CONFERENTE"].dropna().unique().tolist())
        conf_sel = st.selectbox("Conferente", confs)
    with col_f4:
        status_opts = ["Todos"] + sorted(base_f["STATUS"].dropna().unique().tolist())
        status_sel = st.selectbox("Status", status_opts)

    dados = merged_f.copy()
    if busca:
        try:
            dados = dados[dados["ROMANEIO"] == int(busca)]
        except ValueError:
            pass
    if sep_sel != "Todos":
        dados = dados[dados["SEPARADOR"] == sep_sel]
    if conf_sel != "Todos":
        dados = dados[dados["CONFERENTE"] == conf_sel]
    if status_sel != "Todos":
        dados = dados[dados["STATUS"] == status_sel]

    st.markdown(f"**{len(dados)} romaneio(s) encontrado(s)**")

    cols_show = ["DATA", "ROMANEIO", "SEPARADOR", "QTD_FOLHAS", "CONFERENTE",
                 "ERRO_SEPARACAO", "STATUS", "QTD_NOTAS", "QTD_ENTREGUES",
                 "PLACA", "MOTORISTA", "VALOR_TOTAL"]
    disp = dados[[c for c in cols_show if c in dados.columns]].copy()
    disp["VALOR_TOTAL"] = disp["VALOR_TOTAL"].apply(lambda x: fmt_brl(x) if pd.notna(x) else "—")
    disp["QTD_ENTREGUES"] = disp["QTD_ENTREGUES"].fillna(0).astype(int)
    disp["QTD_NOTAS"] = disp["QTD_NOTAS"].fillna(0).astype(int)
    disp.columns = ["Data", "Romaneio", "Separador", "Folhas", "Conferente",
                    "Erro Sep.", "Status", "Nº Notas", "Entregues",
                    "Placa", "Motorista", "Valor Total"][:len(disp.columns)]

    st.dataframe(disp, width="stretch", hide_index=True)

    # Detail: notas do romaneio selecionado
    if busca:
        try:
            rom_num = int(busca)
            notas_rom = notas[notas["idRomaneio"] == rom_num]
            if not notas_rom.empty:
                st.markdown(f'<div class="sec-header">📄 Notas Fiscais — Romaneio {rom_num}</div>', unsafe_allow_html=True)

                row_rom = base[base["ROMANEIO"] == rom_num]
                if not row_rom.empty:
                    r = row_rom.iloc[0]
                    col_i1, col_i2, col_i3, col_i4 = st.columns(4)
                    col_i1.metric("Status", r.get("STATUS", "—"))
                    col_i2.metric("Separador", r.get("SEPARADOR", "—"))
                    col_i3.metric("Conferente", r.get("CONFERENTE", "—"))
                    col_i4.metric("Erro Separação", r.get("ERRO_SEPARACAO", "—"))

                cols_nfe = ["nfe", "NumPedido", "Razao Social", "LocalEntrega",
                            "Municipio", "UF", "Valor Pedido", "EntregaOK",
                            "Data Conclusao Entrega", "Motivo nao entrega"]
                nf_disp = notas_rom[[c for c in cols_nfe if c in notas_rom.columns]].copy()
                nf_disp["Valor Pedido"] = nf_disp["Valor Pedido"].apply(fmt_brl)
                nf_disp["EntregaOK"] = nf_disp["EntregaOK"].map({True: "✅ Sim", False: "❌ Não"})
                nf_disp.columns = ["NF-e", "Pedido", "Cliente", "Local",
                                   "Município", "UF", "Valor", "Entregue",
                                   "Dt. Conclusão", "Motivo N/Entrega"][:len(nf_disp.columns)]
                st.dataframe(nf_disp, width="stretch", hide_index=True)
        except ValueError:
            pass


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: STATUS DE CONFERÊNCIA
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "✅ Status de Conferência":

    # Summary cards per status
    status_list = base_f["STATUS"].dropna().unique()
    color_map = {
        "OK": ("#d5f5e3", "#1e8449"),
        "COM FALTA": ("#fadbd8", "#c0392b"),
        "FALTA DE QUEIMADOS": ("#fdebd0", "#d35400"),
        "NOTA DE RETORNO": ("#d6eaf8", "#1a5276"),
        "SAIU NOTA": ("#e8daef", "#6c3483"),
        "FALTA DO RIO": ("#f9ebea", "#922b21"),
    }

    cols_cards = st.columns(len(status_list) if len(status_list) <= 6 else 3)
    for i, s in enumerate(sorted(status_list)):
        cnt = int((base_f["STATUS"] == s).sum())
        pct = cnt / len(base_f) * 100 if len(base_f) else 0
        bg, fg = color_map.get(s, ("#ecf0f1", "#2c3e50"))
        cols_cards[i % len(cols_cards)].markdown(
            f"""<div style="background:{bg}; border-radius:10px; padding:14px 18px; margin-bottom:10px;">
                    <div style="font-size:0.75rem; color:{fg}; font-weight:700; text-transform:uppercase;">{s}</div>
                    <div style="font-size:2rem; font-weight:800; color:{fg};">{cnt}</div>
                    <div style="font-size:0.8rem; color:{fg}; opacity:.8;">{pct:.1f}% dos romaneios</div>
                </div>""",
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # Filter + table
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        status_filt = st.selectbox(
            "Filtrar por Status",
            ["Todos"] + sorted(base_f["STATUS"].dropna().unique().tolist()),
        )
    with col_f2:
        erro_filt = st.selectbox("Filtrar por Erro de Separação", ["Todos", "SIM", "NÃO"])

    tbl = base_f.copy()
    if status_filt != "Todos":
        tbl = tbl[tbl["STATUS"] == status_filt]
    if erro_filt != "Todos":
        tbl = tbl[tbl["ERRO_SEPARACAO"] == erro_filt]

    tbl_disp = tbl[["DATA", "ROMANEIO", "SEPARADOR", "QTD_FOLHAS",
                     "CONFERENTE", "ERRO_SEPARACAO", "STATUS"]].copy()
    tbl_disp.columns = ["Data", "Romaneio", "Separador", "Folhas",
                        "Conferente", "Erro Separação", "Status"]

    def _color_status(val):
        colors = {
            "OK": "background-color:#d5f5e3; color:#1e8449; font-weight:bold",
            "COM FALTA": "background-color:#fadbd8; color:#c0392b; font-weight:bold",
            "FALTA DE QUEIMADOS": "background-color:#fdebd0; color:#d35400; font-weight:bold",
            "NOTA DE RETORNO": "background-color:#d6eaf8; color:#1a5276; font-weight:bold",
            "SAIU NOTA": "background-color:#e8daef; color:#6c3483; font-weight:bold",
            "FALTA DO RIO": "background-color:#f9ebea; color:#922b21; font-weight:bold",
        }
        return colors.get(val, "")

    def _color_erro(val):
        if val == "SIM":
            return "background-color:#fadbd8; color:#c0392b; font-weight:bold"
        return ""

    st.markdown(f"**{len(tbl_disp)} registro(s)**")
    styled = tbl_disp.style.map(_color_status, subset=["Status"]).map(_color_erro, subset=["Erro Separação"])
    st.dataframe(styled, width="stretch", hide_index=True)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: PENDÊNCIAS
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "⚠️  Pendências":

    tab1, tab2, tab3 = st.tabs(
        ["📋 Romaneios Pendentes", "📄 Notas Retiradas", "❌ Entregas Não Realizadas"]
    )

    with tab1:
        pendentes = merged_f[merged_f["STATUS"] != "OK"].copy()
        st.markdown(f"**{len(pendentes)} romaneio(s) com pendência**")
        if not pendentes.empty:
            cols_p = ["DATA", "ROMANEIO", "SEPARADOR", "CONFERENTE", "STATUS",
                      "QTD_NOTAS", "QTD_ENTREGUES", "PLACA", "MOTORISTA"]
            p_disp = pendentes[[c for c in cols_p if c in pendentes.columns]].copy()
            p_disp["QTD_NOTAS"] = p_disp["QTD_NOTAS"].fillna(0).astype(int)
            p_disp["QTD_ENTREGUES"] = p_disp["QTD_ENTREGUES"].fillna(0).astype(int)
            p_disp.columns = ["Data", "Romaneio", "Separador", "Conferente", "Status",
                               "Nº Notas", "Entregues", "Placa", "Motorista"][:len(p_disp.columns)]

            def _hl_status(val):
                cores = {
                    "COM FALTA": "background-color:#fadbd8",
                    "FALTA DE QUEIMADOS": "background-color:#fdebd0",
                    "NOTA DE RETORNO": "background-color:#d6eaf8",
                    "SAIU NOTA": "background-color:#e8daef",
                    "FALTA DO RIO": "background-color:#f9ebea",
                }
                return cores.get(val, "")

            st.dataframe(
                p_disp.style.map(_hl_status, subset=["Status"]),
                width="stretch",
                hide_index=True,
            )

            # Breakdown by status type
            st.markdown('<div class="sec-header">Distribuição por Tipo de Pendência</div>', unsafe_allow_html=True)
            bp = pendentes["STATUS"].value_counts().reset_index()
            bp.columns = ["Status", "Qtd"]
            fig_p = px.bar(bp, x="Status", y="Qtd", color="Status", text="Qtd",
                           color_discrete_map={
                               "COM FALTA": "#e74c3c",
                               "FALTA DE QUEIMADOS": "#e67e22",
                               "NOTA DE RETORNO": "#3498db",
                               "SAIU NOTA": "#9b59b6",
                               "FALTA DO RIO": "#c0392b",
                           })
            fig_p.update_traces(textposition="outside")
            fig_p.update_layout(showlegend=False, height=280, margin=dict(t=10, b=10))
            st.plotly_chart(fig_p)
        else:
            st.success("✅ Nenhuma pendência de conferência no período selecionado!")

    with tab2:
        st.markdown(f"**{len(notas_ret_f)} nota(s) retirada(s)**")
        if not notas_ret_f.empty:
            nr_disp = notas_ret_f.copy()
            nr_disp.columns = ["Data", "Nota Fiscal", "Cliente", "Motivo"]
            st.dataframe(nr_disp, width="stretch", hide_index=True)

            motivos = notas_ret_f["MOTIVO"].value_counts().reset_index()
            motivos.columns = ["Motivo", "Qtd"]
            fig_nr = px.pie(motivos, names="Motivo", values="Qtd", hole=0.4,
                            title="Motivos de Retirada")
            fig_nr.update_layout(height=260, margin=dict(t=40, b=10))
            st.plotly_chart(fig_nr)
        else:
            st.success("✅ Nenhuma nota retirada no período selecionado!")

    with tab3:
        nao_entregues = notas_f[notas_f["EntregaOK"] == False].copy()
        st.markdown(f"**{len(nao_entregues)} entrega(s) não realizada(s)**")
        if not nao_entregues.empty:
            cols_ne = ["nfe", "idRomaneio", "Razao Social", "LocalEntrega",
                       "Municipio", "placa", "Motorista", "Motivo nao entrega"]
            ne_disp = nao_entregues[[c for c in cols_ne if c in nao_entregues.columns]].copy()
            ne_disp.columns = ["NF-e", "Romaneio", "Cliente", "Local",
                                "Município", "Placa", "Motorista", "Motivo"][:len(ne_disp.columns)]
            st.dataframe(ne_disp, width="stretch", hide_index=True)

            if "Motivo nao entrega" in nao_entregues.columns:
                top_motivos = (
                    nao_entregues["Motivo nao entrega"]
                    .fillna("Não informado")
                    .replace("", "Não informado")
                    .value_counts()
                    .head(10)
                    .reset_index()
                )
                top_motivos.columns = ["Motivo", "Qtd"]
                st.markdown('<div class="sec-header">Top 10 Motivos de Não Entrega</div>', unsafe_allow_html=True)
                fig_motivos = px.bar(
                    top_motivos, x="Qtd", y="Motivo", orientation="h",
                    color="Qtd", color_continuous_scale="Reds", text="Qtd",
                )
                fig_motivos.update_layout(
                    height=320,
                    margin=dict(t=10, b=10),
                    showlegend=False,
                    coloraxis_showscale=False,
                    yaxis=dict(categoryorder="total ascending"),
                )
                fig_motivos.update_traces(textposition="outside")
                st.plotly_chart(fig_motivos)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: VEÍCULOS E MOTORISTAS
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "🚛 Veículos e Motoristas":

    tab1, tab2 = st.tabs(["Por Romaneio", "Por Motorista / Veículo"])

    with tab1:
        cols_v = ["DATA", "ROMANEIO", "PLACA", "MOTORISTA", "QTD_NOTAS",
                  "QTD_ENTREGUES", "VALOR_TOTAL", "STATUS"]
        v_disp = merged_f[[c for c in cols_v if c in merged_f.columns]].copy()
        v_disp["QTD_NOTAS"] = v_disp["QTD_NOTAS"].fillna(0).astype(int)
        v_disp["QTD_ENTREGUES"] = v_disp["QTD_ENTREGUES"].fillna(0).astype(int)
        v_disp["VALOR_TOTAL"] = v_disp["VALOR_TOTAL"].apply(lambda x: fmt_brl(x) if pd.notna(x) else "—")
        v_disp.columns = ["Data", "Romaneio", "Placa", "Motorista", "Nº Notas",
                           "Entregues", "Valor Total", "Status Conf."][:len(v_disp.columns)]

        col_busca, _ = st.columns([2, 4])
        busca_mot = col_busca.text_input("🔍 Buscar por Motorista ou Placa", placeholder="Ex: RELTON ou GDZ2B76")
        if busca_mot:
            mask = (
                v_disp["Motorista"].str.upper().str.contains(busca_mot.upper(), na=False)
                | v_disp["Placa"].str.upper().str.contains(busca_mot.upper(), na=False)
            )
            v_disp = v_disp[mask]

        st.markdown(f"**{len(v_disp)} romaneio(s)**")
        st.dataframe(v_disp, width="stretch", hide_index=True)

    with tab2:
        por_motorista = (
            notas_f.groupby("Motorista")
            .agg(
                Romaneios=("idRomaneio", "nunique"),
                Total_Notas=("nfe", "count"),
                Entregas_OK=("EntregaOK", "sum"),
                Valor_Total=("Valor Pedido", "sum"),
                Placas=("placa", lambda x: ", ".join(sorted(x.dropna().unique()))),
            )
            .reset_index()
        )
        por_motorista["% Entregue"] = (
            por_motorista["Entregas_OK"] / por_motorista["Total_Notas"] * 100
        ).round(1)
        por_motorista["Valor_Total"] = por_motorista["Valor_Total"].apply(fmt_brl)
        por_motorista.columns = [
            "Motorista", "Romaneios", "Total Notas", "Entregas OK",
            "Valor Total", "Placas", "% Entregue",
        ]
        st.dataframe(por_motorista, width="stretch", hide_index=True)

        st.markdown('<div class="sec-header">Taxa de Entrega por Motorista (Top 20)</div>', unsafe_allow_html=True)
        top20 = por_motorista.nlargest(20, "Total Notas").copy()
        fig_mot = px.bar(
            top20,
            x="% Entregue",
            y="Motorista",
            orientation="h",
            color="% Entregue",
            color_continuous_scale="RdYlGn",
            range_color=[0, 100],
            text="% Entregue",
        )
        fig_mot.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig_mot.update_layout(
            height=500,
            margin=dict(t=10, b=10),
            showlegend=False,
            coloraxis_showscale=False,
            yaxis=dict(categoryorder="total ascending"),
        )
        st.plotly_chart(fig_mot)


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: HORA DE CHEGADA E SAÍDA
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "🕐 Hora de Chegada e Saída":

    horarios = load_horarios()

    col_form, col_lista = st.columns([1, 2])

    with col_form:
        st.markdown('<div class="sec-header">Registrar Horário</div>', unsafe_allow_html=True)
        with st.form("form_horario", clear_on_submit=True):
            data_h = st.date_input("Data", value=date.today())
            romaneio_h = st.number_input("Nº Romaneio", min_value=0, step=1, value=0)
            placa_h = st.text_input("Placa", placeholder="Ex: GDZ2B76").upper()
            motorista_h = st.text_input("Motorista", placeholder="Nome completo")
            hora_chegada = st.time_input("🟢 Hora de Chegada", value=None)
            hora_saida = st.time_input("🔴 Hora de Saída", value=None)
            obs_h = st.text_area("Observações", placeholder="Opcional...", height=80)
            salvar = st.form_submit_button("💾 Salvar", type="primary")

        if salvar:
            key = f"{data_h}_{romaneio_h}_{placa_h}"
            horarios[key] = {
                "data": str(data_h),
                "romaneio": int(romaneio_h),
                "placa": placa_h,
                "motorista": motorista_h,
                "chegada": str(hora_chegada) if hora_chegada else "",
                "saida": str(hora_saida) if hora_saida else "",
                "observacoes": obs_h,
                "registrado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
            save_horarios(horarios)
            st.success(f"✅ Horário registrado — Romaneio {romaneio_h} / {placa_h}")
            st.rerun()

    with col_lista:
        st.markdown('<div class="sec-header">Histórico de Horários</div>', unsafe_allow_html=True)
        if horarios:
            df_h = pd.DataFrame(horarios.values())
            df_h = df_h.sort_values("data", ascending=False)

            # Link with conference data for extra info
            cols_h_show = ["data", "romaneio", "placa", "motorista", "chegada", "saida", "observacoes"]
            df_h_disp = df_h[[c for c in cols_h_show if c in df_h.columns]].copy()
            df_h_disp.columns = ["Data", "Romaneio", "Placa", "Motorista",
                                  "Chegada", "Saída", "Obs."][:len(df_h_disp.columns)]
            st.dataframe(df_h_disp, width="stretch", hide_index=True)

            col_del, _ = st.columns([1, 3])
            if col_del.button("🗑️ Limpar Histórico"):
                save_horarios({})
                st.rerun()
        else:
            st.info("Nenhum horário registrado ainda. Use o formulário ao lado.")

    # Metrics from recorded horarios
    if horarios:
        st.markdown('<div class="sec-header">Análise de Horários</div>', unsafe_allow_html=True)
        df_an = pd.DataFrame(horarios.values())
        df_an["chegada_dt"] = pd.to_datetime(
            df_an["data"].astype(str) + " " + df_an["chegada"].astype(str), errors="coerce"
        )
        df_an["saida_dt"] = pd.to_datetime(
            df_an["data"].astype(str) + " " + df_an["saida"].astype(str), errors="coerce"
        )
        df_an["permanencia_min"] = (
            (df_an["saida_dt"] - df_an["chegada_dt"]).dt.total_seconds() / 60
        ).round(0)

        col_m1, col_m2, col_m3 = st.columns(3)
        col_m1.metric("Registros", len(df_an))
        perm_valida = df_an["permanencia_min"].dropna()
        if not perm_valida.empty:
            col_m2.metric("Permanência Média", f"{perm_valida.mean():.0f} min")
            col_m3.metric("Permanência Máx.", f"{perm_valida.max():.0f} min")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE: FUNCIONÁRIOS
# ══════════════════════════════════════════════════════════════════════════════
elif pagina == "👷 Funcionários":

    tab1, tab2 = st.tabs(["Presença Diária", "Ausências"])

    with tab1:
        st.markdown(f"**{len(presentes_f)} registro(s) de presença**")
        if not presentes_f.empty:
            pres_disp = presentes_f.copy()
            pres_disp.columns = ["Data", "Funcionários Presentes"]
            st.dataframe(pres_disp, width="stretch", hide_index=True)

            fig_pres = px.bar(
                pres_disp,
                x="Data",
                y="Funcionários Presentes",
                color="Funcionários Presentes",
                color_continuous_scale="Blues",
                text="Funcionários Presentes",
            )
            fig_pres.update_traces(textposition="outside")
            fig_pres.update_layout(
                height=300,
                margin=dict(t=10, b=10),
                showlegend=False,
                coloraxis_showscale=False,
            )
            st.plotly_chart(fig_pres)
        else:
            st.info("Nenhum registro de presença para o período selecionado.")

    with tab2:
        st.markdown(f"**{len(faltaram_f)} ausência(s) registrada(s)**")
        if not faltaram_f.empty:
            fat_disp = faltaram_f.copy()
            fat_disp.columns = ["Data", "Funcionário", "Motivo"]
            st.dataframe(fat_disp, width="stretch", hide_index=True)

            st.markdown('<div class="sec-header">Motivos de Ausência</div>', unsafe_allow_html=True)
            motivos_fat = faltaram_f["MOTIVO"].value_counts().reset_index()
            motivos_fat.columns = ["Motivo", "Qtd"]
            fig_fat = px.pie(motivos_fat, names="Motivo", values="Qtd", hole=0.4)
            fig_fat.update_layout(height=260, margin=dict(t=10, b=10))
            st.plotly_chart(fig_fat)

            st.markdown('<div class="sec-header">Funcionários com Mais Ausências</div>', unsafe_allow_html=True)
            aus_func = faltaram["FUNCIONARIO"].value_counts().reset_index()
            aus_func.columns = ["Funcionário", "Ausências"]
            fig_af = px.bar(aus_func, x="Funcionário", y="Ausências",
                            color="Ausências", color_continuous_scale="Reds", text="Ausências")
            fig_af.update_traces(textposition="outside")
            fig_af.update_layout(height=260, margin=dict(t=10, b=10),
                                  showlegend=False, coloraxis_showscale=False)
            st.plotly_chart(fig_af)
        else:
            st.success("✅ Nenhuma ausência registrada no período selecionado!")

# ── FOOTER ─────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#95a5a6; font-size:0.8rem;'>"
    "Lanlimp / Bunzl — App de Acompanhamento de Romaneios"
    "</div>",
    unsafe_allow_html=True,
)
