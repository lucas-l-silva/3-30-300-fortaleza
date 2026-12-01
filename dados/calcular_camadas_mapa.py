"""Gera as camadas do mapa que precisam de processamento geoespacial:

1. Regra 300 por hexágono, cobertura completa (2117 hexágonos residenciais,
   não só os ~2% da comparação com praia) — a partir do parquet já agregado
   pelo pipeline rule300-fortaleza-routing a partir de 729 mil edificações.
2. Renda por hexágono (Regra 3, Regra 30, Regra 300) — média dos pontos de
   krigagem de renda 2022 (100m) que caem dentro de cada hexágono, classificada
   nas faixas do IBGE (baixa/média/alta) informadas pelo usuário.
3. Regra 3 agregada por bairro — média de pct_rule3_regular dos hexágonos cujo
   centroide cai dentro de cada bairro (para o donut e a correlação com renda).
4. Áreas verdes grandes (>=0,5ha) para contorno no mapa da Regra 300.

Saídas em site/dados/: hex_regra300.geojson (substituído), hex_regra30.geojson
e hex_regra3.geojson (recebem a propriedade renda_faixa), areas_verdes.geojson,
e fortaleza_bairros_regras_renda.csv (recebe pct_rule3_bairro).
"""

import json

import geopandas as gpd
import pandas as pd
from shapely import wkt

RAIZ_SITE_DADOS = "../site/dados"
EPSG_UTM = "EPSG:31984"
EPSG_GEO = "EPSG:4326"

FAIXAS_IBGE = [0, 6484, 16210, float("inf")]
FAIXAS_IBGE_LABELS = ["Baixa", "Média", "Alta"]

# A classificação do IBGE é para renda FAMILIAR; aplicada à renda individual/krigada quase
# tudo cai em "Baixa"/"Média" (ver dados/README.md), sem mostrar nuance espacial no mapa.
# Para a camada visual do mapa, usamos quintis da distribuição real (recalculados abaixo a
# partir dos hexágonos da Regra 30, cobertura completa da cidade) — o rótulo IBGE continua
# disponível em "renda_faixa" (tooltip), só a cor do mapa passa a vir de "renda_quintil".
QUINTIL_LABELS = ["Muito baixa", "Baixa", "Média", "Alta", "Muito alta"]


def classificar_renda(valor):
    if valor is None or pd.isna(valor):
        return None
    for limite, label in zip(FAIXAS_IBGE[1:], FAIXAS_IBGE_LABELS):
        if valor <= limite:
            return label
    return FAIXAS_IBGE_LABELS[-1]


def calcular_cortes_quintil(serie):
    cortes = serie.dropna().quantile([0.2, 0.4, 0.6, 0.8]).tolist()
    return cortes


def classificar_quintil(valor, cortes):
    if valor is None or pd.isna(valor):
        return None
    for corte, label in zip(cortes, QUINTIL_LABELS):
        if valor <= corte:
            return label
    return QUINTIL_LABELS[-1]


def corrigir_winding(geom):
    """Reverte os anéis se o winding não bater com o padrão usado no site
    (ver dados/README.md — sem isso, hexágonos vindos de certas fontes
    renderizam invertidos no Vega-Lite/d3-geo)."""
    from shapely.geometry import Polygon, MultiPolygon

    def rev_poly(p):
        exterior = list(p.exterior.coords)
        if _area_sinalizada(exterior) > 0:
            exterior = exterior[::-1]
        interiors = []
        for interior in p.interiors:
            pts = list(interior.coords)
            if _area_sinalizada(pts) < 0:
                pts = pts[::-1]
            interiors.append(pts)
        return Polygon(exterior, interiors)

    if isinstance(geom, Polygon):
        return rev_poly(geom)
    if isinstance(geom, MultiPolygon):
        return MultiPolygon([rev_poly(p) for p in geom.geoms])
    return geom


def _area_sinalizada(coords):
    area = 0.0
    for i in range(len(coords) - 1):
        x1, y1 = coords[i][0], coords[i][1]
        x2, y2 = coords[i + 1][0], coords[i + 1][1]
        area += x1 * y2 - x2 * y1
    return area / 2


def carregar_pontos_renda():
    df = pd.read_csv(
        "/Users/lucassilva/Desktop/UFC/Semestre 6/PNL/TC01/dados/krigagem_renda_2022/renda_krigagem_2022_amostra100m.csv"
    )
    gdf = gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df["x_utm_31984"], df["y_utm_31984"]),
        crs=EPSG_UTM,
    ).to_crs(EPSG_GEO)
    return gdf


