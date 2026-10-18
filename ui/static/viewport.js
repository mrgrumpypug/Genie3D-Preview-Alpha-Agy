import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';

// Normalizes LDraw part IDs (lowercased, .dat stripped) to align BOM indices with WebGL meshes
export function normalizePartId(id) {
    if (!id) return '';
    return String(id).toLowerCase().replace(/\.dat$/i, '').trim();
}

// 1. Initialize Renderer for High-Resolution Physical Materials
const container = document.getElementById('canvas-container') || document.body;
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(window.innerWidth, window.innerHeight);
if ('outputColorSpace' in renderer) {
    renderer.outputColorSpace = THREE.SRGBColorSpace || 'srgb';
} else if ('outputEncoding' in renderer) {
    renderer.outputEncoding = THREE.sRGBEncoding;
}
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.alphaToCoverage = false; // Disabled over-aggressive transparency depth pass sorting settings

if (document.getElementById('canvas-container')) {
    document.getElementById('canvas-container').appendChild(renderer.domElement);
} else {
    document.body.appendChild(renderer.domElement);
}

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x181818);

// 2. Camera and OrbitControls
const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 2000);
camera.position.set(1.5, 1.2, 1.8);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.05;
controls.target.set(0, 0.2, 0);

// 3. Post-Processing HDR/Bloom Pipeline Setup (LEGO Shimmer Highlight)
const clock = new THREE.Clock();
const renderScene = new RenderPass(scene, camera);

// bloomPass settings: Vector2 resolution, strength, radius, threshold
const bloomPass = new UnrealBloomPass(
    new THREE.Vector2(window.innerWidth, window.innerHeight),
    2.0,  // Strength of the glow
    0.5,  // Radius of the glow
    2.0   // Threshold (adjusted to 2.0 to block background reflections and allow continuous selection bloom)
);

const renderTarget = new THREE.WebGLRenderTarget(
    window.innerWidth,
    window.innerHeight,
    {
        type: THREE.HalfFloatType,
        format: THREE.RGBAFormat,
        minFilter: THREE.LinearFilter,
        magFilter: THREE.LinearFilter
    }
);
let composer = new EffectComposer(renderer, renderTarget);
composer.addPass(renderScene);
composer.addPass(bloomPass);

// Grid Helper
const gridHelper = new THREE.GridHelper(10, 40, 0xff9900, 0x333333);
scene.add(gridHelper);

// 3. Studio Illumination
const ambientLight = new THREE.AmbientLight(0xffffff, 0.4);
scene.add(ambientLight);

const keyLight = new THREE.DirectionalLight(0xffffff, 1.0);
keyLight.position.set(15, 25, 15);
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0xffffff, 0.5);
fillLight.position.set(-15, 10, -15);
scene.add(fillLight);

const rimLight = new THREE.DirectionalLight(0xffd59e, 0.4);
rimLight.position.set(0, -10, 20);
scene.add(rimLight);

const gltfLoader = new GLTFLoader();
let activeBricksGroup = new THREE.Group();
scene.add(activeBricksGroup);

const geometryCache = new Map();
let currentBomData = null;

