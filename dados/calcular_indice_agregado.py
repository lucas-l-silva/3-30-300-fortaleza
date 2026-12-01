"""Índice agregado 3-30-300, por hexágono e por bairro.

Cálculo pedido pelo usuário: para cada hexágono, normalizar o compliance de cada uma
das três regras para 0–1 (percentual / 100) e somar os três valores, produzindo um
índice contínuo de 0 (nenhuma regra cumprida em nenhum grau) a 3 (as três regras a
100%). Além do índice contínuo, cada hexágono também recebe um rótulo categórico
("combinacao") indicando quais regras ele cumpre, usando um limiar de "maioria"
(>=50%) para Regra 3 e Regra 300 — mesmo critério já usado no resto do projeto para
"cumpre?" dessas duas regras — e o limiar oficial de 30% para a Regra 30.

Base: hex_regra3.geojson (2480 hexágonos, cobertura completa da cidade, grid h3_id
compartilhado com hex_regra300.geojson). A Regra 30 usa um grid de hexágonos próprio
(id numérico, não h3_id), por isso seu valor é trazido por junção espacial (centroide
do hexágono-base dentro do polígono de hex_regra30.geojson), não por id.

Limitação a declarar: ~363 dos 2480 hexágonos não têm edificações residenciais na
Regra 300 (fora do universo de 729 mil prédios). Para esses, o índice soma apenas as
duas regras disponíveis (Regra 300 entra como 0 na soma, e a combinação categórica
trata como "não cumpre Regra 300") — não é o mesmo que "não cumpre", é "sem dado"; os
dois casos ficam indistinguíveis no índice somado, uma simplificação deliberada para
manter o cálculo no tempo disponível. Sinalizado também em uma coluna própria
(`regra_300_tem_dado`) para quem quiser filtrar depois.

Saída: site/dados/hex_indice.geojson (2480 hexágonos) e a coluna `indice_bairro`
(média do índice dos hexágonos do bairro) + `cumpre_regras_bairro` (quantas das três
regras o bairro cumpre, 0–3, no nível de bairro) em fortaleza_bairros_regras_renda.csv.
"""

import geopandas as gpd
import pandas as pd

RAIZ_SITE_DADOS = "../site/dados"
EPSG_UTM = "EPSG:31984"
EPSG_GEO = "EPSG:4326"

LIMIAR_REGRA3 = 50
LIMIAR_REGRA30 = 30
LIMIAR_REGRA300 = 50


