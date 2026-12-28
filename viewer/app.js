import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { DRACOLoader } from "three/addons/loaders/DRACOLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const container = document.getElementById("canvas-wrap");
const loaderScreen = document.getElementById("loader-screen");
const loaderStatus = document.getElementById("loader-status");
const progressBar = document.getElementById("progress-bar");
const progressPct = document.getElementById("progress-pct");
const modelStats = document.getElementById("model-stats");
const fallbackBox = document.getElementById("fallback-box");

// ---------------------------------------------------------------------------
// Curated Camera Presets (Three.js Y-up coords matching export_web_glb.py)
// Blender (X, Y, Z) shifted by (-10.5, -28.0, 0) -> Three.js (X, Z, -Y)
// ---------------------------------------------------------------------------
const CAMERA_PRESETS = {
  hero: {
    pos: new THREE.Vector3(-34, 11.5, 58),
    target: new THREE.Vector3(-2.0, 12.5, 6.0),
    fov: 42,
  },
  front: {
    pos: new THREE.Vector3(-2.5, 11.0, 66),
    target: new THREE.Vector3(-2.5, 14.5, 18.0),
    fov: 40,
  },
  tower: {
    pos: new THREE.Vector3(-23, 21.5, 44),
    target: new THREE.Vector3(-7.8, 20.5, 25.3),
    fov: 40,
  },
  dome: {
    pos: new THREE.Vector3(38, 25, -38),
    target: new THREE.Vector3(1.5, 10.5, -10.5),
    fov: 42,
  },
  aerial: {
    pos: new THREE.Vector3(-42, 46, 46),
    target: new THREE.Vector3(0.0, 5.5, 0.0),
    fov: 44,
  },
  nave: {
    pos: new THREE.Vector3(-0.9, 2.3, 16.5),
    target: new THREE.Vector3(-0.9, 4.0, -20.0),
    fov: 56,
  },
  altar: {
    pos: new THREE.Vector3(-0.9, 2.2, -8.0),
    target: new THREE.Vector3(-0.9, 5.0, -24.5),
    fov: 50,
  },
};

// Lighting Presets: Day (Andean blue sky), Sunset (Golden hour), Night (Architectural uplight)
const LIGHT_MODES = [
  {
    id: "day",
    icon: "☀️",
    label: "Día",
    skyTop: new THREE.Color("#1d5ba0"),
    skyHorizon: new THREE.Color("#b8d9f0"),
    fog: new THREE.Color("#9fc5e2"),
    sunColor: new THREE.Color("#fff7ea"),
    sunIntensity: 2.8,
    sunPos: new THREE.Vector3(-42, 54, 48),
    hemiSky: new THREE.Color("#bfe0ff"),
    hemiGround: new THREE.Color("#5b5349"),
    hemiIntensity: 1.05,
    interiorEnergy: 28,
    emissiveBoost: 0.45,
    exposure: 1.05,
  },
  {
    id: "sunset",
    icon: "🌇",
    label: "Tarde",
    skyTop: new THREE.Color("#2b3668"),
    skyHorizon: new THREE.Color("#f59e6c"),
    fog: new THREE.Color("#d98b68"),
    sunColor: new THREE.Color("#ffae66"),
    sunIntensity: 3.1,
    sunPos: new THREE.Vector3(-64, 18, 36),
    hemiSky: new THREE.Color("#ffd0a8"),
    hemiGround: new THREE.Color("#45353a"),
    hemiIntensity: 0.85,
    interiorEnergy: 65,
    emissiveBoost: 1.15,
    exposure: 1.0,
  },
  {
    id: "night",
    icon: "🌙",
    label: "Noche",
    skyTop: new THREE.Color("#070d1c"),
    skyHorizon: new THREE.Color("#14223d"),
    fog: new THREE.Color("#0e182e"),
    sunColor: new THREE.Color("#7aa7e8"),
    sunIntensity: 0.65,
    sunPos: new THREE.Vector3(30, 48, 42),
    hemiSky: new THREE.Color("#2c4673"),
    hemiGround: new THREE.Color("#181c26"),
    hemiIntensity: 0.55,
    interiorEnergy: 120,
    emissiveBoost: 2.6,
    exposure: 1.12,
  },
];

