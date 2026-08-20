#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
=============================================================================
QUERY AGENT - CONSULTA EM LINGUAGEM NATURAL E SIMULADOR DINÂMICO MBBR
=============================================================================
Suporta perguntas descritivas sobre a planilha e recálculo dinâmico em tempo
real ao receber novos parâmetros em linguagem natural.
=============================================================================
"""

import os
import sys
import json
import re
import argparse
from pathlib import Path

# Garantir UTF-8 no stdout do Windows
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from mbbr_engine import dimensionar_mbbr

EXCEL_FILE = "Cópia de CÁLCULOS_MBBR-SALR-REV00a 1.xlsm"
JSON_MAPPING_FILE = "excel_mapping.json"


# =============================================================================
# BASE DE CONHECIMENTO ESTRUTURADA DE ENGENHARIA MBBR
# =============================================================================
KNOWLEDGE_BASE = {
    "entradas": {
        "hidraulicas_e_fisicas": [
            {"param": "Q", "nome": "Vazão Afluente", "unidade": "m³/dia", "desc": "Vazão diária total de esgoto afluente a ser tratada pela ETE."},
            {"param": "Temperatura de projeto", "nome": "Temperatura Local de Projeto", "unidade": "ºC", "desc": "Temperatura mínima de projeto para cálculo cinético e correção térmica."},
            {"param": "OD_Anox", "nome": "Oxigênio Dissolvido Anóxico", "unidade": "mg/L", "desc": "Concentração de oxigênio dissolvido residual na câmara anóxica."},
            {"param": "Ko", "nome": "Constante de Inibição por OD", "unidade": "mg/L", "desc": "Constante de meia inibição do processo anóxico pela presença de oxigênio dissolvido."}
        ],
        "materia_organica_dbo": [
            {"param": "DBO entrada", "nome": "DBO Afluente", "unidade": "mg/L", "desc": "Concentração de DBO5 afluente bruta que entra no reator."},
            {"param": "DBO saída", "nome": "DBO Requerida no Efluente", "unidade": "mg/L", "desc": "Meta de concentração de DBO no efluente tratado."},
            {"param": "SALR_DBO_20", "nome": "SALR Máximo DBO a 20ºC", "unidade": "g/m²·dia", "desc": "Taxa de carga superficial máxima de DBO recomendada na temperatura padrão de 20ºC."},
            {"param": "Teta_DBO", "nome": "Coeficiente Térmico de DBO (θ)", "unidade": "adimensional", "desc": "Fator de Arrhenius para ajuste da taxa de remoção de DBO com a temperatura (usual 1,04)."}
        ],
        "desnitrificacao_anoxica": [
            {"param": "N_final", "nome": "Nitrato (NO3-N) Requerido", "unidade": "mg/L", "desc": "Meta de concentração de nitrato no efluente final."},
            {"param": "SALR_Anox_20", "nome": "SALR Máximo Anóxico a 20ºC", "unidade": "g/m²·dia", "desc": "Taxa de carga superficial anóxica de projeto a 20ºC."},
            {"param": "Teta_Anox", "nome": "Coeficiente Térmico Anóxico (θ)", "unidade": "adimensional", "desc": "Fator de Arrhenius para ajuste da taxa de desnitrificação com a temperatura (usual 1,04)."},
            {"param": "Ks_Nox", "nome": "Constante de Monod para NOx", "unidade": "mgN/L", "desc": "Constante de meia saturação para disponibilidade de nitrato no meio líquido (usual 0,5 mgN/L)."}
        ],
        "nitrificacao_aerobia": [
            {"param": "Am_in", "nome": "Amônia Afluente ao Aeróbio", "unidade": "mg/L", "desc": "Concentração de N-amoniacal na entrada do bloco aeróbio."},
            {"param": "Am_e1", "nome": "Amônia na Saída do Reator 1", "unidade": "mg/L", "desc": "Concentração de amônia estimada após o primeiro estágio aeróbio."},
            {"param": "Am_final", "nome": "Amônia Requerida no Efluente", "unidade": "mg/L", "desc": "Meta final de amônia no efluente tratado."},
            {"param": "SALR_Aero_20", "nome": "SALR Máximo Aeróbio a 20ºC", "unidade": "g/m²·dia", "desc": "Taxa máxima de nitrificação aeróbia a 20ºC (típico 0,5 a 1,5 g/m²·d)."},
            {"param": "Teta_Aero", "nome": "Coeficiente Térmico Aeróbio (θ)", "unidade": "adimensional", "desc": "Fator de Arrhenius para correção da nitrificação com a temperatura (usual 1,07)."}
        ],
        "biomidia_e_configuracao": [
            {"param": "AP_m", "nome": "Área Superficial Protegida da Mídia", "unidade": "m²/m³", "desc": "Área específica protegida por volume de biomídia (ex: 850 m²/m³)."},
            {"param": "Fr", "nome": "Taxa de Enchimento (Filling Ratio)", "unidade": "%", "desc": "Fração volumétrica do tanque ocupada por biomídia (ex: 60%)."},
            {"param": "Objetivo do processo", "nome": "Modo Operacional (Apenas DBO?)", "unidade": "SIM/NÃO", "desc": "Define se o dimensionamento é apenas carbonáceo (SIM) ou inclui nitrificação/desnitrificação (NÃO)."},
            {"param": "Estágios da Desnitrificação", "nome": "Número de Estágios Anóxicos", "unidade": "1 ou 2", "desc": "Quantidade de reatores anóxicos em série (se 2, divisão padrão 60% e 40%)."}
        ]
    },
    "saidas": {
        "taxas_cineticas_corrigidas": [
            {"param": "SALR_DBO_T", "nome": "SALR de DBO Corrigido pela Temperatura", "unidade": "g/m²·dia", "desc": "Taxa de DBO corrigida: SALR_DBO_20 * θ^(T-20)."},
            {"param": "SALR_Anox_T", "nome": "SALR Anóxico Corrigido pela Temperatura", "unidade": "g/m²·dia", "desc": "Taxa anóxica corrigida: SALR_Anox_20 * θ^(T-20)."},
            {"param": "SALR_Aero_T", "nome": "SALR Aeróbio Corrigido pela Temperatura", "unidade": "g/m²·dia", "desc": "Taxa de nitrificação corrigida: SALR_Aero_20 * θ^(T-20)."},
            {"param": "Fator_Inib_OD", "nome": "Fator de Inibição por OD Anóxico", "unidade": "adimensional (0 a 1)", "desc": "Ko / (Ko + OD_Anox). Reduz a taxa de desnitrificação se houver OD residual."},
            {"param": "Fator Monod Anox 1 e 2", "nome": "Fator de Limitação por Nitrato", "unidade": "adimensional (0 a 1)", "desc": "NOx_médio / (Ks_Nox + NOx_médio)."},
            {"param": "SALR_Anox_Efetivo 1 e 2", "nome": "SALR Anóxico Efetivo", "unidade": "g/m²·dia", "desc": "Taxa anóxica real considerando temperatura, inibição por OD e limitação por Monod."}
        ],
        "recirculacao_e_balanco": [
            {"param": "R", "nome": "Razão de Recirculação Interna", "unidade": "adimensional", "desc": "Relação Q_Rec / Q para retorno de nitrato da zona aeróbia para a zona anóxica."},
            {"param": "Q_Rec", "nome": "Vazão de Recirculação de Nitrato", "unidade": "m³/dia", "desc": "Vazão bombeada do efluente aeróbio para a pré-desnitrificação."},
            {"param": "N_in", "nome": "Nitrato na Entrada do Bloco Anóxico", "unidade": "mg/L", "desc": "Concentração mista de NOx resultante do afluente + recirculação."},
            {"param": "N_final calculado", "nome": "Nitrato Efluente Calculado", "unidade": "mg/L", "desc": "Concentração esperada de nitrato residual na saída do sistema."}
        ],
        "dimensionamento_anoxico": [
            {"param": "Area_Anox 1 e 2", "nome": "Área de Biomídia Anóxica Requerida", "unidade": "m²", "desc": "Área de suporte calculada para desnitrificação nos reatores anóxicos 1 e 2."},
            {"param": "VolMídia_Anox 1 e 2", "nome": "Volume de Biomídia Anóxica", "unidade": "m³", "desc": "Volume aparente de elementos carreadores de biofilme (Área / AP_m)."},
            {"param": "VolTanque_Anox 1 e 2", "nome": "Volume Útil dos Reatores Anóxicos", "unidade": "m³", "desc": "Volume geométrico útil de água dos tanques anóxicos (VolMídia / Fr)."}
        ],
        "dimensionamento_aerobio": [
            {"param": "Área_Tanque_Aero 1 e 2", "nome": "Área de Biomídia Aeróbia Requerida", "unidade": "m²", "desc": "Área de suporte calculada para remoção de DBO e nitrificação nos reatores aeróbios 1 e 2."},
            {"param": "VolMídia_Aero 1 e 2", "nome": "Volume de Biomídia Aeróbia", "unidade": "m³", "desc": "Volume aparente de biomídia necessária nos tanques aeróbios."},
            {"param": "VolTanque_Aero 1 e 2", "nome": "Volume Útil dos Reatores Aeróbios", "unidade": "m³", "desc": "Volume geométrico útil de água dos tanques aeróbios."}
        ],
        "totais_globais_e_verificacoes": [
            {"param": "Area_Global", "nome": "Área Global de Biomídia", "unidade": "m²", "desc": "Área superficial protegida total de todos os reatores do sistema."},
            {"param": "VolTotal_Mídia", "nome": "Volume Total de Biomídia MBBR", "unidade": "m³", "desc": "Soma de todo o volume de mídia carreadora em todos os tanques."},
            {"param": "VolTotal_Tanques", "nome": "Volume Total de Tanques", "unidade": "m³", "desc": "Volume total da obra civil dos reatores biológicos."},
            {"param": "Verificação do SALR adotado", "nome": "Diagnóstico de Validação do SALR", "unidade": "Status", "desc": "Verificação automática se o SALR real é menor ou igual ao SALR de projeto."}
        ]
    }
}


def load_mapping_data():
    """Carrega o mapeamento JSON da planilha ou gera dinamicamente."""
    if os.path.exists(JSON_MAPPING_FILE):
        try:
            with open(JSON_MAPPING_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[!] Erro ao carregar {JSON_MAPPING_FILE}: {e}")
    return None


def extract_parameters_from_text(text: str) -> dict:
    """Extrai valores numéricos de parâmetros informados pelo usuário na pergunta."""
    params = {}
    
    # Vazão Q (ex: vazao 12000, Q = 10000, 8000 m3/d)
    q_match = re.search(r'(?:vaz[aã]o|q\b|fluxo)\s*(?:=|de|para|:)?\s*(\d+(?:[.,]\d+)?)', text, re.IGNORECASE)
    if q_match:
        val = float(q_match.group(1).replace(',', '.'))
        if val > 0:
            params['Q'] = val
            
    # Temperatura T (ex: temp 18, 12 graus, 15ºC, temperatura de 14)
    t_match = re.search(r'(?:temp(?:eratura)?|t\b)\s*(?:=|de|para|:)?\s*(\d+(?:[.,]\d+)?)\s*(?:ºc|c|graus)?', text, re.IGNORECASE)
    if t_match:
        val = float(t_match.group(1).replace(',', '.'))
        if 0 < val < 60:
            params['Temp'] = val
            
    # DBO (ex: dbo 300, dbo de 250, dbo in = 400)
    dbo_match = re.search(r'dbo(?:5)?(?:\s*(?:in|entrada|afluente))?\s*(?:=|de|para|:)?\s*(\d+(?:[.,]\d+)?)', text, re.IGNORECASE)
    if dbo_match:
        val = float(dbo_match.group(1).replace(',', '.'))
        if val > 10:
            params['DBO_in'] = val

    # Amônia (ex: amonia 60, am_in 45)
    am_match = re.search(r'(?:am[oô]nia|nh4|am_in)\s*(?:=|de|para|:)?\s*(\d+(?:[.,]\d+)?)', text, re.IGNORECASE)
    if am_match:
        val = float(am_match.group(1).replace(',', '.'))
        if val > 0:
            params['Am_in'] = val
            
    # AP_m / Biomídia (ex: biomidia 900, ap_m = 650, midia 800)
    ap_match = re.search(r'(?:ap_m|biom[ií]dia|m[ií]dia|area protegida)\s*(?:=|de|para|:)?\s*(\d+(?:[.,]\d+)?)', text, re.IGNORECASE)
    if ap_match:
        val = float(ap_match.group(1).replace(',', '.'))
        if val > 100:
            params['AP_m'] = val

    # Taxa de enchimento Fr (ex: enchimento 50%, fr = 55)
    fr_match = re.search(r'(?:enchimento|fr|filling)\s*(?:=|de|para|:)?\s*(\d+(?:[.,]\d+)?)\s*%?', text, re.IGNORECASE)
    if fr_match:
        val = float(fr_match.group(1).replace(',', '.'))
        if 10 <= val <= 80:
            params['Fr'] = val

    return params


def simulate_and_format_scenario(extracted_params: dict) -> str:
    """Executa o recálculo dinâmico e formata um relatório comparativo."""
    # Executar dimensionamento dinâmico
    res = dimensionar_mbbr(**extracted_params)
    inp = res["inputs"]
    
    # Baseline CEN 03 (20ºC padrão)
    base = dimensionar_mbbr(Temp=20.0)

    lines = []
    lines.append(f"# 🎛️ Simulação Dinâmica de Dimensionamento MBBR\n")
    lines.append("Parâmetros personalizados identificados na sua consulta e recalculados pelo motor cinético:\n")

    lines.append("### ⚙️ Parâmetros Adotados na Simulação")
    lines.append(f"- **Vazão Afluente ($Q$):** `{inp['Q']:,.2f} m³/dia` ({inp['Q']/86.4:,.2f} L/s)")
    lines.append(f"- **Temperatura de Projeto ($T$):** `{inp['Temp']:.1f} ºC`")
    lines.append(f"- **DBO Afluente ($DBO_{{in}}$):** `{inp['DBO_in']:.2f} mg/L` (Meta Efluente: `{inp['DBO_out']:.2f} mg/L`)")
    lines.append(f"- **Biomídia ($AP_m$):** `{inp['AP_m']:.0f} m²/m³` | **Taxa de Enchimento ($Fr$):** `{inp['Fr']:.0f}%`")
    lines.append(f"- **Taxa $SALR_{{DBO}}$ Corrigida ($T$):** `{res['taxas_corrigidas']['SALR_DBO_T']:.2f} g/m²·dia`\n")

    lines.append("### 📊 Resultados do Dimensionamento Recalculado")
    lines.append("| Item Calculado | Unidade | Cenário Simulado | Cenário Base (20ºC) | Variação (%) |")
    lines.append("| :--- | :---: | :---: | :---: | :---: |")
    
    var_area = ((res['areas_m2']['Area_Global'] / base['areas_m2']['Area_Global']) - 1.0) * 100.0
    var_midia = ((res['volumes_midia_m3']['VolTotal_Midia'] / base['volumes_midia_m3']['VolTotal_Midia']) - 1.0) * 100.0
    var_tanque = ((res['volumes_tanques_m3']['VolTotal_Tanques'] / base['volumes_tanques_m3']['VolTotal_Tanques']) - 1.0) * 100.0

    lines.append(f"| **Área Total Requerida** | $m^2$ | **`{res['areas_m2']['Area_Global']:,.2f}`** | `{base['areas_m2']['Area_Global']:,.2f}` | `{var_area:+.1f}%` |")
    lines.append(f"| **Volume Total de Mídia** | $m^3$ | **`{res['volumes_midia_m3']['VolTotal_Midia']:,.2f}`** | `{base['volumes_midia_m3']['VolTotal_Midia']:,.2f}` | `{var_midia:+.1f}%` |")
    lines.append(f"| **Volume Útil de Tanques** | $m^3$ | **`{res['volumes_tanques_m3']['VolTotal_Tanques']:,.2f}`** | `{base['volumes_tanques_m3']['VolTotal_Tanques']:,.2f}` | `{var_tanque:+.1f}%` |")
    lines.append(f"| **Tempo de Detenção (TDH)** | horas | **`{res['desempenho']['TDH_horas']:.2f}`** | `{base['desempenho']['TDH_horas']:.2f}` | - |")
    lines.append(f"| **Status de Validação SALR** | - | **`{res['desempenho']['verificacao_salr']}`** | OK | - |")

    lines.append("\n> **Diagnóstico:** O reator requer **" + f"{res['volumes_tanques_m3']['VolTotal_Tanques']:,.2f} m³" + 
                 f"** de volume total com **{res['volumes_midia_m3']['VolTotal_Midia']:,.2f} m³** de elementos carreadores.")

    return "\n".join(lines)


def get_llm_response(query_text: str, context_str: str) -> str:
    """Tenta responder usando o Google GenAI SDK (Gemini API) se a chave estiver configurada."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return None

    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        
        system_instruction = (
            "Você é um engenheiro especialista em saneamento e tratamento de esgoto com MBBR (Moving Bed Biofilm Reactor) "
            "e assistente analista da planilha Cópia de CÁLCULOS_MBBR-SALR-REV00a 1.xlsm. "
            "Responda à pergunta do usuário de forma clara, técnica, bem formatada com tabelas em markdown, citando valores exatos, "
            "unidades de medida, equações e referências bibliográficas pertinentes presentes no contexto."
        )

        prompt = f"""Contexto da Planilha MBBR-SALR:
{context_str}

Pergunta do Usuário:
{query_text}
"""
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"system_instruction": system_instruction}
        )
        return response.text
    except Exception:
        return None


