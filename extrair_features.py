# -*- coding: utf-8 -*-
"""
EXTRAÇÃO DE FEATURES GRAFOTÉCNICAS
-----------------------------------
Extrai, de cada assinatura pré-processada, um conjunto de medidas
fundamentadas na análise grafotécnica pericial:
 
  - densidade e proporção (características globais)
  - centro de gravidade
  - calibre (tamanho dos grafismos) e proporcionalidade
  - valores angulares e curvilíneos (predominância de ângulos x curvas)
  - inclinação axial (média e variação entre traços)
  - ataque e remate (pontas livres: início e fim de gesto)
  - traços de ligação (junções entre gramas)
  - espessura e contraste de pressão (dinâmica de pressão via traço)
  - tremor / irregularidade do contorno
 
NÃO extraídas, por limitação de imagem estática (declarado no README):
  - Alinhamento / comportamento gráfico: exige a linha de base do
    documento, ausente na assinatura recortada.
  - Velocidade: grandeza dinâmica (temporal), não mensurável de forma
    confiável em imagem estática.
  - Gramas (unidade gráfica): a contagem confiável exige rastrear a
    ordem real do traço (qual pixel sucede qual), o que ultrapassa o
    escopo atual. Fica como trabalho futuro.
"""
 
import cv2
import numpy as np
import csv
from pathlib import Path
 
# --- CONFIGURAÇÃO ---
PASTA_BASE  = Path("/Users/priscilladonaire/Developer/Portfolio/Programa analise de assinaturas/cedar_dataset")
PASTA_PRE   = PASTA_BASE / "pre_processadas"
ARQUIVO_CSV = PASTA_BASE / "features.csv"
 
 
# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------
def esqueleto(img_bin):
    """Reduz o traço à linha central (esqueleto) para analisar a geometria do gesto."""
    try:
        return cv2.ximgproc.thinning(img_bin * 255) > 0
    except Exception:
        # alternativa por erosão sucessiva (dispensa opencv-contrib)
        img = (img_bin * 255).astype(np.uint8)
        skel = np.zeros(img.shape, np.uint8)
        elemento = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
        while True:
            aberta = cv2.morphologyEx(img, cv2.MORPH_OPEN, elemento)
            temp = cv2.subtract(img, aberta)
            erodida = cv2.erode(img, elemento)
            skel = cv2.bitwise_or(skel, temp)
            img = erodida
            if cv2.countNonZero(img) == 0:
                break
        return skel > 0
 
 