let renderer, scene, camera, controls;
let skyMat, sunLight, hemiLight;
const interiorLights = [];
const cutawayMeshes = [];
const emissiveMats = [];
let lightModeIdx = 0;
let isCutaway = false;
let isAutoOrbit = true;
let isPaused = false;
let cameraAnim = null;

function createSkyDome() {
  const geo = new THREE.SphereGeometry(260, 32, 20);
  skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: false,
    uniforms: {
      topColor: { value: LIGHT_MODES[0].skyTop.clone() },
      bottomColor: { value: LIGHT_MODES[0].skyHorizon.clone() },
      offset: { value: 18.0 },
      exponent: { value: 0.62 },
    },
    vertexShader: `
      varying vec3 vWorldPos;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform vec3 topColor;
      uniform vec3 bottomColor;
      uniform float offset;
      uniform float exponent;
      varying vec3 vWorldPos;
      void main() {
        float h = normalize(vWorldPos + vec3(0.0, offset, 0.0)).y;
        gl_FragColor = vec4(mix(bottomColor, topColor, max(pow(max(h, 0.0), exponent), 0.0)), 1.0);
      }
    `,
  });
  scene.add(new THREE.Mesh(geo, skyMat));
}

function applyLightMode(idx) {
  const m = LIGHT_MODES[idx];
  skyMat.uniforms.topColor.value.copy(m.skyTop);
  skyMat.uniforms.bottomColor.value.copy(m.skyHorizon);
  scene.fog.color.copy(m.fog);
  sunLight.color.copy(m.sunColor);
  sunLight.intensity = m.sunIntensity;
  sunLight.position.copy(m.sunPos);
  hemiLight.color.copy(m.hemiSky);
  hemiLight.groundColor.copy(m.hemiGround);
  hemiLight.intensity = m.hemiIntensity;
  renderer.toneMappingExposure = m.exposure;
  for (const pl of interiorLights) pl.intensity = m.interiorEnergy;
  for (const mat of emissiveMats) mat.emissiveIntensity = m.emissiveBoost;
  document.getElementById("light-icon").textContent = m.icon;
  document.getElementById("light-label").textContent = m.label;
}

function flyToPreset(key, duration = 1050) {
  const p = CAMERA_PRESETS[key];
  if (!p) return;
  cameraAnim = {
    startTime: performance.now(),
    duration,
    fromPos: camera.position.clone(),
    toPos: p.pos.clone(),
    fromTarget: controls.target.clone(),
    toTarget: p.target.clone(),
    fromFov: camera.fov,
    toFov: p.fov,
  };
  // Pause auto-orbit inside interior presets so it doesn't clip through walls
  if (key === "nave" || key === "altar") {
    setAutoOrbit(false);
  }
  document.querySelectorAll(".preset-chip").forEach((el) => {
    el.classList.toggle("active", el.dataset.preset === key);
  });
}

function setAutoOrbit(enabled) {
  isAutoOrbit = enabled;
  controls.autoRotate = enabled;
  document.getElementById("btn-orbit").classList.toggle("active", enabled);
}

function showToast(msg) {
  const t = document.getElementById("toast");
  t.textContent = msg;
  t.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => t.classList.add("hidden"), 2400);
}

