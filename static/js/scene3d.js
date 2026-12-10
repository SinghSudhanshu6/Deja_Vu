/* Déjà Vu - 3D background.
   A wireframe "memory core" with orbiting incident nodes. Nodes that sit close together
   link up (like similar cases), the whole scene turns red when the kill switch is on,
   and any button click sends a shockwave through it. Needs Three.js r128 (loaded in base.html). */
(function () {
  'use strict';
  var canvas = document.getElementById('bg3d');
  if (!canvas || typeof THREE === 'undefined') { document.documentElement.classList.add('no-webgl'); return; }

  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cfg = document.getElementById('scene-config');
  var openN = cfg ? parseInt(cfg.dataset.open || '0', 10) || 0 : 0;
  var rollbacks = cfg ? parseInt(cfg.dataset.rollbacks || '0', 10) || 0 : 0;
  var login = document.body.dataset.mode === 'login';
  var NODES = Math.max(14, Math.min(42, openN + 14));

  var renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas: canvas, antialias: true, alpha: true, powerPreference: 'low-power' });
  } catch (e) { document.documentElement.classList.add('no-webgl'); return; }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.75));

  var scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0x04080f, 0.04);
  var camera = new THREE.PerspectiveCamera(55, 1, 0.1, 200);
  camera.position.set(0, 0, 15);

  var ICE = 0x5cf2ff, MAG = 0xff4fd8, AMB = 0xffb020, RED = 0xff4d6a;
  var tinted = [];
  function mat(color, opts) {
    var m = new THREE.MeshBasicMaterial(Object.assign({ color: color, transparent: true }, opts || {}));
    m.userData.base = new THREE.Color(color); tinted.push(m); return m;
  }
  function lineMat(color, opacity) {
    var m = new THREE.LineBasicMaterial({ color: color, transparent: true, opacity: opacity });
    m.userData.base = new THREE.Color(color); tinted.push(m); return m;
  }

  /* ---- core ---- */
  var world = new THREE.Group(); scene.add(world);
  var core = new THREE.Group(); world.add(core);
  var shell = new THREE.Mesh(new THREE.IcosahedronGeometry(2.3, 1), mat(ICE, { wireframe: true, opacity: 0.5 }));
  var inner = new THREE.Mesh(new THREE.IcosahedronGeometry(1.25, 0), mat(ICE, { opacity: 0.16 }));
  var innerEdges = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(1.25, 0)), lineMat(0xffffff, 0.9));
  core.add(shell, inner, innerEdges);
  var rings = [];
  [[3.4, ICE, 0.7, 0], [3.9, MAG, 0.5, 1.1], [4.4, ICE, 0.35, 2.1]].forEach(function (r, i) {
    var ring = new THREE.Mesh(new THREE.TorusGeometry(r[0], 0.014, 8, 160), mat(r[1], { opacity: r[2] }));
    ring.rotation.set(r[3] + 0.6, r[3] * 0.5, i * 0.7); ring.userData.spin = (i % 2 ? -1 : 1) * (0.25 + i * 0.12);
    core.add(ring); rings.push(ring);
  });

  /* ---- orbiting incident nodes ---- */
  var nodeGroup = new THREE.Group(); world.add(nodeGroup);
  var palette = [ICE, ICE, ICE, ICE, ICE, MAG, AMB];
  var nodes = [];
  for (var i = 0; i < NODES; i++) {
    var size = 0.13 + Math.random() * 0.17;
    var m = new THREE.Mesh(new THREE.OctahedronGeometry(size, 0), mat(palette[i % palette.length], { opacity: 0.95 }));
    var orbit = new THREE.Euler(Math.random() * Math.PI, Math.random() * Math.PI, Math.random() * Math.PI);
    nodes.push({ mesh: m, r: 4.8 + Math.random() * 5.2, a: Math.random() * Math.PI * 2, s: (0.08 + Math.random() * 0.22) * (Math.random() > 0.5 ? 1 : -1), orbit: orbit, v: new THREE.Vector3() });
    nodeGroup.add(m);
  }
  var MAXSEG = NODES * 6;
  var linkGeo = new THREE.BufferGeometry();
  var linkPos = new Float32Array(MAXSEG * 6);
  linkGeo.setAttribute('position', new THREE.BufferAttribute(linkPos, 3));
  var links = new THREE.LineSegments(linkGeo, lineMat(ICE, 0.28));
  nodeGroup.add(links);
  var coreLinkGeo = new THREE.BufferGeometry();
  var coreLinkPos = new Float32Array(NODES * 6);
  coreLinkGeo.setAttribute('position', new THREE.BufferAttribute(coreLinkPos, 3));
  nodeGroup.add(new THREE.LineSegments(coreLinkGeo, lineMat(MAG, 0.12)));

  /* ---- data-packet particles ---- */
  var PN = 520, ppos = new Float32Array(PN * 3);
  for (var p = 0; p < PN; p++) { ppos[p * 3] = (Math.random() - 0.5) * 46; ppos[p * 3 + 1] = (Math.random() - 0.5) * 26; ppos[p * 3 + 2] = (Math.random() - 0.5) * 40; }
  var pgeo = new THREE.BufferGeometry(); pgeo.setAttribute('position', new THREE.BufferAttribute(ppos, 3));
  var pmat = new THREE.PointsMaterial({ color: ICE, size: 0.07, transparent: true, opacity: 0.75, depthWrite: false, blending: THREE.AdditiveBlending });
  pmat.userData.base = new THREE.Color(ICE); tinted.push(pmat);
  var points = new THREE.Points(pgeo, pmat); scene.add(points);

  /* ---- floor grid ---- */
  var GRID = 90, DIV = 60, cell = GRID / DIV;
  var grid = new THREE.GridHelper(GRID, DIV, ICE, 0x0d4a63);
  grid.position.y = -8;
  [].concat(grid.material).forEach(function (g) { g.transparent = true; g.opacity = 0.32; });
  scene.add(grid);

  /* ---- layout ---- */
  var placeX = 0, placeY = 0;
  function resize() {
    var w = window.innerWidth, h = window.innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
    var narrow = w / h < 1.1;
    placeX = login ? (narrow ? 0 : 5) : (narrow ? 0 : 5.2);
    placeY = login ? (narrow ? 4.5 : 0) : (narrow ? 4.5 : 3.4);
    var s = login ? (narrow ? 0.7 : 1.2) : (narrow ? 0.6 : 1);
    world.scale.setScalar(s);
    world.position.set(placeX, placeY, 0);
    if (reduce) renderer.render(scene, camera);
  }
  window.addEventListener('resize', resize); resize();

  /* ---- interaction ---- */
  var mx = 0, my = 0, tx = 0, ty = 0, scrollBoost = 0, lastY = window.scrollY;
  window.addEventListener('pointermove', function (e) { mx = e.clientX / window.innerWidth - 0.5; my = e.clientY / window.innerHeight - 0.5; }, { passive: true });
  window.addEventListener('scroll', function () { scrollBoost += Math.abs(window.scrollY - lastY) * 0.0009; lastY = window.scrollY; }, { passive: true });
  var pulses = [];
  window.addEventListener('cyber:pulse', function () {
    if (reduce) return;
    var pm = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: 0.8, side: THREE.DoubleSide, depthWrite: false });
    var pr = new THREE.Mesh(new THREE.RingGeometry(1, 1.05, 96), pm);
    pr.position.copy(world.position); pr.userData.t0 = performance.now(); scene.add(pr); pulses.push(pr);
  });

  /* ---- loop ---- */
  var red = new THREE.Color(RED), tmp = new THREE.Color(), kill = false, t0 = performance.now(), last = t0;
  var v = new THREE.Vector3();
  function frame(now) {
    if (!reduce) requestAnimationFrame(frame);
    if (document.hidden) { last = now; return; }
    var dt = Math.min((now - last) / 1000, 0.05); last = now;
    var t = (now - t0) / 1000;
    kill = document.body.dataset.kill === '1';

    // one orchestrated moment: the core assembles on load
    var boot = Math.min(t / 1.6, 1), ease = 1 - Math.pow(1 - boot, 3);
    core.scale.setScalar(ease * (1 + Math.sin(t * (kill ? 6 : 1.8)) * (kill ? 0.05 : 0.025 * (1 + Math.min(rollbacks, 4)))));
    shell.rotation.y += dt * (0.25 + scrollBoost * 6); shell.rotation.x += dt * 0.11;
    inner.rotation.y -= dt * 0.5; innerEdges.rotation.copy(inner.rotation);
    rings.forEach(function (r) { r.rotation.z += dt * r.userData.spin; r.rotation.x += dt * 0.05; });
    scrollBoost *= 0.92;

    // nodes
    for (var i = 0; i < nodes.length; i++) {
      var n = nodes[i]; n.a += n.s * dt;
      v.set(Math.cos(n.a) * n.r, 0, Math.sin(n.a) * n.r).applyEuler(n.orbit);
      n.mesh.position.copy(v); n.v.copy(v); n.mesh.rotation.x += dt; n.mesh.rotation.y += dt * 0.7;
      n.mesh.scale.setScalar(ease);
      coreLinkPos.set([0, 0, 0, v.x, v.y, v.z], i * 6);
    }
    coreLinkGeo.attributes.position.needsUpdate = true;

    // similar nodes link up
    var seg = 0;
    for (var a = 0; a < nodes.length && seg < MAXSEG; a++) {
      for (var b = a + 1; b < nodes.length && seg < MAXSEG; b++) {
        if (nodes[a].v.distanceToSquared(nodes[b].v) < 11) {
          linkPos.set([nodes[a].v.x, nodes[a].v.y, nodes[a].v.z, nodes[b].v.x, nodes[b].v.y, nodes[b].v.z], seg * 6); seg++;
        }
      }
    }
    linkGeo.setDrawRange(0, seg * 2); linkGeo.attributes.position.needsUpdate = true;

    // packets stream toward the viewer
    var pa = pgeo.attributes.position.array;
    for (var k = 0; k < PN; k++) { pa[k * 3 + 2] += dt * (1.2 + (k % 5) * 0.35); if (pa[k * 3 + 2] > 20) pa[k * 3 + 2] = -20; }
    pgeo.attributes.position.needsUpdate = true;
    grid.position.z = (t * 1.6) % cell;

    // shockwaves
    for (var q = pulses.length - 1; q >= 0; q--) {
      var age = (now - pulses[q].userData.t0) / 1400;
      if (age >= 1) { scene.remove(pulses[q]); pulses[q].geometry.dispose(); pulses[q].material.dispose(); pulses.splice(q, 1); continue; }
      pulses[q].scale.setScalar(1 + age * 16); pulses[q].material.opacity = 0.8 * (1 - age);
    }

    // kill-switch tint
    for (var m = 0; m < tinted.length; m++) tinted[m].color.lerp(kill ? red : tinted[m].userData.base, 0.06);

    // parallax
    tx += (mx * 2.4 - tx) * 0.05; ty += (-my * 1.6 - ty) * 0.05;
    camera.position.x = tx; camera.position.y = ty; camera.lookAt(placeX * 0.35, placeY * 0.35, 0);
    renderer.render(scene, camera);
  }
  if (reduce) frame(t0 + 3000); else requestAnimationFrame(frame);
})();