def renda_media_por_hex(hex_gdf, pontos_renda):
    """Faz o join espacial (ponto dentro do polígono) e retorna uma Series
    indexada igual a hex_gdf com a renda média (NaN se nenhum ponto cair)."""
    juncao = gpd.sjoin(pontos_renda, hex_gdf[["geometry"]], how="inner", predicate="within")
    media = juncao.groupby("index_right")["renda_mensal_brl"].mean()
    return media.reindex(hex_gdf.index)


def atribuir_bairro(hex_gdf, bairros_gdf):
    """Nome do bairro de cada hexágono, pelo centroide (join espacial) — usado para
    agregações por bairro e para o tooltip do mapa (ver nota em dados/README.md sobre
    por que o nome do bairro passou a vir do próprio hexágono, não de uma camada
    separada por cima)."""
    # drop defensivo: o script é idempotente e relê saídas já processadas (que já podem ter
    # "nome_bairro" de uma rodada anterior) — sem isso, o sjoin cria "nome_bairro_right" em vez
    # de "nome_bairro", por colisão de nome de coluna.
    centroides = hex_gdf.drop(columns=["nome_bairro"], errors="ignore").copy()
    centroides["geometry"] = centroides.geometry.to_crs(EPSG_UTM).centroid.to_crs(EPSG_GEO)
    juncao = gpd.sjoin(centroides, bairros_gdf[["nome_bairro", "geometry"]], how="left", predicate="within")
    juncao = juncao[~juncao.index.duplicated(keep="first")]
    return juncao["nome_bairro"].reindex(hex_gdf.index)


def processar_regra30_e_regra3(caminho, campo_valor):
    gdf = gpd.read_file(caminho)
    gdf = gdf.set_crs(EPSG_GEO, allow_override=True)
    pontos_renda = carregar_pontos_renda()
    media = renda_media_por_hex(gdf, pontos_renda)
    gdf["renda_media_hex"] = media.values
    gdf["renda_faixa"] = gdf["renda_media_hex"].apply(classificar_renda)
    return gdf


