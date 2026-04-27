# Projector Simulator

Add-on de Blender que simula projetores de vídeo fisicamente plausíveis no Cycles.
Pensado para VJs, arquitetos, cenógrafos, designers de iluminação e técnicos de
video mapping que precisam pré-visualizar projeções com parâmetros do mundo real
(throw ratio, lens shift, ANSI lumens, temperatura de cor) sem dor de cabeça
com node setup.

| | |
|---|---|
| **Blender** | 4.0+ (testado em 5.0) |
| **Render engine** | Cycles |
| **Licença** | MIT |

## Instalação

1. Baixe o `projector_simulator-vX.Y.Z.zip` da [última release](https://github.com/fazolin/projector-blender/releases/latest).
2. No Blender: `Edit > Preferences > Add-ons > Install from Disk...` e aponte para o zip.
3. Marque a checkbox **Lighting: Projector Simulator**.
4. O painel aparece em `View3D > sidebar (tecla N) > Projector`.

## Uso rápido

1. **Add Projector** — cria um SpotLight chamado `Projector_NNN` dentro da coleção `Projectors`.
2. **Throw Ratio** — distância / largura da projeção. Projetores comuns: `0.8` (curto), `1.8` (padrão), `3.0` (longo).
3. **Aspect Ratio** — `16:9`, `16:10`, `4:3`, `2.39:1` ou Custom.
4. **Lens Shift V** — default `-0.5` simula projetor de mesa (imagem inteira acima do eixo óptico).
5. **Content** — escolha imagem, vídeo (sequência ou .mp4 via `ImageSequence`) ou clique em **Use Test Pattern** para gerar uma grade colorida.
6. **Brightness (ANSI lm)** — luminância em lumens ANSI (típico: 2000–20000).
7. **Color Temp (K)** — 2700K (quente) → 6500K (D65) → 9000K (frio).

Aponte o projetor para a parede e veja a imagem rasterizada respeitando o frustum
retangular (sem máscara circular do spot).

## Como funciona

Internamente o add-on monta um node tree na SpotLight que faz **divisão perspectiva
verdadeira** do tipo de um projetor real:

```
TexCoord.Normal → SeparateXYZ → (x/-z, y/-z) → throw scale → lens shift → CombineXYZ → Image (CLIP) → GoboMix → Emission → Output
```

- `spot_size` é calculado para englobar o **canto mais distante** do retângulo da
  imagem (incluindo lens shift), então o `extension="CLIP"` da Image Texture entrega
  borda retangular nítida.
- A energia da luz (`light.energy`) é compensada pela razão entre solid angle do
  cone do spot e do retângulo da imagem, para que os ANSI lumens configurados
  cheguem efetivamente ao retângulo da projeção.
- Temperatura em Kelvin → cor RGB via aproximação Tanner Helland.

## Estrutura

```
projector_simulator/
├── __init__.py     # bl_info + register/unregister
├── operators.py    # Add Projector, Remove, Test Pattern
├── properties.py   # ProjectorProperties (PropertyGroup)
├── panels.py       # painéis sidebar (Optics, Content, Light)
├── node_setup.py   # builder do node tree da luz
└── utils.py        # math helpers (kelvin, throw, aspect)
```

## Desenvolvimento

```bash
git clone https://github.com/fazolin/projector-blender.git
cd projector-blender
```

Para iterar rápido sem reinstalar o zip a cada mudança, no Python console do Blender:

```python
import sys
sys.path.insert(0, r"<caminho/para/projector-blender>")
import projector_simulator
projector_simulator.register()
```

Recarregar após editar:

```python
import importlib, projector_simulator
projector_simulator.unregister()
for k in list(sys.modules):
    if k.startswith("projector_simulator"):
        del sys.modules[k]
import projector_simulator
projector_simulator.register()
```

## Release

Cada push de tag `vX.Y.Z` dispara o workflow `.github/workflows/release.yml`:

1. Faz checkout
2. Empacota `projector_simulator/` como `projector_simulator-vX.Y.Z.zip`
3. Cria GitHub Release com o zip anexado e changelog gerado dos commits

Para publicar uma nova versão:

```bash
# atualize bl_info["version"] em projector_simulator/__init__.py
git commit -am "chore: bump to vX.Y.Z"
git tag vX.Y.Z
git push && git push --tags
```

## Roadmap

- [ ] Frustum mesh wireframe (filho não-renderável) para visualização retangular precisa
- [ ] Suporte a vídeo via `ImageSequence` com auto-frame
- [ ] Múltiplos projetores em blend e interferência (overlap warning)
- [ ] Preset library (Epson, Barco, Panasonic com throw/aspect típicos)

## Licença

MIT — veja [LICENSE](LICENSE).