def semantic_engine_response(user_query: str, mapping_data: dict) -> str:
    """Motor especialista semântico de resposta direta offline com recálculo dinâmico."""
    q = user_query.lower().strip()

    # 1. Verificar se o usuário informou novos parâmetros numéricos para simular
    extracted = extract_parameters_from_text(user_query)
    if extracted:
        return simulate_and_format_scenario(extracted)
    
    # 2. Pergunta sobre variáveis de entrada e saída
    if ("entrada" in q or "input" in q) and ("saida" in q or "saída" in q or "calculado" in q or "resultado" in q or "parametro" in q or "vari" in q):
        return format_inputs_and_outputs_summary()

    # 3. Pergunta apenas sobre variáveis de entrada
    if "entrada" in q or "input" in q or "dados de entrada" in q:
        return format_inputs_summary()

    # 4. Pergunta apenas sobre parâmetros de saída / resultados
    if "saida" in q or "saída" in q or "resultado" in q or "output" in q or ("volume" in q and "tanque" in q):
        return format_outputs_summary()

    # 5. Pergunta sobre cenários / comparativo
    if "cenario" in q or "cenário" in q or "cen 01" in q or "cen 02" in q or "cen 03" in q or "resumo" in q:
        return format_scenarios_comparison(mapping_data)

    # 6. Pergunta sobre referências / literatura / autores / teses
    if "referencia" in q or "referência" in q or "odegaard" in q or "ødegaard" in q or "metcalf" in q or "bengtson" in q or "autor" in q or "bibliografia" in q or "theta" in q or "teta" in q or "arrhenius" in q:
        return format_references_summary()

    # 7. Pergunta sobre SALR / metodologia / fórmula / cálculo
    if "salr" in q or "formula" in q or "fórmula" in q or "calculo" in q or "cálculo" in q or "como funciona" in q:
        return format_methodology_summary()

    # 8. Pergunta sobre biomídia / mídia / área protegida / filling ratio / enchimento
    if "biomidia" in q or "biomídia" in q or "mídia" in q or "midia" in q or "ap_m" in q or "enchimento" in q or "filling" in q:
        return format_media_summary()

    # 9. Busca genérica / termo não mapeado especificamente
    return format_general_search(user_query, mapping_data)


