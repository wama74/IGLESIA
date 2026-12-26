# Guía de Integración — Adaptación de Web App Existente para Carga de Paquete ZIP (`iglesia_capture_pack.zip`)

> **Objetivo:** Este archivo explica la lógica exacta para adaptar tu **Web App de captura de fotos ya existente** de modo que puedas **cargar este archivo `.zip` directamente en la app** y automáticamente se configuren todas las tomas (`E01–E16` exteriores e `I01–I44` interiores), sus overlays transparentes de encaje de perspectiva, la guía de ubicación (GPS / mapa), brújula/giroscopio y auto-captura tanto en **Android (Chrome)** como en **iPhone (iOS Safari)**.

---

## 1. Contrato del Archivo ZIP (`iglesia_capture_pack.zip`)

Al cargar este `.zip` en tu Web App (mediante `<input type="file" accept=".zip">` y `JSZip`), el programa encontrará esta estructura estándar y autocontenida:

```text
iglesia_capture_pack.zip
├── manifest.json                         # Índice principal JSON (idéntico a shots_manifest.json)
├── README_INTEGRACION_WEBAPP.md          # Esta guía de integración Android + iPhone
├── SPEC_WEBAPP_CAPTURA_IGLESIA.md        # Especificación completa + tabla de las 60 tomas (16 exteriores + 44 interiores exhaustivos)
├── Mapa_Tomas_Exterior.png y Mapa_Tomas_Interior.png              # Mapa de planta con puntos E01–E16 e I01–I44
├── Guia_Exterior_E01_E14.png               # Hoja de contacto visual exterior
├── Guia_Interior_I01_I11.png + Guia_Interior_I12_I22.png               # Hoja de contacto visual interior
├── preview_AR_E1.png                     # Ejemplo visual del overlay AR en exterior
├── preview_AR_I1.png                     # Ejemplo visual del overlay AR en interior
├── renders/
│   ├── E01.jpg ... E16.jpg                 # 16 renders 3D calibrados 4:3 (1024x768) — modo fantasma
│   └── I01.jpg ... I44.jpg                 # 44 renders 3D interiores 4:3 (1024x768)
└── overlays/
    ├── E01_overlay.png ... I44_overlay.png                   # 60 PNG RGBA transparentes (bordes neón + landmarks)
    └── E01_edgemask_240x180.png ... I44_edgemask_240x180.png # 60 máscaras binarias para % de encaje en vivo
```

---

## 2. Lógica de Carga Dinámica del ZIP en tu Web App (Sin Backend)

Tu Web App no necesita subir el ZIP a ningún servidor: todo se descomprime en memoria del navegador con `JSZip` y se convierte en `Blob URLs`:

```ts
import JSZip from "jszip";

export interface LoadedShot {
  id: string;
  zone: "exterior" | "interior";
  priority: "alta" | "media";
  title: string;
  instructions_es: string;
  renderUrl: string;      // ObjectURL de renders/<ID>.jpg (overlay fantasma)
  overlayUrl: string;     // ObjectURL de overlays/<ID>_overlay.png (bordes transparentes AR)
  edgeMaskUrl: string;    // ObjectURL de overlays/<ID>_edgemask_240x180.png (cálculo % encaje)
  position_local_m: { x: number; y: number; z: number };
  orientation_local_deg: { yaw_from_church_north: number; pitch: number; roll: number };
  optics: {
    focal_length_35mm_eq: number;
    hfov_deg: number;
    vfov_deg: number;
    phone_zoom_label: "1x" | "0.5x";
    aspect_ratio: "4:3";
  };
  guidance: {
    use_gps: boolean;
    gps_acceptance_radius_m: number;
    min_alignment_score_pct: number;
  };
  landmarks_2d: Array<{ id: string; u: number; v: number; distance_m: number }>;
}

export async function loadChurchCaptureZip(zipFile: File) {
  const zip = await JSZip.loadAsync(zipFile);
  const manifestRaw = await zip.file("manifest.json")?.async("string");
  if (!manifestRaw) throw new Error("El ZIP no contiene manifest.json en la raíz.");
  const manifest = JSON.parse(manifestRaw);

  const toObjectUrl = async (path: string) => {
    const entry = zip.file(path);
    if (!entry) return "";
    const blob = await entry.async("blob");
    return URL.createObjectURL(blob);
  };

  const floorPlanUrl = await toObjectUrl("Mapa_Tomas_Exterior.png y Mapa_Tomas_Interior.png");
  const shots: LoadedShot[] = [];

  for (const s of manifest.shots) {
    shots.push({
      ...s,
      renderUrl: await toObjectUrl(s.assets.reference_render),
      overlayUrl: await toObjectUrl(s.assets.transparent_edge_overlay),
      edgeMaskUrl: await toObjectUrl(s.assets.alignment_edge_mask_240x180),
    });
  }

  return { manifest, floorPlanUrl, shots };
}
```

