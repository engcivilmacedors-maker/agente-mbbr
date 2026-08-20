#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
=============================================================================
APP STREAMLIT - GESTOR E EDITOR DE TODOS OS CENÁRIOS MBBR
=============================================================================
Permite editar 100% dos parâmetros de qualquer cenário existente (CEN 01, 02, 03,
ou novos), criar novos cenários, duplicar e comparar dinamicamente em tempo real.
=============================================================================
"""

import streamlit as st
import pandas as pd
import json
import os
import sys

# Importar o motor cinético e o query_agent
from mbbr_engine import dimensionar_mbbr
from query_agent import (
    query,
    load_mapping_data,
    format_references_summary,
    format_media_summary,
    KNOWLEDGE_BASE
)

# 1. Configuração da Página
st.set_page_config(
    page_title="Agente MBBR-SALR | Editor de Cenários & ETE",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 2. Injeção de CSS Customizado para Estética Premium e Responsividade Mobile
st.markdown("""
<style>
    /* Tipografia e Títulos */
    .main-title {
        font-size: 2.1rem;
        font-weight: 700;
        color: #1E88E5;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.02rem;
        color: #546E7A;
        margin-bottom: 1.2rem;
    }
    
    /* Cartões de Métricas */
    .metric-card {
        background: linear-gradient(135deg, #f0f7ff 0%, #e1effe 100%);
        border-radius: 12px;
        padding: 14px;
        border: 1px solid #bfdbfe;
        box-shadow: 0 2px 4px rgba(0,0,0,0.04);
        margin-bottom: 12px;
    }
    .metric-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #1e40af;
    }
    .metric-label {
        font-size: 0.82rem;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    div.stButton > button {
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s ease;
    }
</style>
""", unsafe_allow_html=True)


# 3. Inicialização dos Cenários no Session State
def get_default_scenarios():
    return [
        {
            "id": "CEN_01",
            "nome": "CEN 01 (Inverno 14ºC)",
            "params": {
                "Q": 8956.224, "Temp": 14.0, "OD_Anox": 0.0, "Ko": 0.2,
                "DBO_in": 287.15, "DBO_out": 20.0, "SALR_DBO_20": 7.0, "Theta_DBO": 1.04,
                "N_final": 10.0, "SALR_Anox_20": 1.5, "Theta_Anox": 1.04, "Ks_NOx": 0.5,
                "Am_in": 50.6, "Am_final": 20.0, "SALR_Aero_20": 0.6, "Theta_Aero": 1.07,
                "AP_m": 850.0, "Fr": 60.0, "Modo_Apenas_DBO": True, "Estagios_Anoxicos": 1
            }
        },
        {
            "id": "CEN_02",
            "nome": "CEN 02 (Intermediário 15ºC)",
            "params": {
                "Q": 8956.224, "Temp": 15.0, "OD_Anox": 0.0, "Ko": 0.2,
                "DBO_in": 287.15, "DBO_out": 20.0, "SALR_DBO_20": 7.0, "Theta_DBO": 1.04,
                "N_final": 10.0, "SALR_Anox_20": 1.5, "Theta_Anox": 1.04, "Ks_NOx": 0.5,
                "Am_in": 50.6, "Am_final": 20.0, "SALR_Aero_20": 0.6, "Theta_Aero": 1.07,
                "AP_m": 850.0, "Fr": 60.0, "Modo_Apenas_DBO": True, "Estagios_Anoxicos": 1
            }
        },
        {
            "id": "CEN_03",
            "nome": "CEN 03 (Projeto Padrão 20ºC)",
            "params": {
                "Q": 8956.224, "Temp": 20.0, "OD_Anox": 0.0, "Ko": 0.2,
                "DBO_in": 287.15, "DBO_out": 20.0, "SALR_DBO_20": 7.0, "Theta_DBO": 1.04,
                "N_final": 10.0, "SALR_Anox_20": 1.5, "Theta_Anox": 1.04, "Ks_NOx": 0.5,
                "Am_in": 50.6, "Am_final": 20.0, "SALR_Aero_20": 0.6, "Theta_Aero": 1.07,
                "AP_m": 850.0, "Fr": 60.0, "Modo_Apenas_DBO": True, "Estagios_Anoxicos": 1
            }
        }
    ]

if "scenarios" not in st.session_state:
    st.session_state.scenarios = get_default_scenarios()

if "selected_scenario_idx" not in st.session_state:
    st.session_state.selected_scenario_idx = 0

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "👋 Olá! Sou o **Agente de Engenharia MBBR-SALR**.\n\n"
                "Agora **todos os cenários são 100% editáveis** na aba **'🛠️ Editor de Cenários'**. "
                "Você pode alterar qualquer variável de qualquer cenário, criar novos cenários ou fazer perguntas técnicas no chat."
            )
        }
    ]


# 4. Barra Lateral (Sidebar)
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/water.png", width=60)
    st.title("Painel MBBR-SALR")
    st.caption("Planilha Base: `CÁLCULOS_MBBR-SALR-REV00a`")
    
    st.markdown("---")
    st.subheader(f"📁 Cenários Ativos ({len(st.session_state.scenarios)})")
    for idx, sc in enumerate(st.session_state.scenarios):
        is_sel = (idx == st.session_state.selected_scenario_idx)
        prefix = "👉 " if is_sel else "• "
        st.write(f"{prefix}**{sc['nome']}** ({sc['params']['Temp']:.1f}ºC | {sc['params']['Q']:,.0f} m³/d)")

    st.markdown("---")
    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("➕ Novo Cenário", use_container_width=True):
            novo_id = f"CEN_{len(st.session_state.scenarios)+1:02d}"
            novo_cen = {
                "id": novo_id,
                "nome": f"Cenário {len(st.session_state.scenarios)+1}",
                "params": st.session_state.scenarios[-1]["params"].copy()
            }
            st.session_state.scenarios.append(novo_cen)
            st.session_state.selected_scenario_idx = len(st.session_state.scenarios) - 1
            st.rerun()

    with col_s2:
        if st.button("🔄 Restaurar", use_container_width=True, help="Restaura os 3 cenários originais"):
            st.session_state.scenarios = get_default_scenarios()
            st.session_state.selected_scenario_idx = 0
            st.rerun()

    if st.button("🗑️ Limpar Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    llm_active = bool(os.environ.get("GEMINI_API_KEY"))
    if llm_active:
        st.success("🟢 Modo LLM Gemini Ativo")
    else:
        st.info("🔵 Motor Cinético Especialista (Offline)")


# 5. Cabeçalho Principal
st.markdown('<div class="main-title">💧 Gestor & Editor de Cenários MBBR-SALR</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Edite qualquer parâmetro de todos os cenários da ETE, crie novas configurações e compare em tempo real</div>', unsafe_allow_html=True)


# 6. Abas Principais
tab_editor, tab_comparativo, tab_chat, tab_referencias = st.tabs([
    "🛠️ Editor de Cenários (100% Editável)",
    "📊 Matriz Comparativa & Gráficos",
    "💬 Chat com o Agente",
    "📖 Base Normativa & Metodologia"
])


# -----------------------------------------------------------------------------
# ABA 1: EDITOR DE TODOS OS CENÁRIOS (100% EDITÁVEL)
# -----------------------------------------------------------------------------
with tab_editor:
    st.subheader("🛠️ Selecione e Edite os Dados de Entrada do Cenário")

    # Seletor do Cenário a ser Editado
    lista_nomes = [f"{i+1}. {s['nome']}" for i, s in enumerate(st.session_state.scenarios)]
    
    # Garantir índice válido
    if st.session_state.selected_scenario_idx >= len(st.session_state.scenarios):
        st.session_state.selected_scenario_idx = 0

    col_sel1, col_sel2, col_sel3 = st.columns([3, 1, 1])
    with col_sel1:
        sel_nome = st.selectbox(
            "📌 Escolha o cenário para editar os dados:",
            options=range(len(st.session_state.scenarios)),
            format_func=lambda x: lista_nomes[x],
            index=st.session_state.selected_scenario_idx
        )
        st.session_state.selected_scenario_idx = sel_nome

    with col_sel2:
        if st.button("📋 Duplicar Cenário", use_container_width=True):
            cen_atual = st.session_state.scenarios[st.session_state.selected_scenario_idx]
            novo_cen = {
                "id": f"CEN_{len(st.session_state.scenarios)+1:02d}",
                "nome": f"{cen_atual['nome']} (Cópia)",
                "params": cen_atual["params"].copy()
            }
            st.session_state.scenarios.append(novo_cen)
            st.session_state.selected_scenario_idx = len(st.session_state.scenarios) - 1
            st.success("Cenário duplicado!")
            st.rerun()

    with col_sel3:
        if len(st.session_state.scenarios) > 1:
            if st.button("🗑️ Excluir Cenário", use_container_width=True):
                st.session_state.scenarios.pop(st.session_state.selected_scenario_idx)
                st.session_state.selected_scenario_idx = max(0, st.session_state.selected_scenario_idx - 1)
                st.success("Cenário excluído!")
                st.rerun()

    cenario_atual = st.session_state.scenarios[st.session_state.selected_scenario_idx]
    params = cenario_atual["params"]

    st.markdown("---")

    # Formulário de Edição do Cenário Selecionado
    with st.form(key=f"form_edit_cen_{st.session_state.selected_scenario_idx}"):
        col_hdr1, col_hdr2 = st.columns([2, 1])
        with col_hdr1:
            edit_nome = st.text_input("🏷️ Nome do Cenário", value=cenario_atual["nome"])
        with col_hdr2:
            edit_modo_str = st.selectbox(
                "🎯 Modo de Operação",
                ["Apenas DBO (Carbonáceo)", "DBO + Nitrificação / Desnitrificação"],
                index=0 if params.get("Modo_Apenas_DBO", True) else 1
            )
            is_apenas_dbo = (edit_modo_str == "Apenas DBO (Carbonáceo)")

        st.markdown("---")
        col1, col2, col3 = st.columns(3)

        # Coluna 1: Hidráulica & Temperatura
        with col1:
            st.markdown("##### 🌊 1. Dados Hidráulicos & Cinética")
            edit_q = st.number_input("Vazão Afluente Q (m³/dia)", min_value=1.0, max_value=1000000.0, value=float(params["Q"]), step=100.0)
            st.caption(f"Vazão Instantânea: **{edit_q/86.4:,.2f} L/s**")
            edit_temp = st.number_input("Temperatura de Projeto (ºC)", min_value=1.0, max_value=45.0, value=float(params["Temp"]), step=0.5)
            edit_od_anox = st.number_input("OD Anóxico Residual (mg/L)", min_value=0.0, max_value=10.0, value=float(params.get("OD_Anox", 0.0)), step=0.1)
            edit_ko = st.number_input("Constante de Inibição Ko (mg/L)", min_value=0.01, max_value=5.0, value=float(params.get("Ko", 0.2)), step=0.05)

        # Coluna 2: DBO e Nitrogênio
        with col2:
            st.markdown("##### 🧪 2. Cargas e Metas de Efluente")
            edit_dbo_in = st.number_input("DBO Afluente (mg/L)", min_value=1.0, max_value=10000.0, value=float(params["DBO_in"]), step=10.0)
            edit_dbo_out = st.number_input("DBO Meta no Efluente (mg/L)", min_value=0.5, max_value=500.0, value=float(params["DBO_out"]), step=1.0)
            edit_salr_dbo = st.number_input("SALR Máx DBO a 20ºC (g/m²·d)", min_value=0.5, max_value=50.0, value=float(params["SALR_DBO_20"]), step=0.5)
            edit_teta_dbo = st.number_input("θ Arrhenius DBO", min_value=1.00, max_value=1.20, value=float(params.get("Theta_DBO", 1.04)), step=0.01)

            if not is_apenas_dbo:
                st.markdown("---")
                edit_am_in = st.number_input("Amônia Afluente NH₄ (mg/L)", min_value=1.0, max_value=500.0, value=float(params.get("Am_in", 50.6)), step=1.0)
                edit_am_final = st.number_input("Amônia Meta no Efluente (mg/L)", min_value=0.1, max_value=100.0, value=float(params.get("Am_final", 20.0)), step=1.0)
                edit_salr_aero = st.number_input("SALR Máx Aeróbio a 20ºC (g/m²·d)", min_value=0.05, max_value=10.0, value=float(params.get("SALR_Aero_20", 0.6)), step=0.05)
                edit_teta_aero = st.number_input("θ Arrhenius Aeróbio", min_value=1.00, max_value=1.20, value=float(params.get("Theta_Aero", 1.07)), step=0.01)
            else:
                edit_am_in = params.get("Am_in", 50.6)
                edit_am_final = params.get("Am_final", 20.0)
                edit_salr_aero = params.get("SALR_Aero_20", 0.6)
                edit_teta_aero = params.get("Theta_Aero", 1.07)

        # Coluna 3: Biomídia e Desnitrificação
        with col3:
            st.markdown("##### 🧱 3. Biomídia & Configuração")
            edit_apm = st.number_input("Área Específica Protegida AP_m (m²/m³)", min_value=50.0, max_value=3000.0, value=float(params["AP_m"]), step=50.0)
            edit_fr = st.number_input("Taxa de Enchimento Fr (%)", min_value=10.0, max_value=85.0, value=float(params["Fr"]), step=5.0)

            if not is_apenas_dbo:
                st.markdown("---")
                edit_n_final = st.number_input("Nitrato Meta no Efluente NO₃ (mg/L)", min_value=0.5, max_value=100.0, value=float(params.get("N_final", 10.0)), step=1.0)
                edit_salr_anox = st.number_input("SALR Máx Anóxico a 20ºC (g/m²·d)", min_value=0.1, max_value=20.0, value=float(params.get("SALR_Anox_20", 1.5)), step=0.1)
                edit_estagios_anox = st.selectbox("Estágios Anóxicos", [1, 2], index=0 if params.get("Estagios_Anoxicos", 1) == 1 else 1)
            else:
                edit_n_final = params.get("N_final", 10.0)
                edit_salr_anox = params.get("SALR_Anox_20", 1.5)
                edit_estagios_anox = params.get("Estagios_Anoxicos", 1)

        salvar_alteracoes = st.form_submit_button("💾 Salvar Alterações e Recalcular Este Cenário", use_container_width=True)

        if salvar_alteracoes:
            cenario_atual["nome"] = edit_nome
            cenario_atual["params"] = {
                "Q": edit_q,
                "Temp": edit_temp,
                "OD_Anox": edit_od_anox,
                "Ko": edit_ko,
                "DBO_in": edit_dbo_in,
                "DBO_out": edit_dbo_out,
                "SALR_DBO_20": edit_salr_dbo,
                "Theta_DBO": edit_teta_dbo,
                "N_final": edit_n_final,
                "SALR_Anox_20": edit_salr_anox,
                "Theta_Anox": 1.04,
                "Ks_NOx": 0.5,
                "Am_in": edit_am_in,
                "Am_final": edit_am_final,
                "SALR_Aero_20": edit_salr_aero,
                "Theta_Aero": edit_teta_aero,
                "AP_m": edit_apm,
                "Fr": edit_fr,
                "Modo_Apenas_DBO": is_apenas_dbo,
                "Estagios_Anoxicos": edit_estagios_anox
            }
            st.success(f"✅ Cenário '{edit_nome}' atualizado e recalculado com sucesso!")
            st.rerun()

    # Exibição Imediata dos Resultados do Cenário Selecionado
    res_atual = dimensionar_mbbr(**cenario_atual["params"])
    st.markdown("### 🎯 Resultados Calculados para este Cenário:")
    
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    with kpi1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Área Total de Mídia</div>
            <div class="metric-value">{res_atual['areas_m2']['Area_Global']:,.1f} m²</div>
            <small style="color:#64748b;">SALR Corrigido: {res_atual['taxas_corrigidas']['SALR_DBO_T']:.2f} g/m²·d</small>
        </div>
        """, unsafe_allow_html=True)

    with kpi2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Volume de Biomídia</div>
            <div class="metric-value">{res_atual['volumes_midia_m3']['VolTotal_Midia']:,.1f} m³</div>
            <small style="color:#64748b;">Enchimento (Fr): {cenario_atual['params']['Fr']:.0f}%</small>
        </div>
        """, unsafe_allow_html=True)

    with kpi3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Volume Total de Tanques</div>
            <div class="metric-value">{res_atual['volumes_tanques_m3']['VolTotal_Tanques']:,.1f} m³</div>
            <small style="color:#64748b;">Obra Civil Necessária</small>
        </div>
        """, unsafe_allow_html=True)

    with kpi4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Tempo de Detenção (TDH)</div>
            <div class="metric-value">{res_atual['desempenho']['TDH_horas']:.2f} horas</div>
            <small style="color:#16a34a;">Status: {res_atual['desempenho']['verificacao_salr']}</small>
        </div>
        """, unsafe_allow_html=True)


# -----------------------------------------------------------------------------
# ABA 2: MATRIZ COMPARATIVA GERAL & GRÁFICOS
# -----------------------------------------------------------------------------
with tab_comparativo:
    st.subheader(f"📊 Matriz Comparativa de Todos os {len(st.session_state.scenarios)} Cenários")
    
    linhas_tabela = []
    for sc in st.session_state.scenarios:
        calc = dimensionar_mbbr(**sc["params"])
        linhas_tabela.append({
            "Cenário": sc["nome"],
            "Temp. (ºC)": sc["params"]["Temp"],
            "Vazão Q (m³/d)": sc["params"]["Q"],
            "Vazão (L/s)": sc["params"]["Q"] / 86.4,
            "DBO in (mg/L)": sc["params"]["DBO_in"],
            "SALR DBO (g/m²·d)": calc["taxas_corrigidas"]["SALR_DBO_T"],
            "AP_m (m²/m³)": sc["params"]["AP_m"],
            "Fr (%)": sc["params"]["Fr"],
            "Área Mídia Total (m²)": calc["areas_m2"]["Area_Global"],
            "Volume Mídia Total (m³)": calc["volumes_midia_m3"]["VolTotal_Midia"],
            "Volume Tanques Total (m³)": calc["volumes_tanques_m3"]["VolTotal_Tanques"],
            "TDH (horas)": calc["desempenho"]["TDH_horas"],
            "Status": calc["desempenho"]["verificacao_salr"]
        })

    df_cenarios = pd.DataFrame(linhas_tabela)

    st.dataframe(
        df_cenarios.style.format({
            "Temp. (ºC)": "{:.1f}",
            "Vazão Q (m³/d)": "{:,.2f}",
            "Vazão (L/s)": "{:,.1f}",
            "DBO in (mg/L)": "{:.1f}",
            "SALR DBO (g/m²·d)": "{:.2f}",
            "AP_m (m²/m³)": "{:.0f}",
            "Fr (%)": "{:.0f}%",
            "Área Mídia Total (m²)": "{:,.1f}",
            "Volume Mídia Total (m³)": "{:,.1f}",
            "Volume Tanques Total (m³)": "{:,.1f}",
            "TDH (horas)": "{:.2f}"
        }),
        use_container_width=True
    )

    # Exportação CSV
    csv_data = df_cenarios.to_csv(index=False).encode('utf-8')
    st.download_button(
        label="📥 Baixar Matriz de Cenários (CSV)",
        data=csv_data,
        file_name="matriz_cenarios_mbbr.csv",
        mime="text/csv",
        use_container_width=True
    )

    # Gráficos de Visualização Comparativa
    st.markdown("---")
    st.subheader("📈 Gráficos Comparativos")
    
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown("##### Volume Total de Tanques vs Volume de Biomídia (m³)")
        grafico_vol = df_cenarios[["Cenário", "Volume Tanques Total (m³)", "Volume Mídia Total (m³)"]].set_index("Cenário")
        st.bar_chart(grafico_vol)

    with col_g2:
        st.markdown("##### Área Superficial Protegida Requerida (m²)")
        grafico_area = df_cenarios[["Cenário", "Área Mídia Total (m²)"]].set_index("Cenário")
        st.bar_chart(grafico_area)


# -----------------------------------------------------------------------------
# ABA 3: CHAT INTERATIVO COM O AGENTE
# -----------------------------------------------------------------------------
with tab_chat:
    st.subheader("💬 Diálogo com o Agente Especialista")
    
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if user_prompt := st.chat_input("Digite sua dúvida ou simulação (ex: e se a vazão for 15.000 m³/d e temp 16ºC?)..."):
        st.session_state.messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        with st.chat_message("assistant"):
            with st.spinner("Processando consulta e recalculando modelo cinético..."):
                response_text = query(user_prompt)
                st.markdown(response_text)
                st.session_state.messages.append({"role": "assistant", "content": response_text})


# -----------------------------------------------------------------------------
# ABA 4: METODOLOGIA E REFERÊNCIAS
# -----------------------------------------------------------------------------
with tab_referencias:
    st.markdown(format_references_summary())
    st.markdown("---")
    st.markdown(format_media_summary())