function init() {
  try {
    renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: "high-performance",
    });
  } catch (err) {
    fallbackBox.classList.remove("hidden");
    loaderScreen.classList.add("hidden");
    return;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  container.appendChild(renderer.domElement);

  // WebGL context loss resilience
  renderer.domElement.addEventListener("webglcontextlost", (e) => {
    e.preventDefault();
    isPaused = true;
  });
  renderer.domElement.addEventListener("webglcontextrestored", () => {
    isPaused = false;
  });

  scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2("#9fc5e2", 0.0032);

  // Subtle neutral PMREM environment for glass/metal specular reflections
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.35;
  pmrem.dispose();

  createSkyDome();

  camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.25, 420);
  camera.position.copy(CAMERA_PRESETS.hero.pos);

  controls = new OrbitControls(camera, renderer.domElement);
  controls.target.copy(CAMERA_PRESETS.hero.target);
  controls.enableDamping = true;
  controls.dampingFactor = 0.065;
  controls.maxDistance = 135;
  controls.minDistance = 2.0;
  controls.maxPolarAngle = Math.PI * 0.54;
  controls.autoRotate = isAutoOrbit;
  controls.autoRotateSpeed = 0.55;
  controls.update();

  // Pause auto-orbit when user grabs the model
  controls.addEventListener("start", () => {
    cameraAnim = null;
    if (isAutoOrbit) setAutoOrbit(false);
  });

  // Lights
  hemiLight = new THREE.HemisphereLight("#bfe0ff", "#5b5349", 1.05);
  scene.add(hemiLight);

  sunLight = new THREE.DirectionalLight("#fff7ea", 2.8);
  sunLight.position.set(-42, 54, 48);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.set(2048, 2048);
  sunLight.shadow.camera.near = 10;
  sunLight.shadow.camera.far = 180;
  const d = 52;
  sunLight.shadow.camera.left = -d;
  sunLight.shadow.camera.right = d;
  sunLight.shadow.camera.top = d;
  sunLight.shadow.camera.bottom = -d;
  sunLight.shadow.bias = -0.0005;
  scene.add(sunLight);

  // Warm interior sanctuary & architectural uplights (visible in interior views + night mode!)
  const intCoords = [
    [-0.9, 8.2, 8.0],
    [-0.9, 8.2, -12.0],
    [-0.9, 7.5, -20.0],
    [13.0, 5.2, -12.3],
    [-7.8, 12.0, 25.3], // tower inner uplight
  ];
  for (const [x, y, z] of intCoords) {
    const pl = new THREE.PointLight("#ffd699", 28, 36, 1.4);
    pl.position.set(x, y, z);
    scene.add(pl);
    interiorLights.push(pl);
  }

  // Load Draco-compressed Church GLB
  const draco = new DRACOLoader();
  draco.setDecoderPath("https://cdn.jsdelivr.net/npm/three@0.170.0/examples/jsm/libs/draco/gltf/");
  const loader = new GLTFLoader();
  loader.setDRACOLoader(draco);

  loader.load(
    "assets/iglesia.glb",
    (gltf) => {
      const root = gltf.scene;
      let triCount = 0;
      let meshCount = 0;
      root.traverse((obj) => {
        if (obj.isMesh) {
          meshCount++;
          obj.castShadow = true;
          obj.receiveShadow = true;
          if (obj.geometry.index) {
            triCount += obj.geometry.index.count / 3;
          } else if (obj.geometry.attributes.position) {
            triCount += obj.geometry.attributes.position.count / 3;
          }
          if (obj.name.startsWith("Cutaway_")) {
            cutawayMeshes.push(obj);
          }
          const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
          for (const m of mats) {
            if (m && (m.name.includes("StainedGlass") || m.name.includes("Vitral") || m.name.includes("Clock") || m.name.includes("Niche_Glow"))) {
              emissiveMats.push(m);
            }
          }
        }
      });
      scene.add(root);
      applyLightMode(0);

      progressBar.style.width = "100%";
      progressPct.textContent = "100%";
      modelStats.textContent = `360° Interactivo · ${Math.round(triCount / 1000)}k triángulos`;
      setTimeout(() => loaderScreen.classList.add("hidden"), 280);
    },
    (xhr) => {
      if (xhr.total > 0) {
        const pct = Math.min(99, Math.round((xhr.loaded / xhr.total) * 100));
        progressBar.style.width = pct + "%";
        progressPct.textContent = pct + "%";
      } else {
        loaderStatus.textContent = "Descargando modelo 3D…";
      }
    },
    (err) => {
      console.error("Error cargando GLB:", err);
      loaderStatus.textContent = "Error al cargar el modelo 3D. Verifica la conexión.";
    }
  );

  // Wire UI Buttons
  document.querySelectorAll(".preset-chip").forEach((btn) => {
    btn.addEventListener("click", () => flyToPreset(btn.dataset.preset));
  });

  document.getElementById("btn-light").addEventListener("click", () => {
    lightModeIdx = (lightModeIdx + 1) % LIGHT_MODES.length;
    applyLightMode(lightModeIdx);
  });

  document.getElementById("btn-cutaway").addEventListener("click", (e) => {
    isCutaway = !isCutaway;
    for (const m of cutawayMeshes) m.visible = !isCutaway;
    e.currentTarget.classList.toggle("active", isCutaway);
    document.getElementById("cutaway-label").textContent = isCutaway ? "Abierto" : "Techo";
    if (isCutaway) {
      flyToPreset("aerial");
      showToast("Cubiertas abiertas — mira el interior desde arriba");
    }
  });

  document.getElementById("btn-orbit").addEventListener("click", () => {
    setAutoOrbit(!isAutoOrbit);
  });

  document.getElementById("btn-reset").addEventListener("click", () => {
    if (isCutaway) {
      isCutaway = false;
      for (const m of cutawayMeshes) m.visible = true;
      document.getElementById("btn-cutaway").classList.remove("active");
      document.getElementById("cutaway-label").textContent = "Techo";
    }
    flyToPreset("hero");
    setAutoOrbit(true);
  });

  document.getElementById("btn-share").addEventListener("click", async () => {
    const url = window.location.href;
    if (navigator.share) {
      try {
        await navigator.share({
          title: "Iglesia 3D — Visor Interactivo",
          text: "Mira el modelo 3D interactivo de la iglesia (gira y recorre el interior desde tu celular):",
          url,
        });
        return;
      } catch (_) { /* fallback to copy */ }
    }
    try {
      await navigator.clipboard.writeText(url);
      showToast("Enlace copiado — listo para enviar por WhatsApp");
    } catch (_) {
      showToast("Copia la URL de la barra del navegador");
    }
  });

  const helpModal = document.getElementById("help-modal");
  document.getElementById("btn-help").addEventListener("click", () => helpModal.classList.remove("hidden"));
  document.getElementById("btn-close-help").addEventListener("click", () => helpModal.classList.add("hidden"));
  helpModal.addEventListener("click", (e) => { if (e.target === helpModal) helpModal.classList.add("hidden"); });

  window.addEventListener("resize", () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
  });

  document.addEventListener("visibilitychange", () => {
    isPaused = document.hidden;
  });

  animate();
}

function animate() {
  requestAnimationFrame(animate);
  if (isPaused) return;

  if (cameraAnim) {
    const elapsed = performance.now() - cameraAnim.startTime;
    const raw = Math.min(1, elapsed / cameraAnim.duration);
    // Cubic ease-in-out
    const t = raw < 0.5 ? 4 * raw * raw * raw : 1 - Math.pow(-2 * raw + 2, 3) / 2;
    camera.position.lerpVectors(cameraAnim.fromPos, cameraAnim.toPos, t);
    controls.target.lerpVectors(cameraAnim.fromTarget, cameraAnim.toTarget, t);
    camera.fov = THREE.MathUtils.lerp(cameraAnim.fromFov, cameraAnim.toFov, t);
    camera.updateProjectionMatrix();
    if (raw >= 1) cameraAnim = null;
  }

  controls.update();
  renderer.render(scene, camera);
}

init();