// Model Loader with Instanced Physical Materials & Exploded View Base Tracking
export async function loadInstancedLDrawModel(modelName) {
    if (!modelName) return;

    // VRAM protection: dispose composer targets and recreate it
    if (composer) {
        if (typeof composer.dispose === 'function') {
            composer.dispose();
        } else {
            if (composer.renderTarget1) composer.renderTarget1.dispose();
            if (composer.renderTarget2) composer.renderTarget2.dispose();
        }
        const renderTarget = new THREE.WebGLRenderTarget(
            window.innerWidth,
            window.innerHeight,
            {
                type: THREE.HalfFloatType,
                format: THREE.RGBAFormat,
                minFilter: THREE.LinearFilter,
                magFilter: THREE.LinearFilter
            }
        );
        composer = new EffectComposer(renderer, renderTarget);
        composer.addPass(renderScene);
        composer.addPass(bloomPass);
    }

    const slider = document.getElementById('explode-slider');
    const label = document.getElementById('explode-val');
    if (slider) slider.value = 0.0;
    if (label) label.innerText = '0.00x';

    scene.remove(activeBricksGroup);
    activeBricksGroup = new THREE.Group();
    scene.add(activeBricksGroup);

    const response = await fetch(`/api/models/${encodeURIComponent(modelName)}`);
    const payload = await response.json(); 
    const partGroups = payload.instances || (Array.isArray(payload) ? payload : []);

    let totalBricksCount = 0;
    let snotBricksCount = 0;
    let transBricksCount = 0;

    const dummyMatrix = new THREE.Matrix4();
    const dummyColor = new THREE.Color();
    const fallbackGeo = new THREE.BoxGeometry(0.08, 0.096, 0.08); 

    const groupPromises = partGroups.map((group) => {
        const rawInstances = group.instances || (group.matrices ? group.matrices.map((m, idx) => ({ 
            matrix: m, 
            hex_color: (group.colors && group.colors[idx]) || (group.is_snot ? '#00FFAA' : '#FF9900'), 
            is_snot: group.is_snot, 
            is_transparent: group.is_transparent 
        })) : []);
        
        if (rawInstances.length === 0) return Promise.resolve();

        totalBricksCount += rawInstances.length;
        const isTransparent = Boolean(group.is_transparent);
        if (isTransparent) transBricksCount += rawInstances.length;
        
        const partId = normalizePartId(group.part_id || 'unknown');
        const partFileName = `${partId}.glb`;
        const brickGlbUrl = `/ldraw_meshes/${partFileName}`;

        let groupMaterial;
        if (isTransparent) {
            groupMaterial = new THREE.MeshPhysicalMaterial({
                transparent: true,
                transmission: 0.9,
                opacity: 1.0,
                ior: 1.5,
                roughness: 0.1,
                metalness: 0.0,
                side: THREE.DoubleSide,
                depthWrite: false, // Prevents occluding other transparent parts
                depthTest: true,
                flatShading: true,
                emissive: new THREE.Color(0x000001) // Initialize with non-zero emissive to compile shader with USE_EMISSIVE support
            });
        } else {
            groupMaterial = new THREE.MeshPhysicalMaterial({
                roughness: 0.2,
                metalness: 0.0,
                clearcoat: 0.1,
                clearcoatRoughness: 0.1,
                side: THREE.DoubleSide,
                depthTest: true,
                depthWrite: true,
                polygonOffset: true,
                polygonOffsetFactor: -1, // Pulls geometry slightly closer to camera to prevent Z-fighting
                polygonOffsetUnits: -1,
                flatShading: true,
                emissive: new THREE.Color(0x000001) // Initialize with non-zero emissive to compile shader with USE_EMISSIVE support
            });
        }

        return new Promise((resolve) => {
            if (geometryCache.has(partId)) {
                return resolve(geometryCache.get(partId));
            }
            gltfLoader.load(
                brickGlbUrl,
                (gltf) => {
                    let baseGeo = null;
                    gltf.scene.traverse((child) => { 
                        if (child.isMesh && !baseGeo) baseGeo = child.geometry.clone(); 
                    });
                    
                    if (baseGeo) {
                        baseGeo.computeVertexNormals();
                        geometryCache.set(partId, baseGeo);
                        resolve(baseGeo);
                    } else {
                        resolve(fallbackGeo);
                    }
                },
                undefined,
                (error) => {
                    console.warn(`[Asset Warning] Missing ${partFileName}. Using fallback geometry.`);
                    resolve(fallbackGeo);
                }
            );
        }).then((resolvedGeo) => {
            const mesh = new THREE.InstancedMesh(resolvedGeo, groupMaterial, rawInstances.length);
            mesh.frustumCulled = false;
            mesh.renderOrder = isTransparent ? 1 : 0;
            mesh.userData.partId = partId;

            mesh.userData.baseMatrices = [];

            rawInstances.forEach((inst, index) => {
                const matrixArray = inst.matrix || inst;
                const isSnot = inst.is_snot ?? group.is_snot ?? false;
                if (isSnot) snotBricksCount++;

                dummyMatrix.fromArray(matrixArray);
                mesh.setMatrixAt(index, dummyMatrix);
                mesh.userData.baseMatrices.push(dummyMatrix.clone());

                const hexVal = inst.hex_color || group.hex_color || (isSnot ? '#00FFAA' : '#FF9900');
                dummyColor.set(hexVal);
                if (dummyColor.convertSRGBToLinear) {
                    dummyColor.convertSRGBToLinear();
                }
                mesh.setColorAt(index, dummyColor);
            });

            mesh.instanceMatrix.needsUpdate = true;
            if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;

            activeBricksGroup.add(mesh);
        });
    });

    await Promise.all(groupPromises);

    // AUTO-GROUNDING & AUTO-CENTERING
    const box = new THREE.Box3();
    const tempBox = new THREE.Box3();
    const tempMatrix = new THREE.Matrix4();

    activeBricksGroup.children.forEach(mesh => {
        if (mesh.isInstancedMesh && mesh.geometry) {
            if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
            for (let i = 0; i < mesh.count; i++) {
                mesh.getMatrixAt(i, tempMatrix);
                tempBox.copy(mesh.geometry.boundingBox).applyMatrix4(tempMatrix);
                box.union(tempBox);
            }
        }
    });

    if (!box.isEmpty()) {
        const minY = box.min.y;
        const centerX = (box.min.x + box.max.x) / 2.0;
        const centerZ = (box.min.z + box.max.z) / 2.0;

        activeBricksGroup.position.set(-centerX, -minY, -centerZ);

        const center = new THREE.Vector3();
        box.getCenter(center);
        activeBricksGroup.userData.center = center;

        const height = box.max.y - box.min.y;
        controls.target.set(0, height / 2.0, 0);
        controls.update();
    }

    const brickLabel = document.getElementById('total-bricks');
    const snotLabel = document.getElementById('snot-count');
    const transLabel = document.getElementById('trans-count');
    if (brickLabel) brickLabel.innerText = totalBricksCount;
    if (snotLabel) snotLabel.innerText = snotBricksCount;
    if (transLabel) transLabel.innerText = transBricksCount;

    renderer.render(scene, camera);
}