def format_inputs_and_outputs_summary() -> str:
    """Gera um relatório completo e estruturado das variáveis de entrada e saída."""
    lines = []
    lines.append("# 📋 Resumo Técnico de Variáveis de Entrada e Saída da Planilha MBBR-SALR\n")
    lines.append("A planilha foi desenvolvida para dimensionamento de **Reatores de Biofilme de Leito Móvel (MBBR)** "
                 "utilizando a metodologia de **Taxa de Carga Superficial Aplicada (*SALR - Surface Area Loading Rate*)**.\n")

    lines.append("## 📥 1. Principais Variáveis de Entrada de Processo (Inputs)\n")
    lines.append("As variáveis de entrada são organizadas em **5 blocos funcionais** principais nas colunas `A:D` das abas de cenário (`CEN 01`, `CEN 02`, `CEN 03`):\n")

    for cat_key, cat_name in [
        ("hidraulicas_e_fisicas", "A. Dados Hidráulicos e Físicos Gerais"),
        ("materia_organica_dbo", "B. Matéria Orgânica Carbonácea (DBO)"),
        ("desnitrificacao_anoxica", "C. Desnitrificação Anóxica (NO₃-N)"),
        ("nitrificacao_aerobia", "D. Nitrificação Aeróbia (NH₄-N)"),
        ("biomidia_e_configuracao", "E. Biomídia MBBR e Configuração Operacional")
    ]:
        lines.append(f"### {cat_name}")
        lines.append("| Variável / Sigla | Parâmetro | Unidade | Descrição / Função no Modelo |")
        lines.append("| :--- | :--- | :---: | :--- |")
        for item in KNOWLEDGE_BASE["entradas"][cat_key]:
            lines.append(f"| **`{item['param']}`** | {item['nome']} | `{item['unidade']}` | {item['desc']} |")
        lines.append("")

    lines.append("## 📤 2. Principais Parâmetros de Saída Calculados (Outputs)\n")
    lines.append("Os resultados calculados são gerados pelo motor cinético e dispostos nas colunas `E:G` das abas de cenário e consolidados na aba `RESUMO`:\n")

    for cat_key, cat_name in [
        ("taxas_cineticas_corrigidas", "A. Taxas Cinéticas Corrigidas e Fatores de Inibição"),
        ("recirculacao_e_balanco", "B. Recirculação Interna (MLE) e Balanço de Nitrogênio"),
        ("dimensionamento_anoxico", "C. Dimensionamento da Zona Anóxica (2 Estágios)"),
        ("dimensionamento_aerobio", "D. Dimensionamento da Zona Aeróbia (2 Estágios)"),
        ("totais_globais_e_verificacoes", "E. Totais Globais e Diagnósticos de Projeto")
    ]:
        lines.append(f"### {cat_name}")
        lines.append("| Variável / Sigla | Parâmetro Calculado | Unidade | Formulação / Significado Técnico |")
        lines.append("| :--- | :--- | :---: | :--- |")
        for item in KNOWLEDGE_BASE["saidas"][cat_key]:
            lines.append(f"| **`{item['param']}`** | {item['nome']} | `{item['unidade']}` | {item['desc']} |")
        lines.append("")

    lines.append("## 💡 3. Resumo da Lógica Cinética MBBR Implementada")
    lines.append("- **Ajuste Térmico de Arrhenius:** $SALR_T = SALR_{20} \\times \\theta^{(T - 20)}$ (com $\\theta_{DBO}=1,04$, $\\theta_{Aero}=1,07$, $\\theta_{Anox}=1,04$).")
    lines.append("- **Critério de Área Aeróbia:** No mesmo estágio aeróbio que remove DBO e nitrifica, calcula-se a área para DBO e a área para NH₄-N; adota-se a **maior área** entre as duas.")
    lines.append("- **Volume de Mídia:** $Vol_{Mídia} = \\frac{Área_{Requerida}}{AP_m}$ ($m^3$).")
    lines.append("- **Volume Útil do Reator:** $Vol_{Tanque} = \\frac{Vol_{Mídia}}{Fr}$ ($m^3$).")

    return "\n".join(lines)


