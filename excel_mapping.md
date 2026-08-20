# Mapeamento da Planilha: `Cópia de CÁLCULOS_MBBR-SALR-REV00a 1.xlsm`

## Resumo Geral
- **Total de Abas:** 6
- **Total de Fórmulas:** 7
- **Total de Entradas Numéricas:** 189
- **Total de Tabelas Estruturadas:** 0
- **Intervalos Nomeados (Defined Names):** 0

---
## Aba: `FOLHA DE ROSTO` (visible)
- **Dimensões:** Linhas 1 a 1 | Colunas 1 a 1
- **Fórmulas encontradas:** 0
- **Entradas numéricas encontradas:** 0
- **Tabelas estruturadas:** 0
- **Validações de dados:** 0

---
## Aba: `NOTAS E REFERÊNCIAS` (visible)
- **Dimensões:** Linhas 1 a 29 | Colunas 1 a 9
- **Fórmulas encontradas:** 0
- **Entradas numéricas encontradas:** 3
- **Tabelas estruturadas:** 0
- **Validações de dados:** 0

### Principais Células de Entrada Numéricas (Amostra de até 25 de 3)
| Célula | Rótulo/Contexto | Valor Atual | Tipo |
| :--- | :--- | :--- | :--- |
| `C13` | Remoção de DBO / matéria orgânica carbonácea | `1.04` | float |
| `C14` | Nitrificação / remoção de NH₄-N | `1.07` | float |
| `C15` | Desnitrificação | `1.04` | float |

---
## Aba: `RESUMO` (visible)
- **Dimensões:** Linhas 1 a 11 | Colunas 1 a 18
- **Fórmulas encontradas:** 0
- **Entradas numéricas encontradas:** 51
- **Tabelas estruturadas:** 0
- **Validações de dados:** 0

### Principais Células de Entrada Numéricas (Amostra de até 25 de 51)
| Célula | Rótulo/Contexto | Valor Atual | Tipo |
| :--- | :--- | :--- | :--- |
| `B4` | CEN 01 | `8956.224` | float |
| `C4` | CEN 01 | `0` | int |
| `D4` | SALR_DBO_T (g/m².dia) | `5.5322016801110205` | float |
| `E4` | SALR_ANOX_T (g/m².dia) | `1.1854717885952186` | float |
| `F4` | FATOR INIB OD ANÓX | `1` | int |
| `G4` | SALR_AER_T (g/m².dia) | `0.3998053342899074` | float |
| `H4` | Mídia Anox 1 (m³) | `0` | int |
| `I4` | Mídia Anox 2 (m³) | `0` | int |
| `J4` | Mídia Aero 1 (m³) | `546.9112257349292` | float |
| `K4` | Mídia Aero 2 (m³) | `0` | int |
| `L4` | Total Mídia (m³) | `546.9112257349292` | float |
| `M4` | Tanque Anox 1 (m³) | `0` | int |
| `N4` | Tanque Anox 2 (m³) | `0` | int |
| `O4` | Tanque Aero 1 (m³) | `911.5187095582154` | float |
| `P4` | Tanque Aero 2 (m³) | `0` | int |
| `Q4` | Total Tanques (m³) | `911.5187095582154` | float |
| `R4` | Temperatura (ºC) | `14` | int |
| `B5` | CEN 02 | `8956.224` | float |
| `C5` | CEN 02 | `0` | int |
| `D5` | - | `5.753489747315461` | float |
| `E5` | - | `1.2328906601390275` | float |
| `F5` | - | `1` | int |
| `G5` | - | `0.427791707690201` | float |
| `H5` | - | `0` | int |
| `I5` | - | `0` | int |

---
## Aba: `CEN 01` (visible)
- **Dimensões:** Linhas 1 a 54 | Colunas 1 a 10
- **Fórmulas encontradas:** 3
- **Entradas numéricas encontradas:** 45
- **Tabelas estruturadas:** 0
- **Validações de dados:** 2

### Validações de Dados / Listas
- Tipo: `list` | Range: `B32` | Fórmula: `"1,2"`
- Tipo: `list` | Range: `B31` | Fórmula: `"SIM,NÃO"`

### Principais Células de Entrada Numéricas (Amostra de até 25 de 45)
| Célula | Rótulo/Contexto | Valor Atual | Tipo |
| :--- | :--- | :--- | :--- |
| `F2` | SALR_DBO_T | `5.5322016801110205` | float |
| `B3` | Temperatura de projeto | `14` | int |
| `F3` | SALR_Anox_T | `1.1854717885952186` | float |
| `B4` | OD_Anox | `0` | int |
| `F4` | SALR_Aero_T | `0.3998053342899074` | float |
| `B5` | Ko | `0.2` | float |
| `F5` | Fator_Inib_OD | `1` | int |
| `F6` | R | `0` | int |
| `F7` | Q_Rec | `0` | int |
| `B8` | DBO entrada | `287.15` | float |
| `F8` | N_in | `0` | int |
| `B9` | DBO saída | `20` | int |
| `F9` | N_final calculado | `0` | int |
| `B10` | SALR_DBO_20 | `7` | int |
| `F10` | Ks_Nox | `0.5` | float |
| `B11` | Teta_DBO | `1.04` | float |
| `F11` | Fator Monod Anox 1 | `0` | int |
| `F12` | SALR_Anox_Efetivo 1 | `0` | int |
| `F13` | SALR_Anox_Efetivo 2 | `0` | int |
| `B14` | N_final | `10` | int |
| `B15` | SALR_Anox_20 | `1.5` | float |
| `B16` | Teta_Anox | `1.04` | float |
| `F16` | Area_Anox 1 | `0` | int |
| `B17` | Ks_Nox | `0.5` | float |
| `F17` | VolMídia_Anox 1 | `0` | int |

