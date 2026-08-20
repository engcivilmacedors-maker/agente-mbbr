#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
=============================================================================
APP STREAMLIT - INTERFACE WEB & MOBILE COM SIMULADOR EM TEMPO REAL MBBR
=============================================================================
Aplicativo web interativo para consultas em linguagem natural, simulação
dinâmica de parâmetros (vazão, temperatura, DBO, biomídia) e visualização
analítica dos dados da planilha MBBR-SALR.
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
    format_scenarios_comparison,
    format_inputs_and_outputs_summary,
    format_references_summary,
    format_media_summary,
    KNOWLEDGE_BASE
)

# 1. Configuração da Página (Mobile-friendly e Responsiva)
st.set_page_config(
    page_title="Agente MBBR-SALR | Simulador & Consultor ETE",
    page_icon="💧",
    layout="wide",
    initial_sidebar_state="auto"
)

# 2. Injeção de CSS Customizado para Estética Premium e Responsividade Mobile
st.markdown("""
<style>
    /* Estilos Gerais e Tipografia */
    .main-title {
        font-size: 2.1rem;
        font-weight: 700;
        color: #1E88E5;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.05rem;
        color: #546E7A;
        margin-bottom: 1.2rem;
    }
    
    /* Cartões de Métricas */
    .metric-card {
        background: linear-gradient(135deg, #f0f7ff 0%, #e1effe 100%);
        border-radius: 12px;
        padding: 16px;
        border: 1px solid #bfdbfe;
        box-shadow: 0 2px 4px rgba(0,0,0,0.04);
        margin-bottom: 12px;
    }
    .metric-value {
        font-size: 1.6rem;
        font-weight: 700;
        color: #1e40af;
    }
    .metric-label {
        font-size: 0.85rem;
        color: #475569;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }

    /* Ajustes para Mobile */
    @media (max-width: 768px) {
        .main-title {
            font-size: 1.6rem;
        }
        .sub-title {
            font-size: 0.95rem;
        }
        .metric-value {
            font-size: 1.3rem;
        }
    }
    
    /* Botões de atalho rápido */
    div.stButton > button {
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s ease;
    }
</style>
""", unsafe_allow_html=True)


# 3. Inicialização de Estado da Sessão (Histórico de Conversas)
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "👋 Olá! Sou o **Agente de Engenharia MBBR-SALR**.\n\n"
                "Você pode me perguntar sobre os dados da planilha ou **pedir simulações com novos parâmetros**! "
                "(Ex: *'E se a vazão for 12.000 m³/dia e a temperatura 18ºC?'* ou *'Calcule para DBO de 350 mg/L'*)."
            )
        }
    ]