---

## 3. Reglas Críticas de Compatibilidad Android (Chrome) + iPhone (iOS Safari)

Para que cualquier persona con **Android o iPhone** pueda alinear la cámara sin fallos de sensores ni recortes de perspectiva, aplica exactamente estas 5 reglas al adaptar tu visor de cámara:

### 3.1 Video en Proporción Nativa `4:3` Exacta (Evita Deformación de Perspectiva)
Todas las imágenes del paquete (`renders/*.png` y `overlays/*_overlay.png`) están calibradas a **`4:3` (`1024×768`)**, que es el sensor nativo de iPhone y Android.
- En el elemento `<video>`: **obligatorio** poner `playsInline`, `muted` y `autoPlay` (sin `playsInline`, iOS Safari abre fullscreen nativo y oculta tu overlay).
- Solicitar stream `4:3` en horizontal:
  ```ts
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: false,
    video: {
      facingMode: { ideal: "environment" },
      aspectRatio: { ideal: 4 / 3 },
      width: { ideal: 1920 },
      height: { ideal: 1440 },
    },
  });
  ```
- **Encaje exacto video + overlay:** Ambos (`<video>` y `<img>` del overlay) deben vivir dentro de un contenedor fijo `aspect-ratio: 4 / 3` con `object-fit: cover` idéntico. Si el celular tiene pantalla `19.5:9` o `20:9`, deja bandas negras laterales para controles HUD, **nunca estires el overlay al ancho completo de la pantalla**.

### 3.2 Selección de Lente `1x` vs `0.5x` (Gran Angular)
- Las tomas exteriores (`E01–E16`) usan lente principal **`1x` (`22–28 mm`)**.
- Las tomas interiores (`I1, I2, I4, I5, I6, I8`) usan **`0.5x` (`16–20 mm`)**.
- En Android Chrome y iOS Safari moderno, lista las cámaras traseras con `navigator.mediaDevices.enumerateDevices()` buscando etiquetas como `"ultra wide"`, `"0.5"`, `"wide"`, `"back"` y ofrece un botón rápido **`[0.5x] [1x]`** en el visor.
- Si un celular no expone el lente `0.5x` al navegador, muestra un aviso discreto: *"Si tu navegador no activa 0.5x, retrocede 2–3 pasos para encajar las columnas"* y usa el slider de opacidad para alinear visualmente.

### 3.3 Permisos y Normalización Unificada de Brújula + Giroscopio (iOS vs Android)
El error más común entre iPhone y Android es que **iOS usa `webkitCompassHeading`** y requiere un permiso explícito tras clic del usuario, mientras **Android usa `deviceorientationabsolute`** con `heading = (360 - alpha) % 360`. Usa este bloque unificado:

