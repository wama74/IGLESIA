"""Build SPEC_WEBAPP_CAPTURA_IGLESIA.md cleanly from shots_manifest.json."""
import json
import os

PACK_DIR = r"C:\wama\IGLESIA_FF\webapp_pack"
ART_DIR = r"C:\Users\teami\.gemini\antigravity\brain\3ecebcaf-2016-4d8c-a11c-23502a034c0b"

with open(os.path.join(PACK_DIR, "shots_manifest.json"), "r", encoding="utf-8") as f:
    manifest_str = f.read()
manifest = json.loads(manifest_str)

rows = []
for s in manifest["shots"]:
    o = s["orientation_local_deg"]
    p = s["position_local_m"]
    op = s["optics"]
    g = s["guidance"]
    rows.append(
        f"| **{s['id']}** | {s['zone'].capitalize()} | {s['title']} "
        f"| `({p['x']}, {p['y']}, {p['z']})` | `{o['yaw_from_church_north']}°` "
        f"| `{o['pitch']:+.1f}°` | `{op['phone_zoom_label']}` (`{op['focal_length_35mm_eq']}mm`, HFOV `{op['hfov_deg']}°`) "
        f"| `≥{g['min_alignment_score_pct']}%` |"
    )
table_md = "\n".join(rows)

