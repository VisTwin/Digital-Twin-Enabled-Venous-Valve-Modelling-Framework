
# venous_valve_flask_app_extruded_outline.py
from flask import Flask, render_template_string, request, Response, jsonify
import io
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import matplotlib.tri as mtri

app = Flask(__name__)

PAGE = r"""
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>Venous Valve Geometry Simulator </title>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
  <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
  <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
  <style>
    body { padding: 1rem; }
    .controls { gap: 1rem; margin-bottom: 1rem; }
    .controls .form-control { width: 220px; }
    .controls .form-label { font-size: .9rem; }
    .card { border-radius: 1rem; }
    .param-card { border: 1px solid #e5e7eb; }
    .param-card .card-header { background: #f8fafc; font-weight: 600; }
    img.plot2d { display:block; max-width: 100%; width: 100%; height: auto; margin: 0.5rem auto; border:1px solid #ddd; border-radius: 10px; }
    #plot3d, #mesh2d { width: 100%; height: 520px; border:1px solid #ddd; border-radius: 10px; }
    .section-title { font-size: 1.1rem; font-weight: 600; }
    .cam-buttons .btn { margin-right: .5rem; margin-bottom: .5rem; }
    .toggle-btn { width: 100%; display: flex; justify-content: space-between; align-items: center; }
    .toggle-btn .arrow { transition: transform .2s ease; }
    .toggle-btn.collapsed .arrow { transform: rotate(-90deg); }
  </style>
</head>
<body>
<div class="container-xxl">
  <h1 class="mb-3">Venous Valve Geometry Simulator</h1>

  <div class="card param-card mb-3 shadow-sm">
    <div class="card-header">Input Parameters</div>
    <div class="card-body">
      <form method="post" id="param-form">
        {% set vals = defaults if not results else results['inputs'] %}
        {% macro num_input(lbl, name, placeholder) -%}
          <div class="d-flex flex-column">
            <label class="form-label mb-1">{{ lbl }}</label>
            <input class="form-control form-control-sm" type="number" step="any" name="{{name}}"
                   value="{{ vals[name] }}" placeholder="{{placeholder}}" required>
          </div>
        {%- endmacro %}

        <div class="controls d-flex flex-wrap">
          {{ num_input("Leaflet inner-surface spacing at edge", "wE", "0.9") }}
          {{ num_input("Vein radius", "a", "1.0") }}
          {{ num_input("Sinus maximum radius", "b", "1.5") }}
          {{ num_input("Sinus length", "lam", "3.0") }}
        </div>

        <div class="controls d-flex flex-wrap align-items-end">
          {{ num_input("Axial distance beyond sinus maximum", "zD", "0.75") }}
          {{ num_input("Leaflet thickness", "tL", "0.03") }}
          {{ num_input("Fillet radius", "Rf", "0.2") }}
          {{ num_input("Bottom extension", "extA", "0.0") }}
          {{ num_input("Top extension", "extE", "0.0") }}
          {{ num_input("Extrusion thickness", "Ez", "1.0") }}
          <div class="d-flex flex-row align-items-end ms-auto" style="gap:.5rem;">
            <button class="btn btn-primary btn-sm" type="submit">Compute</button>
            <a id="dl-3d" class="btn btn-outline-success btn-sm" href="#" title="Download extruded 3D STL">Download 3D STL</a>
          </div>
        </div>
      </form>
    </div>
  </div>

  <script>
    (function() {
      const form = document.getElementById('param-form');
      const link = document.getElementById('dl-3d');
      function updateLink() {
        const fd = new FormData(form);
        const q = new URLSearchParams();
        ['a','b','lam','zD','wE','tL','Rf','extA','extE','Ez'].forEach(k => q.append(k, fd.get(k)));
        link.href = '/download_stl_3d?' + q.toString();
      }
      form.addEventListener('input', updateLink);
      window.addEventListener('load', updateLink);
    })();
  </script>

  {% if error %}
    <div class="alert alert-danger mt-2">{{ error }}</div>
  {% endif %}

  {% if results %}

  <div class="row g-3 mb-3">
    <div class="col-12 col-xl-6">
      <div class="card shadow-sm h-100">
        <div class="card-body">
          <div class="section-title mb-2">2D Visualization</div>
          <img id="img2d" class="plot2d"
               src="/plot?a={{results['inputs']['a']}}&b={{results['inputs']['b']}}&lam={{results['inputs']['lam']}}&zD={{results['inputs']['zD']}}&wE={{results['inputs']['wE']}}&tL={{results['inputs']['tL']}}&Rf={{results['inputs']['Rf']}}&extA={{results['inputs']['extA']}}&extE={{results['inputs']['extE']}}"
               alt="plot2d">
        </div>
      </div>
    </div>

    <div class="col-12 col-xl-6">
      <div class="card shadow-sm h-100">
        <div class="card-body">
          <div class="d-flex justify-content-between align-items-center">
            <div class="section-title mb-2">3D Visualization (Extruded Outline)</div>
            <div class="cam-buttons">
              <button type="button" class="btn btn-outline-secondary btn-sm" id="view-xy">XY</button>
              <button type="button" class="btn btn-outline-secondary btn-sm" id="view-iso">Iso</button>
              <button type="button" class="btn btn-outline-secondary btn-sm" id="view-xz">XZ</button>
              <button type="button" class="btn btn-outline-secondary btn-sm" id="view-yz">YZ</button>
            </div>
          </div>
          <div id="plot3d"></div>
          <script>
            (function() {
              const q = new URLSearchParams({
                a: "{{results['inputs']['a']}}", b: "{{results['inputs']['b']}}",
                lam: "{{results['inputs']['lam']}}", zD: "{{results['inputs']['zD']}}",
                wE: "{{results['inputs']['wE']}}", tL: "{{results['inputs']['tL']}}",
                Rf: "{{results['inputs']['Rf']}}", extA: "{{results['inputs']['extA']}}",
                extE: "{{results['inputs']['extE']}}", Ez: "{{results['inputs']['Ez']}}"
              });
              fetch("/extrude3d_data?" + q.toString())
                .then(r => { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); })
                .then(data => {
                  const walls = {
                    type: 'mesh3d',
                    x: data.x, y: data.y, z: data.z,
                    i: data.i, j: data.j, k: data.k,
                    flatshading: true, showscale: false, opacity: 1.0
                  };
                  // Outline rings for clarity
                  const ringBottom = {
                    type: 'scatter3d', mode: 'lines',
                    x: data.bot_x, y: data.bot_y, z: data.bot_z,
                    line: { width: 3 }, hoverinfo: 'skip', showlegend: false
                  };
                  const ringTop = {
                    type: 'scatter3d', mode: 'lines',
                    x: data.top_x, y: data.top_y, z: data.top_z,
                    line: { width: 3 }, hoverinfo: 'skip', showlegend: false
                  };

                  const layout = {
                    scene: {
                      xaxis: {title: 'x'},
                      yaxis: {title: 'y'},
                      zaxis: {title: 'z'},
                      aspectmode: 'data',
                      camera: { eye: {x:-1.8,y:1.2,z:1.6}, up:{x:0,y:1,z:0}, center:{x:0,y:0,z:0} },
                      projection: {type: 'perspective'}
                    },
                    margin: {l:0,r:0,t:0,b:0}
                  };
                  Plotly.newPlot('plot3d', [walls, ringBottom, ringTop], layout, {responsive:true, displaylogo:false});

                  function setCamera(eye, up, proj) {
                    const update = { 'scene.camera': {eye, up: (up || {x:0,y:1,z:0}), center:{x:0,y:0,z:0}} };
                    if (proj) update['scene.projection'] = {type: proj};
                    Plotly.relayout('plot3d', update);
                  }
                  document.getElementById('view-xy').onclick  =
                    () => setCamera({x:0.001,y:0,z:2}, {x:0,y:1,z:0}, 'orthographic');
                  document.getElementById('view-iso').onclick =
                    () => setCamera({x:-1.8,y:1.2,z:1.6}, {x:0,y:1,z:0}, 'perspective');
                  document.getElementById('view-xz').onclick  =
                    () => setCamera({x:0.001,y:2,z:0}, {x:0,y:0,z:1}, 'orthographic');
                  document.getElementById('view-yz').onclick  =
                    () => setCamera({x:2,y:0,z:0}, {x:0,y:0,z:1}, 'orthographic');
                })
                .catch(err => {
                  document.getElementById('plot3d').innerHTML = '<div class="text-danger">Extruded 3D plot failed to load.</div>';
                  console.error("Extrude fetch/plot error:", err);
                });
            })();
          </script>
        </div>
      </div>
    </div>
  </div>

  <!-- 2D Mesh panel (kept) -->
  <div class="row g-3">
    <div class="col-12 col-xl-6">
      <div class="card shadow-sm">
        <div class="card-body">
          <div class="section-title mb-2">2D Mesh</div>
          <div id="mesh2d"></div>
          <script>
            (function() {
              const params = {
                a: "{{results['inputs']['a']}}", b: "{{results['inputs']['b']}}",
                lam: "{{results['inputs']['lam']}}", zD: "{{results['inputs']['zD']}}",
                wE: "{{results['inputs']['wE']}}", tL: "{{results['inputs']['tL']}}",
                Rf: "{{results['inputs']['Rf']}}", extA: "{{results['inputs']['extA']}}",
                extE: "{{results['inputs']['extE']}}"
              };
              fetch('/mesh2d_data?' + new URLSearchParams(params).toString())
                .then(r => r.json())
                .then(data => {
                  const edges = { type:'scatter', mode:'lines', x:data.xe, y:data.ye, line:{width:1}, hoverinfo:'skip', showlegend:false };
                  const boundary = { type:'scatter', mode:'lines', x:data.boundary_x, y:data.boundary_y, line:{width:2}, hoverinfo:'skip', showlegend:false };
                  const layout = {
                    margin:{l:0,r:0,t:0,b:0},
                    xaxis:{title:'x', showgrid:true, zeroline:false, scaleanchor:'y', scaleratio:1},
                    yaxis:{title:'y', showgrid:true, zeroline:false},
                    dragmode:'pan', showlegend:false
                  };
                  Plotly.newPlot('mesh2d', [edges, boundary], layout, {responsive:true, displaylogo:false});
                })
                .catch(err => {
                  document.getElementById('mesh2d').innerHTML = '<div class="text-danger">Mesh failed to load.</div>';
                  console.error(err);
                });
            })();
          </script>
        </div>
      </div>
    </div>
  </div>

  {% endif %}

</div>

<!-- Dynamic sync: set 3D height to match rendered 2D image height (never shrink 2D) -->
<script>
window.addEventListener('load', () => {
  const img2d = document.getElementById('img2d');
  const plot3d = document.getElementById('plot3d');
  if (!img2d || !plot3d) return;

  const sync = () => {
    const h = img2d.clientHeight;
    if (h && Math.abs(plot3d.clientHeight - h) > 2) {
      plot3d.style.height = h + 'px';
      if (window.Plotly && plot3d.data) { Plotly.Plots.resize(plot3d); }
    }
  };

  if (img2d.complete) sync(); else img2d.addEventListener('load', sync);
  window.addEventListener('resize', sync);

  if ('ResizeObserver' in window) {
    const ro = new ResizeObserver(sync);
    ro.observe(img2d);
  } else {
    setInterval(sync, 500);
  }
});
</script>

</body>
</html>
"""