```ts
export async function requestMotionPermissions(): Promise<boolean> {
  const D = DeviceOrientationEvent as unknown as {
    requestPermission?: () => Promise<"granted" | "denied">;
  };
  if (typeof D?.requestPermission === "function") {
    // Obligatorio llamarlo dentro de un onClick del usuario en iPhone (iOS 13+)
    const res = await D.requestPermission();
    return res === "granted";
  }
  return true; // Android / Desktop
}

export function normalizeOrientationLandscape(ev: DeviceOrientationEvent) {
  const anyEv = ev as DeviceOrientationEvent & { webkitCompassHeading?: number };
  // 1. Rumbo magnético (0° = Norte, 90° = Este, 180° = Sur, 270° = Oeste)
  let heading: number | null = null;
  if (typeof anyEv.webkitCompassHeading === "number" && !Number.isNaN(anyEv.webkitCompassHeading)) {
    heading = anyEv.webkitCompassHeading;
  } else if (typeof ev.alpha === "number") {
    heading = (360 - ev.alpha) % 360;
  }

  // 2. Ángulo de rotación de pantalla (90° = landscape-primary, 270°/-90° = landscape-secondary)
  const screenAngle = (window.screen?.orientation?.angle ?? (window as any).orientation ?? 90) % 360;
  const beta = ev.beta ?? 0;   // inclinación frente/atrás en portrait
  const gamma = ev.gamma ?? 0; // inclinación izquierda/derecha en portrait

  // En horizontal (landscape):
  // pitch = inclinación arriba (+) / abajo (-) respecto al horizonte (0° = horizontal)
  // roll  = caída lateral del horizonte (0° = nivelado)
  let pitch = 0;
  let roll = 0;
  if (screenAngle === 90) {
    pitch = gamma < 0 ? -(90 + gamma) : 90 - gamma;
    roll = beta;
  } else if (screenAngle === 270 || screenAngle === -90) {
    pitch = gamma > 0 ? -(90 - gamma) : 90 + gamma;
    roll = -beta;
  } else {
    // Portrait fallback
    pitch = beta - 90;
    roll = gamma;
  }

  return {
    heading: heading !== null ? (heading + 360) % 360 : null,
    pitch,
    roll,
  };
}
```
> **Consejo práctico:** En Android escucha primero `window.addEventListener("deviceorientationabsolute", handler)` y, si no emite en 1 segundo, cae a `"deviceorientation"`. Aplica un filtro suavizado exponencial (`smoothed = 0.8 * prev + 0.2 * current`) para que las flechas del HUD no vibren.

### 3.4 Lógica de Posicionamiento: GPS (Exterior) vs. Mapa de Planta (Interior)
- **Calibración única del templo:** Al iniciar un proyecto, si `manifest.coordinate_system.gps_calibration_required.origin_lat === null`, ofrece un modal rápido con dos opciones:
  1. **Pegar pin de Google Maps** de la esquina de la torre `(0, 0)` + rumbo del eje central (`churchNorthBearingDeg`), o
  2. **Calibrar en sitio en 5 segundos:** el usuario se para en la puerta principal mirando hacia el altar y pulsa *"Calibrar origen aquí"* (la app guarda su GPS actual restando el offset de `E2` y fija `churchNorthBearingDeg = headingActual`).
- **Exteriores (`shot.guidance.use_gps === true`):** Convierte `position_local_m` a `(lat, lng)` con `localMetersToGps()` (ver `SPEC_WEBAPP_CAPTURA_IGLESIA.md`), muestra distancia en metros y flecha de dirección hasta entrar al radio (`3.5–5.0 m`). Siempre incluir botón **"Ya estoy aquí — Abrir cámara"** por si el GPS urbano tiene error de 5–10 m.
- **Interiores (`shot.guidance.use_gps === false`):** Ignora el GPS (bajo techo rebota) y muestra el punto exacto sobre `Mapa_Tomas_Exterior.png y Mapa_Tomas_Interior.png` + texto de ubicación; al pulsar **"Abrir cámara"**, guía al usuario únicamente con **Overlay AR + Brújula/Giroscopio + Encaje de Bordes**.

