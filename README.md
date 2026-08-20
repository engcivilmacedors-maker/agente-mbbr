# 💧 Agente de Dimensionamento MBBR-SALR

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://agente-mbbr.streamlit.app)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100%2B-009688.svg)](https://fastapi.tiangolo.com/)

Sistema analítico e assistente em linguagem natural para dimensionamento e verificação de **Reatores de Biofilme de Leito Móvel (MBBR)** com base na metodologia **SALR (*Surface Area Loading Rate*)**, integrado à planilha de engenharia sanitária `CÁLCULOS_MBBR-SALR-REV00a`.

---

## 🚀 Funcionalidades

- **💬 Chat em Linguagem Natural:** Consulta instantânea sobre parâmetros de entrada, taxas cinéticas, volumes de biomídia e tanques.
- **📊 Comparador de Cenários:** Análise paramétrica das variações de temperatura ($14^\circ\text{C}$, $15^\circ\text{C}$ e $20^\circ\text{C}$) e impacto no volume dos reatores.
- **🔌 API REST FastAPI:** Endpoint `/query` pronto para integração com Microsoft Copilot Studio, Power Automate e Teams.
- **📚 Base Normativa Integrada:** Referências cinéticas de *Ødegaard (2006)*, *WEF MOP 35 (2010)* e *Metcalf & Eddy (2014)*.

---

## 🛠️ Instalação e Execução Local

```powershell
# 1. Clonar repositório
git clone https://github.com/engcivilmacedors-maker/agente-mbbr.git
cd agente-mbbr

# 2. Criar e ativar ambiente virtual
python -m venv .venv
.venv\Scripts\activate

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Executar o aplicativo Streamlit
streamlit run app_streamlit.py

# 5. (Opcional) Executar a API REST FastAPI
uvicorn app_api:app --reload --port 8000
```

---

## 📐 Metodologia de Cálculo MBBR

- **Carga Aplicada:** $SALR = \frac{\text{Carga Aplicada } (g/dia)}{\text{Área Superficial Protegida } (m^2)}$
- **Correção Térmica de Arrhenius:** $SALR_T = SALR_{20} \times \theta^{(T - 20)}$
- **Volume de Biomídia:** $Vol_{Mídia} = \frac{Área_{Requerida}}{AP_m}$
- **Volume Útil do Reator:** $Vol_{Tanque} = \frac{Vol_{Mídia}}{Fr}$