# ===== Geometry & utilities and endpoints =====
def parse_float(q, key, default):
    try: return float(q.get(key, default))
    except Exception: return float(default)

def left_geometry(a, b, lam, zD, wE, tL, Rf, extA=0.0, extE=0.0):
    A  = (-a, 0.0)
    F  = (-a/2.0 - wE/4.0, lam/4.0 + zD/2.0)
    G  = (-wE/2.0, lam/2.0 + zD)
    H  = (-wE/2.0 - tL, lam/2.0 + zD)
    D  = (-(a + b)/2.0, 3.0*lam/4.0)
    E  = (-a, lam)
    A1 = (A[0], A[1] - extA)
    E1 = (E[0], E[1] + extE)

    def R_root(a, wE, lam, zD):
        denom = (a - wE/2.0)
        if denom <= 0:
            raise ValueError("Require a > w_E/2 for valid geometry.")
        return denom/4.0 + (lam + 2.0*zD)**2 / (16.0 * denom)

    RAF = R_root(a, wE, lam, zD)
    RFG = RAF
    RHI1 = RFG - tL
    if RHI1 <= 0:
        raise ValueError("Leaflet thickness too large: R_HI1 ≤ 0.")

    denom_ba = (b - a)
    if denom_ba <= 0:
        raise ValueError("Require b > a for valid sinus expansion.")
    RID = denom_ba/4.0 + lam**2 / (16.0 * denom_ba)
    RDE = RID

    C_AF  = (-a + RAF, 0.0)
    C_FG  = (-wE/2.0 - RFG, lam/2.0 + zD)
    C_HI1 = (-wE/2.0 - RFG, lam/2.0 + zD)
    C_ID  = (-b + RID, lam/2.0)
    C_DE  = (-a - RDE, lam)

    if Rf <= 0:
        raise ValueError("Fillet radius R_f must be positive.")
    if Rf >= min(RHI1, RID):
        raise ValueError("Fillet radius must be < min(R_HI1, R_I2D).")

    def circle_intersection_centers(C1, r1, C2, r2):
        x1,y1 = C1; x2,y2 = C2
        dx, dy = x2-x1, y2-y1
        d = float(np.hypot(dx, dy))
        if d == 0:
            raise ValueError("Circle centers coincide; cannot place fillet.")
        if d > r1 + r2 or d < abs(r1 - r2):
            raise ValueError("No valid fillet center: circles do not intersect.")
        a = (r1*r1 - r2*r2 + d*d) / (2*d)
        h_sq = r1*r1 - a*a
        h = 0.0 if h_sq < 0 else float(np.sqrt(h_sq))
        xm = x1 + a * dx / d
        ym = y1 + a * dy / d
        ux, uy = -dy/d, dx/d
        cA = (xm + h*ux, ym + h*uy)
        cB = (xm - h*ux, ym - h*uy)
        return cA, cB

    RHI1_minus = RHI1 - Rf
    RID_minus  = RID  - Rf
    cA, cB = circle_intersection_centers(C_HI1, RHI1_minus, C_ID, RID_minus)

    def tangent_point(Ci, Ri, Cf):
        vx, vy = Cf[0]-Ci[0], Cf[1]-Ci[1]
        d = float(np.hypot(vx, vy))
        if d == 0:
            raise ValueError("Degenerate fillet: center equals neighbor center.")
        ux, uy = vx/d, vy/d
        return (Ci[0] + Ri*ux, Ci[1] + Ri*uy)

    I1A = tangent_point(C_HI1, RHI1, cA)
    I2A = tangent_point(C_ID,  RID,  cA)
    I1B = tangent_point(C_HI1, RHI1, cB)
    I2B = tangent_point(C_ID,  RID,  cB)

    avg_y_A = (I1A[1] + I2A[1]) * 0.5
    avg_y_B = (I1B[1] + I2B[1]) * 0.5
    if avg_y_A <= avg_y_B:
        Cf, I1, I2 = cA, I1A, I2A
    else:
        Cf, I1, I2 = cB, I1B, I2B

    L_HG = float(np.hypot(G[0]-H[0], G[1]-H[1]))

    seg_HG  = ("HG",  {"x0": H[0], "y0": H[1], "x1": G[0], "y1": G[1], "L": L_HG})
    seg_AA1 = ("AA1", {"x0": A[0], "y0": A[1], "x1": A1[0], "y1": A1[1], "L": abs(extA)})
    seg_EE1 = ("EE1", {"x0": E[0], "y0": E[1], "x1": E1[0], "y1": E1[1], "L": abs(extE)})

    points = [("A1", A1), ("A", A), ("F", F), ("G", G), ("H", H),
              ("I1", I1), ("I2", I2), ("D", D), ("E", E), ("E1", E1)]
    arcs = [
        ("AF",   {"R": RAF,  "Cx": C_AF[0],  "Cy": C_AF[1]}),
        ("FG",   {"R": RFG,  "Cx": C_FG[0],  "Cy": C_FG[1]}),
        ("HI1",  {"R": RHI1, "Cx": C_HI1[0], "Cy": C_HI1[1]}),
        ("I1I2", {"R": Rf,   "Cx": Cf[0],    "Cy": Cf[1]}),
        ("I2D",  {"R": RID,  "Cx": C_ID[0],  "Cy": C_ID[1]}),
        ("DE",   {"R": RDE,  "Cx": C_DE[0],  "Cy": C_DE[1]}),
    ]
    return {"points": points, "arcs": arcs, "segments": [seg_HG, seg_AA1, seg_EE1]}