def format_inputs_summary() -> str:
    lines = ["# 📥 Variáveis de Entrada de Processo (Inputs)\n"]
    for cat_key, items in KNOWLEDGE_BASE["entradas"].items():
        lines.append(f"### {cat_key.replace('_', ' ').title()}")
        lines.append("| Variável | Nome | Unidade | Descrição |")
        lines.append("| :--- | :--- | :---: | :--- |")
        for it in items:
            lines.append(f"| **`{it['param']}`** | {it['nome']} | `{it['unidade']}` | {it['desc']} |")
        lines.append("")
    return "\n".join(lines)


def format_outputs_summary() -> str:
    lines = ["# 📤 Parâmetros de Saída Calculados (Outputs)\n"]
    for cat_key, items in KNOWLEDGE_BASE["saidas"].items():
        lines.append(f"### {cat_key.replace('_', ' ').title()}")
        lines.append("| Variável | Nome | Unidade | Formulação / Significado |")
        lines.append("| :--- | :--- | :---: | :--- |")
        for it in items:
            lines.append(f"| **`{it['param']}`** | {it['nome']} | `{it['unidade']}` | {it['desc']} |")
        lines.append("")
    return "\n".join(lines)


def format_scenarios_comparison(mapping_data: dict) -> str:
    c1 = dimensionar_mbbr(Temp=14.0)
    c2 = dimensionar_mbbr(Temp=15.0)
    c3 = dimensionar_mbbr(Temp=20.0)

    lines = [
        "# 📊 Comparativo dos Cenários Calculados na Planilha\n",
        "A planilha contém 3 cenários de projeto com vazão $Q = 8.956,22\\text{ m}^3/\\text{dia}$ ($103,66\\text{ L/s}$):\n",
        "| Parâmetro | Unidade | CEN 01 (Inverno 14ºC) | CEN 02 (Intermediário 15ºC) | CEN 03 (Projeto 20ºC) |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| **Temperatura de Projeto** | ºC | **14,0** | **15,0** | **20,0** |",
        f"| **Vazão Afluente (Q)** | m³/dia | `8.956,22` | `8.956,22` | `8.956,22` |",
        f"| **DBO Entrada / Saída** | mg/L | `287,15` / `20,0` | `287,15` / `20,0` | `287,15` / `20,0` |",
        f"| **Amônia Entrada / Saída** | mg/L | `50,60` / `20,0` | `50,60` / `20,0` | `50,60` / `20,0` |",
        f"| **Modo Operacional** | - | *Apenas DBO* | *Apenas DBO* | *Apenas DBO* |",
        f"| **SALR DBO Corrigido (T)** | g/m²·d | `{c1['taxas_corrigidas']['SALR_DBO_T']:.2f}` | `{c2['taxas_corrigidas']['SALR_DBO_T']:.2f}` | `{c3['taxas_corrigidas']['SALR_DBO_T']:.2f}` |",
        f"| **Área Total Requerida** | m² | **`{c1['areas_m2']['Area_Global']:,.2f}`** | **`{c2['areas_m2']['Area_Global']:,.2f}`** | **`{c3['areas_m2']['Area_Global']:,.2f}`** |",
        f"| **Volume Total de Mídia** | m³ | **`{c1['volumes_midia_m3']['VolTotal_Midia']:,.2f}`** | **`{c2['volumes_midia_m3']['VolTotal_Midia']:,.2f}`** | **`{c3['volumes_midia_m3']['VolTotal_Midia']:,.2f}`** |",
        f"| **Volume Total de Tanques** | m³ | **`{c1['volumes_tanques_m3']['VolTotal_Tanques']:,.2f}`** | **`{c2['volumes_tanques_m3']['VolTotal_Tanques']:,.2f}`** | **`{c3['volumes_tanques_m3']['VolTotal_Tanques']:,.2f}`** |",
        "",
        "> **Nota Cinética:** Conforme a temperatura reduz de 20ºC para 14ºC, a atividade biológica diminui (SALR passa de 7,00 para 5,53 g/m²·d), "
        "exigindo um aumento de **+26,5%** no volume do reator e biomídia para garantir o mesmo efluente tratado."
    ]
    return "\n".join(lines)