# 4. Barra Lateral (Sidebar)
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/water.png", width=64)
    st.title("Painel de Controle")
    st.caption("Planilha: `CÁLCULOS_MBBR-SALR-REV00a`")
    
    st.markdown("---")
    st.subheader("💡 Perguntas e Simulações Rápidas")
    
    quick_queries = [
        ("📥 Variáveis de Entrada e Saída", "quais são as principais variáveis de entrada de processo e os parâmetros de saída calculados na planilha?"),
        ("⚡ Simular Q=12.000 m³/d e T=18ºC", "calcule para vazão de 12000 m3/d e temperatura de 18 graus"),
        ("❄️ Simular Inverno Severo (T=10ºC)", "calcule para temperatura de 10 graus e dbo de 300"),
        ("📊 Comparar Cenários da Planilha", "quais são os cenários calculados e a diferença entre eles?"),
        ("🧪 Especificação da Biomídia", "quais são os dados da biomídia e taxa de enchimento?"),
        ("📚 Referências & θ Arrhenius", "quais são as referências bibliográficas da planilha?")
    ]
    
    for label, prompt_text in quick_queries:
        if st.button(label, use_container_width=True):
            st.session_state.messages.append({"role": "user", "content": prompt_text})
            resp = query(prompt_text)
            st.session_state.messages.append({"role": "assistant", "content": resp})
            st.rerun()

    st.markdown("---")
    if st.button("🗑️ Limpar Histórico do Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
        
    st.markdown("---")
    llm_active = bool(os.environ.get("GEMINI_API_KEY"))
    if llm_active:
        st.success("🟢 Modo LLM Gemini Ativo")
    else:
        st.info("🔵 Motor Cinético Especialista (Offline)")


# 5. Cabeçalho Principal e Métricas Resumo
st.markdown('<div class="main-title">💧 Assistente Analítico & Simulador MBBR-SALR</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Simulação Dinâmica de Parâmetros, Consultas em Linguagem Natural e Dimensionamento de ETE</div>', unsafe_allow_html=True)


# 6. Abas Principais: Simulador Interativo, Chat com a Planilha, Cenários e Metodologia
tab_simulador, tab_chat, tab_tabelas, tab_sobre = st.tabs([
    "🎛️ Simulador em Tempo Real",
    "💬 Chat com a Planilha",
    "📊 Cenários da Planilha",
    "📖 Metodologia & Referências"
])

# -----------------------------------------------------------------------------
# ABA 1: SIMULADOR INTERATIVO EM TEMPO REAL (MUDANÇA DE PARÂMETROS)
# -----------------------------------------------------------------------------
with tab_simulador:
    st.subheader("⚙️ Altere os Parâmetros para Recalcular em Tempo Real")
    
    col_input1, col_input2, col_input3 = st.columns(3)
    
    with col_input1:
        st.markdown("##### 🌊 Dados Hidráulicos & Temperatura")
        sim_q = st.number_input("Vazão Afluente Q (m³/dia)", min_value=100.0, max_value=200000.0, value=8956.224, step=500.0, help="Vazão média diária")
        sim_temp = st.slider("Temperatura de Projeto (ºC)", min_value=5.0, max_value=35.0, value=20.0, step=0.5, help="Temperatura mínima para cálculo cinético")
        sim_modo_dbo = st.checkbox("Modo Apenas DBO (Sem Nitrificação)", value=True, help="Se desmarcado, calcula nitrificação e desnitrificação completa")

    with col_input2:
        st.markdown("##### 🧪 Matéria Orgânica & Cinética")
        sim_dbo_in = st.number_input("DBO Afluente (mg/L)", min_value=10.0, max_value=2000.0, value=287.15, step=10.0)
        sim_dbo_out = st.number_input("DBO Meta no Efluente (mg/L)", min_value=1.0, max_value=100.0, value=20.0, step=1.0)
        sim_salr_dbo = st.number_input("SALR Máx DBO a 20ºC (g/m²·dia)", min_value=1.0, max_value=30.0, value=7.0, step=0.5)

    with col_input3:
        st.markdown("##### 🧱 Biomídia MBBR")
        sim_apm = st.number_input("Área Específica da Mídia AP_m (m²/m³)", min_value=100.0, max_value=2000.0, value=850.0, step=50.0)
        sim_fr = st.slider("Taxa de Enchimento Fr (%)", min_value=20.0, max_value=70.0, value=60.0, step=1.0)
        sim_teta_dbo = st.number_input("Coeficiente Térmico θ (Arrhenius)", min_value=1.00, max_value=1.10, value=1.04, step=0.01)

    # Executar recálculo instantâneo
    resultado_sim = dimensionar_mbbr(
        Q=sim_q,
        Temp=sim_temp,
        DBO_in=sim_dbo_in,
        DBO_out=sim_dbo_out,
        SALR_DBO_20=sim_salr_dbo,
        Theta_DBO=sim_teta_dbo,
        AP_m=sim_apm,
        Fr=sim_fr,
        Modo_Apenas_DBO=sim_modo_dbo
    )

    st.markdown("---")
    st.subheader("🎯 Resultados Recalculados Instantaneamente")

    # Cards de KPIs Recalculados
    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    with kpi1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Área Total de Mídia</div>
            <div class="metric-value">{resultado_sim['areas_m2']['Area_Global']:,.1f} m²</div>
            <small style="color:#64748b;">SALR Corrigido: {resultado_sim['taxas_corrigidas']['SALR_DBO_T']:.2f} g/m²·d</small>
        </div>
        """, unsafe_allow_html=True)

    with kpi2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Volume de Biomídia</div>
            <div class="metric-value">{resultado_sim['volumes_midia_m3']['VolTotal_Midia']:,.1f} m³</div>
            <small style="color:#64748b;">Enchimento: {sim_fr:.0f}%</small>
        </div>
        """, unsafe_allow_html=True)

    with kpi3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Volume Total de Tanques</div>
            <div class="metric-value">{resultado_sim['volumes_tanques_m3']['VolTotal_Tanques']:,.1f} m³</div>
            <small style="color:#64748b;">Obra Civil Requerida</small>
        </div>
        """, unsafe_allow_html=True)

    with kpi4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Tempo de Detenção (TDH)</div>
            <div class="metric-value">{resultado_sim['desempenho']['TDH_horas']:.2f} horas</div>
            <small style="color:#16a34a;">Status: {resultado_sim['desempenho']['verificacao_salr']}</small>
        </div>
        """, unsafe_allow_html=True)

    # Comparativo: Cenário Simulado vs Cenários da Planilha
    st.markdown("#### 📊 Comparativo: Cenário Simulado vs Cenários da Planilha")
    c1 = dimensionar_mbbr(Temp=14.0)
    c2 = dimensionar_mbbr(Temp=15.0)
    c3 = dimensionar_mbbr(Temp=20.0)

    tabela_comp = pd.DataFrame([
        {
            "Cenário": "👉 Seu Cenário Simulado",
            "Temp. (ºC)": sim_temp,
            "Vazão Q (m³/d)": sim_q,
            "DBO in (mg/L)": sim_dbo_in,
            "SALR DBO (g/m²·d)": resultado_sim['taxas_corrigidas']['SALR_DBO_T'],
            "Área Mídia (m²)": resultado_sim['areas_m2']['Area_Global'],
            "Volume Mídia (m³)": resultado_sim['volumes_midia_m3']['VolTotal_Midia'],
            "Volume Tanques (m³)": resultado_sim['volumes_tanques_m3']['VolTotal_Tanques'],
            "TDH (h)": resultado_sim['desempenho']['TDH_horas']
        },
        {
            "Cenário": "CEN 01 (Planilha - 14ºC)",
            "Temp. (ºC)": 14.0,
            "Vazão Q (m³/d)": 8956.22,
            "DBO in (mg/L)": 287.15,
            "SALR DBO (g/m²·d)": c1['taxas_corrigidas']['SALR_DBO_T'],
            "Área Mídia (m²)": c1['areas_m2']['Area_Global'],
            "Volume Mídia (m³)": c1['volumes_midia_m3']['VolTotal_Midia'],
            "Volume Tanques (m³)": c1['volumes_tanques_m3']['VolTotal_Tanques'],
            "TDH (h)": c1['desempenho']['TDH_horas']
        },
        {
            "Cenário": "CEN 02 (Planilha - 15ºC)",
            "Temp. (ºC)": 15.0,
            "Vazão Q (m³/d)": 8956.22,
            "DBO in (mg/L)": 287.15,
            "SALR DBO (g/m²·d)": c2['taxas_corrigidas']['SALR_DBO_T'],
            "Área Mídia (m²)": c2['areas_m2']['Area_Global'],
            "Volume Mídia (m³)": c2['volumes_midia_m3']['VolTotal_Midia'],
            "Volume Tanques (m³)": c2['volumes_tanques_m3']['VolTotal_Tanques'],
            "TDH (h)": c2['desempenho']['TDH_horas']
        },
        {
            "Cenário": "CEN 03 (Planilha - 20ºC)",
            "Temp. (ºC)": 20.0,
            "Vazão Q (m³/d)": 8956.22,
            "DBO in (mg/L)": 287.15,
            "SALR DBO (g/m²·d)": c3['taxas_corrigidas']['SALR_DBO_T'],
            "Área Mídia (m²)": c3['areas_m2']['Area_Global'],
            "Volume Mídia (m³)": c3['volumes_midia_m3']['VolTotal_Midia'],
            "Volume Tanques (m³)": c3['volumes_tanques_m3']['VolTotal_Tanques'],
            "TDH (h)": c3['desempenho']['TDH_horas']
        }
    ])

    st.dataframe(
        tabela_comp.style.format({
            "Temp. (ºC)": "{:.1f}",
            "Vazão Q (m³/d)": "{:,.2f}",
            "DBO in (mg/L)": "{:.1f}",
            "SALR DBO (g/m²·d)": "{:.2f}",
            "Área Mídia (m²)": "{:,.1f}",
            "Volume Mídia (m³)": "{:,.1f}",
            "Volume Tanques (m³)": "{:,.1f}",
            "TDH (h)": "{:.2f}"
        }),
        use_container_width=True
    )

    # Gráfico de comparação de volume de tanques
    grafico_df = pd.DataFrame({
        "Cenário": ["Simulado", "CEN 01 (14ºC)", "CEN 02 (15ºC)", "CEN 03 (20ºC)"],
        "Volume dos Tanques (m³)": [
            resultado_sim['volumes_tanques_m3']['VolTotal_Tanques'],
            c1['volumes_tanques_m3']['VolTotal_Tanques'],
            c2['volumes_tanques_m3']['VolTotal_Tanques'],
            c3['volumes_tanques_m3']['VolTotal_Tanques']
        ],
        "Volume de Biomídia (m³)": [
            resultado_sim['volumes_midia_m3']['VolTotal_Midia'],
            c1['volumes_midia_m3']['VolTotal_Midia'],
            c2['volumes_midia_m3']['VolTotal_Midia'],
            c3['volumes_midia_m3']['VolTotal_Midia']
        ]
    }).set_index("Cenário")
    st.bar_chart(grafico_df)


# -----------------------------------------------------------------------------
# ABA 2: CHAT INTERATIVO COM A PLANILHA (LIVRE + SIMULAÇÃO)
# -----------------------------------------------------------------------------
with tab_chat:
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
# ABA 3: CENÁRIOS E DADOS ORIGINAIS DA PLANILHA
# -----------------------------------------------------------------------------
with tab_tabelas:
    st.subheader("📊 Cenários Originais da Planilha (CEN 01, 02 e 03)")
    st.markdown(format_scenarios_comparison(load_mapping_data()))


# -----------------------------------------------------------------------------
# ABA 4: METODOLOGIA E REFERÊNCIAS
# -----------------------------------------------------------------------------
with tab_sobre:
    st.markdown(format_references_summary())
    st.markdown("---")
    st.markdown(format_media_summary())