def mirror_right(left):
    pts_r  = [(name, (-x, y)) for name, (x,y) in left["points"]]
    arcs_r = [(name, {"R": data["R"], "Cx": -data["Cx"], "Cy": data["Cy"]}) for name, data in left["arcs"]]
    segs_r = [(name, {"x0": -S["x0"], "y0": S["y0"], "x1": -S["x1"], "y1": S["y1"], "L": S["L"]}) for name, S in left["segments"]]
    return {"points": pts_r, "arcs": arcs_r, "segments": segs_r}

def compute_both(a,b,lam,zD,wE,tL,Rf,extA=0.0,extE=0.0):
    left = left_geometry(a,b,lam,zD,wE,tL,Rf,extA,extE)
    right = mirror_right(left)
    return left, right

def arc_points(C, R, P0, P1, n=120):
    xC, yC = C
    a0 = float(np.arctan2(P0[1]-yC, P0[0]-xC))
    a1 = float(np.arctan2(P1[1]-yC, P1[0]-xC))
    da = a1 - a0
    while da > np.pi:  a1 -= 2*np.pi; da = a1 - a0
    while da < -np.pi: a1 += 2*np.pi; da = a1 - a0
    ts = np.linspace(a0, a1, n)
    xs = xC + R*np.cos(ts)
    ys = yC + R*np.sin(ts)
    return xs.tolist(), ys.tolist()

