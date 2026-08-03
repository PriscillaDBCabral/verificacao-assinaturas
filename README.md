# Verificação de Assinaturas por Padrão de Confronto

Sistema de triagem para verificação de autenticidade de assinaturas manuscritas, construído a partir do raciocínio pericial de **confronto grafotécnico**: em vez de perguntar "esta assinatura é genuína ou falsa no geral?", o sistema pergunta "esta assinatura é compatível com o padrão gráfico **desta pessoa específica**?".

O objetivo é apoiar o trabalho pericial em casos de grande volume, como verificar milhares de cheques atribuídos a uma mesma pessoa, priorizando a captura de falsificações e organizando a revisão humana de forma eficiente.

---

## Resultado em uma frase

Para cada pessoa, o sistema aprende o perfil das assinaturas conhecidas dela e mede o quanto uma nova assinatura se afasta desse perfil. **As assinaturas falsas ficam, em média, mais de duas vezes mais distantes do padrão do que as genuínas** (distância média 26,1 contra 11,1), o que permite usá-lo como um filtro de triagem confiável antes da análise pericial detalhada.

---

## O problema

Assinatura não tem padrão universal: a assinatura genuína de uma pessoa não se parece com a de outra. Tratar o problema como uma classificação genérica "genuína × falsa" misturando todos os assinantes pede o impossível ao modelo, porque não existe um formato único de "assinatura verdadeira".

O confronto grafotécnico real é sempre **relativo a uma pessoa**: o perito compara o documento questionado com um conjunto de assinaturas-padrão daquele indivíduo. Este projeto traduz esse método para um procedimento mensurável, fundamentado na primeira Lei da Grafoscopia de Solange Pellat, segundo a qual o gesto gráfico está sob influência imediata do cérebro e sua forma não é modificada pelo órgão escritor quando este funciona normalmente. É essa individualidade involuntária do gesto que torna o padrão de confronto possível.

---

## A abordagem: verificação contra padrão de confronto

Para cada pessoa, o processo tem três etapas:

**1. Construção do padrão de confronto.** Um conjunto de assinaturas genuínas conhecidas da pessoa é usado para calcular o perfil dela: a média de cada característica medida e, principalmente, o quanto essas características variam naturalmente entre as assinaturas dela.

**2. Medição de distância.** Para qualquer nova assinatura, calcula-se a **distância de Mahalanobis** até esse perfil. Essa distância tem uma propriedade que espelha o olhar pericial: ela pondera cada característica pela constância dela naquela pessoa. Se a pessoa tem inclinação muito estável, um pequeno desvio de inclinação já é suspeito; se ela varia bastante a densidade do traço, um desvio grande de densidade é considerado normal.

**3. Decisão por limiar.** Assinaturas cuja distância fica abaixo de um limiar são compatíveis com o padrão (autênticas); acima do limiar, são incompatíveis (suspeitas). A escolha do limiar é uma decisão de risco, detalhada abaixo.

---

## Características medidas (features)

Cada assinatura é descrita por dezesseis medidas grafotécnicas extraídas do traço:

**Características globais e de proporção.** Densidade do traço (tinta em relação à área), proporção largura/altura, centro de gravidade da tinta, calibre do corpo da escrita (tamanho absoluto dos grafismos) e razão entre corpo e altura total.

**Valores angulares e curvilíneos.** Proporção de pontos angulosos (mudanças bruscas de direção) e proporção de pontos curvilíneos (transições suaves) ao longo do traço, medindo a predominância de ângulos versus curvas.

**Inclinação axial.** Orientação média dos eixos dos traços e sua variação entre os traços da assinatura.

**Dinâmica de pressão.** Espessura média e variação da espessura do traço, além do contraste de pressão (razão entre espessura máxima e mínima), obtidos por transformada de distância.

**Ataque, remate e ligações.** Densidade de pontas livres do traço (início e fim de gesto, onde se manifestam ataque e remate) e densidade de junções (traços de ligação entre elementos).

**Irregularidade do contorno.** Medida de tremor, pela razão entre o perímetro real do contorno e uma versão suavizada dele.

### O que não é medido, e por quê

Três características periciais relevantes não são extraídas, por limitação intrínseca da imagem estática:

- **Alinhamento (comportamento gráfico):** a direção e a distância da escrita em relação à linha de base do documento exigem a pauta como referência, ausente na assinatura recortada.
- **Velocidade:** é uma grandeza dinâmica (temporal). A imagem final não registra a que velocidade a mão se moveu, apenas indícios indiretos.
- **Gramas (unidade gráfica):** a contagem confiável do número de gramas exige rastrear a ordem real do traço (qual ponto sucede qual), o que ultrapassa o escopo atual e fica como trabalho futuro.

---

## Validação honesta: separação por pessoa