### Principais Células com Fórmulas (Amostra de até 30 de 3)
| Célula | Rótulo/Contexto | Fórmula | Valor em Cache |
| :--- | :--- | :--- | :--- |
| `B2` | Q | `=103.66*86.4` | `8956.224` |
| `I8` | mg/L | `=+B8*5%` | `14.3575` |
| `B21` | Am_e1 | `=+B20*0.4` | `20.240000000000002` |

---
## Aba: `CEN 02` (visible)
- **Dimensões:** Linhas 1 a 54 | Colunas 1 a 10
- **Fórmulas encontradas:** 2
- **Entradas numéricas encontradas:** 45
- **Tabelas estruturadas:** 0
- **Validações de dados:** 2

### Validações de Dados / Listas
- Tipo: `list` | Range: `B31` | Fórmula: `"SIM,NÃO"`
- Tipo: `list` | Range: `B32` | Fórmula: `"1,2"`

### Principais Células de Entrada Numéricas (Amostra de até 25 de 45)
| Célula | Rótulo/Contexto | Valor Atual | Tipo |
| :--- | :--- | :--- | :--- |
| `F2` | SALR_DBO_T | `5.753489747315461` | float |
| `B3` | Temperatura de projeto | `15` | int |
| `F3` | SALR_Anox_T | `1.2328906601390275` | float |
| `B4` | OD_Anox | `0` | int |
| `F4` | SALR_Aero_T | `0.427791707690201` | float |
| `B5` | Ko | `0.2` | float |
| `F5` | Fator_Inib_OD | `1` | int |
| `F6` | R | `0` | int |
| `F7` | Q_Rec | `0` | int |
| `B8` | DBO entrada | `287.15` | float |
| `F8` | N_in | `0` | int |
| `B9` | DBO saída | `20` | int |
| `F9` | N_final calculado | `0` | int |
| `B10` | SALR_DBO_20 | `7` | int |
| `F10` | Ks_Nox | `0.5` | float |
| `B11` | Teta_DBO | `1.04` | float |
| `F11` | Fator Monod Anox 1 | `0` | int |
| `F12` | SALR_Anox_Efetivo 1 | `0` | int |
| `F13` | SALR_Anox_Efetivo 2 | `0` | int |
| `B14` | N_final | `10` | int |
| `B15` | SALR_Anox_20 | `1.5` | float |
| `B16` | Teta_Anox | `1.04` | float |
| `F16` | Area_Anox 1 | `0` | int |
| `B17` | Ks_Nox | `0.5` | float |
| `F17` | VolMídia_Anox 1 | `0` | int |

### Principais Células com Fórmulas (Amostra de até 30 de 2)
| Célula | Rótulo/Contexto | Fórmula | Valor em Cache |
| :--- | :--- | :--- | :--- |
| `B2` | Q | `=103.66*86.4` | `8956.224` |
| `B21` | Am_e1 | `=+B20*0.4` | `20.240000000000002` |

---
## Aba: `CEN 03` (visible)
- **Dimensões:** Linhas 1 a 54 | Colunas 1 a 10
- **Fórmulas encontradas:** 2
- **Entradas numéricas encontradas:** 45
- **Tabelas estruturadas:** 0
- **Validações de dados:** 2

### Validações de Dados / Listas
- Tipo: `list` | Range: `B32` | Fórmula: `"1,2"`
- Tipo: `list` | Range: `B31` | Fórmula: `"SIM,NÃO"`

### Principais Células de Entrada Numéricas (Amostra de até 25 de 45)
| Célula | Rótulo/Contexto | Valor Atual | Tipo |
| :--- | :--- | :--- | :--- |
| `F2` | SALR_DBO_T | `7` | int |
| `B3` | Temperatura de projeto | `20` | int |
| `F3` | SALR_Anox_T | `1.5` | float |
| `B4` | OD_Anox | `0` | int |
| `F4` | SALR_Aero_T | `0.6` | float |
| `B5` | Ko | `0.2` | float |
| `F5` | Fator_Inib_OD | `1` | int |
| `F6` | R | `0` | int |
| `F7` | Q_Rec | `0` | int |
| `B8` | DBO entrada | `287.15` | float |
| `F8` | N_in | `0` | int |
| `B9` | DBO saída | `20` | int |
| `F9` | N_final calculado | `0` | int |
| `B10` | SALR_DBO_20 | `7` | int |
| `F10` | Ks_Nox | `0.5` | float |
| `B11` | Teta_DBO | `1.04` | float |
| `F11` | Fator Monod Anox 1 | `0` | int |
| `F12` | SALR_Anox_Efetivo 1 | `0` | int |
| `F13` | SALR_Anox_Efetivo 2 | `0` | int |
| `B14` | N_final | `10` | int |
| `B15` | SALR_Anox_20 | `1.5` | float |
| `B16` | Teta_Anox | `1.04` | float |
| `F16` | Area_Anox 1 | `0` | int |
| `B17` | Ks_Nox | `0.5` | float |
| `F17` | VolMídia_Anox 1 | `0` | int |

### Principais Células com Fórmulas (Amostra de até 30 de 2)
| Célula | Rótulo/Contexto | Fórmula | Valor em Cache |
| :--- | :--- | :--- | :--- |
| `B2` | Q | `=103.66*86.4` | `8956.224` |
| `B21` | Am_e1 | `=+B20*0.4` | `20.240000000000002` |