def build_left_profile_polyline(left):
    P = dict(left["points"])
    A = {n:d for n,d in left["arcs"]}
    poly = []
    poly.append((P['A1'][0], P['A1'][1]))
    if (P['A1'][0], P['A1'][1]) != (P['A'][0], P['A'][1]):
        poly.append((P['A'][0], P['A'][1]))

    def append_arc(name, p0, p1, n=180):
        xs, ys = arc_points((A[name]['Cx'], A[name]['Cy']), A[name]['R'], P[p0], P[p1], n=n)
        if poly and (abs(poly[-1][0]-xs[0])>1e-9 or abs(poly[-1][1]-ys[0])>1e-9):
            poly.append((xs[0], ys[0]))
        poly.extend(zip(xs[1:], ys[1:]))

    append_arc('AF','A','F')
    append_arc('FG','F','G')

    for name,S in left["segments"]:
        if name=='HG':
            if poly and (abs(poly[-1][0]-P['G'][0])>1e-9 or abs(poly[-1][1]-P['G'][1])>1e-9):
                poly.append((P['G'][0], P['G'][1]))
            poly.append((S["x0"], S["y0"]))
            break

    append_arc('HI1','H','I1')
    append_arc('I1I2','I1','I2')
    append_arc('I2D','I2','D')
    append_arc('DE','D','E')

    if poly and (abs(poly[-1][0]-P['E'][0])>1e-9 or abs(poly[-1][1]-P['E'][1])>1e-9):
        poly.append((P['E'][0], P['E'][1]))
    if (P['E'][0], P['E'][1]) != (P['E1'][0], P['E1'][1]):
        poly.append((P['E1'][0], P['E1'][1]))

    return np.array(poly)

