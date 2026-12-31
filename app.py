"""
CAD Score Calculator (Flask)
"""
import math

from flask import Flask, request

app = Flask(__name__)

# ============================================================
# EDITABLE SECTION: replace the formula and ranges below.
# ============================================================

SCORE_MAX = 100
NMOL_PER_UGDL = 27.59  # cortisol unit conversion
LIMITS = {"age": (18, 110), "cortisol_ug": (1, 60)}


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def calculate_cad_score(age_years: float, cortisol_ug_dl: float) -> dict:
    """PLACEHOLDER formula. Replace the body with the clinical formula.

    Cortisol is passed in as ug/dL (converted from nmol/L if needed).
    Return {"score": 0..SCORE_MAX, "factors": [...]}. "factors" is optional
    (it feeds the breakdown bars); use [] if your formula has no such split.
    """
    w_age, w_cort = 55, 45
    age_pts = w_age * clamp((age_years - 20) / 70, 0, 1)
    cort_pts = w_cort * clamp((cortisol_ug_dl - 5) / 20, 0, 1)
    return {
        "score": round(age_pts + cort_pts),
        "factors": [
            {"name": "Age", "points": round(age_pts, 1), "max": w_age},
            {"name": "Cortisol", "points": round(cort_pts, 1), "max": w_cort},
        ],
    }


# Checked in order: a score below `below` falls in that range.
RANGES = [
    {"below": 25, "key": "low", "label": "Low range", "color": "#2f8f6b",
     "summary": "Your inputs point to a lower level of concern.",
     "suggestions": [
         "Keep up regular activity: aim for about 150 minutes of moderate exercise each week.",
         "Eat mostly vegetables, fruit, whole grains, legumes and fish, with little processed food.",
         "Check blood pressure and cholesterol at your routine health visits.",
     ]},
    {"below": 50, "key": "moderate", "label": "Moderate range", "color": "#a8841a",
     "summary": "Some factors could use attention.",
     "suggestions": [
         "Add stress-reduction habits such as walking, breathing exercises, or regular sleep hours.",
         "Cut back on salt, sugary drinks and saturated fat.",
         "Ask your doctor about a blood pressure, lipid and blood sugar check this year.",
         "If you smoke, make a plan to quit.",
     ]},
    {"below": 75, "key": "elevated", "label": "Elevated range", "color": "#cc6a22",
     "summary": "A medical review is worth scheduling.",
     "suggestions": [
         "Book an appointment with a doctor to review your heart risk and cortisol result.",
         "Ask whether an ECG, lipid profile or other cardiac screening makes sense for you.",
         "Work on sleep, stress and a heart-healthy diet, and track your blood pressure at home.",
         "Increase activity gradually, and check with your doctor first if you have symptoms.",
     ]},
    {"below": float("inf"), "key": "high", "label": "High range", "color": "#c23b4a",
     "summary": "Please speak with a doctor soon.",
     "suggestions": [
         "See a doctor or cardiologist promptly for a full evaluation.",
         "Seek emergency care right away for chest pain, pressure, fainting, or trouble breathing.",
         "Do not start intense exercise until a doctor has assessed you.",
         "Bring your cortisol result and this score to the appointment.",
     ]},
]

# ============================ END EDITABLE SECTION ============================


def get_range(score):
    return next(r for r in RANGES if score < r["below"])


def scale_legend():
    legend, prev = [], 0
    for r in RANGES:
        hi = r["below"] - 1 if r["below"] != float("inf") else SCORE_MAX
        legend.append({"text": f"{prev}\u2013{hi} {r['key']}", "color": r["color"]})
        prev = r["below"]
    return legend


def segments():
    segs, prev = [], 0
    for r in RANGES:
        end = min(r["below"], SCORE_MAX)
        segs.append({"start": prev / SCORE_MAX * 100, "len": (end - prev) / SCORE_MAX * 100, "color": r["color"]})
        prev = end
    return segs


def parse_float(raw):
    try:
        return float(raw)
    except (TypeError, ValueError):
        return None


import json

from flask import Response, jsonify


def run_calc(data):
    """Validate raw input and compute the result. Returns (errors, result)."""
    errors, unit = {}, data.get("unit", "ug")
    age, cortisol = parse_float(data.get("age")), parse_float(data.get("cortisol"))
    lo_a, hi_a = LIMITS["age"]
    if age is None or not lo_a <= age <= hi_a:
        errors["age"] = f"Enter an age between {lo_a} and {hi_a}."
    cort_ug = None if cortisol is None else (cortisol / NMOL_PER_UGDL if unit == "nmol" else cortisol)
    lo_c, hi_c = LIMITS["cortisol_ug"]
    if cort_ug is None or not lo_c <= cort_ug <= hi_c:
        if unit == "nmol":
            lo_c, hi_c, lab = round(lo_c * NMOL_PER_UGDL), round(hi_c * NMOL_PER_UGDL), "nmol/L"
        else:
            lab = "\u00b5g/dL"
        errors["cortisol"] = f"Enter a cortisol value between {lo_c} and {hi_c} {lab}."
    if errors:
        return errors, None
    calc = calculate_cad_score(age, cort_ug)
    score = clamp(calc["score"], 0, SCORE_MAX)
    r = get_range(score)
    return {}, {"score": score, "key": r["key"], "label": r["label"], "color": r["color"],
               "summary": r["summary"], "suggestions": r["suggestions"],
               "factors": calc.get("factors", [])}


