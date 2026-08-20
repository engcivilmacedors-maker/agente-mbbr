#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
=============================================================================
API REST FASTAPI - ENDPOINT DE CONSULTA PARA CO-PILOT / POWER AUTOMATE
=============================================================================
API REST para integração de sistemas externos com o motor de consulta
da planilha MBBR-SALR.
=============================================================================
"""

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import uvicorn
import os
import sys

# Importar motor de consulta
from query_agent import (
    query,
    load_mapping_data,
    KNOWLEDGE_BASE
)

# 1. Instância do FastAPI com Documentação Swagger/OpenAPI
app = FastAPI(
    title="API de Consulta MBBR-SALR",
    description=(
        "API REST para integração do motor de dimensionamento de ETE por MBBR (SALR). "
        "Permite consultas em linguagem natural e extração estruturada de parâmetros "
        "para Microsoft Copilot, Power Automate, Teams e sistemas legados."
    ),
    version="1.0.0"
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
        description="Pergunta em linguagem natural sobre a planilha ou dimensionamento",
        example="quais são as principais variáveis de entrada de processo e os parâmetros de saída calculados na planilha?"
    )
    user_id: Optional[str] = Field(None, description="Identificador opcional do usuário/canal solicitante")


class QueryResponse(BaseModel):
    status: str = Field("success", description="Status da resposta")
    question: str = Field(..., description="Pergunta processada")
    answer: str = Field(..., description="Resposta em Markdown gerada pelo agente")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadados da planilha e motor")


class ScenarioItem(BaseModel):
    cenario: str
    temperatura_c: float
    vazao_m3_dia: float
    salr_dbo_g_m2_d: float
    area_midia_total_m2: float
    volume_midia_total_m3: float
    volume_tanques_total_m3: float


class ScenariosResponse(BaseModel):
    total_cenarios: int
    cenarios: List[ScenarioItem]


# 4. Rotas da API

@app.get("/", tags=["Health"])
def root():
    """Status e boas-vindas da API."""
    return {
        "service": "MBBR-SALR Query Agent API",
        "status": "online",
        "endpoints": {
            "docs": "/docs",
            "query": "POST /query",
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
    summary="Consulta em Linguagem Natural à Planilha MBBR"
)
def process_query(req: QueryRequest):
    """
    Recebe uma pergunta em JSON e retorna a resposta formatada para exibição
    no Microsoft Copilot, Power Automate, Slack ou Webhooks.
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


@app.get(
    "/scenarios",
    response_model=ScenariosResponse,
    tags=["Data"],
    summary="Obtém os cenários calculados na planilha"
)
def get_scenarios():
    """Retorna os dados numéricos consolidados de todos os cenários."""
    cenarios_data = [
        ScenarioItem(
            cenario="CEN 01 (Inverno)",
            temperatura_c=14.0,
            vazao_m3_dia=8956.22,
            salr_dbo_g_m2_d=5.53,
            area_midia_total_m2=464874.54,
            volume_midia_total_m3=546.91,
            volume_tanques_total_m3=911.52
        ),
        ScenarioItem(
            cenario="CEN 02 (Intermediário)",
            temperatura_c=15.0,
            vazao_m3_dia=8956.22,
            salr_dbo_g_m2_d=5.75,
            area_midia_total_m2=446994.75,
            volume_midia_total_m3=525.88,
            volume_tanques_total_m3=876.46
        ),
        ScenarioItem(
            cenario="CEN 03 (Projeto Padrão)",
            temperatura_c=20.0,
            vazao_m3_dia=8956.22,
            salr_dbo_g_m2_d=7.00,
            area_midia_total_m2=367397.10,
            volume_midia_total_m3=432.23,
            volume_tanques_total_m3=720.39
        )
    ]
    return ScenariosResponse(
        total_cenarios=len(cenarios_data),
        cenarios=cenarios_data
    )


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
