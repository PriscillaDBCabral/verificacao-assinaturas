# -*- coding: utf-8 -*-
"""
PASSO 2 (versão completa) - Pré-processamento da base CEDAR inteira
--------------------------------------------------------------------
Para cada imagem das pastas full_org e full_forg, o script:
  1. Lê a imagem e converte para escala de cinza
  2. Binariza com Otsu (separa tinta do fundo)
  3. Remove ruído (respingos pequenos e isolados do escaneamento)
  4. Recorta a caixa da assinatura (tira o branco em volta)
  5. Salva a imagem limpa na pasta pre_processadas, separada por classe
"""

import cv2
import numpy as np
from pathlib import Path

# --- CONFIGURAÇÃO: ajuste apenas esta linha se mudar de máquina ---
PASTA_BASE = Path("/Users/priscilladonaire/Developer/Portfolio/Programa analise de assinaturas/cedar_dataset")

PASTA_GENUINAS = PASTA_BASE / "full_org"
PASTA_FALSAS   = PASTA_BASE / "full_forg"
PASTA_SAIDA    = PASTA_BASE / "pre_processadas"

# Área mínima (em pixels) para um borrão ser considerado parte da assinatura.
# Manchas menores que isso são tratadas como ruído e apagadas.
AREA_MINIMA_RUIDO = 30


def preprocessar_imagem(caminho_imagem):
    """Recebe o caminho de uma imagem e devolve a assinatura limpa e recortada."""

    # 1. Lê em escala de cinza
    imagem = cv2.imread(str(caminho_imagem), cv2.IMREAD_GRAYSCALE)
    if imagem is None:
        return None

    # 2. Binariza com Otsu.
    #    THRESH_BINARY_INV deixa o traço em BRANCO (255) e o fundo em PRETO (0).
    _, binarizada = cv2.threshold(
        imagem, 0, 255,
        cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
    )

    # 3. Remove ruído.
    #    Identifica cada grupo de pixels brancos conectados (cada "borrão") e
    #    apaga os que têm área menor que AREA_MINIMA_RUIDO.
    num_grupos, rotulos, estatisticas, _ = cv2.connectedComponentsWithStats(binarizada)
    imagem_limpa = np.zeros_like(binarizada)
    for i in range(1, num_grupos):  # começa em 1 para pular o fundo
        area = estatisticas[i, cv2.CC_STAT_AREA]
        if area >= AREA_MINIMA_RUIDO:
            imagem_limpa[rotulos == i] = 255

    # 4. Recorta a caixa da assinatura
    linhas_com_tinta  = np.where(imagem_limpa.any(axis=1))[0]
    colunas_com_tinta = np.where(imagem_limpa.any(axis=0))[0]

    if len(linhas_com_tinta) == 0 or len(colunas_com_tinta) == 0:
        return None

    topo, base        = linhas_com_tinta[0], linhas_com_tinta[-1]
    esquerda, direita = colunas_com_tinta[0], colunas_com_tinta[-1]

    margem = 5
    recortada = imagem_limpa[
        max(topo - margem, 0): base + margem,
        max(esquerda - margem, 0): direita + margem
    ]

    return recortada


def processar_pasta(pasta_entrada, nome_classe):
    """Processa todas as imagens de uma pasta e salva na subpasta da classe."""

    pasta_destino = PASTA_SAIDA / nome_classe
    pasta_destino.mkdir(parents=True, exist_ok=True)

    imagens = sorted(pasta_entrada.glob("*.png"))
    total = len(imagens)
    processadas = 0
    falhas = 0

    print(f"\nProcessando classe '{nome_classe}': {total} imagens encontradas.")

    for caminho in imagens:
        resultado = preprocessar_imagem(caminho)
        if resultado is not None:
            cv2.imwrite(str(pasta_destino / caminho.name), resultado)
            processadas += 1
        else:
            falhas += 1
            print(f"  Falha ao processar: {caminho.name}")

    print(f"  Concluído: {processadas} salvas, {falhas} falhas.")
    return processadas, falhas


# --------- PROCESSA O DATASET INTEIRO ---------
if __name__ == "__main__":

    print("Iniciando pré-processamento da base CEDAR...")

    total_genuinas, falhas_g = processar_pasta(PASTA_GENUINAS, "genuinas")
    total_falsas,   falhas_f = processar_pasta(PASTA_FALSAS, "falsas")

    print("\n" + "=" * 50)
    print("RESUMO FINAL")
    print(f"  Genuínas processadas: {total_genuinas}")
    print(f"  Falsas processadas:   {total_falsas}")
    print(f"  Total de falhas:      {falhas_g + falhas_f}")
    print(f"  Imagens salvas em: {PASTA_SAIDA}")
    print("=" * 50)
