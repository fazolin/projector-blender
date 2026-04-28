# Projector Simulator — Blender add-on

Plugin de Blender para simulação de projetores de vídeo (Cycles). Construído incrementalmente, **uma feature por vez**, com validação do usuário antes de avançar.

## Regras de trabalho

- **Trabalhar SEMPRE dentro desta pasta do projeto.** Nada de criar arquivos em `AppData`, `scripts/startup` do Blender, ou qualquer caminho fora deste diretório. Tudo que o plugin precisa fica aqui dentro e é versionado no git.
- Não tocar em código já validado. Cada feature listada abaixo está congelada — só altero se o usuário pedir explicitamente.
- Não mexer em `.blend` do usuário por iniciativa própria. Antes de qualquer mudança em rotação, posição ou parâmetros de luz, leio o estado atual e descrevo pra ele confirmar.
- Sem refactors, abstrações ou "limpezas" colaterais durante uma feature. Faço só o que foi pedido.
- Quando o usuário diz que uma feature está pronta, **adiciono uma linha em "Features validadas" abaixo** antes de seguir adiante.

## Features validadas

- **Add Projector** (sidebar `View3D > N > Projector`) cria um SpotLight com:
  - corpo mesh `ProjectorBody` filho (caixa 60×27×72 cm + lente cilíndrica ø16cm × 5cm na face frontal); `visible_shadow = False` para não bloquear o cone.
  - rotação default `rotation_euler = (90°, 0, 0)` — emissão aponta `+Y` mundial.
  - node tree com perspective divide (`TexCoord.Normal → SeparateXYZ → x/-z, y/-z → throw scale → shift → CombineXYZ → Image (CLIP) → Emission → Output`). Imagem projetada é retangular, sem máscara circular do spot.
  - default vertical: borda inferior da imagem alinhada ao eixo óptico (projetor de mesa apontado pra cima — toda imagem na metade superior do cone).
  - `spot_size` recalculado para englobar a diagonal do retângulo (incluindo lens shifts).
- **Controles no objeto luz** (`Properties Editor > Object Data Properties`, painel "Projector"):
  - `Brightness (ANSI lm)` — `light.energy` 1:1 com lumens (range 0–50 000).
  - `Throw Ratio` — distância / largura (0.4–4.0, default 1.8).
  - `Content` — seletor `template_ID` para imagem / vídeo / sequência. Vídeo e sequência ativam `image_user.use_auto_refresh` automaticamente.
  - **Use Test Pattern** — botão que limpa `content_image` e volta para o COLOR_GRID gerado da resolução atual.
  - `Resolution` — preset 1920×1080 / 3840×2160 / 1920×1200 / Custom. Cada resolução tem sua própria imagem `ProjectorTexture_WxH` (COLOR_GRID gerado, compartilhada entre projetores). Custom expõe `Width`/`Height`. Mudar resolução também atualiza aspect ratio (throw_y) e spot cone.
  - `Lens Shift H/V` — range −1..1, default 0. Shift V = 0 mantém a borda inferior no eixo (default real); positivo desce a imagem, negativo sobe ainda mais.

## Backlog / Futuro

- **Sincronização FPS de vídeo.** Por enquanto assumimos que o vídeo carregado tem o mesmo FPS da cena (1 source frame = 1 scene frame, sem retiming). Implementar depois: detectar o FPS nativo do arquivo e oferecer um botão "Match scene FPS to video" — o jeito padrão da indústria de mapping. Ver discussão em chat sobre as 3 abordagens (a, b, c).