def client_config():
    return {
        "scoreMax": SCORE_MAX, "nmol": NMOL_PER_UGDL, "segs": segments(),
        "ranges": [{"key": r["key"], "color": r["color"]} for r in RANGES],
    }


PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CAD Score — Gravity</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;900&family=JetBrains+Mono:wght@400;500;700&family=Raleway:wght@400;500;600;700&display=swap">
<script type="importmap">{"imports":{"three":"https://unpkg.com/three@0.160.0/build/three.module.js"}}</script>
<style>
:root{--blue:#0E2AC5;--ink:#0a0a0a;--muted:#5a6275;--err:#b3261e}
html,body{margin:0;padding:0;width:100%}
body{overflow-x:hidden;font-family:Raleway,system-ui,sans-serif;color:#1a1a1a;background:#f7fafc;-webkit-font-smoothing:antialiased}
*{box-sizing:border-box}
::-webkit-scrollbar{width:8px}::-webkit-scrollbar-track{background:transparent}
::-webkit-scrollbar-thumb{background:rgba(14,42,197,.18);border-radius:99px}
#bg{position:fixed;inset:0;z-index:-10;transition:background 1.2s cubic-bezier(.65,0,.35,1)}
#cv{position:fixed;inset:0;z-index:0;pointer-events:none}#cv canvas{display:block;width:100%;height:100%}
.mono{font-family:"JetBrains Mono",monospace}
.label{font:400 11px "JetBrains Mono",monospace;letter-spacing:.25em;text-transform:uppercase;color:rgba(14,42,197,.8)}
/* loader */
#loader{position:fixed;inset:0;z-index:100;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:26px;background:radial-gradient(circle at 50% 42%,#fff 0%,#eef2ff 45%,#dbe4ff 100%);transition:opacity .55s cubic-bezier(.65,0,.35,1)}
#loader.leave{opacity:0;pointer-events:none}
#loader>*{opacity:0;transform:translateY(18px);filter:blur(6px);animation:rise .9s cubic-bezier(.16,1,.3,1) forwards}
#loader>:nth-child(1){animation-delay:.1s}#loader>:nth-child(2){animation-delay:.26s}#loader>:nth-child(3){animation-delay:.42s}
@keyframes rise{to{opacity:1;transform:none;filter:none}}
#lstat{font:400 10px "JetBrains Mono",monospace;letter-spacing:.28em;text-transform:uppercase;color:#6b7bb5}
#ltrack{width:clamp(180px,32vw,280px);height:2px;border-radius:99px;background:rgba(14,42,197,.14)}
#lfill{height:100%;width:0;border-radius:99px;background:linear-gradient(90deg,#5175ff,#0e2ac5);box-shadow:0 0 14px rgba(47,105,255,.55);transition:width .45s cubic-bezier(.16,1,.3,1)}
#lnum{font:700 11px "JetBrains Mono",monospace;letter-spacing:.1em;color:#0e2ac5;font-variant-numeric:tabular-nums}
/* header */
header{position:fixed;top:0;left:0;right:0;z-index:30;height:80px;padding:0 24px;display:flex;align-items:center;justify-content:space-between;pointer-events:none}
@media(min-width:768px){header{height:96px;padding:0 48px}}
.wordmark{font:900 18px "Space Grotesk",sans-serif;letter-spacing:.25em;color:#0a0a0a}
.chip{font:500 13px Raleway,sans-serif;padding:8px 8px 8px 20px;border-radius:99px;display:inline-flex;align-items:center;gap:12px;color:var(--ink);border:1px solid rgba(255,255,255,.4);border-top-color:rgba(255,255,255,.9);background:rgba(255,255,255,.12);backdrop-filter:blur(20px);box-shadow:inset 0 1.5px 2px rgba(255,255,255,.7),0 8px 30px rgba(0,0,0,.04)}
.orb{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;background:radial-gradient(circle at 50% 30%,#5175ff 0%,#0e2ac5 55%,#020b40 100%);color:#fff}
.orb svg{width:16px;height:16px}
.in{opacity:0;transform:translateY(-16px);transition:all .8s cubic-bezier(.16,1,.3,1)}
body.go .in{opacity:1;transform:none}
/* layout */
main{position:relative;z-index:10;min-height:100svh;padding:120px 24px 40px;display:flex;flex-direction:column;gap:32px;max-width:1280px;margin:0 auto}
@media(min-width:768px){main{padding:140px 48px 48px}}
.reveal{opacity:0;transform:translateY(42px);filter:blur(8px);transition:all 1.5s cubic-bezier(.16,1,.3,1)}
body.go .reveal{opacity:1;transform:none;filter:none}
.eyebrow{font:500 14px Raleway;letter-spacing:.05em;text-transform:uppercase;color:var(--blue);margin:0 0 20px}
h1{font:500 clamp(2.6rem,7vw,5.4rem)/.98 Raleway;letter-spacing:-.04em;color:#0a0a0a;margin:0}
.lede{font:500 15px/1.4 Raleway;max-width:360px;margin:18px 0 0;color:#2d3340}
.grid{display:grid;gap:22px;align-items:start;grid-template-columns:1fr}
@media(min-width:1000px){.grid{grid-template-columns:380px 1fr 420px}.grid .gap{display:block}}
.gap{display:none}
.glass{border-radius:1.4rem;padding:24px;background:rgba(255,255,255,.3);backdrop-filter:blur(22px);-webkit-backdrop-filter:blur(22px);border:1px solid rgba(255,255,255,.7);box-shadow:0 14px 40px -12px rgba(14,42,197,.18),inset 0 1.5px 2px rgba(255,255,255,.8);pointer-events:auto}
.card-h{display:flex;align-items:center;justify-content:space-between;margin-bottom:20px}
.dot{width:8px;height:8px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#5175ff,#0e2ac5);box-shadow:0 0 8px rgba(47,105,255,.6)}
label{display:block;font:600 14px Raleway;margin-bottom:6px;color:var(--ink)}
.field{margin-bottom:22px}.row{display:flex;gap:8px}
input[type=number],select{font:500 15px Raleway;color:var(--ink);background:rgba(255,255,255,.6);border:1px solid rgba(255,255,255,.9);border-radius:12px;padding:11px 12px;width:100%;min-width:0}
select{width:auto}
input.bad{border-color:var(--err)}
input[type=range]{width:100%;margin:12px 0 0;accent-color:#0e2ac5}
.hint{font:400 10px/1.6 "JetBrains Mono",monospace;letter-spacing:.06em;color:#6b7280;margin:8px 0 0}
.err{color:var(--err);font-size:13px;margin:6px 0 0;min-height:0}
.btns{display:flex;gap:10px;align-items:center}
.cta{flex:1;font:600 14px Raleway;border:1px solid rgba(255,255,255,.4);border-top-color:rgba(255,255,255,.9);background:rgba(255,255,255,.35);backdrop-filter:blur(20px);color:var(--ink);padding:6px 6px 6px 24px;border-radius:99px;display:flex;align-items:center;justify-content:space-between;cursor:pointer;box-shadow:inset 0 1.5px 2px rgba(255,255,255,.7)}
.cta:hover .orb{transform:scale(1.05)}.cta:disabled{opacity:.7;cursor:progress}
.orb{transition:transform .3s}
.clear{font:500 11px "JetBrains Mono",monospace;letter-spacing:.2em;text-transform:uppercase;background:none;border:0;color:#5a6275;cursor:pointer;padding:10px}
:focus-visible{outline:3px solid #0e2ac5;outline-offset:2px}
.empty{font:400 12px/1.7 "JetBrains Mono",monospace;font-style:italic;color:#8a91a3;margin:0}
#score{font:500 clamp(4rem,9vw,6rem)/1 Raleway;letter-spacing:-.04em;color:var(--ink)}
#score small{font:400 11px "JetBrains Mono",monospace;letter-spacing:.2em;color:#8a91a3;margin-left:8px}
#band{font:600 18px Raleway;margin:6px 0 2px}
#sum{font:500 14px Raleway;color:#3b4252;margin:0 0 20px}
.scale{position:relative;height:8px;border-radius:99px;overflow:hidden;display:flex;margin:0 0 6px}
.scale i{display:block;height:100%}
.mark{position:relative;height:14px;margin-bottom:22px}
.mark b{position:absolute;top:0;width:2px;height:14px;background:var(--ink);border-radius:2px;transform:translateX(-1px);transition:left 1.2s cubic-bezier(.16,1,.3,1)}
h3{font:400 10px "JetBrains Mono",monospace;letter-spacing:.2em;text-transform:uppercase;color:#8a91a3;margin:0 0 10px}
.bars{display:grid;gap:12px;margin-bottom:22px}
.bt{display:flex;justify-content:space-between;font:500 13px Raleway;margin-bottom:4px}
.bar{height:6px;border-radius:99px;background:rgba(14,42,197,.1);overflow:hidden}.bar i{display:block;height:100%;border-radius:99px;transition:width 1.2s cubic-bezier(.16,1,.3,1)}
ul{list-style:none;margin:0;padding:0;display:grid;gap:10px}
li{padding:11px 14px;border-left:3px solid var(--c);background:rgba(255,255,255,.45);border-radius:0 12px 12px 0;font:500 14px/1.45 Raleway;color:#2d3340}
.note{margin:18px 0 0;font:400 10px/1.7 "JetBrains Mono",monospace;letter-spacing:.04em;color:#8a91a3}
[hidden]{display:none!important}
</style>
</head>
<body>
<div id="bg" style="background:radial-gradient(circle at center,#fff 0%,#ecefff 35%,#c2d1ff 100%)"></div>
<div id="cv"><canvas id="c"></canvas></div>

<div id="loader"><div id="lstat">Calibrating gravity field</div><div id="ltrack"><div id="lfill"></div></div><div id="lnum">000%</div></div>

<header>
  <div class="wordmark in">CAD SCORE</div>
  <div class="chip in" style="transition-delay:.1s">Heart risk check<span class="orb"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg></span></div>
</header>

<main>
  <div class="reveal">
    <p class="eyebrow">[ Coronary artery disease ]</p>
    <h1>Less guesswork.<br>More heart.</h1>
    <p class="lede">Enter your biological age and cortisol level. The field gathers into a heart and your score appears.</p>
  </div>

  <div class="grid">
    <section class="glass reveal" style="transition-delay:.15s">
      <div class="card-h"><span class="label">[ 01 — Inputs ]</span><span class="dot"></span></div>
      <form id="f" novalidate>
        <div class="field">
          <label for="age">Biological age (years)</label>
          <input id="age" type="number" step="0.1" placeholder="e.g. 45">
          <input type="range" id="age-s" min="18" max="110" step="1" aria-label="Age slider">
          <p class="err" id="age-e" role="alert"></p>
        </div>
        <div class="field">
          <label for="cortisol">Cortisol level</label>
          <div class="row">
            <input id="cortisol" type="number" step="0.1" placeholder="e.g. 14">
            <select id="unit" aria-label="Cortisol unit"><option value="ug">µg/dL</option><option value="nmol">nmol/L</option></select>
          </div>
          <input type="range" id="cort-s" aria-label="Cortisol slider">
          <p class="hint">Blood, saliva or urine test. Morning blood values are typically 6–23 µg/dL.</p>
          <p class="err" id="cort-e" role="alert"></p>
        </div>
        <div class="btns">
          <button class="cta" id="go" type="submit">Calculate score<span class="orb"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="m9 18 6-6-6-6"/></svg></span></button>
          <button class="clear" id="clear" type="button">Clear</button>
        </div>
      </form>
    </section>

    <div class="gap"></div>

    <section class="glass reveal" style="transition-delay:.3s" aria-live="polite">
      <div class="card-h"><span class="label">[ 02 — Result ]</span><span class="dot"></span></div>
      <p class="empty" id="empty">Your score and suggestions will appear here after you calculate.</p>
      <div id="res" hidden>
        <div id="score">0<small>/ <span id="max"></span></small></div>
        <p id="band"></p><p id="sum"></p>
        <div class="scale" id="scale"></div><div class="mark"><b id="marker" style="left:0"></b></div>
        <div id="fwrap"><h3>What contributed</h3><div class="bars" id="bars"></div></div>
        <h3>Suggested next steps</h3><ul id="sugg"></ul>
      </div>
      <p class="note">General information, not a diagnosis. The scoring formula is currently a placeholder. See a doctor about any result, or about symptoms such as chest pain or shortness of breath.</p>
    </section>
  </div>
</main>

<script>
/* Safety net: if WebGL or the Three.js CDN fails, still show the interface. */
setTimeout(function(){ if(!document.body.classList.contains('go')){ var l=document.getElementById('loader'); if(l) l.remove(); document.body.classList.add('go'); } }, 8000);
</script>
<script type="module">
import * as THREE from 'three';
const CFG = __CONFIG__;
const $ = id => document.getElementById(id);
const clamp01 = v => v < 0 ? 0 : v > 1 ? 1 : v;
const lerp = (a, b, t) => a + (b - a) * t;
const smoothstep = (a, b, x) => { const t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const easeOutCubic = t => 1 - Math.pow(1 - t, 3);

/* ---------- palettes ---------- */
const getColors = (hex) => {
  hex = hex.toLowerCase();
  if (hex === '#e1fc03') return { pastel: new THREE.Color('#FBFFE2'), light: new THREE.Color('#EFFE69'), medium: new THREE.Color('#E1FC03'), deep: new THREE.Color('#B1E200'), glass: new THREE.Color('#DCFF32') };
  if (hex === '#ffc5c2') return { pastel: new THREE.Color('#FFF5F4'), light: new THREE.Color('#FFECEB'), medium: new THREE.Color('#FFA6B3'), deep: new THREE.Color('#FF4D6D'), glass: new THREE.Color('#FFA6B3') };
  if (hex === '#2f69ff') return { pastel: new THREE.Color('#ECEFFF'), light: new THREE.Color('#A8C1FF'), medium: new THREE.Color('#2F69FF'), deep: new THREE.Color('#0A33BF'), glass: new THREE.Color('#4D80FF') };
  const c = new THREE.Color(hex);
  return { pastel: c.clone().offsetHSL(0, -0.15, 0.25), light: c.clone().offsetHSL(0, -0.05, 0.12), medium: c.clone(), deep: c.clone().offsetHSL(0.01, 0.1, -0.12), glass: c.clone() };
};
const SPHERE = { low: '#E1FC03', moderate: '#FFD25A', elevated: '#FF9A5C', high: '#FFC5C2' };
const ROLES = ['pastel', 'light', 'medium', 'deep', 'glass'];
const palHero = getColors('#2F69FF');
const curPal = {}, tgtPal = {};
ROLES.forEach(r => { curPal[r] = palHero[r].clone(); tgtPal[r] = palHero[r].clone(); });
const setTarget = (pal) => ROLES.forEach(r => tgtPal[r].copy(pal[r]));
const hx = c => '#' + c.getHexString();
const setBg = (pal) => { $('bg').style.background = `radial-gradient(circle at center,#fff 0%,${hx(pal.pastel)} 38%,${hx(pal.light)} 100%)`; };

/* ---------- scene ---------- */
const container = $('cv'), canvas = $('c');
const control = { started: false, ready: false };
const mousePos = { x: 99, y: 99, isDown: false };
addEventListener('pointermove', e => { mousePos.x = (e.clientX / innerWidth) * 2 - 1; mousePos.y = -(e.clientY / innerHeight) * 2 + 1; });
addEventListener('mousedown', () => mousePos.isDown = true);
addEventListener('mouseup', () => mousePos.isDown = false);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(38, container.clientWidth / container.clientHeight, 0.1, 100);
camera.position.set(0, 0, 11);
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setSize(container.clientWidth, container.clientHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;

const hemi = new THREE.HemisphereLight(0xffffff, new THREE.Color('#2F69FF'), 1.6); scene.add(hemi);
const addDir = (i, x, y, z) => { const l = new THREE.DirectionalLight(0xffffff, i); l.position.set(x, y, z); scene.add(l); };
addDir(1.4, -6, 10, 8); addDir(1.25, 8, 7, -8); addDir(0.4, 0, 0, 11); addDir(0.3, -9, -2, 4);

let vw = 10, vh = 6;
const updateBounds = () => { vh = 2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2) * camera.position.z; vw = vh * (container.clientWidth / container.clientHeight); };
updateBounds();

const ballCount = innerWidth < 768 ? 54 : 96;
const geo = new THREE.SphereGeometry(1, 48, 48);
const balls = [];
for (let i = 0; i < ballCount; i++) {
  let radius; const rr = Math.random();
  if (rr < 0.3) radius = 0.27 + Math.random() * 0.12; else if (rr < 0.8) radius = 0.42 + Math.random() * 0.18; else radius = 0.66 + Math.random() * 0.21;
  const isGlass = Math.random() < 0.22; let role = 'medium', mat;
  if (isGlass) {
    role = 'glass';
    mat = new THREE.MeshPhysicalMaterial({ color: palHero.glass, roughness: 0.08, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.03, transmission: 0.95, ior: 1.485, thickness: 2.2, specularIntensity: 1, attenuationColor: palHero.pastel, attenuationDistance: 1, emissive: palHero.glass, emissiveIntensity: 0.12, transparent: true });
  } else {
    const cr = Math.random();
    role = cr < 0.25 ? 'pastel' : cr < 0.55 ? 'light' : cr < 0.85 ? 'medium' : 'deep';
    mat = new THREE.MeshPhysicalMaterial({ color: palHero[role], roughness: 0.44, metalness: 0, clearcoat: 0.24, clearcoatRoughness: 0.35, emissive: palHero[role], emissiveIntensity: 0.08, transparent: true });
  }
  const group = new THREE.Group(), mesh = new THREE.Mesh(geo, mat);
  mesh.scale.setScalar(radius); group.add(mesh); scene.add(group);
  balls.push({ id: i, radius, mass: Math.pow(radius, 3), position: new THREE.Vector3(), velocity: new THREE.Vector3(), group, sphere: mesh, material: mat, role, isGlass, visualScale: radius, shapeTarget: new THREE.Vector3() });
}
const meanRadius = balls.reduce((s, b) => s + b.radius, 0) / balls.length;
let shapeScale = 1;

const inHeart = (x, y) => { const a = x * x + y * y - 1; return a * a * a - x * x * y * y * y <= 0; };
const assignHeartTargets = () => {
  const S = Math.min(vw * 0.30, vh * 0.27), baseCY = -vh * 0.03;
  shapeScale = Math.max(0.3, Math.min(1, (S * 0.45 / 2.3) / meanRadius));
  for (const b of balls) {
    let x = 0, y = 0, t = 0;
    do { x = (Math.random() * 2 - 1) * 1.25; y = Math.random() * 2.55 - 1.4; t++; } while (!inHeart(x, y) && t < 60);
    b.shapeTarget.set(x * S, (y + 0.12) * S + baseCY, (Math.random() - 0.5) * 0.35);
  }
};
assignHeartTargets();

const scatterFar = (inward) => {
  const R = Math.max(vw, vh) * 1.5;
  for (const b of balls) {
    const a = Math.random() * Math.PI * 2, px = Math.cos(a) * R * 1.25, py = Math.sin(a) * R * 0.85, pz = (Math.random() - 0.5) * 4;
    b.position.set(px, py, pz); b.group.position.copy(b.position);
    if (inward) b.velocity.set(-px, -py, -pz).normalize().multiplyScalar(0.08 + Math.random() * 0.05); else b.velocity.set(0, 0, 0);
  }
};
scatterFar(false);

const params = { rebound: -0.3, mouseRepelForce: 0.05, mouseRepelRadius: 4.4, centerAttractForce: 0.0035, bounciness: 0.02 };
const mProj = new THREE.Vector3(), mWorld = new THREE.Vector3(), prevM = new THREE.Vector3();
const updateMouse3D = () => { mProj.set(mousePos.x, mousePos.y, 0.5).unproject(camera); const d = mProj.sub(camera.position).normalize(); mWorld.copy(camera.position).add(d.multiplyScalar(-camera.position.z / d.z)); };

/* scene modes: hero float -> drop -> heart. Targets are eased each frame. */
const S = { hero: 1, drop: 0, shape: 0 }, T = { hero: 1, drop: 0, shape: 0 };
let modeTimer = 0;
const setMode = (m) => { clearTimeout(modeTimer); Object.assign(T, m); };

const clock = new THREE.Clock();
let localStarted = false, entranceStart = 0, reported = false, mouseSpeed = 0;
const diff = new THREE.Vector3(), cd = new THREE.Vector3(), rv = new THREE.Vector3(), dp = new THREE.Vector3(), axis = new THREE.Vector3();

const loop = () => {
  requestAnimationFrame(loop);
  const time = clock.getElapsedTime(); updateMouse3D();
  if (control.started && !localStarted) { localStarted = true; entranceStart = time; scatterFar(true); }
  if (!localStarted) { renderer.render(scene, camera); if (!reported) { reported = true; control.ready = true; } return; }

  for (const k in S) S[k] += (T[k] - S[k]) * 0.06;
  const heroF = S.hero, dropF = S.drop, shapeF = S.shape;
  for (const r of ROLES) curPal[r].lerp(tgtPal[r], 0.05);
  hemi.groundColor.copy(curPal.medium);

  const entranceT = easeOutCubic(clamp01((time - entranceStart) / 2.2));
  const boost = lerp(7.5, 1, entranceT);
  const interacting = Math.abs(mousePos.x) < 0.99 || Math.abs(mousePos.y) < 0.99;
  mouseSpeed = interacting ? Math.min(3, mWorld.distanceTo(prevM)) : 0; prevM.copy(mWorld);

  let damping = lerp(lerp(0.91, 0.992, dropF), 0.90, shapeF);
  const clusterActive = Math.max(heroF, entranceT < 1 ? 1 : 0);

  for (const b of balls) {
    if (heroF > 0.01) {
      b.velocity.x += Math.sin(time * 0.4 + b.id * 1.5) * 0.0004 * b.radius * heroF;
      b.velocity.y += Math.cos(time * 0.5 + b.id * 1.2) * 0.0004 * b.radius * heroF;
      b.velocity.z += Math.sin(time * 0.35 + b.id) * 0.0001 * heroF;
    }
    const cs = params.centerAttractForce * boost * clusterActive;
    if (cs > 0.00001) { b.velocity.x -= b.position.x * cs * 0.38; b.velocity.y -= b.position.y * cs * 1.85; b.velocity.z -= b.position.z * cs * 1.8; }
    if (dropF > 0.001) b.velocity.y -= 0.011 * dropF;
    if (shapeF > 0.001) { const k = 0.06 * shapeF; b.velocity.x += (b.shapeTarget.x - b.position.x) * k; b.velocity.y += (b.shapeTarget.y - b.position.y) * k; b.velocity.z += (b.shapeTarget.z - b.position.z) * k; }
    if (interacting) {
      diff.subVectors(b.position, mWorld);
      const d = diff.length(), down = mousePos.isDown;
      const rad = down ? params.mouseRepelRadius * 1.4 : params.mouseRepelRadius, frc = down ? params.mouseRepelForce * 1.7 : params.mouseRepelForce;
      if (d < rad && d > 0.0001) {
        const ratio = d / rad, sf = 1 - (ratio * ratio * (3 - 2 * ratio));
        diff.normalize(); diff.z *= 0.12; diff.normalize();
        b.velocity.addScaledVector(diff, sf * frc * (1 + mouseSpeed * 3.2));
      }
    }
    b.velocity.multiplyScalar(damping);
    b.position.add(b.velocity);
    const c = b.isGlass ? curPal.glass : curPal[b.role];
    b.material.color.copy(c); b.material.emissive.copy(c);
    const tv = b.radius * (1 - (1 - shapeScale) * shapeF);
    b.visualScale += (tv - b.visualScale) * 0.12; b.sphere.scale.setScalar(b.visualScale);
  }

  const collideScale = 0.28 * (1 - 0.93 * shapeF);
  for (let s = 0; s < 4; s++) for (let i = 0; i < balls.length; i++) for (let j = i + 1; j < balls.length; j++) {
    const b1 = balls[i], b2 = balls[j];
    cd.subVectors(b2.position, b1.position);
    const dist = cd.length(), minD = b1.visualScale + b2.visualScale;
    if (dist < minD && dist > 0.001) {
      const ov = minD - dist; cd.multiplyScalar(1 / dist);
      const tm = b1.mass + b2.mass;
      b1.position.addScaledVector(cd, -ov * (b2.mass / tm) * collideScale);
      b2.position.addScaledVector(cd, ov * (b1.mass / tm) * collideScale);
      rv.subVectors(b2.velocity, b1.velocity);
      const van = rv.dot(cd);
      if (van < -0.0001) {
        const imp = -(1 + params.bounciness) * van / (1 / b1.mass + 1 / b2.mass);
        b1.velocity.addScaledVector(cd, -imp / b1.mass); b2.velocity.addScaledVector(cd, imp / b2.mass);
      }
    }
  }

  const xB = vw / 2 - 0.2, topY = vh / 2 - 0.05, floorY = -vh / 2 + 0.05, rest = 0.30 + 0.35 * dropF;
  for (const b of balls) {
    const r = b.visualScale;
    if (b.position.x < -xB - r) { b.position.x = -xB - r; b.velocity.x *= params.rebound; } else if (b.position.x > xB + r) { b.position.x = xB + r; b.velocity.x *= params.rebound; }
    if (b.position.y - r < floorY) { b.position.y = floorY + r; if (b.velocity.y < 0) b.velocity.y = -b.velocity.y * rest; if (dropF > 0.3) { b.velocity.x *= 0.86; b.velocity.z *= 0.86; } }
    if (b.position.y + r > topY) { b.position.y = topY - r; if (b.velocity.y > 0) b.velocity.y *= params.rebound; }
    if (b.position.z < -2) { b.position.z = -2; b.velocity.z *= params.rebound; } else if (b.position.z > 2) { b.position.z = 2; b.velocity.z *= params.rebound; }
    dp.copy(b.position).sub(b.group.position);
    if (dp.lengthSq() > 0.000001) { axis.set(dp.y, -dp.x, 0).normalize(); b.group.rotateOnWorldAxis(axis, (dp.length() / b.radius) * 0.95); }
    b.group.position.copy(b.position);
  }
  renderer.render(scene, camera);
};
loop();

new ResizeObserver(() => {
  camera.aspect = container.clientWidth / container.clientHeight; camera.updateProjectionMatrix();
  renderer.setSize(container.clientWidth, container.clientHeight); updateBounds(); assignHeartTargets();
}).observe(container);

/* ---------- loader ---------- */
let lv = 0, last = performance.now(), leaving = false;
const tick = (now) => {
  const dt = Math.min(0.05, (now - last) / 1000); last = now;
  if (!control.ready) lv += (92 - lv) * 1.7 * dt; else { lv += (100 - lv) * 6 * dt; if (lv >= 99.4) lv = 100; }
  $('lfill').style.width = lv + '%';
  $('lnum').textContent = String(Math.round(lv)).padStart(3, '0') + '%';
  $('lstat').textContent = lv >= 100 ? 'Entering orbit' : 'Calibrating gravity field';
  if (lv >= 99.9 && control.ready && !leaving) {
    leaving = true;
    setTimeout(() => $('loader').classList.add('leave'), 140);
    setTimeout(() => { control.started = true; document.body.classList.add('go'); $('loader').remove(); }, 660);
    return;
  }
  requestAnimationFrame(tick);
};
requestAnimationFrame(tick);

/* ---------- form ---------- */
const age = $('age'), ageS = $('age-s'), cort = $('cortisol'), cortS = $('cort-s'), unit = $('unit');
const bounds = () => { const n = unit.value === 'nmol'; cortS.min = n ? 25 : 1; cortS.max = n ? 1100 : 40; cortS.step = n ? 5 : 0.5; };
const sync = (i, s) => { if (i.value !== '') s.value = i.value; };
bounds(); ageS.value = 45; cortS.value = 14;
ageS.oninput = () => age.value = ageS.value; cortS.oninput = () => cort.value = cortS.value;
age.oninput = () => sync(age, ageS); cort.oninput = () => sync(cort, cortS);
unit.onchange = () => {
  const v = parseFloat(cort.value);
  if (!isNaN(v)) cort.value = (unit.value === 'nmol' ? v * CFG.nmol : v / CFG.nmol).toFixed(unit.value === 'nmol' ? 0 : 1);
  bounds(); cortS.value = unit.value === 'nmol' ? 400 : 14; sync(cort, cortS);
};
$('scale').innerHTML = CFG.segs.map(g => `<i style="width:${g.len}%;background:${g.color};opacity:.85"></i>`).join('');
$('max').textContent = CFG.scoreMax;

const showErrors = (e) => {
  $('age-e').textContent = e.age || ''; $('cort-e').textContent = e.cortisol || '';
  age.classList.toggle('bad', !!e.age); cort.classList.toggle('bad', !!e.cortisol);
};
const render = (r) => {
  const col = r.color;
  $('empty').hidden = true; $('res').hidden = false;
  $('band').textContent = r.label; $('band').style.color = col; $('sum').textContent = r.summary;
  $('sugg').innerHTML = r.suggestions.map(s => `<li style="--c:${col}">${s}</li>`).join('');
  $('fwrap').hidden = !r.factors.length;
  $('bars').innerHTML = r.factors.map(f => `<div><div class="bt"><span>${f.name}</span><span class="mono" style="font-size:11px">${f.points} / ${f.max} pts</span></div><div class="bar"><i style="width:0;background:${col}" data-w="${f.max ? f.points / f.max * 100 : 0}"></i></div></div>`).join('');
  requestAnimationFrame(() => requestAnimationFrame(() => {
    document.querySelectorAll('.bar i').forEach(i => i.style.width = i.dataset.w + '%');
    $('marker').style.left = (r.score / CFG.scoreMax * 100) + '%';
  }));
  const t0 = performance.now(), el = $('score').firstChild;
  const count = (now) => { const t = clamp01((now - t0) / 1200); el.textContent = Math.round(r.score * easeOutCubic(t)); if (t < 1) requestAnimationFrame(count); };
  requestAnimationFrame(count);
  // scene: palette morph, drop, then heart
  const pal = getColors(SPHERE[r.key] || col);
  setTarget(pal); setBg(pal);
  setMode({ hero: 0, drop: 1, shape: 0 });
  modeTimer = setTimeout(() => Object.assign(T, { hero: 0, drop: 0, shape: 1 }), 1300);
};

$('f').addEventListener('submit', async (e) => {
  e.preventDefault();
  const btn = $('go'); btn.disabled = true;
  try {
    const res = await fetch('/api/calculate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ age: age.value, cortisol: cort.value, unit: unit.value }) });
    const data = await res.json();
    if (data.errors && Object.keys(data.errors).length) { showErrors(data.errors); return; }
    showErrors({}); render(data.result);
  } catch (err) { showErrors({ cortisol: 'Could not reach the server. Check that app.py is running.' }); }
  finally { btn.disabled = false; }
});
$('clear').addEventListener('click', () => {
  age.value = ''; cort.value = ''; showErrors({});
  $('res').hidden = true; $('empty').hidden = false;
  setTarget(palHero); setBg(palHero); setMode({ hero: 1, drop: 0, shape: 0 });
  $('bg').style.background = 'radial-gradient(circle at center,#fff 0%,#ecefff 35%,#c2d1ff 100%)';
});
</script>
</body>
</html>"""


@app.route("/")
def index():
    html = PAGE.replace("__CONFIG__", json.dumps(client_config()))
    return Response(html, mimetype="text/html")


@app.route("/api/calculate", methods=["POST"])
def api_calculate():
    errors, result = run_calc(request.get_json(silent=True) or {})
    return jsonify({"errors": errors, "result": result})


if __name__ == "__main__":
    app.run(debug=True)