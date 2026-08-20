#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
=============================================================================
MOTOR CINÉTICO DE DIMENSIONAMENTO MBBR POR SALR (PYTHON)
=============================================================================
Implementação fidedigna das equações de engenharia e rotinas VBA da planilha
Cópia de CÁLCULOS_MBBR-SALR-REV00a 1.xlsm.
Permite simulação e recálculo dinâmico com qualquer conjunto de parâmetros.
=============================================================================
"""

def dimensionar_mbbr(
    Q: float = 8956.224,           # Vazão afluente (m³/dia)
    Temp: float = 20.0,            # Temperatura local (ºC)
    OD_Anox: float = 0.0,          # OD na câmara anóxica (mg/L)
    Ko: float = 0.2,               # Constante de inibição pelo OD (mg/L)
    DBO_in: float = 287.15,        # DBO afluente (mg/L)
    DBO_out: float = 20.0,         # DBO requerida no efluente (mg/L)
    SALR_DBO_20: float = 7.0,      # SALR Máx DBO a 20ºC (g/m²·dia)
    Theta_DBO: float = 1.04,       # Coeficiente Arrhenius DBO
    N_final: float = 10.0,         # NO3 no efluente final (mg/L)
    SALR_Anox_20: float = 1.5,     # SALR Máx Anóxico a 20ºC (g/m²·dia)
    Theta_Anox: float = 1.04,      # Coeficiente Arrhenius Anóxico
    Ks_NOx: float = 0.5,           # Constante Monod para NOx (mgN/L)
    Am_in: float = 50.6,           # Amônia na entrada do bloco aeróbio (mg/L)
    Am_e1: float = None,           # Amônia na saída do tanque 1 (mg/L)
    Am_final: float = 20.0,        # Amônia no efluente final (mg/L)
    SALR_Aero_20: float = 0.6,     # SALR Máx Aeróbio a 20ºC (g/m²·dia)
    Theta_Aero: float = 1.07,      # Coeficiente Arrhenius Aeróbio
    AP_m: float = 850.0,           # Área específica protegida da mídia (m²/m³)
    Fr: float = 60.0,              # Taxa de enchimento (% ex: 60)
    Modo_Apenas_DBO: bool = True,  # True = apenas DBO, False = DBO + N
    Estagios_Anoxicos: int = 1     # 1 ou 2 estágios
) -> dict:
    """Executa o dimensionamento completo por SALR e retorna todos os parâmetros e volumes."""
    
    # 1. Taxa de enchimento decimal
    Fr_dec = Fr / 100.0 if Fr > 0 else 0.6

    # 2. Correção de temperatura para taxas cinéticas (Arrhenius)
    if Temp < 20.0:
        SALR_DBO_T = SALR_DBO_20 * (Theta_DBO ** (Temp - 20.0))
        SALR_Anox_T = SALR_Anox_20 * (Theta_Anox ** (Temp - 20.0))
        SALR_Aero_T = SALR_Aero_20 * (Theta_Aero ** (Temp - 20.0))
    else:
        SALR_DBO_T = SALR_DBO_20
        SALR_Anox_T = SALR_Anox_20
        SALR_Aero_T = SALR_Aero_20

    # 3. Fator de inibição por oxigênio dissolvido
    Fator_Inib_OD = Ko / (Ko + OD_Anox) if (Ko + OD_Anox) > 0 else 1.0

    # 4. Amônia intermediária
    if Am_e1 is None:
        Am_e1 = Am_in * 0.4

    # 5. Cargas aplicadas
    Carga_DBO_g_d = Q * DBO_in  # g DBO / dia
    Area_DBO = Carga_DBO_g_d / SALR_DBO_T if SALR_DBO_T > 0 else 0.0

    # Inicializar variáveis de estágio
    Area_Anox1 = 0.0
    Area_Anox2 = 0.0
    Area_Aero1 = 0.0
    Area_Aero2 = 0.0
    R = 0.0
    Q_Rec = 0.0
    N_in = 0.0
    N_calc = 0.0
    Fator_Monod_Anox1 = 0.0
    SALR_Anox_Efetivo1 = 0.0
    SALR_Anox_Efetivo2 = 0.0

    if Modo_Apenas_DBO:
        # Modo Simplificado / Apenas Remoção de Matéria Orgânica
        Area_Aero1 = Area_DBO
        Area_Aero2 = 0.0
        Area_Anox1 = 0.0
        Area_Anox2 = 0.0
    else:
        # Modo Completo: DBO + Nitrificação + Desnitrificação
        # Bloco Aeróbio: Área para Amônia 1
        Carga_Am1_g_d = Q * Am_in
        Area_Aero_NH4_1 = Carga_Am1_g_d / SALR_Aero_T if SALR_Aero_T > 0 else 0.0
        # No reator 1 aeróbio, adota-se a MAIOR área entre DBO e Amônia
        Area_Aero1 = max(Area_DBO, Area_Aero_NH4_1)

        # Bloco Aeróbio: Área para Amônia 2 (se houver segundo estágio para polimento)
        if Am_e1 > Am_final:
            Carga_Am2_g_d = Q * Am_e1
            Area_Aero2 = Carga_Am2_g_d / SALR_Aero_T if SALR_Aero_T > 0 else 0.0

        # Balanço de Nitrato e Desnitrificação Anóxica (MLE)
        N_gerado = max(0.0, Am_in - Am_final)
        if N_final > 0 and N_gerado > N_final:
            R = (N_gerado - N_final) / N_final
            R = min(4.0, max(0.0, R))  # Limite usual de 400%
            Q_Rec = R * Q
            N_in = (Q_Rec * N_gerado) / (Q + Q_Rec) if (Q + Q_Rec) > 0 else 0.0
            N_calc = N_gerado / (1.0 + R) if (1.0 + R) > 0 else 0.0
            
            NOx_medio = max(0.1, (N_in + N_calc) / 2.0)
            Fator_Monod_Anox1 = NOx_medio / (Ks_NOx + NOx_medio) if (Ks_NOx + NOx_medio) > 0 else 1.0
            SALR_Anox_Efetivo1 = SALR_Anox_T * Fator_Inib_OD * Fator_Monod_Anox1

            Carga_NOx_g_d = (Q + Q_Rec) * (N_in - N_calc)
            Area_Anox_Total = Carga_NOx_g_d / SALR_Anox_Efetivo1 if SALR_Anox_Efetivo1 > 0 else 0.0
            
            if Estagios_Anoxicos == 2:
                Area_Anox1 = Area_Anox_Total * 0.60
                Area_Anox2 = Area_Anox_Total * 0.40
                SALR_Anox_Efetivo2 = SALR_Anox_Efetivo1
            else:
                Area_Anox1 = Area_Anox_Total
                Area_Anox2 = 0.0

    # 6. Volumes de Biomídia e Volumes Úteis dos Tanques
    VolMidia_Anox1 = Area_Anox1 / AP_m if AP_m > 0 else 0.0
    VolMidia_Anox2 = Area_Anox2 / AP_m if AP_m > 0 else 0.0
    VolTanque_Anox1 = VolMidia_Anox1 / Fr_dec if Fr_dec > 0 else 0.0
    VolTanque_Anox2 = VolMidia_Anox2 / Fr_dec if Fr_dec > 0 else 0.0

    VolMidia_Aero1 = Area_Aero1 / AP_m if AP_m > 0 else 0.0
    VolMidia_Aero2 = Area_Aero2 / AP_m if AP_m > 0 else 0.0
    VolTanque_Aero1 = VolMidia_Aero1 / Fr_dec if Fr_dec > 0 else 0.0
    VolTanque_Aero2 = VolMidia_Aero2 / Fr_dec if Fr_dec > 0 else 0.0

    # Totais Globais
    Area_Global = Area_Anox1 + Area_Anox2 + Area_Aero1 + Area_Aero2
    VolTotal_Midia = VolMidia_Anox1 + VolMidia_Anox2 + VolMidia_Aero1 + VolMidia_Aero2
    VolTotal_Tanques = VolTanque_Anox1 + VolTanque_Anox2 + VolTanque_Aero1 + VolTanque_Aero2
    
    # Tempo de Detenção Hidráulica Global (horas)
    TDH_horas = (VolTotal_Tanques / Q) * 24.0 if Q > 0 else 0.0

    # Verificação de SALR real
    SALR_real_DBO = (Q * DBO_in) / Area_Aero1 if Area_Aero1 > 0 else 0.0

    return {
        "inputs": {
            "Q": Q,
            "Temp": Temp,
            "OD_Anox": OD_Anox,
            "Ko": Ko,
            "DBO_in": DBO_in,
            "DBO_out": DBO_out,
            "SALR_DBO_20": SALR_DBO_20,
            "Theta_DBO": Theta_DBO,
            "N_final": N_final,
            "SALR_Anox_20": SALR_Anox_20,
            "Theta_Anox": Theta_Anox,
            "Ks_NOx": Ks_NOx,
            "Am_in": Am_in,
            "Am_e1": Am_e1,
            "Am_final": Am_final,
            "SALR_Aero_20": SALR_Aero_20,
            "Theta_Aero": Theta_Aero,
            "AP_m": AP_m,
            "Fr": Fr,
            "Modo_Apenas_DBO": Modo_Apenas_DBO,
            "Estagios_Anoxicos": Estagios_Anoxicos
        },
        "taxas_corrigidas": {
            "SALR_DBO_T": SALR_DBO_T,
            "SALR_Anox_T": SALR_Anox_T,
            "SALR_Aero_T": SALR_Aero_T,
            "Fator_Inib_OD": Fator_Inib_OD,
            "Fator_Monod_Anox1": Fator_Monod_Anox1,
            "SALR_Anox_Efetivo1": SALR_Anox_Efetivo1,
            "SALR_Anox_Efetivo2": SALR_Anox_Efetivo2
        },
        "recirculacao": {
            "R": R,
            "Q_Rec": Q_Rec,
            "N_in": N_in,
            "N_final_calculado": N_calc
        },
        "areas_m2": {
            "Area_Anox1": Area_Anox1,
            "Area_Anox2": Area_Anox2,
            "Area_Aero1": Area_Aero1,
            "Area_Aero2": Area_Aero2,
            "Area_Global": Area_Global
        },
        "volumes_midia_m3": {
            "VolMidia_Anox1": VolMidia_Anox1,
            "VolMidia_Anox2": VolMidia_Anox2,
            "VolMidia_Aero1": VolMidia_Aero1,
            "VolMidia_Aero2": VolMidia_Aero2,
            "VolTotal_Midia": VolTotal_Midia
        },
        "volumes_tanques_m3": {
            "VolTanque_Anox1": VolTanque_Anox1,
            "VolTanque_Anox2": VolTanque_Anox2,
            "VolTanque_Aero1": VolTanque_Aero1,
            "VolTanque_Aero2": VolTanque_Aero2,
            "VolTotal_Tanques": VolTotal_Tanques
        },
        "desempenho": {
            "TDH_horas": TDH_horas,
            "SALR_real_DBO": SALR_real_DBO,
            "verificacao_salr": "OK" if SALR_real_DBO <= (SALR_DBO_T * 1.001) else "ALERTA_SOBRECARGA"
        }
    }

if __name__ == "__main__":
    # Teste com os 3 cenários da planilha
    print("=== CENÁRIO 1 (14ºC) ===")
    c1 = dimensionar_mbbr(Temp=14.0)
    print(f"Area: {c1['areas_m2']['Area_Global']:.2f} m² | Vol Mídia: {c1['volumes_midia_m3']['VolTotal_Midia']:.2f} m³ | Vol Tanques: {c1['volumes_tanques_m3']['VolTotal_Tanques']:.2f} m³")

    print("\n=== CENÁRIO 2 (15ºC) ===")
    c2 = dimensionar_mbbr(Temp=15.0)
    print(f"Area: {c2['areas_m2']['Area_Global']:.2f} m² | Vol Mídia: {c2['volumes_midia_m3']['VolTotal_Midia']:.2f} m³ | Vol Tanques: {c2['volumes_tanques_m3']['VolTotal_Tanques']:.2f} m³")

    print("\n=== CENÁRIO 3 (20ºC) ===")
    c3 = dimensionar_mbbr(Temp=20.0)
    print(f"Area: {c3['areas_m2']['Area_Global']:.2f} m² | Vol Mídia: {c3['volumes_midia_m3']['VolTotal_Midia']:.2f} m³ | Vol Tanques: {c3['volumes_tanques_m3']['VolTotal_Tanques']:.2f} m³")