Um cuidado central do projeto é evitar **vazamento de dados**: nenhuma pessoa aparece ao mesmo tempo na construção do padrão e no teste da mesma etapa. O perfil de cada pessoa é construído com um subconjunto de suas genuínas, e a avaliação é feita nas genuínas restantes mais as falsas, simulando o cenário real, em que o sistema encontra assinaturas que não usou para se calibrar.

Isso produz números mais modestos e **honestos** do que uma divisão descuidada produziria, e é o que sustenta o resultado numa análise crítica. Com esse protocolo, o sistema atinge **80,9% de acurácia**. A partir daí, o limiar de decisão é calibrado conforme a política de risco desejada, como detalhado na próxima seção.

---

## Calibração por risco: um filtro de triagem, não um juiz

O sistema não substitui o perito. Ele **organiza a fila de trabalho**. Por isso, os dois tipos de erro têm custos muito diferentes:

- **Deixar passar uma falsa como autêntica** é o erro caro: uma fraude entra sem revisão.
- **Marcar uma genuína como suspeita** é o erro barato: ela apenas vai para a análise humana.

A escolha do limiar segue essa lógica. Em vez de buscar um equilíbrio entre os dois erros, fixa-se uma **meta de captura de fraude** e mede-se o custo em revisão manual:

| Meta de captura de falsas | Falsas capturadas | Genuínas enviadas para revisão |
|:---:|:---:|:---:|
| 90% | 90,0% | 34,5% |
| **95%** | **95,0%** | **46,1%** |
| 99% | 98,9% | 67,0% |
| 100% | 100,0% | 89,4% |

A meta de **100%** revela uma limitação honesta de qualquer sistema de triagem: para não deixar escapar nenhuma fraude, o limiar fica tão restritivo que quase tudo vai para revisão, e o filtro perde a utilidade. Capturar o último resíduo de fraude custa caro demais.

### Política escolhida: 95%, com revisão em duas etapas

O sistema foi calibrado para capturar **95% das falsas**, dentro de um fluxo de trabalho pericial em dois momentos:

- **Momento 1:** revisar a pilha classificada como suspeita (concentra 95% das fraudes).
- **Momento 2:** conferir a pilha classificada como autêntica, cujo risco residual é baixo (apenas 5% das fraudes).

Essa política equilibra a carga entre as duas etapas e mantém baixo o risco no lado revisado por último, permitindo que a conferência final seja mais rápida e segura.

---

## Gráficos

**Distribuição das distâncias ao padrão de confronto.** Genuínas se concentram perto do padrão; falsas se espalham para longe. A linha tracejada marca o limiar de decisão.

![Distribuição das distâncias](distribuicao_distancias.png)

**Curva de trade-off.** Mostra como mover o limiar troca captura de fraude por custo de revisão, a visualização da decisão de risco.

![Curva de trade-off](curva_tradeoff.png)

---

## Nota metodológica sobre prevalência

A base pública usada para desenvolvimento contém proporção artificial de assinaturas falsas (mais falsas do que genuínas), por ser uma base de estudo. Num caso real, a esmagadora maioria das assinaturas é legítima e apenas uma fração é falsa.

Como a pilha suspeita é formada por todas as fraudes mais as genuínas retidas pelo filtro, uma base rica em fraude infla o tamanho dessa pilha. **Num cenário real, com baixa prevalência de fraude, o mesmo limiar produz uma triagem consideravelmente mais enxuta.** Ou seja, o filtro tende a ser mais útil na prática do que os números da base de estudo sugerem.

---

## Limitações

- O sistema retém para revisão cerca de metade das assinaturas genuínas. No fluxo de duas etapas isso é aceitável (elas vão para análise humana, não viram fraude), mas indica o teto de features grafotécnicas artesanais para esta tarefa.
- A qualidade do padrão de confronto depende da quantidade e da representatividade das assinaturas-padrão disponíveis por pessoa.
- O resultado é uma ferramenta de **triagem**, não um parecer: a decisão final é sempre do perito.

---

## Pipeline técnico

1. **Pré-processamento:** conversão para escala de cinza, binarização por Otsu, remoção de ruído por componentes conectados e recorte da região da assinatura.
2. **Extração de features:** cálculo das dezesseis medidas grafotécnicas para cada assinatura, gerando uma tabela.
3. **Verificação por pessoa:** construção do padrão de confronto e cálculo da distância de Mahalanobis.
4. **Calibração e avaliação:** escolha do limiar por meta de captura e medição do desempenho com separação por pessoa.

### Ferramentas

Python, OpenCV, NumPy, SciPy, pandas, scikit-learn e Matplotlib.

---

## Referências

- PELLAT, Edmond Solange. *Les Lois de l'Écriture.* Fundamentos das Quatro Leis da Grafoscopia.
- Instituto Brasileiro de Peritos (IBP). Comparação grafotécnica e análise de assinaturas: critérios técnicos e limitações da grafoscopia.
- Literatura pericial sobre detecção de imitação: caracterização da falsificação por traçado lento, interrupções, perda de fluidez e espontaneidade.