def format_references_summary() -> str:
    lines = [
        "# 📚 Notas Técnicas e Referências Bibliográficas (Aba: NOTAS E REFERÊNCIAS)\n",
        "A planilha incorpora referências normativas consagradas de dimensionamento de MBBR:\n",
        "### 1. Faixas de SALR Recomendadas",
        "- **Ødegaard (2006) & WEF MOP 35 (2010):**",
        "  - DBO Alta Taxa / Roughing: 15 a 25 g/m²·d (70-85% remoção)",
        "  - DBO Secundário Convencional: 8 a 15 g/m²·d (85-95% remoção)",
        "  - DBO em estágio combinado com nitrificação: 3 a 6 g/m²·d",
        "  - Nitrificação aeróbia: 1,0 a 2,0 g/m²·d",
        "  - Pré-Desnitrificação anóxica: 1,5 a 3,0 g/m²·d (limitada por carbono)",
        "  - Pós-Desnitrificação com carbono externo: 4,0 a 7,0 g/m²·d",
        "",
        "### 2. Coeficientes Térmicos de Arrhenius (θ)",
        "- **Remoção de DBO:** $\\theta = 1,04$ (faixa usual 1,03 a 1,06) - *Metcalf & Eddy (2014)*",
        "- **Nitrificação (NH₄-N):** $\\theta = 1,07$ (faixa usual 1,06 a 1,08) - Processo mais sensível ao frio",
        "- **Desnitrificação (NOx-N):** $\\theta = 1,04$ (faixa usual 1,03 a 1,06)"
    ]
    return "\n".join(lines)


