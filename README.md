# Projector Simulator

Add-on de Blender que simula projetores de vídeo fisicamente plausíveis no Cycles.
Pensado para VJs, arquitetos, cenógrafos, designers de iluminação e técnicos de
video mapping que precisam pré-visualizar projeções com parâmetros do mundo real
(throw ratio, lens shift, ANSI lumens, conteúdo de imagem ou vídeo) sem dor de
cabeça com node setup.

| | |
|---|---|
| **Blender** | 4.0+ |
| **Render engine** | Cycles |
| **Estado** | em desenvolvimento — built feature-por-feature, validado a cada passo |

## Instalação (dev)

Por enquanto não há zip de release publicado nesta versão. Para testar localmente,
no Python console do Blender:

```python
import sys
sys.path.insert(0, r"E:\caminho\para\projector-blender")
import projector_simulator
projector_simulator.register()
```

O painel principal aparece em `View3D > sidebar (N) > Projector` e os controles
do projetor selecionado em `Properties Editor > Object Data Properties > Projector`.

## Uso rápido

1. Sidebar `N > Projector > Add Projector` — cria um SpotLight chamado
   `Projector` com um corpo mesh (caixa + lente cilíndrica) já alinhado e
   apontando para `+Y`.
2. Em `Properties > Object Data Properties > Projector` ajuste:
   - **Brightness (ANSI lm)** — luminância em lumens (default 3 000, máx 50 000).
   - **Throw Ratio** — distância / largura (curto ≈ 0.8, padrão ≈ 1.8, longo ≈ 3.0).
   - **Content** — seletor de imagem, vídeo (`.mp4`, `.mov`) ou sequência. Botão
     **Use Test Pattern** volta para a grade COLOR_GRID gerada da resolução.
   - **Resolution** — 1920×1080, 3840×2160, 1920×1200 ou Custom (com Width/Height).
   - **Lens Shift H/V** — desloca a imagem dentro do frustum do projetor.

## Como funciona

A SpotLight tem uma node tree com **divisão perspectiva verdadeira**, equivalente
a um projetor real:

```
TexCoord.Normal → SeparateXYZ → (x/-z, y/-z) → throw scale → lens shift
              → CombineXYZ → Image (CLIP) → Emission → Output
```

- `spot_size` é dimensionado para englobar o canto mais distante do retângulo
  da imagem (incluindo lens shift), e a Image Texture usa `extension="CLIP"`,
  então a borda da projeção é retangular nítida — sem máscara circular do spot.
- A borda inferior do retângulo fica no eixo óptico por default (Lens Shift V = 0),
  como um projetor de mesa apontado para cima. Lens shift V positivo abaixa a
  imagem, negativo sobe ainda mais.
- `light.energy` é igual ao valor de `Brightness (ANSI lm)`. Calibrado
  empiricamente — projetor de 3 000 lm a 5 m parece com um projetor real
  desse porte.

## Licença

A definir.
