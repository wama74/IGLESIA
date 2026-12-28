# Diagnóstico Fase 1 (59 Tomas) y Plan de Captura Fase 2 Hiperrealismo (24 Tomas: H01–H24)

## 1. Diagnóstico de la Captura Fase 1 (`capturas_iglesia_retorno`)
- **Total recibido:** 59 de 60 tomas (`I22` del coro alto quedó faltante).
- **Puntaje promedio de encaje:** 47.0% (26 tomas por debajo del 35% de encaje geométrico).
- **Tomas exteriores desviadas / obstruidas:**
  - `E01` (45%, pitch -80.7°): fotografió el piso de la acera en lugar de la fachada frontal.
  - `E12` (45%): fotografió el Hotel Ciudad de Piñas frente a la iglesia en vez de la fachada Norte.
  - `E13` (17%): ábside Este obstruido parcialmente por árbol y cerramiento metálico.
- **Obstrucciones estacionales navideñas en presbiterio:**
  - El Nacimiento/Belén cubrió totalmente el frontal del Altar Mayor (`I29`, `I06`).
  - Los árboles de Navidad y guirnaldas taparon los flancos bajos del Retablo Mayor y el ingreso de las capillas laterales (`I05`, `I07`, `I08`, `I25`, `I28`).
- **Vacíos patrimoniales clave para llevar el modelo a hiperrealismo fotogramétrico:**
  - Acercamientos ortogonales PBR para mapas de normales/rugosidad (tallas del Vía Crucis, veta de madera caoba, mármol diagonal sin alfombra, puerta forjada cerrada).
  - Detalles finos del Retablo Mayor (arcos lobulados, frondas, brocado, baldaquín), Ambón (púlpito), Pila Bautismal con agua, mural celeste del ábside de la Capilla Este, los 2 vitrales del costado Este y los 2 vitrales restantes de los 7 Sacramentos en el muro Oeste.

## 2. Cómo usar este Paquete Fase 2 en tu Web App de Captura
1. Carga `iglesia_capture_pack_fase2_hiperrealismo.zip` directamente en tu módulo de captura (mismo `schema_version: 1.2.0` y mismas rutas `manifest.json`, `renders/*.jpg`, `overlays/*_overlay.png`, `overlays/*_edgemask_240x180.png`).
2. La calibración GPS de la Iglesia Matriz de Piñas ya viene pre-cargada en `manifest.json`.
3. Al exportar el ZIP de retorno, compárteme la ruta para inyectar automáticamente las texturas 4K, mapas normales y geometría fina en Blender 5.2.
