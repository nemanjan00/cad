/**
 * Orbit viewer for one STL at a time. build123d is Z-up and in mm: the part
 * stands on a 10 mm grid at z = 0, centred in X and Y. Renders on demand
 * (camera moves, resize, new model) instead of every frame.
 */
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { STLLoader } from "three/addons/loaders/STLLoader.js";

const MODEL_COLOR = 0x3b82c4;
const GRID_STEP = 10;
const VIEW_DIRECTION = new THREE.Vector3(1, -1.4, 0.9).normalize();
const FOV = 35;

export const createViewer = (container) => {
	const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
	const scene = new THREE.Scene();
	const camera = new THREE.PerspectiveCamera(FOV, 1, 0.1, 10000);
	const controls = new OrbitControls(camera, renderer.domElement);
	const loader = new STLLoader();
	const material = new THREE.MeshStandardMaterial({ color: MODEL_COLOR, metalness: 0.05, roughness: 0.55 });
	const sky = new THREE.HemisphereLight(0xffffff, 0x555555, 1.6);
	const key = new THREE.DirectionalLight(0xffffff, 1.4);
	const objects = { mesh: null, grid: null };
	let request = 0;

	const render = () => {
		renderer.render(scene, camera);
	};

	const resize = () => {
		const width = container.clientWidth;
		const height = container.clientHeight;

		if(width === 0 || height === 0) {
			return;
		}

		renderer.setSize(width, height, false);
		camera.aspect = width / height;
		camera.updateProjectionMatrix();
		render();
	};

	const clear = () => {
		["mesh", "grid"].forEach((name) => {
			if(objects[name]) {
				scene.remove(objects[name]);
				objects[name].geometry.dispose();
				objects[name] = null;
			}
		});
	};

	const frame = (size) => {
		const radius = size.length() / 2;
		const distance = radius / Math.sin(THREE.MathUtils.degToRad(FOV / 2)) * 1.05;
		const target = new THREE.Vector3(0, 0, size.z / 2);

		camera.near = distance / 100;
		camera.far = distance * 100;
		camera.position.copy(VIEW_DIRECTION).multiplyScalar(distance).add(target);
		camera.updateProjectionMatrix();
		controls.target.copy(target);
		controls.update();
	};

	const place = (geometry) => {
		geometry.computeBoundingBox();

		const box = geometry.boundingBox;
		const size = box.getSize(new THREE.Vector3());
		const span = Math.ceil(Math.max(size.x, size.y) * 1.6 / GRID_STEP) * GRID_STEP;
		const grid = new THREE.GridHelper(span, span / GRID_STEP, 0x888888, 0x888888);

		geometry.translate(-(box.min.x + box.max.x) / 2, -(box.min.y + box.max.y) / 2, -box.min.z);
		grid.rotation.x = Math.PI / 2;
		grid.material.transparent = true;
		grid.material.opacity = 0.35;

		clear();
		objects.mesh = new THREE.Mesh(geometry, material);
		objects.grid = grid;
		scene.add(objects.mesh, grid);
		frame(size);
		render();

		return size;
	};

	camera.up.set(0, 0, 1);
	sky.position.set(0, 0, 1);
	key.position.set(0.5, -0.3, 1);
	camera.add(key);
	scene.add(sky, camera);
	renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
	renderer.domElement.classList.add("block", "size-full", "touch-none");
	container.append(renderer.domElement);
	controls.addEventListener("change", render);

	const observer = new ResizeObserver(resize);

	observer.observe(container);

	return {
		/**
		 * Load an STL and frame it. Resolves with its size in mm, or null when
		 * another show() started before this one finished.
		 *
		 * @param {string} url
		 * @param {Function} [onProgress] (fraction 0..1) => void
		 * @returns {Promise<THREE.Vector3|null>}
		 */
		show: (url, onProgress) => {
			request += 1;

			const mine = request;

			return loader.loadAsync(url, (event) => {
				if(onProgress && event.lengthComputable) {
					onProgress(event.loaded / event.total);
				}
			}).then((geometry) => {
				if(mine !== request) {
					geometry.dispose();

					return null;
				}

				return place(geometry);
			});
		},

		dispose: () => {
			observer.disconnect();
			controls.dispose();
			clear();
			material.dispose();
			renderer.dispose();
		}
	};
};
