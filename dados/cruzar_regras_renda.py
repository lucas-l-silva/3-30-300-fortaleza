"""Cruza Regra 30, Regra 300 e renda, por bairro, em Fortaleza.

Substitui cruzar_renda_copa.py (zonal-stats por raster): agora usa os
resultados reais e já processados do ecossistema 3-30-300, colocados em
projeto-final/dados/Regra30/ e Regra300/ em 01/12/2026.

Fontes (não copiadas para cá, só lidas):
- Regra30/Bairros_Fortaleza_resultado_regra30.geojson: 620 features
  (121 bairros, multi-parte), "Copa de árvores (%)" e "regra 30" (sim/não),
  valores idênticos confirmados entre as partes do mesmo bairro.
- Regra300/regra300_v1/Bairros/Bairros_rule300_agg.geojson: 121 bairros,
  "pct_rule300_sim" (% de edificações a <=300m de área verde).
- fortaleza_bairros_area_renda_2022.csv: renda média/mediana do responsável
  por domicílio, por bairro (IBGE Censo 2022 + SEFIN/IPTU 2022).

Saída: fortaleza_bairros_regras_renda.csv, uma linha por bairro.
A geometria dos bairros NÃO entra aqui — o mapa lê a geometria direto dos
GeoJSON de origem (ver PLANO-DE-EXECUCAO.md, decisão de datasets separados).
"""

import json
import unicodedata

import pandas as pd

REGRA30_GEOJSON = "Regra30/Bairros_Fortaleza_resultado_regra30.geojson"
REGRA300_GEOJSON = "Regra300/regra300_v1/Bairros/Bairros_rule300_agg.geojson"
CSV_RENDA = (
    "/Users/lucassilva/Desktop/UFC/Semestre 6/PNL/TC01/dados/"
    "fortaleza_bairros_area_renda_2022.csv"
)
SAIDA_CSV = "fortaleza_bairros_regras_renda.csv"


def normalizar_nome(nome: str) -> str:
    nome = unicodedata.normalize("NFKD", str(nome)).encode("ascii", "ignore").decode()
    return nome.strip().upper()


def carregar_regra30() -> pd.DataFrame:
    with open(REGRA30_GEOJSON, encoding="utf-8") as f:
        dados = json.load(f)
    linhas = []
    vistos = set()
    for feat in dados["features"]:
        p = feat["properties"]
        nome = p["nome_bairro"]
        if nome in vistos:
            continue
        vistos.add(nome)
        linhas.append(
            {
                "nome_bairro_regra30": nome,
                "cobertura_copa_pct": p["Copa de árvores (%)"],
                "regra_30_cumpre": p["regra 30"],
            }
        )
    return pd.DataFrame(linhas)


def carregar_regra300() -> pd.DataFrame:
    with open(REGRA300_GEOJSON, encoding="utf-8") as f:
        dados = json.load(f)
    linhas = [
        {
            "nome_bairro_regra300": feat["properties"]["nome_bairro"],
            "pct_rule300_sim": feat["properties"]["pct_rule300_sim"],
            "total_buildings": feat["properties"]["total_buildings"],
        }
        for feat in dados["features"]
    ]
    return pd.DataFrame(linhas)


def main() -> None:
    regra30 = carregar_regra30()
    regra300 = carregar_regra300()
    renda = pd.read_csv(CSV_RENDA)

    regra30["chave_bairro"] = regra30["nome_bairro_regra30"].map(normalizar_nome)
    regra300["chave_bairro"] = regra300["nome_bairro_regra300"].map(normalizar_nome)
    renda["chave_bairro"] = renda["NM_BAIRRO"].map(normalizar_nome)

    print(f"Regra 30: {len(regra30)} bairros únicos")
    print(f"Regra 300: {len(regra300)} bairros únicos")
    print(f"Renda: {len(renda)} bairros únicos")

    combinado = regra30.merge(
        regra300, on="chave_bairro", how="outer", indicator="_merge_300"
    )
    combinado = combinado.merge(
        renda, on="chave_bairro", how="outer", indicator="_merge_renda"
    )

    sem_par = combinado[
        (combinado["_merge_300"] != "both") | (combinado["_merge_renda"] != "both")
    ]
    if not sem_par.empty:
        print("\nAVISO: bairros sem correspondência 1:1 nas três fontes:")
        print(
            sem_par[
                ["nome_bairro_regra30", "nome_bairro_regra300", "NM_BAIRRO", "_merge_300", "_merge_renda"]
            ].to_string(index=False)
        )

    completo = combinado[
        (combinado["_merge_300"] == "both") & (combinado["_merge_renda"] == "both")
    ].copy()

    completo["nome_bairro"] = completo["nome_bairro_regra30"]

    faixas_300 = ["0-25%", "25-50%", "50-75%", "75-100%"]
    completo["faixa_rule300"] = pd.cut(
        completo["pct_rule300_sim"], bins=[-0.01, 25, 50, 75, 100], labels=faixas_300
    )

    faixas_renda = ["Até R$1.500", "R$1.500-2.500", "R$2.500-4.500", "Acima de R$4.500"]
    completo["faixa_renda"] = pd.cut(
        completo["renda_media_resp_RS"],
        bins=[0, 1500, 2500, 4500, float("inf")],
        labels=faixas_renda,
    )

    colunas_finais = [
        "nome_bairro",
        "cobertura_copa_pct",
        "regra_30_cumpre",
        "pct_rule300_sim",
        "faixa_rule300",
        "total_buildings",
        "renda_media_resp_RS",
        "renda_mediana_resp_RS",
        "faixa_renda",
        "responsaveis",
        "moradores",
    ]
    completo = completo[colunas_finais].sort_values("nome_bairro").reset_index(drop=True)

    completo.to_csv(SAIDA_CSV, index=False)
    print(f"\n{len(completo)} bairros com as três fontes combinadas.")
    print(f"Salvo em {SAIDA_CSV}")

    print("\nRegra 30 (sim/não):", completo["regra_30_cumpre"].value_counts().to_dict())
    print("Regra 300 (pct_rule300_sim): média", round(completo["pct_rule300_sim"].mean(), 1))

    correlacao = completo[["cobertura_copa_pct", "renda_media_resp_RS"]].corr().iloc[0, 1]
    print(f"Correlação (Pearson) cobertura_copa_pct x renda_media_resp_RS: {correlacao:.3f}")
    correlacao300 = completo[["pct_rule300_sim", "renda_media_resp_RS"]].corr().iloc[0, 1]
    print(f"Correlação (Pearson) pct_rule300_sim x renda_media_resp_RS: {correlacao300:.3f}")


if __name__ == "__main__":
    main()
