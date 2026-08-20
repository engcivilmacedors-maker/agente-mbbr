#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
=============================================================================
APP STREAMLIT - GESTOR & SIMULADOR DE CENÁRIOS MBBR PERSONALIZADOS
=============================================================================
Permite criar, editar, duplicar, comparar e exportar múltiplos cenários de
dimensionamento de ETE por MBBR com conjunto completo de dados de entrada.
=============================================================================
"""

import streamlit as st
import pandas as pd
import json
import io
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
    page_title="Agente MBBR-SALR | Gestor de Cenários & ETE",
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

    /* Container de Criação de Cenários */
    .scenario-box {
        background-color: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 18px;
        margin-bottom: 20px;
    }
    
    div.stButton > button {
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s ease;
    }
</style>
""", unsafe_allow_html=True)


# 3. Inicialização do Gerenciador de Cenários no Session State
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

if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "👋 Olá! Sou o **Agente de Engenharia MBBR-SALR**.\n\n"
                "Agora você pode **criar e personalizar múltiplos cenários** com todo o set de dados de entrada na aba **'🗂️ Gerenciador de Cenários'**, "
                "ou conversar comigo para tirar dúvidas e simular cenários rapidamente."
            )
        }
    ]


# 4. Barra Lateral (Sidebar)
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/water.png", width=60)
    st.title("Painel MBBR-SALR")
    st.caption("Planilha Base: `CÁLCULOS_MBBR-SALR-REV00a`")
    
    st.markdown("---")
    st.subheader(f"📁 Cenários Salvos ({len(st.session_state.scenarios)})")
    for sc in st.session_state.scenarios:
        st.write(f"• **{sc['nome']}**")

    st.markdown("---")
    if st.button("🔄 Restaurar Cenários Originais", use_container_width=True):
        st.session_state.scenarios = get_default_scenarios()
        st.success("Cenários restaurados!")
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
st.markdown('<div class="main-title">💧 Gestor de Cenários & Dimensionamento MBBR-SALR</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Crie, personalize e compare múltiplos cenários operacionais com recálculo cinético instantâneo</div>', unsafe_allow_html=True)


# 6. Abas Principais
tab_gestor, tab_comparativo, tab_chat, tab_referencias = st.tabs([
    "🗂️ Criar / Editar Cenários",
    "📊 Matriz Comparativa & Gráficos",
    "💬 Chat com o Agente",
    "📖 Base Normativa & Metodologia"
])