def main():
    pontos_renda = carregar_pontos_renda()
    print(f"{len(pontos_renda)} pontos de renda carregados (WGS84).")
    bairros = gpd.read_file(f"{RAIZ_SITE_DADOS}/bairros_contorno.geojson").set_crs(EPSG_GEO, allow_override=True)

    # ---------- 1) Regra 30: renda por hexágono ----------
    print("\n== Regra 30 (renda por hexágono) ==")
    g30 = gpd.read_file(f"{RAIZ_SITE_DADOS}/hex_regra30.geojson").set_crs(EPSG_GEO, allow_override=True)
    g30["renda_media_hex"] = renda_media_por_hex(g30, pontos_renda).values
    g30["renda_faixa"] = g30["renda_media_hex"].apply(classificar_renda)
    # Quintis calculados aqui (hexágonos da Regra 30, cobertura completa da cidade) e
    # reaplicados nos outros dois grids de hexágono, para os três mapas usarem a mesma escala.
    cortes_quintil = calcular_cortes_quintil(g30["renda_media_hex"])
    print(f"Cortes de quintil da renda por hexágono (R$): {[round(c) for c in cortes_quintil]}")
    g30["renda_quintil"] = g30["renda_media_hex"].apply(lambda v: classificar_quintil(v, cortes_quintil))
    g30["nome_bairro"] = atribuir_bairro(g30, bairros).values
    g30.to_file(f"{RAIZ_SITE_DADOS}/hex_regra30.geojson", driver="GeoJSON")
    print(f"{g30['renda_faixa'].notna().sum()} de {len(g30)} hexágonos com renda; distribuição IBGE:")
    print(g30["renda_faixa"].value_counts())
    print("distribuição por quintil:")
    print(g30["renda_quintil"].value_counts())

    # ---------- 2) Regra 3: renda por hexágono + agregação por bairro ----------
    print("\n== Regra 3 (renda por hexágono + agregação por bairro) ==")
    g3 = gpd.read_file(f"{RAIZ_SITE_DADOS}/hex_regra3.geojson").set_crs(EPSG_GEO, allow_override=True)
    g3["renda_media_hex"] = renda_media_por_hex(g3, pontos_renda).values
    g3["renda_faixa"] = g3["renda_media_hex"].apply(classificar_renda)
    g3["renda_quintil"] = g3["renda_media_hex"].apply(lambda v: classificar_quintil(v, cortes_quintil))
    # Nome do bairro atribuído por centroide (join espacial) — salvo na própria camada de
    # hexágonos para o mapa poder mostrar/selecionar o bairro a partir do hexágono em vez de
    # uma camada de contorno clicável por cima (que escondia o tooltip do hexágono; ver README).
    g3["nome_bairro"] = atribuir_bairro(g3, bairros).values
    g3.to_file(f"{RAIZ_SITE_DADOS}/hex_regra3.geojson", driver="GeoJSON")

    # "pct_rule3_regular" é a métrica que o artigo do GrID rotula "Proposed 3TV compliance"
    # (ver maps_gs.ipynb, TITLE_REGULAR_EN) — a metodologia usada no produto final, não
    # "pct_rule3_nature" ("Baseline 3TV compliance"), usada só até esta rodada por engano.
    regra3_por_bairro = g3.dropna(subset=["nome_bairro"]).groupby("nome_bairro")["pct_rule3_regular"].mean().round(2)
    print(f"Regra 3 agregada em {len(regra3_por_bairro)} bairros (de {bairros['nome_bairro'].nunique()} bairros no contorno).")

    # ---------- 3) Regra 300: hexágonos com cobertura completa (729 mil edificações) ----------
    print("\n== Regra 300 (cobertura completa, 2117 hexágonos) ==")
    df300 = pd.read_parquet(f"Regra300/regra300_v1/Parquet 300/Hex_rule300_agg.parquet")
    df300["geometry"] = df300["wkt"].apply(wkt.loads)
    g300 = gpd.GeoDataFrame(df300.drop(columns=["wkt"]), geometry="geometry", crs=EPSG_UTM).to_crs(EPSG_GEO)
    g300["geometry"] = g300["geometry"].apply(corrigir_winding)
    g300["renda_media_hex"] = renda_media_por_hex(g300, pontos_renda).values
    g300["renda_faixa"] = g300["renda_media_hex"].apply(classificar_renda)
    g300["renda_quintil"] = g300["renda_media_hex"].apply(lambda v: classificar_quintil(v, cortes_quintil))
    print(f"{len(g300)} hexágonos (antes: só 49 tinham valor). pct_rule300_sim médio (sem orla): {g300['pct_rule300_sim'].mean():.1f}")

    # ---------- 3b) Regra 300 considerando a orla (praia) como área verde ----------
    print("\n== Regra 300 com orla (729 mil edificações, cenário 'with_beaches') ==")
    prédios_geom = pd.read_parquet(f"Regra300/regra300_v1/Parquet 300/predios_rule300_wkt.parquet")
    prédios_geom["geometry"] = prédios_geom["wkt"].apply(wkt.loads)
    prédios_gdf = gpd.GeoDataFrame(prédios_geom[["id_orig", "geometry"]], geometry="geometry", crs=EPSG_UTM)
    prédios_gdf["geometry"] = prédios_gdf.geometry.centroid

    compliance_orla = gpd.read_file(
        "Regra300/regra300_v2(praia)/Prédios/home_rule300_metrics_with_beaches.geojson", ignore_geometry=True
    )[["home_id", "compliant_300m"]]
    prédios_gdf = prédios_gdf.merge(compliance_orla, left_on="id_orig", right_on="home_id", how="inner")
    print(f"{len(prédios_gdf)} edificações com centroide + compliance (com orla) juntadas.")

    hex_utm = gpd.GeoDataFrame(df300[["h3_id", "geometry"]], geometry="geometry", crs=EPSG_UTM)
    juncao_predios = gpd.sjoin(prédios_gdf, hex_utm, how="inner", predicate="within")
    agg_orla = juncao_predios.groupby("h3_id")["compliant_300m"].mean() * 100
    g300["pct_rule300_sim_orla"] = g300["h3_id"].map(agg_orla).round(2)
    print(f"{g300['pct_rule300_sim_orla'].notna().sum()} de {len(g300)} hexágonos com valor (com orla). Média: {g300['pct_rule300_sim_orla'].mean():.1f}")
    print(f"Diferença média (com orla − sem orla): {(g300['pct_rule300_sim_orla'] - g300['pct_rule300_sim']).mean():.1f} pontos percentuais")

    # Mesmo grid de h3_id do Regra 3 (confirmado por interseção) — reaproveita o nome de
    # bairro já atribuído ali em vez de refazer o join espacial.
    mapa_bairro_por_h3 = g3.set_index("h3_id")["nome_bairro"]
    g300["nome_bairro"] = g300["h3_id"].map(mapa_bairro_por_h3)

    g300.to_file(f"{RAIZ_SITE_DADOS}/hex_regra300.geojson", driver="GeoJSON")

    # A orla passou a ser considerada sempre (não é mais um toggle no site) — agregamos também
    # por bairro a partir do cenário "com orla", para P1/P2/P3/heatmap ficarem consistentes com
    # o que o mapa mostra por padrão. O cenário "sem orla" continua nas colunas antigas, só como
    # registro histórico (não aparece mais no produto).
    orla_por_bairro = g300.dropna(subset=["nome_bairro"]).groupby("nome_bairro")["pct_rule300_sim_orla"].mean().round(2)
    print(f"Regra 300 (com orla) agregada em {len(orla_por_bairro)} bairros. Média da cidade: {orla_por_bairro.mean():.1f}%")

    # ---------- 4) Áreas verdes grandes (>=0,5ha) para contorno no mapa ----------
    print("\n== Áreas verdes (>=0,5ha) ==")
    verdes = gpd.read_file(
        "/Volumes/mini-lab/Projects/3-30-300-dossie-catedra-ia/spark_sedona_3-30-300/data/input/fortaleza/greenspaces.geojson"
    ).set_crs(EPSG_UTM, allow_override=True)
    verdes_grandes = verdes[verdes["area"] >= 5000].to_crs(EPSG_GEO).copy()
    verdes_grandes["geometry"] = verdes_grandes["geometry"].apply(corrigir_winding)
    verdes_grandes = verdes_grandes[["Name", "area", "geometry"]].rename(columns={"Name": "nome"})
    verdes_grandes.to_file(f"{RAIZ_SITE_DADOS}/areas_verdes.geojson", driver="GeoJSON")
    print(f"{len(verdes_grandes)} de {len(verdes)} áreas verdes com >=0,5ha salvas.")

    # ---------- 5) Atualizar o CSV tabular com Regra 3 por bairro + Regra 300 com orla ----------
    print("\n== Atualizando CSV tabular ==")
    csv_path = f"{RAIZ_SITE_DADOS}/fortaleza_bairros_regras_renda.csv"
    tabela = pd.read_csv(csv_path)
    mapa_regra3 = {k.upper().strip(): v for k, v in regra3_por_bairro.items()}
    tabela["pct_rule3_bairro"] = tabela["nome_bairro"].str.upper().str.strip().map(mapa_regra3)
    # Limiar de 50% para "cumpre" a Regra 3 (maioria das residências do bairro com 3 árvores
    # visíveis) — não há um corte oficial como o dos 30% da Regra 30; escolha documentada aqui.
    tabela["regra_3_cumpre"] = tabela["pct_rule3_bairro"].apply(lambda v: "sim" if v >= 50 else "não")
    sem_regra3 = tabela["pct_rule3_bairro"].isna().sum()
    print(f"{len(tabela) - sem_regra3} de {len(tabela)} bairros com Regra 3 agregada ({sem_regra3} sem correspondência).")

    mapa_orla = {k.upper().strip(): v for k, v in orla_por_bairro.items()}
    tabela["pct_rule300_sim_orla_bairro"] = tabela["nome_bairro"].str.upper().str.strip().map(mapa_orla)
    # Mesmo corte de 50% usado para decidir "cumpre?" da Regra 300 nos painéis que passam a usar
    # o cenário com orla (donut do índice agregado) — a Regra 300 em si não tem corte oficial de
    # bairro (por isso o botão próprio da Regra 300 continua mostrando distribuição, não sim/não).
    tabela["regra_300_cumpre"] = tabela["pct_rule300_sim_orla_bairro"].apply(
        lambda v: "sim" if pd.notna(v) and v >= 50 else "não"
    )
    faixas_300 = [0, 25, 50, 75, 100.0001]
    labels_300 = ["0-25%", "25-50%", "50-75%", "75-100%"]
    tabela["faixa_rule300_orla"] = pd.cut(
        tabela["pct_rule300_sim_orla_bairro"], bins=faixas_300, labels=labels_300, include_lowest=True, right=False
    )

    tabela.to_csv(csv_path, index=False)
    # também salvar no diretório de dados "oficial" (fonte), não só na cópia do site
    tabela.to_csv("fortaleza_bairros_regras_renda.csv", index=False)

    corr3 = tabela[["pct_rule3_bairro", "renda_media_resp_RS"]].corr().iloc[0, 1]
    print(f"Correlação (Pearson) pct_rule3_bairro x renda_media_resp_RS: {corr3:.3f}")

    print("\nFeito.")


if __name__ == "__main__":
    main()
