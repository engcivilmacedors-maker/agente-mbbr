#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
=============================================================================
APP STREAMLIT - INTERFACE WEB & MOBILE RESPONSIVA PARA CONSULTA MBBR
=============================================================================
Aplicativo web interativo para consultas em linguagem natural e visualização
analítica dos dados da planilha MBBR-SALR.
=============================================================================
"""

import streamlit as st
import pandas as pd
import json
import os
import sys

# Importar o motor do query_agent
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
    page_title="Agente MBBR-SALR | Dimensionamento de ETE",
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
                "Estou conectado à planilha `Cópia de CÁLCULOS_MBBR-SALR-REV00a 1.xlsm`. "
                "Você pode me perguntar sobre **variáveis de entrada, volumes de tanques calculados, "
                "mídia carreadora, comparações entre cenários (14ºC, 15ºC, 20ºC)** ou fórmulas cinéticas."
            )
        }
    ]

# 4. Barra Lateral (Sidebar)
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/water.png", width=64)
    st.title("Painel de Controle")
    st.caption("Planilha: `CÁLCULOS_MBBR-SALR-REV00a`")
    
    st.markdown("---")
    st.subheader("💡 Perguntas Frequentes")
    
    quick_queries = [
        ("📥 Variáveis de Entrada e Saída", "quais são as principais variáveis de entrada de processo e os parâmetros de saída calculados na planilha?"),
        ("📊 Comparar Cenários", "quais são os cenários calculados e a diferença entre eles?"),
        ("📚 Referências & θ Arrhenius", "quais são as referências bibliográficas da planilha?"),
        ("🧪 Especificação da Biomídia", "quais são os dados da biomídia e taxa de enchimento?"),
        ("📐 Metodologia SALR", "como funciona o método de dimensionamento por SALR?")
    ]
    
    for label, prompt_text in quick_queries:
        if st.button(label, use_container_width=True):
            st.session_state.messages.append({"role": "user", "content": prompt_text})
            resp = query(prompt_text)
            st.session_state.messages.append({"role": "assistant", "content": resp})
            st.rerun()

    st.markdown("---")
    if st.button("🗑️ Limpar Conversa", use_container_width=True):
        st.session_state.messages = []
        st.rerun()
        
    st.markdown("---")
    llm_active = bool(os.environ.get("GEMINI_API_KEY"))
    if llm_active:
        st.success("🟢 Modo LLM Gemini Ativo")
    else:
        st.info("🔵 Motor Semântico Especialista (Offline)")


# 5. Cabeçalho Principal e Métricas Resumo
st.markdown('<div class="main-title">💧 Assistente Analítico MBBR-SALR</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Consultas em Linguagem Natural e Análise de Dimensionamento de ETE</div>', unsafe_allow_html=True)

# Cards de Métricas Rápidas no topo
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.markdown("""
    <div class="metric-card">
        <div class="metric-label">Vazão de Projeto (Q)</div>
        <div class="metric-value">8.956 m³/d</div>
        <small style="color:#64748b;">103,66 L/s</small>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="metric-card">
        <div class="metric-label">Cenários Mapeados</div>
        <div class="metric-value">3 Cenários</div>
        <small style="color:#64748b;">14ºC | 15ºC | 20ºC</small>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="metric-card">
        <div class="metric-label">Biomídia (AP_m)</div>
        <div class="metric-value">850 m²/m³</div>
        <small style="color:#64748b;">Enchimento (Fr): 60%</small>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
    <div class="metric-card">
        <div class="metric-label">Metodologia</div>
        <div class="metric-value">SALR</div>
        <small style="color:#64748b;">Surface Area Loading Rate</small>
    </div>
    """, unsafe_allow_html=True)


# 6. Abas Principais: Chat Interativo & Tabela Comparativa de Cenários
tab_chat, tab_tabelas, tab_sobre = st.tabs(["💬 Chat com a Planilha", "📊 Cenários & Dados", "📖 Metodologia & Referências"])

with tab_chat:
    # Exibir Histórico de Mensagens
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Entrada de Consulta via Chat Input
    if user_prompt := st.chat_input("Digite sua pergunta sobre a planilha (ex: quais as variáveis de entrada?)..."):
        # Adicionar mensagem do usuário
        st.session_state.messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        # Gerar resposta
        with st.chat_message("assistant"):
            with st.spinner("Analisando dados da planilha..."):
                response_text = query(user_prompt)
                st.markdown(response_text)
                st.session_state.messages.append({"role": "assistant", "content": response_text})

with tab_tabelas:
    st.subheader("📊 Comparativo Detalhado de Cenários")
    
    cenarios_df = pd.DataFrame([
        {
            "Cenário": "CEN 01 (Inverno)",
            "Temp. (ºC)": 14.0,
            "Vazão Q (m³/d)": 8956.22,
            "SALR DBO (g/m²·d)": 5.53,
            "Área Mídia Total (m²)": 464874.54,
            "Volume Mídia Total (m³)": 546.91,
            "Volume Tanques (m³)": 911.52
        },
        {
            "Cenário": "CEN 02 (Intermediário)",
            "Temp. (ºC)": 15.0,
            "Vazão Q (m³/d)": 8956.22,
            "SALR DBO (g/m²·d)": 5.75,
            "Área Mídia Total (m²)": 446994.75,
            "Volume Mídia Total (m³)": 525.88,
            "Volume Tanques (m³)": 876.46
        },
        {
            "Cenário": "CEN 03 (Projeto Padrão)",
            "Temp. (ºC)": 20.0,
            "Vazão Q (m³/d)": 8956.22,
            "SALR DBO (g/m²·d)": 7.00,
            "Área Mídia Total (m²)": 367397.10,
            "Volume Mídia Total (m³)": 432.23,
            "Volume Tanques (m³)": 720.39
        }
    ])
    
    st.dataframe(
        cenarios_df.style.format({
            "Temp. (ºC)": "{:.1f}",
            "Vazão Q (m³/d)": "{:,.2f}",
            "SALR DBO (g/m²·d)": "{:.2f}",
            "Área Mídia Total (m²)": "{:,.2f}",
            "Volume Mídia Total (m³)": "{:,.2f}",
            "Volume Tanques (m³)": "{:,.2f}"
        }),
        use_container_width=True
    )
    
    # Gráficos Comparativos
    st.markdown("#### 📈 Variação de Volume Requerido com a Temperatura")
    chart_data = pd.DataFrame({
        "Cenário": ["14 ºC (CEN 01)", "15 ºC (CEN 02)", "20 ºC (CEN 03)"],
        "Volume Tanques (m³)": [911.52, 876.46, 720.39],
        "Volume Mídia (m³)": [546.91, 525.88, 432.23]
    }).set_index("Cenário")
    st.bar_chart(chart_data)

with tab_sobre:
    st.markdown(format_references_summary())
    st.markdown("---")
    st.markdown(format_media_summary())