// Exploded View Math: P_exploded = P_base + (P_base - C) * factor
export function updateExplodedView(factor) {
    const center = (activeBricksGroup.userData && activeBricksGroup.userData.center) ? activeBricksGroup.userData.center : new THREE.Vector3(0, 0.2, 0);
    const tempMatrix = new THREE.Matrix4();
    const pos = new THREE.Vector3();
    const rot = new THREE.Quaternion();
    const scale = new THREE.Vector3();

    activeBricksGroup.children.forEach(mesh => {
        if (mesh.isInstancedMesh && mesh.userData.baseMatrices) {
            mesh.userData.baseMatrices.forEach((baseMat, index) => {
                baseMat.decompose(pos, rot, scale);
                
                const disp = pos.clone().sub(center);
                const explodedPos = pos.clone().addScaledVector(disp, factor);

                tempMatrix.compose(explodedPos, rot, scale);
                mesh.setMatrixAt(index, tempMatrix);
            });
            mesh.instanceMatrix.needsUpdate = true;
        }
    });
    renderer.render(scene, camera);
}

// Animation Loop
function animate() {
    requestAnimationFrame(animate);
    controls.update();

    const elapsedTime = clock.getElapsedTime();

    // Modulate emissive intensity for a calm, breathing glow effect on highlighted parts
    activeBricksGroup.traverse((child) => {
        if (child.isInstancedMesh && child.userData.isHighlighted) {
            if (child.material && child.material.emissive) {
                // Smooth breathing pulse between 4.0 (soft glow) and 8.0 (stronger bloom) at ~0.24Hz
                // Kept strictly above 2.0 threshold to prevent hard pop-off flashing.
                child.material.emissiveIntensity = 6.0 + Math.sin(elapsedTime * 1.5) * 2.0;
            }
        }
    });

    if (composer) {
        composer.render();
    } else {
        renderer.render(scene, camera);
    }
}
animate();

window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
    if (composer) {
        composer.setSize(window.innerWidth, window.innerHeight);
    }
});

// 3D Scene Highlight Pipeline & Camera Focusing
let highlightedPartId = null;