def build_closed_polygon(left):
    left_poly = build_left_profile_polyline(left)
    right_poly = left_poly.copy()
    right_poly[:,0] *= -1.0
    right_poly = right_poly[::-1]
    return np.vstack([left_poly, right_poly])

def polygon_area(poly):
    x = poly[:,0]; y = poly[:,1]
    return 0.5 * np.abs(np.dot(x, np.r_[y[1:], y[0]]) - np.dot(y, np.r_[x[1:], x[0]]))

def point_in_poly(x, y, poly):
    n = len(poly); inside = False
    xj, yj = poly[-1]
    for i in range(n):
        xi, yi = poly[i]
        if ((yi > y) != (yj > y)) and (x < (xj - xi)*(y - yi) / (yj - yi + 1e-15) + xi):
            inside = not inside
        xj, yj = xi, yi
    return inside

def resample_polyline_closed(poly, ds):
    p = np.asarray(poly, float)
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    seg = p[(np.arange(len(p))+1) % len(p)] - p
    Ls = np.hypot(seg[:,0], seg[:,1])
    Ltot = float(np.sum(Ls))
    if Ltot <= 1e-12:
        return p.copy()
    n_new = max(8, int(np.ceil(Ltot / max(ds, 1e-9))))
    s_targets = np.linspace(0.0, Ltot, n_new, endpoint=False)
    cum = np.concatenate([[0.0], np.cumsum(Ls)])
    out = []
    j = 0
    for s in s_targets:
        while j+1 < len(cum) and s >= cum[j+1]:
            j += 1
        t = (s - cum[j]) / max(Ls[j], 1e-15)
        q = p[j] + t * seg[j]
        out.append(q)
    return np.array(out)

def hex_lattice_points_in_polygon(poly, h=None, target_pts=None):
    if h is None:
        area = max(polygon_area(poly), 1e-12)
        rho = float(max(target_pts or 2500, 10)) / area
        h = np.sqrt(2.0 / (np.sqrt(3.0) * rho))
    h = max(float(h), 1e-6)
    dx = h
    dy = h * np.sqrt(3.0) / 2.0

    xmin, ymin = np.min(poly, axis=0)
    xmax, ymax = np.max(poly, axis=0)
    xmin -= dx; xmax += dx; ymin -= dy; ymax += dy

    xs, ys = [], []
    row = 0
    y = ymin
    while y <= ymax:
        offset = 0.5*dx if (row % 2) else 0.0
        x = xmin - offset
        while x <= xmax:
            if point_in_poly(x, y, poly):
                xs.append(x); ys.append(y)
            x += dx
        row += 1
        y += dy

    return np.array(xs), np.array(ys)

