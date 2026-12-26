# Iglesia 3D — Modelo Arquitectónico y Visor Web Interactivo

Proyecto completo de reconstrucción arquitectónica 3D en **Blender 5.2.2 LTS** a partir de los planos AutoCAD (`IGLESIA.dwg` / `ACAD-IGLESIA.dxf`) y fotografías de referencia, junto con un **visor web 3D interactivo optimizado para celulares (iPhone / Android)** en **Three.js + Draco GLB**.

## Visor 3D en Vivo (Enlace Compartible)

👉 **[Abrir Visor 3D Interactivo](https://wama74.github.io/IGLESIA/)**

*(Si es la primera vez que activas GitHub Pages en el repositorio, ve a **Settings → Pages → Source: GitHub Actions** o **Branch: `main` / `(root)`**).*

### Funciones del Visor 3D en Celular y PC
- **Órbita 360° táctil fluida** (1 dedo girar, 2 dedos zoom/desplazar, 20 draw calls, solo `0.54 MB` GLB Draco).
- **7 vistas rápidas de cámara:** Fachada 3/4, Frontal, Torre y Reloj, Cúpula y Bóvedas, Aérea, **Interior Nave** y **Altar**.
- **Corte de Techo (`Techo`):** oculta cubiertas y cielo raso para explorar el interior desde arriba.
- **3 modos de iluminación:** Día Andino (`☀️`), Atardecer (`🌇`) y Noche con vitrales/reloj iluminados (`🌙`).
- **Botón Compartir:** copia el enlace o abre el menú nativo para enviar por WhatsApp.

## Estructura del Repositorio

- `index.html`, `viewer/app.js`, `viewer/styles.css` — Visor web 3D móvil (Three.js + OrbitControls + Draco).
- `assets/iglesia.glb` — Modelo 3D optimizado (`0.54 MB`, `99.6k` triángulos, `20` draw calls, texturas empaquetadas).
- `assets/poster.jpg` — Render Cycles OptiX de vista previa.
- `build_iglesia.py`, `generate_textures.py`, `export_web_glb.py` — Scripts reproducibles en Python/Blender.
- `iglesia_3d.blend` — Escena editable completa en Blender 5.2 con 60 cámaras calibradas de photo-matching (`09_Camaras_Guia_Fotos`).
- `IGLESIA.dwg`, `ACAD-IGLESIA.dxf` — Planos base originales de AutoCAD.
- `webapp_pack/*.md`, `webapp_pack/manifest.json` — Documentación técnica y contrato del sistema de captura AR guiada de 60 tomas.
- `renders/v3/`, `mockups_app/` — Renders fotorrealistas en Cycles OptiX y vistas previas del HUD móvil.