md = f"""# Especificación Técnica — Web App de Captura Fotográfica Guiada AR (Iglesia 3D Photo-Matching)

> **Cómo usar este documento:** Pega este Markdown completo en el generador/editor donde vas a crear la Web App y copia la carpeta `C:\\wama\\IGLESIA_FF\\webapp_pack\\` dentro de `public/assets/iglesia/`. Contiene todas las coordenadas 3D exactas, parámetros ópticos (`4:3`, focal 35mm equivalente, HFOV/VFOV), ángulos (`yaw/pitch/roll`), puntos de anclaje 2D (`landmarks_2d`), fórmulas GPS y el algoritmo en tiempo real de encaje visual + auto-captura.

---

## 1. Vista Previa del Sistema de Overlay AR Generado

Las 16 plantillas transparentes (`overlays/*_overlay.png`) ya están generadas desde las **mismas 16 cámaras exactas** de `iglesia_3d.blend` en proporción nativa de celular **`4:3` (`1200×900`)**, con bordes arquitectónicos en neón (cian para exterior, ámbar para interior), cruceta central y círculos rojos sobre los puntos clave visibles de alineación (`landmarks_2d`):

![Vista previa AR Exterior E1](C:/Users/teami/.gemini/antigravity/brain/3ecebcaf-2016-4d8c-a11c-23502a034c0b/preview_AR_E1.png)

![Vista previa AR Interior I1](C:/Users/teami/.gemini/antigravity/brain/3ecebcaf-2016-4d8c-a11c-23502a034c0b/preview_AR_I1.png)

---

## 2. Estructura del Paquete de Assets (`webapp_pack/`)

Copiar todo el contenido de `C:\\wama\\IGLESIA_FF\\webapp_pack\\` a `public/assets/iglesia/`:

```text
public/assets/iglesia/
├── shots_manifest.json                         # Dataset oficial con las 16 tomas y parámetros ópticos/3D
├── Mapa_Ubicacion_Tomas.png                    # Mapa de planta con las 16 ubicaciones y conos de visión
├── renders/
│   ├── E1.png ... E8.png                       # Renders 3D 4:3 (1200x900) para overlay fantasma translúcido
│   └── I1.png ... I8.png
└── overlays/
    ├── E1_overlay.png ... I8_overlay.png                   # PNG RGBA transparente con bordes AR + landmarks
    └── E1_edgemask_240x180.png ... I8_edgemask_240x180.png # Máscaras binarias rápidas para % de encaje en vivo
```

---

## 3. Arquitectura Técnica de la Web App (Mobile-First PWA)

- **Stack recomendado:** React + Vite + TypeScript + Tailwind CSS (desplegar en **HTTPS** obligatorio para permisos de cámara, GPS y giroscopio en iOS Safari y Android Chrome).
- **APIs del navegador requeridas (funciona 100% cliente / offline-first):**
  1. **Cámara (`navigator.mediaDevices.getUserMedia`):** cámara trasera (`facingMode: "environment"`), forzando relación de aspecto nativa **`4:3`** (`width: {{ ideal: 1600 }}, height: {{ ideal: 1200 }}`) y selector de lentes traseros disponibles (`1x` principal y `0.5x` ultra gran angular).
  2. **GPS (`navigator.geolocation.watchPosition`):** `enableHighAccuracy: true` para guiar al usuario caminando hasta cada punto exterior (`use_gps: true`).
  3. **Brújula y Giroscopio (`DeviceOrientationEvent`):** incluir botón explícito de permiso para iOS (`DeviceOrientationEvent.requestPermission()`). Leer en vivo **azimut/brújula (`heading`)**, **inclinación vertical (`pitch`)** y **nivel de horizonte (`roll`)**.
  4. **Motor de Encaje de Perspectiva en Vivo (HTML5 Canvas 2D `240×180`):** a 10–15 FPS aplica detección de bordes Sobel sobre el video de la cámara y calcula la coincidencia contra `overlays/*_edgemask_240x180.png`.
  5. **Persistencia y Exportación (`IndexedDB` + `JSZip`):** guarda las fotos localmente aunque no haya señal dentro del templo y permite exportar un único `capturas_iglesia.zip` con `E1.jpg ... I8.jpg` + `capture_session_metadata.json`.

---

## 4. Calibración GPS y Conversión (Metros CAD ↔ WGS84 Lat/Lng)

El plano CAD `ACAD-IGLESIA.dxf` está en coordenadas métricas locales con origen `(0, 0)` en la **esquina frontal izquierda de la torre (Eje A / Eje 14)** y eje `+Y` apuntando desde la entrada principal hacia el altar mayor.

### 4.1 Calibración en Sitio (1 sola vez, en 5 segundos)
Incluir una pantalla de **Configuración / Calibración del Templo** que guarde en `localStorage`:
- `originLat` y `originLng`: coordenadas GPS de la esquina frontal izquierda de la torre `(x=0, y=0)` (se puede pegar desde Google Maps o calibrar en sitio tocando un botón).
- `churchNorthBearingDeg`: rumbo real de brújula (`0°–360°`, Norte=0°, Este=90°) del eje central mirando desde la puerta principal hacia el altar mayor. *(Incluir botón "Fijar rumbo actual del pasillo central" usando la brújula del celular).*

### 4.2 Fórmula Exacta (Local Metros → GPS WGS84 y Rumbo Real)
```ts
export interface ChurchCalibration {{
  originLat: number;             // Latitud WGS84 de (x=0, y=0)
  originLng: number;             // Longitud WGS84 de (x=0, y=0)
  churchNorthBearingDeg: number; // Azimut real (0-360°) del eje +Y (entrada -> altar)
}}

const METERS_PER_DEG_LAT = 111320.0;

export function localMetersToGps(
  xMeters: number,
  yMeters: number,
  cal: ChurchCalibration
): {{ lat: number; lng: number }} {{
  const rad = (cal.churchNorthBearingDeg * Math.PI) / 180;
  const eastMeters  =  xMeters * Math.cos(rad) + yMeters * Math.sin(rad);
  const northMeters = -xMeters * Math.sin(rad) + yMeters * Math.cos(rad);
  const dLat = northMeters / METERS_PER_DEG_LAT;
  const dLng = eastMeters / (METERS_PER_DEG_LAT * Math.cos((cal.originLat * Math.PI) / 180));
  return {{ lat: cal.originLat + dLat, lng: cal.originLng + dLng }};
}}

export function localYawToCompassHeading(
  yawFromChurchNorthDeg: number,
  churchNorthBearingDeg: number
): number {{
  return (churchNorthBearingDeg + yawFromChurchNorthDeg + 360) % 360;
}}
```

> **Diferencia clave Exterior vs. Interior:**
> - **Exteriores (`E1–E8`, `use_gps: true`):** Mostrar flecha de caminata + distancia en metros al punto GPS objetivo (`gps_acceptance_radius_m`: `3.5–5.0 m`). Siempre ofrecer botón "Abrir cámara aquí" por si hay deriva GPS urbana.
> - **Interiores (`I1–I8`, `use_gps: false`):** El GPS bajo losa/techo falla. Mostrar el punto destacado sobre `Mapa_Ubicacion_Tomas.png` + texto guía; al pulsar "Estoy en el punto", abrir directamente el visor AR con brújula/giroscopio y alineación visual de columnas y bordes.

---

## 5. Flujo de Pantallas (UX/UI)

1. **Pantalla 1 — Galería de Tomas (`E1–E8` Exteriores / `I1–I8` Interiores / `Mapa`):**
   - Miniatura `renders/*.png`, etiqueta de lente (`1x` o `0.5x`), prioridad (`alta`/`media`), estado (`Pendiente` / `Capturada ✓` + `% encaje`), progreso global (`X / 16`), botón **Calibrar GPS/Brújula** y botón **Descargar ZIP**.
2. **Pantalla 2 — Guía de Ubicación al Punto:**
   - Exterior: radar GPS + distancia en metros + dirección para caminar.
   - Interior: pin pulsante en `Mapa_Ubicacion_Tomas.png` + instrucción textual.
3. **Pantalla 3 — Visor de Cámara AR (Horizontal `4:3`):**
   - Contenedor exacto `aspect-[4/3]` centrado (sin estirar ni recortar el overlay sobre el `<video>`).
   - **Controles de superposición:**
     - Modo: **`Bordes AR` (`overlays/*_overlay.png`, por defecto)** | **`Render Fantasma` (`renders/*.png`)** | **`Mixto`**.
     - Slider de transparencia (`15%–80%`, defecto `45%`).
     - Toggle de puntos de anclaje (`landmarks_2d`).
     - Recordatorio visible del lente requerido (`Usa lente 1x` o `Cambia a 0.5x gran angular`).
   - **Indicadores HUD en vivo:**
     - **Brújula / Giro horizontal (`yaw`):** `← Gira izquierda X°` / `→ Gira derecha X°` / `✓ Dirección OK` (`±9°`).
     - **Inclinación vertical (`pitch`):** `↑ Inclina más arriba` / `↓ Inclina abajo` / `✓ Ángulo OK` (`±7°`).
     - **Nivel de horizonte (`roll`):** barra central verde cuando `|roll| ≤ 4°`.
     - **Anillo de Encaje (`0–100%`):** rojo (`<50%`) → ámbar (`50–74%`) → verde brillante (`≥ min_alignment_score_pct`).
   - **Auto-Captura Inteligente + Disparo Manual:**
     - Cuando `Auto-Captura = ON`, `totalScore ≥ min_alignment_score_pct` y `|roll| ≤ 4°` sostenidos durante **`650 ms`**, el borde parpadea en verde, vibra (`navigator.vibrate(80)`), suena un clic suave y captura la foto automáticamente en resolución completa `4:3`.
     - Incluir siempre botón manual **"Capturar ahora"** como respaldo (árboles, vehículos o contraluz).
4. **Pantalla 4 — Verificación Rápida Post-Captura:**
   - Slider comparador (*antes/después*) superponiendo la foto real tomada sobre `renders/*.png` con botones **`Repetir`** y **`Guardar y Siguiente`**.

---

## 6. Algoritmo de Encaje en Tiempo Real (Canvas 2D `240×180`, 10–15 FPS)

```ts
// 1. Pre-cargar targetMask (Uint8Array de 240*180 con 0/1 desde overlays/<ID>_edgemask_240x180.png).
// 2. Cada 80 ms: dibujar el recorte exacto 4:3 del <video> en un canvas oculto 240x180 -> getImageData().
// 3. Calcular gradiente Sobel en escala de grises -> bordes binarios liveEdges (umbral ~55).
// 4. Dilatar liveEdges con vecindario 5x5 (radio ±2 px) para tolerar pequeñas diferencias de lente/distancia.
// 5. edgeMatchPct = (píxeles donde targetMask===1 && liveEdgesDilated===1) / totalTargetEdgePixels * 100
// 6. Si hay sensores de orientación calibrados:
//      yawScore   = Math.max(0, 1 - angularDiff(liveHeading, targetHeading) / 25)
//      pitchScore = Math.max(0, 1 - Math.abs(livePitch - targetPitch) / 20)
//      rollScore  = Math.max(0, 1 - Math.abs(liveRoll) / 12)
//      orientPct  = (0.45 * yawScore + 0.40 * pitchScore + 0.15 * rollScore) * 100
//      totalScore = 0.65 * edgeMatchPct + 0.35 * orientPct
//    Si no hay sensores disponibles:
//      totalScore = edgeMatchPct
// 7. Auto-disparo: mantener totalScore >= shot.guidance.min_alignment_score_pct y |roll| <= 4° por 650 ms.
```

---

## 7. Exportación ZIP Lista para Volver a Blender

El botón **"Exportar Capturas (.zip)"** debe descargar `capturas_iglesia.zip` con:
- `E1.jpg` ... `I8.jpg` (resolución máxima `4:3`, nombradas exactamente con el `id` de la toma).
- `capture_session_metadata.json` incluyendo la calibración usada y por cada foto: `shot_id`, `filename`, `captured_at_iso`, `alignment_score_pct`, `gps_actual`, `orientation_actual`, `image_resolution` y `capture_mode` (`"auto"` o `"manual"`).

---

## 8. Tabla Resumen de las 16 Tomas Calibradas

| ID | Zona | Título | Posición Local `(X,Y,Z m)` | Yaw (Norte Iglesia) | Pitch | Lente / HFOV | Umbral Auto-Captura |
| --- | --- | --- | --- | --- | --- | --- | --- |
{table_md}

---

## 9. Dataset Completo (`shots_manifest.json`)

```json
{manifest_str}
```
"""

out_pack = os.path.join(PACK_DIR, "SPEC_WEBAPP_CAPTURA_IGLESIA.md")
with open(out_pack, "w", encoding="utf-8") as f:
    f.write(md)
print("Wrote:", out_pack, "chars:", len(md))