# -----------------------------------------------------------------------------
# ABA 1: CRIADOR E EDITOR DE CENÁRIOS COM SET COMPLETO DE ENTRADA
# -----------------------------------------------------------------------------
with tab_gestor:
    st.subheader("➕ Criar Novo Cenário de Dimensionamento")
    st.markdown("Abra o conjunto completo de variáveis de processo para gerar um novo cenário personalizado:")

    # Opção de Clonar de um Cenário Existente
    nomes_cenarios = [s["nome"] for s in st.session_state.scenarios]
    template_idx = st.selectbox("📋 Preencher com base em um cenário existente (opcional):", ["-- Novo em Branco (Padrão) --"] + nomes_cenarios)
    
    base_params = st.session_state.scenarios[2]["params"].copy() # CEN 03 padrão
    if template_idx != "-- Novo em Branco (Padrão) --":
        for s in st.session_state.scenarios:
            if s["nome"] == template_idx:
                base_params = s["params"].copy()
                break

    with st.expander("🛠️ Formulário Completo de Dados de Entrada", expanded=True):
        with st.form("form_novo_cenario"):
            col_id1, col_id2 = st.columns([2, 1])
            with col_id1:
                novo_nome = st.text_input("🏷️ Nome do Cenário", value=f"Cenário Customizado {len(st.session_state.scenarios) + 1}", help="Ex: Cenário Verão, Ampliação 2035, etc.")
            with col_id2:
                novo_modo_dbo = st.selectbox("🎯 Objetivo do Processo", ["Apenas DBO (Carbonáceo)", "DBO + Nitrificação / Desnitrificação"])
                is_apenas_dbo = (novo_modo_dbo == "Apenas DBO (Carbonáceo)")

            st.markdown("---")
            col_f1, col_f2, col_f3 = st.columns(3)

            # Bloco 1: Hidráulica e Temperatura
            with col_f1:
                st.markdown("##### 🌊 1. Hidráulica & Temperatura")
                novo_q = st.number_input("Vazão Afluente Q (m³/dia)", min_value=10.0, max_value=500000.0, value=float(base_params["Q"]), step=500.0)
                st.caption(f"Vazão em L/s: **{novo_q/86.4:,.2f} L/s**")
                novo_temp = st.number_input("Temperatura de Projeto (ºC)", min_value=1.0, max_value=40.0, value=float(base_params["Temp"]), step=0.5)
                novo_od_anox = st.number_input("OD na Zona Anóxica (mg/L)", min_value=0.0, max_value=5.0, value=float(base_params.get("OD_Anox", 0.0)), step=0.1)
                novo_ko = st.number_input("Constante Inibição Ko (mg/L)", min_value=0.01, max_value=2.0, value=float(base_params.get("Ko", 0.2)), step=0.05)

            # Bloco 2: Matéria Orgânica e Nitrogênio
            with col_f2:
                st.markdown("##### 🧪 2. Cargas e Metas de Efluente")
                novo_dbo_in = st.number_input("DBO Afluente (mg/L)", min_value=10.0, max_value=5000.0, value=float(base_params["DBO_in"]), step=10.0)
                novo_dbo_out = st.number_input("DBO Meta no Efluente (mg/L)", min_value=1.0, max_value=100.0, value=float(base_params["DBO_out"]), step=1.0)
                novo_salr_dbo = st.number_input("SALR Máx DBO a 20ºC (g/m²·d)", min_value=1.0, max_value=30.0, value=float(base_params["SALR_DBO_20"]), step=0.5)
                novo_teta_dbo = st.number_input("θ Arrhenius DBO", min_value=1.00, max_value=1.15, value=float(base_params.get("Theta_DBO", 1.04)), step=0.01)

                if not is_apenas_dbo:
                    st.markdown("---")
                    novo_am_in = st.number_input("Amônia Afluente NH₄ (mg/L)", min_value=1.0, max_value=200.0, value=float(base_params.get("Am_in", 50.6)), step=1.0)
                    novo_am_final = st.number_input("Amônia Meta no Efluente (mg/L)", min_value=0.5, max_value=50.0, value=float(base_params.get("Am_final", 20.0)), step=1.0)
                    novo_salr_aero = st.number_input("SALR Máx Aeróbio a 20ºC (g/m²·d)", min_value=0.1, max_value=5.0, value=float(base_params.get("SALR_Aero_20", 0.6)), step=0.1)
                else:
                    novo_am_in = 50.6
                    novo_am_final = 20.0
                    novo_salr_aero = 0.6

            # Bloco 3: Biomídia e Desnitrificação
            with col_f3:
                st.markdown("##### 🧱 3. Biomídia & Configuração")
                novo_apm = st.number_input("Área Específica Protegida AP_m (m²/m³)", min_value=100.0, max_value=2000.0, value=float(base_params["AP_m"]), step=50.0)
                novo_fr = st.number_input("Taxa de Enchimento Fr (%)", min_value=10.0, max_value=80.0, value=float(base_params["Fr"]), step=5.0)

                if not is_apenas_dbo:
                    st.markdown("---")
                    novo_n_final = st.number_input("Nitrato Meta no Efluente NO₃ (mg/L)", min_value=1.0, max_value=50.0, value=float(base_params.get("N_final", 10.0)), step=1.0)
                    novo_salr_anox = st.number_input("SALR Máx Anóxico a 20ºC (g/m²·d)", min_value=0.5, max_value=10.0, value=float(base_params.get("SALR_Anox_20", 1.5)), step=0.1)
                    novo_estagios_anox = st.selectbox("Estágios Anóxicos", [1, 2], index=0)
                else:
                    novo_n_final = 10.0
                    novo_salr_anox = 1.5
                    novo_estagios_anox = 1

            salvar_btn = st.form_submit_button("💾 Salvar e Calcular Cenário", use_container_width=True)

            if salvar_btn:
                novo_cenario = {
                    "id": f"CEN_{len(st.session_state.scenarios)+1:02d}",
                    "nome": novo_nome,
                    "params": {
                        "Q": novo_q,
                        "Temp": novo_temp,
                        "OD_Anox": novo_od_anox,
                        "Ko": novo_ko,
                        "DBO_in": novo_dbo_in,
                        "DBO_out": novo_dbo_out,
                        "SALR_DBO_20": novo_salr_dbo,
                        "Theta_DBO": novo_teta_dbo,
                        "N_final": novo_n_final,
                        "SALR_Anox_20": novo_salr_anox,
                        "Theta_Anox": 1.04,
                        "Ks_NOx": 0.5,
                        "Am_in": novo_am_in,
                        "Am_final": novo_am_final,
                        "SALR_Aero_20": novo_salr_aero,
                        "Theta_Aero": 1.07,
                        "AP_m": novo_apm,
                        "Fr": novo_fr,
                        "Modo_Apenas_DBO": is_apenas_dbo,
                        "Estagios_Anoxicos": novo_estagios_anox
                    }
                }
                st.session_state.scenarios.append(novo_cenario)
                st.success(f"✅ Cenário '{novo_nome}' adicionado e calculado com sucesso!")
                st.rerun()

    # Gerenciamento / Exclusão de Cenários Existentes
    st.markdown("---")
    st.subheader("📋 Cenários Ativos")
    
    for i, sc in enumerate(st.session_state.scenarios):
        with st.expander(f"📌 {sc['nome']}", expanded=False):
            res_sc = dimensionar_mbbr(**sc["params"])
            col_sc1, col_sc2, col_sc3, col_sc4 = st.columns(4)
            with col_sc1:
                st.write(f"**Vazão Q:** {sc['params']['Q']:,.2f} m³/d")
                st.write(f"**Temperatura:** {sc['params']['Temp']:.1f} ºC")
            with col_sc2:
                st.write(f"**DBO in:** {sc['params']['DBO_in']:.1f} mg/L")
                st.write(f"**SALR DBO:** {res_sc['taxas_corrigidas']['SALR_DBO_T']:.2f} g/m²·d")
            with col_sc3:
                st.write(f"**Vol. Mídia:** {res_sc['volumes_midia_m3']['VolTotal_Midia']:,.2f} m³")
                st.write(f"**Vol. Tanques:** {res_sc['volumes_tanques_m3']['VolTotal_Tanques']:,.2f} m³")
            with col_sc4:
                st.write(f"**TDH:** {res_sc['desempenho']['TDH_horas']:.2f} h")
                if len(st.session_state.scenarios) > 1:
                    if st.button(f"🗑️ Excluir", key=f"del_{i}"):
                        st.session_state.scenarios.pop(i)
                        st.rerun()


