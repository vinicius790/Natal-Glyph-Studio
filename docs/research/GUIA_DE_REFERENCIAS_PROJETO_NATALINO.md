# Guia de pesquisa — projeto natalino inspirado no vídeo de referência

**Data da pesquisa:** 6 de dezembro de 2026  
**Material analisado:** vídeo vertical enviado na conversa (aprox. 42 s, 720 × 1280, ~30 fps).

## 1. Leitura da referência visual

O vídeo mostra uma composição natalina digital, com estética cinematográfica e noturna. A árvore é o foco central e vai sendo construída/iluminada progressivamente. Os principais elementos visíveis são:

- **Árvore:** forma cônica em camadas, folhagem verde composta visualmente por muitos pequenos caracteres/símbolos ou pontos gráficos; não parece ser apenas uma árvore 3D convencional com textura fotográfica.
- **Decoração:** cordão de luzes quentes em espiral, pontos luminosos, bolas predominantemente vermelhas e douradas, estrela brilhante no topo e presentes na base.
- **Ambiente:** céu azul-marinho/arroxeado, pinheiros escuros ao fundo, chão nevado, partículas/flocos de neve e pequenas luzes ambientais.
- **Animação:** surgimento gradual da composição; árvore e decoração aparecem em etapas, com brilho e partículas. O enquadramento é vertical, adequado a Reels/Shorts/TikTok.
- **Pista técnica:** durante o vídeo aparece código Python; são legíveis o nome `christmas_tree.py`, uma classe `Composition` e métodos como `fir()` e `topper()`. Isso sugere uma cena procedural programada. Não foi possível confirmar que algum dos repositórios encontrados seja o código-fonte exato do vídeo.

### Interpretação técnica mais provável

A direção mais fiel é **arte generativa 3D projetada em uma grade de caracteres (ASCII/glyph art), com partículas, profundidade, iluminação e animação procedural**. Uma alternativa é renderizar a cena como partículas 3D ou malha 3D realista. Essas alternativas podem aproveitar muitos elementos visuais da referência, mas não reproduzem necessariamente o efeito tipográfico.

---

## 2. Repositórios mais próximos da referência

### 2.1 `applelog/ascii-art-studio` — melhor ponto de partida para fidelidade visual

**Link:** https://github.com/applelog/ascii-art-studio  
**Peça natalina:** https://github.com/applelog/ascii-art-studio/tree/main/pieces/christmas-tree  
**Código principal:** https://github.com/applelog/ascii-art-studio/blob/main/pieces/christmas-tree/piece.py  
**Brief da peça:** https://github.com/applelog/ascii-art-studio/blob/main/pieces/christmas-tree/brief.md

Por que é importante:

- Projeto em Python/NumPy voltado à geração de animações em arte ASCII.
- Inclui uma implementação completa de árvore de Natal em `pieces/christmas-tree/piece.py`.
- Usa grade de caracteres e técnicas 3D/procedurais para compor a árvore, em vez de depender exclusivamente de um modelo estático.
- A peça documenta uma saída vertical de 1080 × 1920 (9:16), com 180 × 192 células de caracteres.
- Há parâmetros para altura/largura da árvore, camadas, galhos, folhagem, bolas, cordão de luzes, estrela, presentes, neve, fundo, câmera e iluminação.
- O roteiro de animação descrito no projeto inclui ambiente/neve, preenchimento da árvore de baixo para cima, acendimento dos enfeites/luzes, brilho da estrela e movimento de elementos no céu.
- O projeto prevê imagens e vídeos finais e descreve comandos para gerar etapas e o MP4.

**Licença — atenção:** o repositório declara MIT, mas adiciona condições obrigatórias de atribuição. O crédito exigido é `ascii-art-studio by applelog — https://github.com/applelog/ascii-art-studio`. A condição também se aplica a trabalhos derivados e a usos com sistemas de IA. Antes de incorporar código ou resultados, leia o arquivo LICENSE completo e mantenha o crédito visível.

**Uso recomendado:** estudar e adaptar o pipeline de grade de caracteres, projeção 3D, renderização, iluminação, composição e sequência de animação. É a referência número 1 para tentar chegar ao mesmo tipo de resultado do vídeo.

