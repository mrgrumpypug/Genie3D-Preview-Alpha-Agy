import * as THREE from 'three';

/** Inspect the loaded asset, rather than the settings used by its last job. */
export function hasModelAppearance(root: THREE.Object3D) {
  let available = false;
  root.traverse(object => {
    if (!(object instanceof THREE.Mesh)) return;
    for (const material of Array.isArray(object.material) ? object.material : [object.material]) {
      const standard = material as THREE.MeshStandardMaterial;
      if (standard.map || standard.normalMap || standard.roughnessMap || standard.metalnessMap
        || (standard.vertexColors && object.geometry.getAttribute('color'))
        || material.name.startsWith('Mat_')) available = true;
    }
  });
  return available;
}