def masked_triangulation_inside(poly, x_all, y_all):
    tri = mtri.Triangulation(x_all, y_all)
    if tri.triangles.size == 0:
        return tri
    T = tri.triangles
    xc = (x_all[T[:,0]] + x_all[T[:,1]] + x_all[T[:,2]]) / 3.0
    yc = (y_all[T[:,0]] + y_all[T[:,1]] + y_all[T[:,2]]) / 3.0
    mask = np.array([not point_in_poly(cx, cy, poly) for cx,cy in zip(xc, yc)])
    tri.set_mask(mask)
    return tri

def estimate_h_from_npts(left, target_pts=2500):
    poly = build_closed_polygon(left)
    area = max(polygon_area(poly), 1e-12)
    rho = target_pts / area
    return float(np.sqrt(2.0 / (np.sqrt(3.0) * rho)))

# ---------- Routes ----------
@app.route("/plot")
def plot():
    a   = parse_float(request.args, "a", 1.0)
    b   = parse_float(request.args, "b", 1.5)
    lam = parse_float(request.args, "lam", 3.0)
    zD  = parse_float(request.args, "zD", 0.75)
    wE  = parse_float(request.args, "wE", 0.9)
    tL  = parse_float(request.args, "tL", 0.03)
    Rf  = parse_float(request.args, "Rf", 0.2)
    extA= parse_float(request.args, "extA", 0.0)
    extE= parse_float(request.args, "extE", 0.0)

    left, right = compute_both(a,b,lam,zD,wE,tL,Rf,extA,extE)

    fig, ax = plt.subplots(figsize=(7,6), dpi=140)
    def draw_side(side):
        P = dict(side["points"]); A = {n:d for n,d in side["arcs"]}
        def draw_arc(name, p0, p1):
            xs, ys = arc_points((A[name]['Cx'], A[name]['Cy']), A[name]['R'], P[p0], P[p1])
            ax.plot(xs, ys, lw=2)
        draw_arc('AF','A','F'); draw_arc('FG','F','G'); draw_arc('HI1','H','I1')
        draw_arc('I1I2','I1','I2'); draw_arc('I2D','I2','D'); draw_arc('DE','D','E')
        for name, S in side["segments"]:
            if name in ("HG", "AA1", "EE1"):
                ax.plot([S["x0"], S["x1"]], [S["y0"], S["y1"]], lw=2)

    draw_side(left); draw_side(right)
    for x0,y0 in [p for _,p in left["points"]+right["points"]]:
        ax.plot(x0,y0,'ko',ms=3)

    ax.set_aspect('equal'); ax.grid(True, alpha=0.3); ax.set_xlabel('x'); ax.set_ylabel('y')
    xs_all = [p[0] for _,p in left["points"]+right["points"]]; ys_all = [p[1] for _,p in left["points"]+right["points"]]
    pad = 0.4*max(1,a)
    ymin = min(min(ys_all), -0.2*lam)
    ymax = max(max(ys_all), lam+0.2*lam)
    ax.set_xlim(min(xs_all)-pad, max(xs_all)+pad); ax.set_ylim(ymin, ymax)
    fig.tight_layout()
    buf = io.BytesIO(); fig.savefig(buf, format='png', bbox_inches='tight'); plt.close(fig); buf.seek(0)
    return Response(buf.getvalue(), mimetype='image/png')

