"""Data for the Brain Networks cookbook, from the multiscale human connectomes of
L. Barjuan, J. Soriano and M. A. Serrano, "Optimal navigability of weighted human
brain connectomes in physical space", NeuroImage 297, 120703 (2024), CC BY 4.0
(doi:10.5281/zenodo.14017270), as served by Netzschleuder
(networks.skewed.de/net/human_connectomes_multiscale).

    py/.venv/bin/python cookbooks/data/make_brain.py [folder]

downloads one subject's network (hcp_00_layer3; or reads it from folder) and writes:

human-connectome.gdf
    128 grey-matter regions of one Human Connectome Project subject (the Lausanne
    parcellation at 128 regions), with name, hemisphere (left/right), region (the
    anatomical region the parcel belongs to), lobe, the region's centre in the
    scanner's space in millimetres (cx: left to right, cy: back to front, cz: bottom
    to top) and a top view of it as x, y. Edges are white-matter connections found
    by tractography, with weight (fiber density) and fiber_length (mm). The full
    network links 48% of all pairs, mostly by a handful of fibres; this file keeps
    the strongest 1,200 connections (15% of pairs), plus a maximum spanning tree
    so that no region is cut off, as is usual before analysis.
human-connectome-fc-SIMULATED.csv
    SIMULATED functional connectivity: the correlations between the regions'
    activity in a noisy firing-rate model running on the full network
    (dx/dt = -x + tanh(g W x) + noise, W the fiber densities scaled to a largest
    eigenvalue of 1, g = 0.9), 128 x 128 with a header row of region names. It is
    not a measurement: it stands in for resting-state fMRI, which this data set
    doesn't have.
"""
import csv
import io
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
URL = "https://networks.skewed.de/net/human_connectomes_multiscale/files/hcp_00_layer3.csv.zip"
KEEP = 1200
LOBES = {
    "frontal": "superiorfrontal rostralmiddlefrontal caudalmiddlefrontal parsopercularis parstriangularis parsorbitalis "
               "lateralorbitofrontal medialorbitofrontal precentral paracentral frontalpole",
    "parietal": "superiorparietal inferiorparietal supramarginal postcentral precuneus",
    "temporal": "superiortemporal middletemporal inferiortemporal bankssts fusiform transversetemporal entorhinal "
                "temporalpole parahippocampal",
    "occipital": "lateraloccipital lingual cuneus pericalcarine",
    "cingulate": "rostralanteriorcingulate caudalanteriorcingulate posteriorcingulate isthmuscingulate",
    "insula": "insula",
    "subcortical": "Thalamus_Proper Caudate Putamen Pallidum Accumbens_area Hippocampus Amygdala",
}
LOBE = {r: lobe for lobe, rs in LOBES.items() for r in rs.split()}


def load(folder):
    z = folder / "hcp_00_layer3.csv.zip"
    if not z.exists():
        print("downloading", URL)
        req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (dataset script)"})
        with urllib.request.urlopen(req) as r:
            z.write_bytes(r.read())
    with zipfile.ZipFile(z) as zf:
        nodes = list(csv.reader(io.StringIO(zf.read("nodes.csv").decode())))[1:]
        edges = list(csv.reader(io.StringIO(zf.read("edges.csv").decode())))[1:]
    names = [r[1] for r in nodes]
    xyz = np.array([[float(r[i]) for i in (2, 3, 4)] for r in nodes])
    es = [(int(a), int(b), float(w), float(fl)) for a, b, w, fl in edges if int(a) != int(b)]
    return names, xyz, es


def region(name):
    parts = name.split("_")
    return "_".join(parts[1:-1]) if parts[-1].isdigit() else "_".join(parts[1:])


def keep_edges(n, es):
    """The strongest KEEP edges plus a maximum spanning tree (Kruskal)."""
    order = sorted(range(len(es)), key=lambda i: -es[i][2])
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    tree = set()
    for i in order:
        a, b = find(es[i][0]), find(es[i][1])
        if a != b and es[i][2] > 0:
            parent[a] = b
            tree.add(i)
    return sorted(set(order[:KEEP]) | tree)


def simulate_fc(n, es, seed=7):
    W = np.zeros((n, n))
    for a, b, w, _ in es:
        W[a, b] = W[b, a] = w
    W /= np.abs(np.linalg.eigvalsh(W)).max()
    rng = np.random.default_rng(seed)
    x = np.zeros(n)
    dt, g, sigma = 0.1, 0.9, 0.3
    out = []
    for t in range(60000):
        x = x + dt * (-x + np.tanh(g * W @ x)) + np.sqrt(dt) * sigma * rng.standard_normal(n)
        if t >= 5000 and t % 10 == 0:
            out.append(x.copy())
    return np.corrcoef(np.array(out).T)


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.gettempdir())
    names, xyz, es = load(folder)
    n = len(names)
    kept = keep_edges(n, es)
    with open(HERE / "human-connectome.gdf", "w") as f:
        f.write("nodedef> name VARCHAR,hemisphere VARCHAR,region VARCHAR,lobe VARCHAR,cx DOUBLE,cy DOUBLE,cz DOUBLE,"
                "x DOUBLE,y DOUBLE\n")
        for nm, (cx, cy, cz) in zip(names, xyz):
            reg = region(nm)
            f.write(f"{nm},{'right' if nm.startswith(('rh', 'Right')) else 'left'},{reg},{LOBE[reg]},{cx:.2f},{cy:.2f},{cz:.2f},"
                    f"{(cx - 90) * 6:.1f},{-(cy - 110) * 6:.1f}\n")
        f.write("edgedef> node1 VARCHAR,node2 VARCHAR,directed BOOLEAN,weight DOUBLE,fiber_length DOUBLE\n")
        for i in kept:
            a, b, w, fl = es[i]
            f.write(f"{names[a]},{names[b]},false,{w:.6g},{fl:.1f}\n")
    fc = simulate_fc(n, es)
    with open(HERE / "human-connectome-fc-SIMULATED.csv", "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow([""] + names)
        for nm, row in zip(names, fc):
            wr.writerow([nm] + [f"{v:.4f}" for v in row])
    print(f"wrote {n} regions, {len(kept)} connections, and the simulated FC")


if __name__ == "__main__":
    main()
