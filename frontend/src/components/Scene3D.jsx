import { useEffect, useRef } from "react";

import * as THREE from "three";

import { OrbitControls } from
  "three/addons/controls/OrbitControls.js";

function Scene3D() {
  const containerRef = useRef(null);

  useEffect(() => {
    const container = containerRef.current;

    // 1. Create the scene
    const scene = new THREE.Scene();

    scene.background = new THREE.Color(0xdce9ef);

    // 2. Create the camera
    const camera = new THREE.PerspectiveCamera(
      50,
      container.clientWidth / container.clientHeight,
      0.1,
      2000
    );

    camera.position.set(130, 120, 150);

    // 3. Create the renderer
    const renderer = new THREE.WebGLRenderer({
      antialias: true
    });

    renderer.setSize(
      container.clientWidth,
      container.clientHeight
    );

    renderer.setPixelRatio(
      Math.min(window.devicePixelRatio, 2)
    );

    container.appendChild(renderer.domElement);

    // 4. Create ground
    const groundGeometry =
      new THREE.PlaneGeometry(200, 200);

    const groundMaterial =
      new THREE.MeshStandardMaterial({
        color: 0x91b79a
      });

    const ground = new THREE.Mesh(
      groundGeometry,
      groundMaterial
    );

    ground.rotation.x = -Math.PI / 2;

    scene.add(ground);

    // 5. Create measurement grid
    const grid = new THREE.GridHelper(
      200,
      20,
      0x456b61,
      0x719783
    );

    grid.position.y = 0.02;

    scene.add(grid);

    // 6. Ambient lighting
    const ambientLight =
      new THREE.AmbientLight(0xffffff, 1.2);

    scene.add(ambientLight);

    // 7. Directional lighting
    const sunlight =
      new THREE.DirectionalLight(0xffffff, 2);

    sunlight.position.set(80, 150, 60);

    scene.add(sunlight);

    // 8. Camera controls
    const controls = new OrbitControls(
      camera,
      renderer.domElement
    );

    controls.enableDamping = true;
    controls.dampingFactor = 0.08;

    controls.minDistance = 20;
    controls.maxDistance = 500;

    controls.maxPolarAngle =
      Math.PI / 2 - 0.05;

    controls.target.set(0, 0, 0);

    controls.update();

    // 9. Rendering loop
    function animate() {
      controls.update();

      renderer.render(scene, camera);
    }

    renderer.setAnimationLoop(animate);

    // 10. Handle browser resizing
    function handleResize() {
      const width = container.clientWidth;
      const height = container.clientHeight;

      if (!width || !height) return;

      camera.aspect = width / height;

      camera.updateProjectionMatrix();

      renderer.setSize(width, height);
    }

    window.addEventListener(
      "resize",
      handleResize
    );

    // 11. Release resources
    return () => {
      renderer.setAnimationLoop(null);

      window.removeEventListener(
        "resize",
        handleResize
      );

      controls.dispose();

      groundGeometry.dispose();
      groundMaterial.dispose();

      grid.dispose();

      renderer.dispose();

      renderer.domElement.remove();
    };
  }, []);

  return (
    <div
      ref={containerRef}
      className="scene-container"
    />
  );
}

export default Scene3D;