def main():
    print("== Índice agregado 3-30-300 (por hexágono) ==")
    g3 = gpd.read_file(f"{RAIZ_SITE_DADOS}/hex_regra3.geojson").set_crs(EPSG_GEO, allow_override=True)
    g30 = gpd.read_file(f"{RAIZ_SITE_DADOS}/hex_regra30.geojson").set_crs(EPSG_GEO, allow_override=True)
    g300 = gpd.read_file(f"{RAIZ_SITE_DADOS}/hex_regra300.geojson").set_crs(EPSG_GEO, allow_override=True)

    # "pct_rule3_regular" é a metodologia "Proposed" do artigo do GrID (ver calcular_camadas_mapa.py).
    base = g3[[
        "h3_id", "pct_rule3_regular", "nome_bairro", "renda_media_hex", "renda_faixa", "renda_quintil", "geometry"
    ]].copy()

    # Regra 30: grid de hexágonos diferente (id numérico próprio) — junção espacial por
    # centroide do hexágono-base dentro do polígono de hex_regra30.geojson.
    centroides = base.copy()
    centroides["geometry"] = centroides.geometry.to_crs(EPSG_UTM).centroid.to_crs(EPSG_GEO)
    juncao30 = gpd.sjoin(centroides, g30[["cobertura_pct", "geometry"]], how="left", predicate="within")
    juncao30 = juncao30[~juncao30.index.duplicated(keep="first")]
    base["cobertura_pct"] = juncao30["cobertura_pct"].reindex(base.index).values
    print(f"Regra 30 trazida por junção espacial: {base['cobertura_pct'].notna().sum()} de {len(base)} hexágonos com valor.")

    # Regra 300: mesmo grid de h3_id (confirmado em calcular_camadas_mapa.py) — junção direta.
    base["pct_rule300_sim_orla"] = base["h3_id"].map(g300.set_index("h3_id")["pct_rule300_sim_orla"])
    base["regra_300_tem_dado"] = base["pct_rule300_sim_orla"].notna()
    print(f"Regra 300 por h3_id: {base['regra_300_tem_dado'].sum()} de {len(base)} hexágonos com dado residencial.")

    # ---------- normalização e soma (0–3) ----------
    base["norm_regra3"] = base["pct_rule3_regular"].fillna(0) / 100
    base["norm_regra30"] = base["cobertura_pct"].fillna(0) / 100
    base["norm_regra300"] = base["pct_rule300_sim_orla"].fillna(0) / 100
    base["indice"] = (base["norm_regra3"] + base["norm_regra30"] + base["norm_regra300"]).round(3)

    # ---------- combinação categórica (quais regras o hexágono cumpre) ----------
    base["cumpre_regra3"] = base["pct_rule3_regular"] >= LIMIAR_REGRA3
    base["cumpre_regra30"] = base["cobertura_pct"] >= LIMIAR_REGRA30
    base["cumpre_regra300"] = base["pct_rule300_sim_orla"].fillna(0) >= LIMIAR_REGRA300
    base["n_regras_cumpridas"] = (
        base["cumpre_regra3"].astype(int) + base["cumpre_regra30"].astype(int) + base["cumpre_regra300"].astype(int)
    )

    def combinacao(row):
        regras = [r for r, ok in [("Regra 3", row["cumpre_regra3"]), ("Regra 30", row["cumpre_regra30"]), ("Regra 300", row["cumpre_regra300"])] if ok]
        if not regras:
            return "Nenhuma"
        if len(regras) == 3:
            return "Todas"
        return " + ".join(regras)

    base["combinacao"] = base.apply(combinacao, axis=1)
    print("Distribuição por combinação de regras cumpridas (limiares: Regra 3 >=50%, Regra 30 >=30% [oficial], Regra 300 >=50%):")
    print(base["combinacao"].value_counts())
    print(f"Índice médio da cidade: {base['indice'].mean():.2f} (de 0 a 3)")

    gdf_saida = gpd.GeoDataFrame(base, geometry="geometry", crs=EPSG_GEO)
    gdf_saida.to_file(f"{RAIZ_SITE_DADOS}/hex_indice.geojson", driver="GeoJSON")
    print(f"Salvo hex_indice.geojson ({len(gdf_saida)} hexágonos).")

    # ---------- agregação por bairro ----------
    print("\n== Agregação por bairro ==")
    indice_bairro = base.dropna(subset=["nome_bairro"]).groupby("nome_bairro")["indice"].mean().round(3)

    csv_path = f"{RAIZ_SITE_DADOS}/fortaleza_bairros_regras_renda.csv"
    tabela = pd.read_csv(csv_path)
    mapa_indice = {k.upper().strip(): v for k, v in indice_bairro.items()}
    tabela["indice_bairro"] = tabela["nome_bairro"].str.upper().str.strip().map(mapa_indice)

    # Quantas das três regras o BAIRRO cumpre (0–3), a partir das colunas de bairro já
    # existentes no CSV — mesmos limiares de "cumpre?" usados no resto do site (Regra 30
    # oficial 30%; Regra 3 e Regra 300 por maioria, 50%, decisão documentada em dados/README.md).
    tabela["cumpre_regras_bairro"] = (
        (tabela["regra_3_cumpre"] == "sim").astype(int)
        + (tabela["regra_30_cumpre"] == "sim").astype(int)
        + (tabela["regra_300_cumpre"] == "sim").astype(int)
    )

    sem_indice = tabela["indice_bairro"].isna().sum()
    print(f"{len(tabela) - sem_indice} de {len(tabela)} bairros com índice agregado ({sem_indice} sem correspondência).")
    print("Distribuição de cumpre_regras_bairro (quantas das 3 regras cada bairro cumpre):")
    print(tabela["cumpre_regras_bairro"].value_counts().sort_index())

    corr_indice = tabela[["indice_bairro", "renda_media_resp_RS"]].corr().iloc[0, 1]
    print(f"Correlação (Pearson) indice_bairro x renda_media_resp_RS: {corr_indice:.3f}")

    tabela.to_csv(csv_path, index=False)
    tabela.to_csv("fortaleza_bairros_regras_renda.csv", index=False)

    print("\nFeito.")


if __name__ == "__main__":
    main()