def format_methodology_summary() -> str:
    lines = [
        "# 📐 Metodologia de Cálculo MBBR por SALR\n",
        "A planilha utiliza o método **SALR** (*Surface Area Loading Rate*):\n",
        "1. **Diferença conceitual:**",
        "   - **SARR (*Removal Rate*):** Área = Carga Removida / SARR",
        "   - **SALR (*Loading Rate*):** Área = Carga Aplicada / SALR",
        "2. **Correção com a Temperatura:**",
        "   $$SALR_T = SALR_{20} \\times \\theta^{(T - 20)}$$",
        "   *(Os fatores são aplicados para $T < 20^\\circ C$; para $T \\ge 20^\\circ C$ mantém-se a taxa de 20ºC).*",
        "3. **Inibição por Oxigênio na Zona Anóxica:**",
        "   $$Fator\\_Inib\\_OD = \\frac{K_o}{K_o + OD_{Anox}}$$",
        "4. **Limitação por Nitrato (Monod):**",
        "   $$Fator\\_Monod\\_NO_x = \\frac{NO_{x,médio}}{K_{s,NOx} + NO_{x,médio}}$$",
        "5. **Dimensionamento Geométrico:**",
        "   - $Vol_{Mídia} = \\frac{Área_{Requerida}}{AP_m}$",
        "   - $Vol_{Tanque} = \\frac{Vol_{Mídia}}{Fr}$"
    ]
    return "\n".join(lines)


