"""Build the LaTeX example: four figures written by exportTikZ, three PDF figures (one with legends=)
(docs/tikz/pdf/, from web/demo/latex-pdfs.mjs; they come first) and a short LaTeX document that includes them (example.tex and example.pdf), into
docs/manual/build/tikz/.

    py/.venv/bin/python docs/tikz/make.py

docs/manual/build.py runs this too (the PDF needs pdflatex), and
web/scripts/copy-manuals.mjs deploys the folder beside the manual (manuals/tikz/).
"""
import shutil
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "docs" / "manual" / "build" / "tikz"
DATA = ROOT / "cookbooks" / "data"
sys.path.insert(0, str(ROOT / "py"))

# Each figure: the Gython that draws it. The same code is quoted in example.tex.
FIGURES = {
    "lesmis": f"""makeFromGDF({str(DATA / "lesmis.gdf")!r})
louvainClusters(seed=1)
louvain_class >> color
totaldegree >> size(4, 18)
g.edges.color = "200,200,200"
(totaldegree >= 15).labelvisible = true
exportTikZ("lesmis.tex", width=9)""",
    "florentine": f"""makeFromGDF({str(DATA / "florentine.gdf")!r})
g.nodes.labelvisible = true
g.nodes.color = "70,110,170"
Medici.style = "diamond"
Medici.color = "200,60,60"
Medici.size = 16
bridges().linestyle = "dashed"
exportTikZ("florentine.tex", width=10)""",
    "pipeline": """remove(g.nodes)
for i, step in enumerate(["Collect", "Clean", "Model", "Report"]):
    addNode(step, x=i * 120, y=0, width=70, height=28, style=6,
                labelvisible=true, color="225,235,250", strokecolor="70,110,170")
for a, b in [(Collect, Clean), (Clean, Model), (Model, Report)]:
    addDirectedEdge(a, b, color="70,110,170", width=2)
back = addDirectedEdge(Report, Clean, color="200,60,60", width=1.5)
back.arc = 40
back.linestyle = "dashed"
back.label = "revise"
back.labelvisible = true
exportTikZ("pipeline.tex", width=11)""",
    "nodetrix": f"""makeFromGDF({str(DATA / "karate.gdf")!r})
louvainClusters(seed=1)
nodeTrix(louvain_class)
exportTikZ("nodetrix.tex", width=12)""",
}