export function highlightPart(selectedPartId, forceOn = false) {
    const normSelectedId = normalizePartId(selectedPartId);
    // 1. Reset any previously highlighted parts
    activeBricksGroup.traverse((child) => {
        if (child.isInstancedMesh) {
            child.userData.isHighlighted = false;
            if (child.material && child.material.emissive) {
                child.material.emissive.setHex(0x000001); // Reset to base minimal emissive state
                child.material.emissiveIntensity = 1.0;
                if (child.material.color) {
                    child.material.color.setHex(0xffffff); // Restore full diffuse base color
                }
                // Restore original material properties if they were stored
                if (typeof child.userData.originalRoughness !== 'undefined') {
                    child.material.roughness = child.userData.originalRoughness;
                    child.material.metalness = child.userData.originalMetalness;
                    child.material.clearcoat = child.userData.originalClearcoat;
                    child.material.clearcoatRoughness = child.userData.originalClearcoatRoughness;
                }
                child.material.toneMapped = true; // Re-enable tone mapping
                child.material.needsUpdate = true; // Force shader recompilation
            }
        }
    });

    if (!forceOn && normalizePartId(highlightedPartId) === normSelectedId) {
        highlightedPartId = null;
        if (composer) {
            composer.render();
        } else {
            renderer.render(scene, camera);
        }
        return;
    }

    highlightedPartId = normSelectedId;

    // 2. Search scene graph for meshes matching userData.partId
    let targetMeshes = [];
    activeBricksGroup.traverse((child) => {
        if (child.isInstancedMesh && normalizePartId(child.userData.partId) === normSelectedId) {
            targetMeshes.push(child);
        }
    });

    if (targetMeshes.length === 0) return;

    // 3. Apply temporary emissive color
    targetMeshes.forEach(mesh => {
        if (mesh.material && mesh.material.emissive) {
            // Store original material properties if not already stored
            if (typeof mesh.userData.originalRoughness === 'undefined') {
                mesh.userData.originalRoughness = mesh.material.roughness;
                mesh.userData.originalMetalness = mesh.material.metalness;
                mesh.userData.originalClearcoat = mesh.material.clearcoat || 0;
                mesh.userData.originalClearcoatRoughness = mesh.material.clearcoatRoughness || 0;
            }

            mesh.material.emissive.setHex(0x00FFFF); // Electric Cyan selection glow (LEGO style)
            mesh.material.emissiveIntensity = 6.0; // Initialized to mid-point of breathing range [4.0, 8.0] over 2.0 threshold
            if (mesh.material.color) {
                mesh.material.color.setHex(0x000000); // Black out diffuse to prevent color washout
            }
            mesh.material.roughness = 1.0; // Disable specular highlights
            mesh.material.metalness = 0.0;
            mesh.material.clearcoat = 0.0; // Disable clearcoat reflections
            mesh.material.clearcoatRoughness = 1.0;
            mesh.material.toneMapped = false; // Disable tone mapping to preserve HDR intensity for bloom
            mesh.material.needsUpdate = true; // Force shader recompilation
            mesh.userData.isHighlighted = true;
        }
    });

    // 4. Smoothly pan/zoom the camera to center the highlighted part
    const box = new THREE.Box3();
    const tempBox = new THREE.Box3();
    const tempMatrix = new THREE.Matrix4();

    targetMeshes.forEach(mesh => {
        if (mesh.geometry) {
            if (!mesh.geometry.boundingBox) mesh.geometry.computeBoundingBox();
            for (let i = 0; i < mesh.count; i++) {
                mesh.getMatrixAt(i, tempMatrix);
                tempBox.copy(mesh.geometry.boundingBox).applyMatrix4(tempMatrix);
                box.union(tempBox);
            }
        }
    });

    if (!box.isEmpty()) {
        const center = new THREE.Vector3();
        box.getCenter(center);
        
        // Add the group offset to get world position
        center.add(activeBricksGroup.position);

        const startTarget = controls.target.clone();
        const endTarget = center.clone();

        const duration = 600; // ms
        const startTime = performance.now();

        function animateCamera(now) {
            const elapsed = now - startTime;
            const progress = Math.min(elapsed / duration, 1.0);
            
            // Ease-in-out cubic
            const ease = progress < 0.5 
                ? 4 * progress * progress * progress 
                : 1 - Math.pow(-2 * progress + 2, 3) / 2;

            controls.target.lerpVectors(startTarget, endTarget, ease);
            controls.update();

            if (progress < 1.0) {
                requestAnimationFrame(animateCamera);
            }
        }
        requestAnimationFrame(animateCamera);
    } else {
        renderer.render(scene, camera);
    }
}

// 4. Raycaster & Bidirectional BOM Interaction Setup
const raycaster = new THREE.Raycaster();
const mouse = new THREE.Vector2();
let isDragging = false;
let startX = 0;
let startY = 0;

renderer.domElement.addEventListener('mousedown', (event) => {
    isDragging = false;
    startX = event.clientX;
    startY = event.clientY;
});

renderer.domElement.addEventListener('mouseup', (event) => {
    const deltaX = Math.abs(event.clientX - startX);
    const deltaY = Math.abs(event.clientY - startY);
    if (deltaX > 3 || deltaY > 3) {
        isDragging = true;
    }
});

renderer.domElement.addEventListener('click', (event) => {
    if (isDragging) return; // Skip clicks if orbiting/dragging camera

    const rect = renderer.domElement.getBoundingClientRect();
    mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
    mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

    raycaster.setFromCamera(mouse, camera);

    const intersects = raycaster.intersectObjects(activeBricksGroup.children, true);
    if (intersects.length > 0) {
        const hitObject = intersects[0].object;
        if (hitObject.isInstancedMesh && hitObject.userData.partId) {
            const partId = normalizePartId(hitObject.userData.partId);

            // Toggle or highlight in the 3D scene
            highlightPart(partId);

            // Sync state to BOM UI components
            const bomModal = document.getElementById('bom-modal');
            if (normalizePartId(highlightedPartId) === partId) {
                if (bomModal && !bomModal.classList.contains('open')) {
                    bomModal.classList.add('open');
                }

                document.querySelectorAll('.bom-item').forEach(el => {
                    el.classList.remove('active-sparkle-border');
                });

                const domElement = document.getElementById(`bom-item-${partId}`);
                if (domElement) {
                    domElement.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    domElement.classList.add('active-sparkle-border');
                }
            } else {
                document.querySelectorAll('.bom-item').forEach(el => {
                    el.classList.remove('active-sparkle-border');
                });
            }
        }
    }
});

if (typeof window !== 'undefined') {
    window.loadInstancedLDrawModel = loadInstancedLDrawModel;
    window.updateExplodedView = updateExplodedView;
    window.highlightPart = highlightPart;
    window.normalizePartId = normalizePartId;
}
