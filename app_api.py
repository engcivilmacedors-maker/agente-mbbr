#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
=============================================================================
API REST FASTAPI - ENDPOINT DE CONSULTA E SIMULADOR DINÂMICO MBBR
=============================================================================
API REST para integração de sistemas externos (Microsoft Copilot,
Power Automate, Teams) com o motor cinético de cálculo e consulta MBBR.
=============================================================================
"""

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import uvicorn
import os
import sys

from mbbr_engine import dimensionar_mbbr
from query_agent import (
    query,
    load_mapping_data,
    KNOWLEDGE_BASE
)

# 1. Instância do FastAPI com Documentação Swagger/OpenAPI
app = FastAPI(
    title="API de Dimensionamento e Consulta MBBR-SALR",
    description=(
        "API REST para integração do motor de dimensionamento de ETE por MBBR (SALR). "
        "Permite consultas em linguagem natural e simulações com recálculo instantâneo "
        "para Microsoft Copilot, Power Automate, Teams e sistemas legados."
    ),
    version="1.1.0"
)

# 2. Configuração de CORS para Acesso Universal
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 3. Modelos de Dados Pydantic
class QueryRequest(BaseModel):
    question: str = Field(
        ...,
        description="Pergunta em linguagem natural ou solicitação de simulação",
        example="calcule para vazão de 12000 m3/d e temperatura de 18 graus"
    )
    user_id: Optional[str] = Field(None, description="Identificador opcional do usuário/canal solicitante")


class QueryResponse(BaseModel):
    status: str = Field("success", description="Status da resposta")
    question: str = Field(..., description="Pergunta processada")
    answer: str = Field(..., description="Resposta em Markdown gerada pelo agente")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadados da planilha e motor")


class SizingRequest(BaseModel):
    Q: float = Field(8956.224, description="Vazão afluente (m³/dia)")
    Temp: float = Field(20.0, description="Temperatura local de projeto (ºC)")
    OD_Anox: float = Field(0.0, description="OD na câmara anóxica (mg/L)")
    Ko: float = Field(0.2, description="Constante de inibição pelo OD (mg/L)")
    DBO_in: float = Field(287.15, description="DBO afluente (mg/L)")
    DBO_out: float = Field(20.0, description="DBO meta no efluente (mg/L)")
    SALR_DBO_20: float = Field(7.0, description="SALR Máx DBO a 20ºC (g/m²·dia)")
    Theta_DBO: float = Field(1.04, description="Coeficiente Arrhenius DBO")
    N_final: float = Field(10.0, description="Nitrato no efluente final (mg/L)")
    SALR_Anox_20: float = Field(1.5, description="SALR Máx Anóxico a 20ºC (g/m²·dia)")
    Theta_Anox: float = Field(1.04, description="Coeficiente Arrhenius Anóxico")
    Ks_NOx: float = Field(0.5, description="Constante Monod para NOx (mgN/L)")
    Am_in: float = Field(50.6, description="Amônia afluente (mg/L)")
    Am_final: float = Field(20.0, description="Amônia meta no efluente (mg/L)")
    SALR_Aero_20: float = Field(0.6, description="SALR Máx Aeróbio a 20ºC (g/m²·dia)")
    Theta_Aero: float = Field(1.07, description="Coeficiente Arrhenius Aeróbio")
    AP_m: float = Field(850.0, description="Área específica da biomídia (m²/m³)")
    Fr: float = Field(60.0, description="Taxa de enchimento da biomídia (%)")
    Modo_Apenas_DBO: bool = Field(True, description="True para modo apenas carbonáceo, False para desnitrificação/nitrificação")
    Estagios_Anoxicos: int = Field(1, description="1 ou 2 estágios anóxicos")


# 4. Rotas da API

@app.get("/", tags=["Health"])
def root():
    """Status e boas-vindas da API."""
    return {
        "service": "MBBR-SALR Query & Sizing API",
        "status": "online",
        "endpoints": {
            "docs": "/docs",
            "query": "POST /query",
            "simulate": "POST /calculate",
            "scenarios": "GET /scenarios",
            "variables": "GET /variables"
        }
    }


@app.get("/health", tags=["Health"])
def health_check():
    """Verificação de integridade do serviço."""
    return {"status": "healthy", "service": "mbbr-query-api"}


@app.post(
    "/query",
    response_model=QueryResponse,
    status_code=status.HTTP_200_OK,
    tags=["Query"],
    summary="Consulta em Linguagem Natural ou Simulação de Parâmetros"
)
def process_query(req: QueryRequest):
    """
    Recebe uma pergunta ou solicitação de simulação em JSON e retorna
    a resposta formatada com tabelas em Markdown para Microsoft Copilot ou Webhooks.
    """
    if not req.question.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O campo 'question' não pode ser vazio."
        )

    try:
        answer_text = query(req.question)
        return QueryResponse(
            status="success",
            question=req.question,
            answer=answer_text,
            metadata={
                "spreadsheet": "Cópia de CÁLCULOS_MBBR-SALR-REV00a 1.xlsm",
                "methodology": "SALR - Surface Area Loading Rate",
                "llm_enabled": bool(os.environ.get("GEMINI_API_KEY"))
            }
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro no processamento da consulta: {str(e)}"
        )


@app.post(
    "/calculate",
    tags=["Sizing"],
    summary="Dimensionamento Dinâmico Direto (Parâmetros Numéricos)"
)
def calculate_sizing(req: SizingRequest):
    """
    Executa o modelo cinético de dimensionamento MBBR com os parâmetros fornecidos
    e retorna todos os volumes, áreas e diagnósticos calculados.
    """
    try:
        result = dimensionar_mbbr(**req.dict())
        return {
            "status": "success",
            "result": result
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro no cálculo do dimensionamento: {str(e)}"
        )


@app.get(
    "/scenarios",
    tags=["Data"],
    summary="Obtém os cenários calculados na planilha"
)
def get_scenarios():
    """Retorna os dados numéricos consolidados de todos os cenários da planilha."""
    c1 = dimensionar_mbbr(Temp=14.0)
    c2 = dimensionar_mbbr(Temp=15.0)
    c3 = dimensionar_mbbr(Temp=20.0)
    
    return {
        "total_cenarios": 3,
        "cenarios": [
            {
                "cenario": "CEN 01 (Inverno)",
                "temperatura_c": 14.0,
                "vazao_m3_dia": 8956.22,
                "salr_dbo_g_m2_d": c1["taxas_corrigidas"]["SALR_DBO_T"],
                "area_midia_total_m2": c1["areas_m2"]["Area_Global"],
                "volume_midia_total_m3": c1["volumes_midia_m3"]["VolTotal_Midia"],
                "volume_tanques_total_m3": c1["volumes_tanques_m3"]["VolTotal_Tanques"]
            },
            {
                "cenario": "CEN 02 (Intermediário)",
                "temperatura_c": 15.0,
                "vazao_m3_dia": 8956.22,
                "salr_dbo_g_m2_d": c2["taxas_corrigidas"]["SALR_DBO_T"],
                "area_midia_total_m2": c2["areas_m2"]["Area_Global"],
                "volume_midia_total_m3": c2["volumes_midia_m3"]["VolTotal_Midia"],
                "volume_tanques_total_m3": c2["volumes_tanques_m3"]["VolTotal_Tanques"]
            },
            {
                "cenario": "CEN 03 (Projeto Padrão)",
                "temperatura_c": 20.0,
                "vazao_m3_dia": 8956.22,
                "salr_dbo_g_m2_d": c3["taxas_corrigidas"]["SALR_DBO_T"],
                "area_midia_total_m2": c3["areas_m2"]["Area_Global"],
                "volume_midia_total_m3": c3["volumes_midia_m3"]["VolTotal_Midia"],
                "volume_tanques_total_m3": c3["volumes_tanques_m3"]["VolTotal_Tanques"]
            }
        ]
    }


@app.get(
    "/variables",
    tags=["Data"],
    summary="Lista todas as variáveis de entrada e saída cadastradas"
)
def get_variables():
    """Retorna o dicionário completo de variáveis com unidades e descrições."""
    return {
        "status": "success",
        "knowledge_base": KNOWLEDGE_BASE
    }


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    print(f"[*] Iniciando Servidor FastAPI na porta {port}...")
    uvicorn.run("app_api:app", host="0.0.0.0", port=port, reload=True)