def format_media_summary() -> str:
    lines = [
        "# 🧪 Parâmetros da Biomídia Carreadora (Moving Bed)\n",
        "A biomídia adotada na planilha possui as seguintes especificações:",
        "- **Área Superficial Específica Protegida ($AP_m$):** `850 m²/m³`",
        "  - Representa a área interna/protegida dos anéis/chips plásticos onde o biofilme cresce protegido de choques mecânicos e atrito.",
        "- **Taxa de Enchimento do Reator ($Fr$ - Filling Ratio):** `60%` (0,60)",
        "  - Representa a fração do volume útil do tanque preenchida por biomídia em repouso (faixas usuais de projeto: 40% a 70%).",
        "- **Fórmula de Conversão:**",
        "  - $\\text{Volume de Mídia } (m^3) = \\frac{\\text{Área de Biofilme } (m^2)}{AP_m}$",
        "  - $\\text{Volume Útil do Tanque } (m^3) = \\frac{\\text{Volume de Mídia } (m^3)}{Fr}$"
    ]
    return "\n".join(lines)


def format_general_search(user_query: str, mapping_data: dict) -> str:
    """Busca em texto e nas células quando a consulta for aberta."""
    terms = [t for t in re.split(r'\W+', user_query.lower()) if len(t) > 2]
    matched_cells = []
    
    if mapping_data and "sheets" in mapping_data:
        for sheet in mapping_data["sheets"]:
            sname = sheet["sheet_name"]
            for inp in sheet.get("input_cells", []):
                lbl = str(inp.get("label") or "").lower()
                if any(t in lbl for t in terms):
                    matched_cells.append(f"- **Aba `{sname}`** Célula `{inp['cell']}`: **{inp['label']}** = `{inp['value']}`")
            for fc in sheet.get("formula_cells", []):
                lbl = str(fc.get("label") or "").lower()
                form = str(fc.get("formula") or "").lower()
                if any(t in lbl or t in form for t in terms):
                    matched_cells.append(f"- **Aba `{sname}`** Célula `{fc['cell']}`: **{fc['label']}** | Fórmula: `{fc['formula']}` (Valor: `{fc['cached_value']}`)")

    if matched_cells:
        lines = [f"# 🔍 Resultados encontrados para a consulta: *\"{user_query}\"*\n"]
        lines.extend(matched_cells[:20])
        return "\n".join(lines)

    return (
        f"# 💬 Consulta: *\"{user_query}\"*\n\n"
        "Não foram encontradas correspondências exatas diretas. Tente perguntar sobre:\n"
        "- *Variáveis de entrada e saída*\n"
        "- *Comparativo entre cenários (CEN 01, CEN 02, CEN 03)*\n"
        "- *Simulação com novos parâmetros (ex: 'vazao 12000 e temp 18')*\n"
        "- *Metodologia SALR e fórmulas*\n"
        "- *Biomídia, AP_m e taxa de enchimento (Fr)*\n"
        "- *Referências bibliográficas (Ødegaard, Metcalf & Eddy, Bengtson)*"
    )