DOC = r"""\documentclass[11pt]{article}
\usepackage[margin=1in]{geometry}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{tikz}
\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds}
\usepackage{graphicx}
\usepackage{listings, float}
\lstset{basicstyle=\ttfamily\small, columns=fullflexible, upquote=true, frame=single, framerule=0.3pt,
        rulecolor=\color{black!25}, backgroundcolor=\color{black!3}, xleftmargin=4pt, xrightmargin=4pt}
\usepackage[colorlinks, urlcolor=blue!60!black]{hyperref}
\title{Network figures for \LaTeX{} with GUESS}
\author{exportPDF and exportTikZ examples}
\date{}
\begin{document}
\maketitle

This file shows two ways to put a network made in GUESS into a \LaTeX{} paper. Every
figure was made by the GUESS code printed with it, so you can copy the code and change it.

\begin{itemize}
  \item \textbf{PDF figures} (first). \texttt{exportPDF} and \texttt{figure} save the graph as
    drawn on screen, and a chart's \texttt{.save} saves a chart, as vector PDFs to place with
    \verb|\includegraphics|. This is the simplest route and keeps everything you see on
    screen, legends included. They end with the karate club as NodeTrix matrices.
  \item \textbf{TikZ figures} (second). \texttt{exportTikZ} writes the graph as TikZ code to
    \verb|\input|. The labels are set in the paper's own font, and the figure is text you can
    edit by hand. There are four: \emph{Les Mis\'erables} communities, the Florentine
    families, a small diagram built in code, and the karate club as NodeTrix matrices.
\end{itemize}

\section*{PDF figures}

A figure can come as a PDF, made in GUESS and placed with \verb|\includegraphics|
from the \texttt{graphicx} package, which every \LaTeX{} installation has. \texttt{exportPDF("fig.pdf")}
saves the graph as it is drawn on screen, hulls and bundled edges included, and a chart's
\texttt{.save("chart.pdf")} saves the chart. Both are vector PDFs, sharp at any size. The
two below were made in one session, in this order:
\begin{lstlisting}[language=Python]
%(pdf_code)s
\end{lstlisting}
and placed with
\begin{lstlisting}
\usepackage{graphicx}   %% in the preamble
\includegraphics[width=0.55\textwidth]{lesmis-graph.pdf}
\includegraphics[width=0.42\textwidth]{lesmis-degree.pdf}
\end{lstlisting}

\begin{figure}[H]
  \centering
  \includegraphics[width=0.55\textwidth]{lesmis-graph.pdf}\hfill
  \includegraphics[width=0.42\textwidth]{lesmis-degree.pdf}
  \caption{The \emph{Les Mis\'erables} network from \texttt{exportPDF} (left), and the
  distribution of how many characters each one meets, from \texttt{plotHistogram}'s
  \texttt{.save} (right).}
\end{figure}

Unlike TikZ, the labels keep GUESS's font rather than the document's, and the figure can't
be edited as text. Change it in GUESS and export it again.

\subsection*{Legends in the figure}

On screen, a legend floats over the graph, so \texttt{exportPDF} leaves it out unless asked.
\texttt{figure} saves the whole graph as a figure for a paper: \texttt{width} is its printed
width (in inches; \texttt{units="cm"} and others work too), \texttt{legends="right"} draws the
legends beside the graph, as text and shapes, so they never cover part of it
(\texttt{"left"}, \texttt{"top"} and \texttt{"bottom"} work too), and their text comes out at
8~points (\texttt{fontsize=} changes it). The same session went on with
\begin{lstlisting}[language=Python]
%(legend_code)s
\end{lstlisting}
and, because the PDF already has its printed size, it is placed without scaling:
\begin{lstlisting}
\includegraphics{lesmis-legend.pdf}
\end{lstlisting}

\begin{figure}[H]
  \centering
  \includegraphics{lesmis-legend.pdf}
  \caption{The \emph{Les Mis\'erables} network with its legend: \texttt{legendFor} names each
  community's color, and \texttt{figure(\ldots, legends="right")} puts it beside the graph, at
  4.5 inches wide with 8-point legend text.}
\end{figure}

\texttt{figure("fig.png", width=3.5, dpi=600)} makes a PNG instead (or \texttt{.svg}, \texttt{.jpg});
\textsf{File \textrightarrow{} Export figure\ldots} in GUESS sets all of this in a dialog.

\clearpage
\subsection*{NodeTrix}

Dense communities read better as adjacency matrices, with the sparse ties between them as
lines (NodeTrix). The figure keeps the matrices as drawn on screen:
\begin{figure}[H]
  \centering
  \includegraphics{karate-nodetrix.pdf}
  \begin{lstlisting}[language=Python]
%(nodetrix_code)s
\end{lstlisting}
  \caption{Zachary's karate club as NodeTrix, from \texttt{figure}: each community as its
  adjacency matrix, the ties between communities leaving from the members' rows and columns.
  The same graph from \texttt{exportTikZ} is the last figure below.}
\end{figure}

\clearpage
\section*{TikZ figures}

\texttt{exportTikZ("fig.tex")} writes the graph as a TikZ picture: one \verb|\node| per
node and one \verb|\draw| per edge, with positions, sizes, shapes, colors, labels, arrows,
dashes and curved edges taken from the GUESS fields. The figure is plain text, so it can be
edited by hand, kept under version control, and its labels are set in the document's own
font. Every figure below was made by the GUESS code printed with it.

To use a figure, add this to the preamble:
\begin{lstlisting}
\usepackage{tikz}
\usetikzlibrary{shapes.geometric, arrows.meta, backgrounds}
\end{lstlisting}
and \verb|\input{fig.tex}| where it should appear, usually inside a \texttt{figure}.

\begin{figure}[H]
  \centering
  \input{lesmis.tex}
  \begin{lstlisting}[language=Python]
%(lesmis)s
\end{lstlisting}
  \caption{Who meets whom in \emph{Les Mis\'erables}: communities as colors,
  size by the number of characters each one meets.}
\end{figure}

\begin{figure}[H]
  \centering
  \input{florentine.tex}
  \begin{lstlisting}[language=Python]
%(florentine)s
\end{lstlisting}
  \caption{Marriage ties between Florentine families. The Medici are a diamond; the
  dashed ties are bridges, whose removal would cut a family off.}
\end{figure}

\begin{figure}[H]
  \centering
  \input{pipeline.tex}
  \begin{lstlisting}[language=Python]
%(pipeline)s
\end{lstlisting}
  \caption{A small directed graph built in code: labels inside the nodes, arrowheads,
  and a curved, dashed, labeled edge (\texttt{arc} and \texttt{linestyle}).}
\end{figure}

\begin{figure}[H]
  \centering
  \input{nodetrix.tex}
  \begin{lstlisting}[language=Python]
%(nodetrix)s
\end{lstlisting}
  \caption{Zachary's karate club as NodeTrix: each community drawn as its adjacency
  matrix (a filled cell per tie, members named along the rows and columns), with the ties
  between communities as lines that leave from the members' own rows and columns.
  Collapsed groups drawn as pies or thumbnails (\texttt{showGroupsAs}) come out the same way.}
\end{figure}

The width is set with \texttt{exportTikZ("fig.tex", width=12)} (in centimetres). Screen-only
effects (bundled edges, hulls) are not part of the TikZ output; use the SVG export for those.
\end{document}
"""