@app.route("/mesh2d_data")
def mesh2d_data():
    def pf(k,d):
        try: return float(request.args.get(k, d))
        except: return float(d)
    a   = pf("a",1.0); b = pf("b",1.5); lam = pf("lam",3.0); zD = pf("zD",0.75)
    wE  = pf("wE",0.9); tL = pf("tL",0.03); Rf  = pf("Rf",0.2);  extA=pf("extA",0.0); extE=pf("extE",0.0)

    left, _ = compute_both(a,b,lam,zD,wE,tL,Rf,extA,extE)
    poly    = build_closed_polygon(left)

    h = estimate_h_from_npts(left, 2500)

    xi, yi = hex_lattice_points_in_polygon(poly, h=h)

    boundary_rs = resample_polyline_closed(poly, ds=h*0.9)
    xb, yb = boundary_rs[:,0], boundary_rs[:,1]

    boundary_start = len(xi)
    x_all = np.concatenate([xi, xb])
    y_all = np.concatenate([yi, yb])
    tri = masked_triangulation_inside(poly, x_all, y_all)

    xe, ye = [], []
    if tri.triangles.size:
        T = tri.triangles if tri.mask is None else tri.triangles[~tri.mask]
        edges = set()
        for i0, i1, i2 in T:
            for u, v in ((i0,i1),(i1,i2),(i2,i0)):
                a_, b_ = (u,v) if u < v else (v,u)
                if a_ < boundary_start and b_ < boundary_start:
                    edges.add((a_, b_))
                elif (a_ < boundary_start) ^ (b_ < boundary_start):
                    dx = x_all[a_] - x_all[b_]
                    dy = y_all[a_] - y_all[b_]
                    if (dx*dx + dy*dy) <= (1.75*h)**2:
                        edges.add((a_, b_))
        for i, j in edges:
            xe.extend([float(x_all[i]), float(x_all[j]), None])
            ye.extend([float(y_all[i]), float(y_all[j]), None])

    bx = boundary_rs[:,0].tolist() + [boundary_rs[0,0]]
    by = boundary_rs[:,1].tolist() + [boundary_rs[0,1]]

    return jsonify({"xe": xe, "ye": ye, "boundary_x": bx, "boundary_y": by})

@app.route("/extrude3d_data")
def extrude3d_data():
    def pf(k,d):
        try: return float(request.args.get(k, d))
        except: return float(d)
    a   = pf("a",1.0); b = pf("b",1.5); lam = pf("lam",3.0); zD = pf("zD",0.75)
    wE  = pf("wE",0.9); tL = pf("tL",0.03); Rf  = pf("Rf",0.2);  extA=pf("extA",0.0); extE=pf("extE",0.0)
    Ez  = pf("Ez", 1.0)

    try:
        left, _ = compute_both(a,b,lam,zD,wE,tL,Rf,extA,extE)
        poly    = build_closed_polygon(left)

        # Use a slightly denser boundary resampling for smooth walls
        h_est = estimate_h_from_npts(left, target_pts=1800)
        boundary_rs = resample_polyline_closed(poly, ds=0.6 * h_est)
        xb, yb = boundary_rs[:,0], boundary_rs[:,1]
        m  = len(xb)

        # Two rings: z=0 and z=Ez
        x = np.concatenate([xb, xb]).astype(float)
        y = np.concatenate([yb, yb]).astype(float)
        z = np.concatenate([np.zeros(m), np.full(m, Ez)]).astype(float)

        # Side walls only (no interior caps): triangles along the boundary
        i_list, j_list, k_list = [], [], []
        def idx0(k):  return k
        def idx1(k):  return k + m
        for k in range(m):
            k2 = (k+1) % m
            i_list.append(idx0(k));   j_list.append(idx0(k2)); k_list.append(idx1(k))
            i_list.append(idx0(k2));  j_list.append(idx1(k2)); k_list.append(idx1(k))

        # Outline rings for clarity in Plotly
        top_x,  top_y,  top_z  = xb.tolist(), yb.tolist(), [Ez]*m
        bot_x,  bot_y,  bot_z  = xb.tolist(), yb.tolist(), [0.0]*m

        return jsonify({
            "x": x.tolist(), "y": y.tolist(), "z": z.tolist(),
            "i": i_list, "j": j_list, "k": k_list,
            "top_x": top_x, "top_y": top_y, "top_z": top_z,
            "bot_x": bot_x, "bot_y": bot_y, "bot_z": bot_z
        })
    except Exception as e:
        return jsonify({"error": str(e), "x": [], "y": [], "z": [], "i": [], "j": [], "k": [],
                        "top_x": [], "top_y": [], "top_z": [], "bot_x": [], "bot_y": [], "bot_z": []}), 200