# ---------------------------------------------------------------------------
# Extração principal
# ---------------------------------------------------------------------------
def extrair_features(caminho_imagem):
    img = cv2.imread(str(caminho_imagem), cv2.IMREAD_GRAYSCALE)
    if img is None:
        return None
 
    altura, largura = img.shape
    tinta = img > 0
    total_tinta = np.count_nonzero(tinta)
    if total_tinta == 0:
        return None
 
    img_bin = tinta.astype(np.uint8)
 
    # ---------- GLOBAIS ----------
    densidade = total_tinta / (altura * largura)
    proporcao_la = largura / altura
 
    ys, xs = np.where(tinta)
    centro_x = xs.mean() / largura
    centro_y = ys.mean() / altura
 
    # ---------- ESPESSURA e CONTRASTE DE PRESSÃO ----------
    # A transformada de distância dá a meia-espessura local do traço.
    dist = cv2.distanceTransform(img_bin, cv2.DIST_L2, 5)
    valores_espessura = dist[dist > 0]
    if len(valores_espessura) > 0:
        espessura_media = float(np.mean(valores_espessura))
        espessura_desvio = float(np.std(valores_espessura))
        espessura_max = float(np.max(valores_espessura))
        positivos = valores_espessura[valores_espessura > 0]
        espessura_min = float(np.min(positivos)) if len(positivos) else 0.0
    else:
        espessura_media = espessura_desvio = espessura_max = espessura_min = 0.0
    # contraste de pressão: razão entre espessura máxima e mínima
    contraste_pressao = espessura_max / espessura_min if espessura_min > 0 else 1.0
 
    # ---------- TREMOR / IRREGULARIDADE DO CONTORNO ----------
    contornos, _ = cv2.findContours(img_bin, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    perimetro_real = perimetro_suave = 0.0
    for c in contornos:
        perimetro_real += cv2.arcLength(c, True)
        epsilon = 0.01 * cv2.arcLength(c, True)
        c_suave = cv2.approxPolyDP(c, epsilon, True)
        perimetro_suave += cv2.arcLength(c_suave, True)
    tremor = perimetro_real / perimetro_suave if perimetro_suave > 0 else 1.0
 
    # ---------- CALIBRE e PROPORCIONALIDADE ----------
    # calibre: tamanho absoluto do corpo da escrita (faixa central da tinta)
    perfil_vertical = tinta.sum(axis=1)
    linhas_tinta = np.where(perfil_vertical > 0)[0]
    if len(linhas_tinta) > 0:
        p10, p90 = np.percentile(linhas_tinta, [10, 90])
        calibre_corpo = float(p90 - p10)
        razao_corpo_total = calibre_corpo / altura
    else:
        calibre_corpo = 0.0
        razao_corpo_total = 0.0
 
    # ---------- VALORES ANGULARES e CURVILÍNEOS ----------
    # Percorre o contorno medindo a mudança de direção ponto a ponto.
    # Ângulo acentuado = anguloso; variação suave = curvilíneo.
    total_pontos = 0
    pontos_angulosos = 0
    pontos_curvilineos = 0
    for c in contornos:
        pts = c.reshape(-1, 2)
        if len(pts) < 3:
            continue
        for i in range(1, len(pts) - 1):
            v1 = pts[i] - pts[i - 1]
            v2 = pts[i + 1] - pts[i]
            n1 = np.linalg.norm(v1)
            n2 = np.linalg.norm(v2)
            if n1 == 0 or n2 == 0:
                continue
            cosang = np.clip(np.dot(v1, v2) / (n1 * n2), -1, 1)
            ang = np.degrees(np.arccos(cosang))
            total_pontos += 1
            if ang > 60:              # mudança brusca = ponto anguloso
                pontos_angulosos += 1
            elif 10 < ang <= 60:      # curvatura moderada = curvilíneo
                pontos_curvilineos += 1
    if total_pontos > 0:
        proporcao_angulosa = pontos_angulosos / total_pontos
        proporcao_curvilinea = pontos_curvilineos / total_pontos
    else:
        proporcao_angulosa = proporcao_curvilinea = 0.0
 
    # ---------- ESQUELETO: ataque/remate, ligações, gramas ----------
    skel = esqueleto(img_bin)
    skel_u8 = skel.astype(np.uint8)
    comprimento_traco = int(np.count_nonzero(skel))
 
    # conta vizinhos de cada pixel do esqueleto
    kernel_viz = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], np.uint8)
    vizinhos = cv2.filter2D(skel_u8, -1, kernel_viz)
 
    # ATAQUE e REMATE: pontas livres (1 vizinho) = inícios e fins de gesto
    pontas = np.logical_and(skel, vizinhos == 1)
    num_pontas = int(np.count_nonzero(pontas))
    densidade_pontas = num_pontas / comprimento_traco if comprimento_traco > 0 else 0.0
 
    # TRAÇOS DE LIGAÇÃO: junções (3+ vizinhos) = pontos que ligam gramas
    juncoes = np.logical_and(skel, vizinhos >= 3)
    num_juncoes = int(np.count_nonzero(juncoes))
    densidade_juncoes = num_juncoes / comprimento_traco if comprimento_traco > 0 else 0.0
 
    # ---------- INCLINAÇÃO AXIAL (média e variação entre traços) ----------
    # e GRAMAS (somando os gramas de cada traço/componente)
    num_lab, labels = cv2.connectedComponents(img_bin)
    orientacoes = []
    componentes_validos = 0
    for i in range(1, num_lab):
        comp = (labels == i)
        area = np.count_nonzero(comp)
        if area < 20:               # ignora fragmentos minúsculos
            continue
        componentes_validos += 1
        # orientação do eixo principal do traço (inclinação axial)
        m = cv2.moments(comp.astype(np.uint8), binaryImage=True)
        if (m["mu20"] - m["mu02"]) != 0 or m["mu11"] != 0:
            ang = 0.5 * np.degrees(np.arctan2(2 * m["mu11"], m["mu20"] - m["mu02"]))
            orientacoes.append(ang)
 
    if len(orientacoes) > 0:
        inclinacao_axial_media = float(np.mean(orientacoes))
        inclinacao_axial_desvio = float(np.std(orientacoes))
    else:
        inclinacao_axial_media = inclinacao_axial_desvio = 0.0
 
    return [
        densidade, proporcao_la, centro_x, centro_y,
        espessura_media, espessura_desvio, contraste_pressao, tremor,
        calibre_corpo, razao_corpo_total,
        proporcao_angulosa, proporcao_curvilinea,
        densidade_pontas, densidade_juncoes,
        inclinacao_axial_media, inclinacao_axial_desvio,
    ]
 
 
COLUNAS = [
    "densidade", "proporcao_la", "centro_x", "centro_y",
    "espessura_media", "espessura_desvio", "contraste_pressao", "tremor",
    "calibre_corpo", "razao_corpo_total",
    "proporcao_angulosa", "proporcao_curvilinea",
    "densidade_pontas", "densidade_juncoes",
    "inclinacao_axial_media", "inclinacao_axial_desvio",
]
 
 
def processar_classe(nome_pasta, rotulo, escritor_csv):
    pasta = PASTA_PRE / nome_pasta
    imagens = sorted(pasta.glob("*.png"))
    contador = 0
    total = len(imagens)
    print(f"\nExtraindo features da classe '{nome_pasta}' ({total} imagens)...")
    for k, caminho in enumerate(imagens, 1):
        features = extrair_features(caminho)
        if features is not None:
            escritor_csv.writerow([caminho.name] + features + [rotulo])
            contador += 1
        if k % 200 == 0:
            print(f"    ... {k}/{total}")
    print(f"  {contador} assinaturas processadas.")
    return contador
 
 
if __name__ == "__main__":
    print("Iniciando extração de features grafotécnicas...")
    with open(ARQUIVO_CSV, mode="w", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["arquivo"] + COLUNAS + ["rotulo"])
        total_g = processar_classe("genuinas", 1, escritor)
        total_f = processar_classe("falsas", 0, escritor)
    print("\n" + "=" * 50)
    print("EXTRAÇÃO CONCLUÍDA")
    print(f"  Genuínas: {total_g}   Falsas: {total_f}")
    print(f"  Total de features: {len(COLUNAS)}")
    print(f"  Arquivo salvo em: {ARQUIVO_CSV}")
    print("=" * 50)
 