### 2.2 `gustavocampelo/christmas-tree` — árvore ASCII 3D em React/Canvas

**Repositório:** https://github.com/gustavocampelo/christmas-tree  
**Demonstração:** https://gustavocampelo.github.io/christmas-tree/

Por que é útil:

- Árvore 3D animada em caracteres ASCII, usando React, TypeScript e Canvas 2D.
- A geometria é calculada proceduralmente; a cena usa perspectiva, profundidade e caracteres para representar a forma.
- O README descreve galhos em camadas, tronco, neve, esferas, cordão luminoso, luzes, estrela e presentes.
- Possui opções de pausa/reinício, velocidade de rotação, neve, diagnóstico e exportação de imagem PNG.

**Licença:** não encontrei uma licença explícita no conteúdo consultado. Trate como referência de estudo; não copie nem distribua o código sem confirmar a licença com o autor.

**Uso recomendado:** referência para a lógica geométrica da árvore, controle de animação, renderização em Canvas e versão web interativa.

### 2.3 Gist `alenpaulvarghese` — árvore 3D rotativa com cerca de 100 mil pontos

**Código/descrição:** https://gist.github.com/alenpaulvarghese/92aa3c5566a7c6bf92592c8c2d645298

Por que é útil:

- Árvore 3D construída como nuvem procedural de pontos e renderizada com caracteres monoespaçados coloridos.
- O autor descreve galhos, tronco, guirlanda dourada, bolas, luzes e presentes como pontos da cena.
- Usa projeção para grade de caracteres, z-buffer/profundidade, iluminação difusa e brilho suave nas luzes/estrela.
- O README descreve geração de MP4, modo 4K e loop de wallpaper.

**Licença:** não identifiquei licença explícita na página consultada. Use como referência técnica até obter autorização ou confirmação de licença.

**Uso recomendado:** estudar a construção da nuvem de pontos, profundidade, brilho e gravação de vídeo em loop.

---

## 3. Repositórios para versões 3D, partículas e interatividade

Estes projetos não são necessariamente ASCII/glyph art, mas ajudam a construir uma versão mais tridimensional, realista, interativa ou visualmente complexa.