def query(user_question: str) -> str:
    """Função principal de consulta."""
    mapping_data = load_mapping_data()
    
    # 1. Se contém novos parâmetros numéricos na pergunta, simular dinamicamente
    extracted = extract_parameters_from_text(user_question)
    if extracted:
        return simulate_and_format_scenario(extracted)

    # 2. Tentar LLM se chave configurada
    context_str = ""
    if mapping_data:
        context_str = (
            f"Arquivo: {mapping_data.get('file_name')}\n"
            f"Total de Abas: {len(mapping_data.get('sheets', []))}\n"
            f"Cenários disponíveis: CEN 01 (14ºC), CEN 02 (15ºC), CEN 03 (20ºC)\n"
            f"Conhecimento MBBR: {json.dumps(KNOWLEDGE_BASE, ensure_ascii=False, indent=1)}"
        )
    llm_resp = get_llm_response(user_question, context_str)
    if llm_resp:
        return llm_resp

    # 3. Executar Motor Semântico Especialista Offline
    return semantic_engine_response(user_question, mapping_data)


def interactive_cli():
    """CLI interativo em loop para diálogo no terminal."""
    print("=" * 75)
    print("🤖 AGENTE DE CONSULTA MBBR-SALR (Antigravity IDE)")
    print("=" * 75)
    print("Consulte em linguagem natural qualquer informação ou simule novos cenários.")
    print("Exemplos de simulação:")
    print("  'e se a vazão for 12000 m3/d e temperatura 18ºC?'")
    print("  'calcule com dbo de 350 e temp de 15'")
    print("Comandos especiais:")
    print("  :entradas   -> Lista todas as variáveis de entrada")
    print("  :saidas     -> Lista todos os parâmetros calculados de saída")
    print("  :cenarios   -> Mostra tabela comparativa dos cenários")
    print("  :refs       -> Mostra referências bibliográficas e coeficientes θ")
    print("  :sair       -> Encerra o agente")
    print("-" * 75)

    while True:
        try:
            user_input = input("\n🗣️  Pergunta / Parâmetros: ").strip()
            if not user_input:
                continue

            if user_input.lower() in [":sair", ":exit", "sair", "exit", "quit"]:
                print("Até logo!")
                break
            elif user_input.lower() == ":entradas":
                print("\n" + format_inputs_summary())
            elif user_input.lower() == ":saidas":
                print("\n" + format_outputs_summary())
            elif user_input.lower() == ":cenarios":
                mapping = load_mapping_data()
                print("\n" + format_scenarios_comparison(mapping))
            elif user_input.lower() == ":refs":
                print("\n" + format_references_summary())
            else:
                response = query(user_input)
                print("\n" + response)
        except (KeyboardInterrupt, EOFError):
            print("\nEncerrando sessão.")
            break


def main():
    parser = argparse.ArgumentParser(description="Agente de Consulta em Linguagem Natural para Planilha MBBR")
    parser.add_argument("query", nargs="*", help="Pergunta ou novos parâmetros para simulação")
    args = parser.parse_args()

    if args.query:
        question = " ".join(args.query)
        response = query(question)
        print(response)
    else:
        interactive_cli()


if __name__ == "__main__":
    main()