@app.route("/download_stl_3d")
def download_stl_3d():
    def gf(q, k, d): 
        try: return float(q.get(k, d))
        except: return float(d)
    a   = gf(request.args, "a", 1.0)
    b   = gf(request.args, "b", 1.5)
    lam = gf(request.args, "lam", 3.0)
    zD  = gf(request.args, "zD", 0.75)
    wE  = gf(request.args, "wE", 0.9)
    tL  = gf(request.args, "tL", 0.03)
    Rf  = gf(request.args, "Rf", 0.2)
    extA= gf(request.args, "extA", 0.0)
    extE= gf(request.args, "extE", 0.0)
    Ez  = gf(request.args, "Ez", 1.0)

    # Keep STL behavior as in your original: filled volume via interior triangulation
    left = left_geometry(a,b,lam,zD,wE,tL,Rf,extA,extE)
    poly = build_closed_polygon(left)

    h = estimate_h_from_npts(left, 1500)
    xi, yi = hex_lattice_points_in_polygon(poly, h=h)
    boundary_rs = resample_polyline_closed(poly, ds=h*0.9)
    xb, yb = boundary_rs[:,0], boundary_rs[:,1]

    boundary_start = len(xi)
    x_all = np.concatenate([xi, xb])
    y_all = np.concatenate([yi, yb])

    T = np.zeros((0,3), dtype=int)
    try:
        tri = masked_triangulation_inside(poly, x_all, y_all)
        if tri.triangles.size:
            T = tri.triangles if tri.mask is None else tri.triangles[~tri.mask]
    except Exception:
        T = np.zeros((0,3), dtype=int)

    tris = []
    for a0,a1,a2 in T:
        p0 = (float(x_all[a0]), float(y_all[a0]), 0.0)
        p1 = (float(x_all[a1]), float(y_all[a1]), 0.0)
        p2 = (float(x_all[a2]), float(y_all[a2]), 0.0)
        tris.append((p0,p1,p2))
    for a0,a1,a2 in T:
        p0 = (float(x_all[a0]), float(y_all[a0]), Ez)
        p1 = (float(x_all[a2]), float(y_all[a2]), Ez)
        p2 = (float(x_all[a1]), float(y_all[a1]), Ez)
        tris.append((p0,p1,p2))

    m = len(xb)
    def bidx(k): return boundary_start + k
    for k in range(m):
        k2 = (k+1) % m
        a0 = bidx(k); a1 = bidx(k2)
        p00 = (float(x_all[a0]), float(y_all[a0]), 0.0)
        p10 = (float(x_all[a1]), float(y_all[a1]), 0.0)
        p01 = (float(x_all[a0]), float(y_all[a0]), Ez)
        p11 = (float(x_all[a1]), float(y_all[a1]), Ez)
        tris.append((p00, p10, p01))
        tris.append((p10, p11, p01))

    def write_ascii_stl(tris, name="venous_valve_extruded_Ez"):
        out = io.StringIO()
        out.write(f"solid {name}\n")
        import numpy as np
        for tri in tris:
            p0, p1, p2 = np.array(tri[0]), np.array(tri[1]), np.array(tri[2])
            n = np.cross(p1 - p0, p2 - p0)
            norm = np.linalg.norm(n); n = (n / norm) if norm>0 else np.array([0,0,1])
            out.write(f"  facet normal {n[0]:.7e} {n[1]:.7e} {n[2]:.7e}\n")
            out.write("    outer loop\n")
            for p in (p0,p1,p2):
                out.write(f"      vertex {p[0]:.7e} {p[1]:.7e} {p[2]:.7e}\n")
            out.write("    endloop\n")
            out.write("  endfacet\n")
        out.write(f"endsolid {name}\n")
        return out.getvalue().encode("utf-8")

    stl_bytes = write_ascii_stl(tris)
    return Response(stl_bytes, mimetype='application/sla',
                    headers={"Content-Disposition":"attachment; filename=venous_valve_extruded_Ez.stl"})

@app.route("/", methods=["GET", "POST"])
def index():
    defaults = dict(a=1.0, b=1.5, lam=3.0, zD=0.75, wE=0.9, tL=0.03, Rf=0.2, extA=0.0, extE=0.0, Ez=1.0)
    if request.method == "POST":
        try:
            a   = float(request.form["a"]); b   = float(request.form["b"])
            lam = float(request.form["lam"]); zD  = float(request.form["zD"])
            wE  = float(request.form["wE"]); tL  = float(request.form["tL"])
            Rf  = float(request.form["Rf"]); extA = float(request.form["extA"]); extE = float(request.form["extE"])
            Ez  = float(request.form["Ez"])
            left, right = compute_both(a,b,lam,zD,wE,tL,Rf,extA,extE)
            return render_template_string(PAGE, defaults=defaults, error=None,
                    results={"inputs": dict(a=a,b=b,lam=lam,zD=zD,wE=wE,tL=tL,Rf=Rf,extA=extA,extE=extE, Ez=Ez),
                             "left": left, "right": right})
        except Exception as e:
            return render_template_string(PAGE, defaults=defaults, error=str(e), results=None)
    else:
        return render_template_string(PAGE, defaults=defaults, error=None, results=None)

if __name__ == "__main__":
    app.run(debug=True)