def main():
    from guess import Session
    OUT.mkdir(parents=True, exist_ok=True)
    for name, code in FIGURES.items():
        errors = []
        s = Session(lambda m: errors.append(m) if m.get("type") == "error" else None)
        out = str(OUT / f"{name}.tex")
        if not s.run(code.replace(f'"{name}.tex"', repr(out))) or errors:
            sys.exit(f"tikz example {name} failed: {errors}")
    # the document quotes each figure's code, with the data paths shortened to file names
    shown = {k: v.replace(str(DATA) + "/", "") for k, v in FIGURES.items()}
    # the PDF figures are drawn by the browser: web/demo/latex-pdfs.mjs (npm run latex-pdfs) makes them
    import json
    pdfs = HERE / "pdf"
    made = json.loads((pdfs / "figures.json").read_text())
    shown["pdf_code"] = "\n".join(v for k, v in made.items() if k in ("lesmis-graph", "lesmis-degree"))
    shown["legend_code"] = made["lesmis-legend"]
    shown["nodetrix_code"] = made["karate-nodetrix"]
    for f in pdfs.glob("*.pdf"):
        shutil.copy(f, OUT / f.name)
    (OUT / "example.tex").write_text(DOC % shown)
    if shutil.which("pdflatex"):
        # a fixed date (and so a fixed PDF id): the same source gives the same bytes, so git sees no change
        env = {**os.environ, "SOURCE_DATE_EPOCH": "0", "FORCE_SOURCE_DATE": "1"}
        r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "example.tex"], env=env,
                           cwd=OUT, capture_output=True, text=True)
        if r.returncode:
            sys.exit("tikz example: pdflatex failed\n" + r.stdout[-2000:])
        for f in OUT.glob("example.*"):
            if f.suffix in (".aux", ".log", ".out"):
                f.unlink()
        print(f"  {OUT.relative_to(ROOT)}/ (example.tex, example.pdf and the figures)")
    else:
        print(f"  {OUT.relative_to(ROOT)}/ (no pdflatex: example.tex and the figures only)")


if __name__ == "__main__":
    main()