### 3.5 Motor de Overlay Transparente + Porcentaje de Encaje + Disparo
Sobre el `<video>` en vivo (`4:3`), renderiza:
1. **Capa Overlay (conmutable):**
   - **Modo Bordes AR (defecto):** `overlays/<ID>_overlay.png` (fondo 100% transparente con líneas neón de columnas, arcos, torre, frontón y círculos rojos en `landmarks_2d`).
   - **Modo Fantasma 3D:** `renders/<ID>.jpg` con opacidad configurable (`20%–70%`, defecto `45%`).
   - **Modo Mixto:** ambos combinados (`renders` al `25%` + `overlay` al `85%`).
2. **Cálculo en tiempo real del `% de encaje` (cada `80–100 ms` en Canvas oculto `240×180`):**
   - Aplica Sobel en escala de grises al frame vivo `4:3`, dilata los bordes ±2 px y mide qué porcentaje de píxeles activos de `overlays/<ID>_edgemask_240x180.png` coinciden con los bordes de la cámara (`edgeMatchPct`).
   - Combina `totalScore = 0.65 * edgeMatchPct + 0.35 * orientationPct` (si los sensores están calibrados; si no, `totalScore = edgeMatchPct`).
3. **Condición de Auto-Captura (con interruptor ON/OFF y botón manual siempre activo):**
   - Cuando `totalScore >= shot.guidance.min_alignment_score_pct` **y** `|roll| <= 4°` de manera continua durante **`650 ms`**, dispara automáticamente la foto a resolución completa del `<video>`, emite vibración corta (`navigator.vibrate?.(80)`) y abre la pantalla de verificación *antes/después* con slider comparador.

---

## 4. Exportación Final para Devolver las Fotos al Modelo 3D (Blender)

> **IMPORTANTE:** Para que Blender y el agente reconozcan cada imagen automáticamente con solo subir el ZIP resultante, implementa exactamente el contrato detallado en **[`CONTRATO_RETORNO_BLENDER.md`](CONTRATO_RETORNO_BLENDER.md)** (incluido en la raíz de este ZIP).

Resumen obligatorio del ZIP de retorno **`capturas_iglesia_retorno.zip`**:
- **Rutas y renombrado estricto** (nunca `IMG_XXXX.jpg`):
  - Exteriores: `photos/exterior/<ID>__Cam_Foto_<ID>__<SCORE>pct.jpg` (ej. `E01__Cam_Foto_E01__89pct.jpg`)
  - Interiores: `photos/interior/<ID>__Cam_Foto_<ID>__<SCORE>pct.jpg` (ej. `I05__Cam_Foto_I05__84pct.jpg`)
  - Extras libres de detalle (tallas, retablo, piso, vitral): `photos/extras/X<NN>__<etiqueta>__<nearest_shot_id>.jpg`
- **`capture_index.json`:** índice maestro con calibración GPS, `blender_camera_name`, `is_best_take`, resolución `4:3`, métricas de encaje (`edge_match_pct`, `delta_yaw_deg`, `delta_pitch_deg`, `roll_deg`), pose medida, etiquetas semánticas y notas.
- **`spatial_vectors.jsonl`:** 1 línea JSON por foto con el vector espacial de 12 dimensiones `pose_vector_12d` (`[x, y, z, yaw, pitch, roll, hfov, vfov, dist, score, dYaw, dPitch]`) + `semantic_text` listo para indexación vectorial/RAG y vinculación automática en Blender.
- **Referencias visuales del HUD:** revisa la carpeta `mockups/` dentro de este ZIP (`Mockup_Captura_01_Alineando.png`, `Mockup_Captura_02_Encajado.png`, `Mockup_Captura_03_Interior.png`) para ver el diseño objetivo exacto del visor en celular.