# -----------------------------------------------------------------------------
# ABA 2: MATRIZ COMPARATIVA GERAL & GRÁFICOS
# -----------------------------------------------------------------------------
with tab_comparativo:
    st.subheader("📊 Matriz Comparativa de Todos os Cenários Criados")
    
    # Montar DataFrame com todos os cenários cadastrados
    linhas_tabela = []
    for sc in st.session_state.scenarios:
        calc = dimensionar_mbbr(**sc["params"])
        linhas_tabela.append({
            "Cenário": sc["nome"],
            "Temp. (ºC)": sc["params"]["Temp"],
            "Vazão Q (m³/d)": sc["params"]["Q"],
            "DBO in (mg/L)": sc["params"]["DBO_in"],
            "SALR DBO (g/m²·d)": calc["taxas_corrigidas"]["SALR_DBO_T"],
            "AP_m (m²/m³)": sc["params"]["AP_m"],
            "Fr (%)": sc["params"]["Fr"],
            "Área Mídia Total (m²)": calc["areas_m2"]["Area_Global"],
            "Volume Mídia Total (m³)": calc["volumes_midia_m3"]["VolTotal_Midia"],
            "Volume Tanques Total (m³)": calc["volumes_tanques_m3"]["VolTotal_Tanques"],
            "TDH (horas)": calc["desempenho"]["TDH_horas"],
            "Status SALR": calc["desempenho"]["verificacao_salr"]
        })

    df_cenarios = pd.DataFrame(linhas_tabela)

    st.dataframe(
        df_cenarios.style.format({
            "Temp. (ºC)": "{:.1f}",
            "Vazão Q (m³/d)": "{:,.2f}",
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

    # Botão de Exportação CSV / Excel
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
    st.subheader("📈 Gráficos Comparativos de Volumes e Áreas")
    
    col_g1, col_g2 = st.columns(2)
    with col_g1:
        st.markdown("##### Volume Total de Tanques vs Volume de Biomídia (m³)")
        grafico_vol = df_cenarios[["Cenário", "Volume Tanques Total (m³)", "Volume Mídia Total (m³)"]].set_index("Cenário")
        st.bar_chart(grafico_vol)

    with col_g2:
        st.markdown("##### Área Superficial Protegida de Biomídia Requerida (m²)")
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