| Projeto | Tecnologias e recursos | Melhor uso | Licença / cautela |
|---|---|---|---|
| [Veba-n/procedural-christmas-tree](https://github.com/Veba-n/procedural-christmas-tree) | Three.js, React Three Fiber, partículas em espiral, rastros luminosos, neve, piso refletivo, Bloom e parâmetros ajustáveis | Árvore procedural formada por partículas e efeitos luminosos | Não foi localizada licença explícita no arquivo consultado; verificar antes de reutilizar código |
| [ApenasCaio/Christmas-Tree-3D](https://github.com/ApenasCaio/Christmas-Tree-3D) | Three.js/WebGL, enfeites 3D, materiais emissivos/metálicos, estrela com brilho, ~400 partículas de neve, presentes e controles de câmera | Construir os objetos 3D e os efeitos da árvore | Não foi localizada licença explícita no arquivo consultado |
| [cconsta1/christmas-scene](https://github.com/cconsta1/christmas-scene) | Three.js, Vite, GLSL/shaders, céu noturno, neve, partículas luminosas, toon/Ghibli shading e iluminação cinematográfica | Criar o ambiente de inverno e a atmosfera da cena | MIT identificada; manter o aviso de copyright e a licença |
| [napkil/ChristmasTree3D](https://github.com/napkil/ChristmasTree3D) | Three.js, MediaPipe/gestos da mão, árvore de partículas, neve, fundo estrelado e modos de explosão/rotação | Acrescentar interação por webcam e gestos | README declara MIT; confirmar o conteúdo da licença antes de distribuir derivados |
| [HairuFan/interactive-xmas-tree](https://github.com/HairuFan/interactive-xmas-tree) | Three.js e MediaPipe; partículas, estrela dourada, ornamentos brilhantes, neve e interações | Experiência interativa controlada por gestos | Verificar licença do repositório |
| [TpppT/merry-christmas-tree](https://github.com/TpppT/merry-christmas-tree) | Three.js, MediaPipe, modos de animação e fotos como enfeites | Árvore personalizada com fotos e interação | Verificar licença do repositório |
| [Kaaviya-S-S/Christmas-Scene](https://github.com/Kaaviya-S-S/Christmas-Scene) | Three.js, modelos GLTF, Papai Noel/rena em movimento, casa, igreja, boneco de neve, presentes, neve e áudio | Expandir a árvore para uma vila/cena natalina completa | README indica MIT; conferir arquivo LICENSE e dependências |
| [ZekangLi-Zico/Christmas-Tree](https://github.com/ZekangLi-Zico/Christmas-Tree) | Python/Pygame, árvore 3D rotativa, luzes em espiral, partículas e neve em primeiro plano | Algoritmos de rotação e renderização em Python | Verificar licença antes de copiar código |
| [willow788/christmas-snowglobe](https://github.com/willow788/christmas-snowglobe) | Python, Matplotlib e NumPy; neve acumulando, árvore em camadas, luzes pulsantes e estrela | Estudar uma animação procedural mais simples em Python | Verificar licença antes de reutilizar |
| [jessicacousins/animated-christmas-tree](https://github.com/jessicacousins/animated-christmas-tree) | HTML/CSS/JavaScript, neve, estrela giratória e ornamentos animados | Microanimações e efeitos de interface | Verificar licença antes de reutilizar |
| [winchxyz/afterglyph](https://github.com/winchxyz/afterglyph) | Ferramenta HTML para converter imagem/vídeo em arte de glifos brilhantes, com hachura, contorno, granulação e rotação 3D | Aplicar ou prototipar o estilo tipográfico/glyph em imagens e vídeos | MIT identificada; preservar a licença |
| [manikantapalla2728/particle-rose](https://github.com/manikantapalla2728/particle-rose) | Python, NumPy, Pygame e OpenCV; simulação 3D de partículas, brilho e exportação vertical 1080 × 1920 | Adaptar pipeline de partículas, câmera, atmosfera e MP4 vertical | Verificar licença antes de reutilizar |

### Complementos simples

- [sontek/snowmachine](https://github.com/sontek/snowmachine): efeito de neve em terminal; útil para lógica simples de partículas e queda de flocos.
- [Christmas Tree Particles — KodeWick](https://kodewick.com/en/compiler/turtle/christmas-tree-particles/): exemplo didático interativo de pontos em espiral ao redor de uma árvore; bom para entender seno/cosseno, velocidade e quantidade de partículas.

---

## 4. Tutoriais em vídeo e estudos de modelagem

### Blender / Geometry Nodes

1. **[Creating a Christmas Tree using Geometry Nodes — Ryan King Art](https://www.youtube.com/watch?v=WdkuBnhVN3k)**  
   Tutorial longo, com tronco, galhos, agulhas, materiais procedurais, Geometry Nodes, estrela, fundo, luzes, profundidade de campo, render e composição. Excelente para entender como gerar uma árvore sem modelar cada galho manualmente.

2. **[make a christmas tree in blender! (with geometry nodes!) — george makes](https://www.youtube.com/watch?v=yRP7vJUY9kQ)**  
   Percorre a forma espiral da árvore, agulhas, distribuição de pontos/instâncias, bolas, luzes, tinsel, estrela, materiais e composição. Boa referência para construir a árvore de modo procedural.

3. **[Christmas Tree Scene with Ornaments — Ryan King Art](https://www.youtube.com/watch?v=P5pyV7TcaLY)**  
   Tutorial com galhos, agulhas, materiais, Geometry Nodes, iluminação HDRI, bolas, luzes, renderização e composição. Os arquivos de projeto são oferecidos separadamente pelo criador; confira os termos antes de adquiri-los.

4. **[Stylized Christmas Presents — Ryan King Art](https://www.youtube.com/watch?v=FMS5Ty1K6VI)**  
   Modelagem de presentes, fitas, laços, materiais e iluminação. Serve para construir uma coleção de caixas com variação de escala, cor e formato.

5. **[Christmas Gift Box 3D in Blender | Easy Modeling & Rendering Tutorial — Mattvctr](https://www.youtube.com/watch?v=9abJKZu9fKM)**  
   Tutorial passo a passo de caixa de presente, fita, laço, materiais, iluminação e renderização; adequado para iniciantes e intermediários.

### Como usar esses tutoriais

Mesmo que a versão final seja feita em Python ou Three.js, os tutoriais de Blender ajudam a entender proporção dos galhos, silhueta, distribuição dos enfeites, materiais metálicos, reflexos, luzes, presentes e composição cinematográfica.

---

## 5. Modelos 3D e bibliotecas de assets

### Bibliotecas com licença CC0 indicada nas páginas consultadas

- **[Mint — modelos de Natal](https://mint.gg/free-3d-models/category/christmas):** coleção de árvores, bonecos de neve, ornamentos, presentes e outros objetos. A página da categoria consultada declara CC0 1.0 e uso comercial livre; confirme a licença na página individual de cada modelo.
- **[Mint — árvores e decoração realistas](https://mint.gg/free-3d-models/style/realistic/christmas):** modelos GLB de enfeites, caixas, sinos e outros props; página declara CC0 1.0.
- **[Mint — decoração natalina](https://mint.gg/free-3d-models/collection/christmas-decorations):** bolas, estrela, sinos, guirlandas, luzes, meias e coroas; página declara CC0 1.0.
- **[Mint — árvore decorada](https://mint.gg/free-3d-models/decorated-christmas-tree):** árvore estilizada com galhos verdes em camadas, enfeites vermelhos/bronze, pequenas luzes e estrela dourada; GLB de aproximadamente 3,1 MB; CC0 1.0 declarado.
- **[Mint — árvore low-poly](https://mint.gg/free-3d-models/low-poly-christmas-tree):** árvore simples low-poly com estrela; GLB de aproximadamente 1,1 MB; CC0 1.0 declarado.
- **[Mint — caixas de presentes](https://mint.gg/free-3d-models/collection/gift-boxes-and-presents):** modelos de presentes individuais e conjuntos; conferir licença na página do modelo.
- **[Mint — pinheiros](https://mint.gg/free-3d-models/collection/pine-trees):** 21 modelos de coníferas, incluindo fir, spruce e pinheiros cobertos de neve; página declara CC0 1.0.
- **[Mint — personagens natalinos](https://mint.gg/free-3d-models/collection/christmas-figures):** Papai Noel, rena, boneco de neve, elfos e outros personagens; página declara CC0 1.0.
- **[ZaddyFi — Voxel Christmas & Winter Holidays](https://zaddyfi.itch.io/winter-holidays):** pacote com modelos voxel de Natal/inverno, incluindo árvores, presentes, ornamentos e personagens. A página descreve a versão gratuita como CC0 1.0; verifique o conteúdo exato do ZIP escolhido.
- **[Grab3D — Christmas Gift Box](https://grab3d.com/models/props/gift-box/):** caixa de presente com múltiplos formatos 3D; a página indica CC0.
- **[Grab3D — Stack of Christmas Presents](https://grab3d.com/models/props/gift-box-stack/):** conjunto de caixas de presentes; a página indica CC0.
- **[Codelove — Christmas 3D Models](https://models.codelove.in/models/collection/christmas/):** coleção de objetos low-poly; a página declara CC0 1.0.
- **[Innerscene — Decorated Christmas Tree](https://www.innerscene.com/tools/library/3d-parts/decorated-christmas-tree-with-baubles-lights-and-star-7264dab6):** árvore GLB com galhos em níveis, bolas e luzes em espiral; a página indica CC0.

**Nota:** CC0 facilita a reutilização, mas guarde a URL, a página da licença e a data em que o asset foi obtido. Reconfirme os termos individuais antes de publicar ou vender o projeto.

### HDRIs e ambientes de inverno

- **[Poly Haven — Snowy Forest](https://polyhaven.com/a/snowy_forest):** iluminação/ambiente de floresta nevada; CC0.
- **[Poly Haven — Snow Field](https://polyhaven.com/a/snow_field):** ambiente aberto de neve; CC0.
- **[Poly Haven — Snowy Forest Path 01](https://polyhaven.com/a/snowy_forest_path_01):** caminho entre árvores nevadas; CC0.
- **[Poly Haven — Forest Grove](https://polyhaven.com/a/forest_grove):** ambiente de bosque; CC0.
- **[OpenHDRI — Skarpa Winter Forest](https://openhdri.org/h/skarpa-winter-forest):** HDRI de floresta de inverno; CC0 indicado na página.

Esses HDRIs são úteis para reflexos e iluminação. Para reproduzir o fundo escuro do vídeo, combine-os com iluminação mais baixa, luz principal azulada, neblina discreta, silhuetas de pinheiros e partículas de neve.

---

## 6. Fotografias e referências visuais

As imagens abaixo servem para estudar composição, silhueta, paleta e distribuição de objetos. Nem todas são liberadas para reutilização; inspiração visual não significa permissão para baixar, incorporar ou redistribuir a imagem.

- **[Christmas tree winter — Public Domain Pictures](https://www.publicdomainpictures.net/en/view-image.php?image=552908&picture=christmas-tree-winter):** árvore iluminada em floresta de inverno, céu noturno, lua, neve e presentes. A página identifica a imagem como domínio público; ainda assim, confira os termos da página antes de usar o arquivo final.
- **[Festive Christmas Tree in Snowy Forest — Pikbest](https://id.pikbest.com/backgrounds/festive-christmas-tree-adorned-with-glowing-lights-encircled-by-wrapped-gifts_11170335.html):** composição central com árvore, bolas vermelhas/douradas, estrela, presentes e pinheiros escuros. Trate como referência até verificar a licença de download.
- **[Goodfon — árvore de Natal em floresta nevada](https://www.goodfon.ru/new-year/wallpaper-zima-sneg-ukrasheniia-noch-elka-novyi-god-rozhdestvo-fonar-1.html):** referência de neve, profundidade de floresta, árvore e presentes. Verifique os termos do arquivo específico.
- **[ASCII Christmas Tree — Turtle's homepage](https://turtlesmoke.dev/posts/advent-of-code/):** referência direta de árvore formada por caracteres coloridos sobre fundo escuro.
- **[sontek/snowmachine — imagem de exemplo no GitHub](https://github.com/sontek/snowmachine):** árvore ASCII com neve em terminal, útil para tipografia e partículas simples.

---

## 7. Comparação: qual caminho seguir?

| Objetivo | Caminho técnico | Referências prioritárias |
|---|---|---|
| Reproduzir o estilo do vídeo (caracteres, profundidade e luzes) | Python + NumPy + Pillow/Pygame + OpenCV/FFmpeg; grade de glifos com projeção 3D e z-buffer | `ascii-art-studio`, Gist ASCII 3D, `gustavocampelo/christmas-tree` |
| Criar árvore de partículas com brilho e movimentos | Three.js ou React Three Fiber, buffers de partículas, shaders e Bloom | `Veba-n/procedural-christmas-tree`, `particle-rose`, `ApenasCaio/Christmas-Tree-3D` |
| Criar cena 3D realista/cinematográfica | Blender + Geometry Nodes + materiais + render/composição | Ryan King Art, george makes, assets CC0 de Mint/Poly Haven |
| Criar experiência web interativa | Three.js + React + controles de câmera/gestos | `gustavocampelo/christmas-tree`, `napkil/ChristmasTree3D`, `HairuFan/interactive-xmas-tree` |
| Fazer uma vila ou cenário completo | Three.js/Blender com modelos GLTF/GLB, personagens, casas e animações | `Kaaviya-S-S/Christmas-Scene`, bibliotecas CC0 |

### Recomendação principal

Para uma primeira versão que mantenha a identidade do vídeo, eu começaria pelo **caminho Python/glyph art**. Usaria o projeto `ascii-art-studio` como referência técnica principal, respeitando a atribuição exigida, e cruzaria a lógica geométrica com o Gist e com o projeto React/Canvas. Manteria a cena dividida em módulos independentes:

1. **Renderizador:** grade de caracteres, atlas de fonte, projeção, profundidade e anti-aliasing/supersampling.
2. **Árvore procedural:** tronco, camadas de galhos, folhagem, contorno, variação natural e densidade de caracteres.
3. **Decoração:** bolas, guirlanda, lâmpadas, estrela e presentes.
4. **Ambiente:** céu noturno, pinheiros de fundo, neblina, neve no chão, estrelas e flocos em movimento.
5. **Iluminação:** luz ambiente azul, luz quente das lâmpadas, brilho da estrela, reflexo no chão e bloom.
6. **Animação:** formação de baixo para cima, acendimento sequencial, brilho/pulsação, queda da neve e loop contínuo.
7. **Saída:** composição 9:16 em 1080 × 1920, MP4 H.264 via FFmpeg, além de PNGs de quadro e prévias menores.

Depois da versão fiel, uma segunda versão pode trocar o renderizador de glifos por partículas 3D/Three.js ou por uma árvore realista do Blender, reutilizando a mesma direção artística.

---

## 8. Paleta e direção artística sugeridas

Valores aproximados para iniciar testes, não amostras colorimétricas extraídas diretamente do vídeo:

- Fundo: azul-marinho quase preto (`#050817` a `#0B1024`).
- Neblina/horizonte: azul frio (`#17213B`).
- Folhagem: verde escuro e verde médio (`#0E472B`, `#27834A`, `#55B96B`).
- Luzes: amarelo quente/dourado (`#FFD36B`, `#FFF0B3`).
- Bolas: vermelho profundo (`#B51F2B`) e dourado (`#D8A943`).
- Estrela: dourado claro quase branco (`#FFE7A1`).
- Neve: azul muito claro/cinza frio (`#DCE7F5`) com brilhos brancos.

A árvore deve ser o ponto de maior contraste e luminosidade. O fundo deve permanecer mais escuro e menos detalhado para não competir com o foco central.

---

## 9. Termos de busca para ampliar a pesquisa

Use estas consultas em GitHub, YouTube, Blender Artists, ArtStation, Sketchfab, Poly Haven, itch.io e bibliotecas de modelos:

- `ASCII Christmas tree 3D animation Python`
- `generative Christmas tree glyph art`
- `procedural Christmas tree NumPy Pygame`
- `3D point cloud Christmas tree animation`
- `Christmas tree particle shader Three.js`
- `Three.js procedural Christmas tree ornaments snow`
- `Blender Geometry Nodes procedural fir tree needles`
- `Blender procedural Christmas lights geometry nodes`
- `cinematic snowy forest night HDRI CC0`
- `Christmas tree ornaments gifts GLB CC0`
- `procedural snowfall shader GLSL`
- `3D ASCII renderer z-buffer glyph atlas Python`

---

## 10. Licenças e reutilização — checklist obrigatório

Antes de incorporar qualquer material ao projeto:

- Leia o `LICENSE` do repositório e verifique se cobre código, assets, imagens e fontes separadamente.
- Não presuma que ausência de licença significa domínio público ou uso livre.
- Em repositórios sem licença explícita, use como referência de estudo e obtenha permissão antes de copiar código.
- Respeite avisos de atribuição, inclusive a condição adicional do `ascii-art-studio`.
- Para modelos CC0, salve a página individual, a licença e a versão/data do download.
- Confira se texturas, fontes, músicas, vídeos e imagens de terceiros têm licenças independentes.
- Para publicar um vídeo, jogo, site ou projeto comercial, faça uma revisão final de todos os componentes incorporados.

---

## 11. Limites da pesquisa

Foi feita uma busca ampla em repositórios de código, projetos web/3D, tutoriais em vídeo, bibliotecas de modelos e fotografias/HDRIs. Isso não equivale a examinar literalmente toda a internet: redes sociais fechadas, páginas que exigem login, conteúdos removidos e arquivos privados podem não ser indexados.

O vídeo enviado contém a marca d'água `@CODEDREAMSART` e trechos de código Python, mas não foi possível confirmar publicamente o perfil/post original nem localizar o código-fonte exato. Os projetos listados são referências independentes, organizadas pela proximidade técnica e visual; nenhum deles deve ser apresentado como a origem confirmada do vídeo.
