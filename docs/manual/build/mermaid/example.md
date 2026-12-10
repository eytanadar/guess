# Mermaid diagrams from GUESS

Each diagram is a Mermaid flowchart written by `exportMermaid`; Markdown viewers that
support Mermaid (GitHub, GitLab, Notion, Obsidian) draw it from the code block.

## A flowchart built in GUESS

Nodes and links made in code; labels, shapes, a dotted labelled link and colours come through as Mermaid syntax.

```python
remove(g.nodes)
for i, step in enumerate(["Collect", "Clean", "Model", "Report"]):
    addNode(step, x=i * 120, y=0, color="225,235,250", strokecolor="70,110,170")
for a, b in [(Collect, Clean), (Clean, Model), (Model, Report)]:
    addDirectedEdge(a, b)
back = addDirectedEdge(Report, Clean)
back.linestyle = "dotted"
back.label = "revise"
Model.style = "diamond"
Report.color = "255,224,178"
exportMermaid("pipeline.mmd", direction="LR")
```

```mermaid
flowchart LR
    Collect(("Collect"))
    Clean(("Clean"))
    Model{"Model"}
    Report(("Report"))
    Collect --> Clean
    Clean --> Model
    Model --> Report
    Report -.->|"revise"| Clean
    classDef c0 fill:#e1ebfa,stroke:#466eaa
    class Collect,Clean,Model c0
    classDef c1 fill:#ffe0b2,stroke:#466eaa
    class Report c1
```

## Communities as subgraphs

The Florentine families, with Louvain communities as Mermaid subgraphs (`clusters=` names the field) and as colours (`classDef`).

```python
makeFromGDF('florentine.gdf')
louvainClusters(seed=1)
colorize(louvain_class)
Medici.style = "diamond"
exportMermaid("florentine.mmd", direction="LR", clusters="louvain_class")
```

```mermaid
flowchart LR
    subgraph sg0 ["louvain_class 0"]
        Acciaiuoli(("Acciaiuoli"))
        Medici{"Medici"}
        Barbadori(("Barbadori"))
        Ridolfi(("Ridolfi"))
        Tornabuoni(("Tornabuoni"))
    end
    subgraph sg1 ["louvain_class 1"]
        Castellani(("Castellani"))
        Peruzzi(("Peruzzi"))
        Strozzi(("Strozzi"))
        Bischeri(("Bischeri"))
    end
    subgraph sg2 ["louvain_class 2"]
        Albizzi(("Albizzi"))
        Guadagni(("Guadagni"))
        Ginori(("Ginori"))
        Lamberteschi(("Lamberteschi"))
    end
    subgraph sg3 ["louvain_class 3"]
        Salviati(("Salviati"))
        Pazzi(("Pazzi"))
    end
    Acciaiuoli --- Medici
    Medici --- Barbadori
    Medici --- Ridolfi
    Medici --- Tornabuoni
    Medici --- Albizzi
    Medici --- Salviati
    Castellani --- Peruzzi
    Castellani --- Strozzi
    Castellani --- Barbadori
    Peruzzi --- Strozzi
    Peruzzi --- Bischeri
    Strozzi --- Ridolfi
    Strozzi --- Bischeri
    Ridolfi --- Tornabuoni
    Tornabuoni --- Guadagni
    Albizzi --- Ginori
    Albizzi --- Guadagni
    Salviati --- Pazzi
    Bischeri --- Guadagni
    Guadagni --- Lamberteschi
    classDef c0 fill:#c95293
    class Acciaiuoli,Medici,Barbadori,Ridolfi,Tornabuoni c0
    classDef c1 fill:#7cab5b
    class Castellani,Peruzzi,Strozzi,Bischeri c1
    classDef c2 fill:#cb7441
    class Albizzi,Guadagni,Ginori,Lamberteschi c2
    classDef c3 fill:#8479cd
    class Salviati,Pazzi c3
```

## Round trip: analyse a diagram

A Mermaid architecture chart (services.mmd) read into GUESS, its single points of failure found with `cutNodes()` and painted red, and written back.

```python
makeFromMermaid("services.mmd")
g.nodes.color = "236,236,255"
cutNodes().color = "255,170,170"
cutNodes().strokecolor = "200,40,40"
exportMermaid("services-risk.mmd", direction="LR")
```

```mermaid
flowchart LR
    web["Web app"]
    gw{{"API gateway"}}
    mobile["Mobile app"]
    auth("Auth")
    orders("Orders")
    search("Search")
    pay("Payments")
    db[("Orders DB")]
    idx[("Search index")]
    bank[/"Bank API"/]
    users[("Users DB")]
    web --> gw
    mobile --> gw
    gw --> auth
    gw --> orders
    gw --> search
    orders --> pay
    orders --> db
    search --> idx
    pay --> bank
    auth --> users
    classDef c0 fill:#ececff,stroke:#9370db,color:#000000
    class web,mobile,db,idx,bank,users c0
    classDef c1 fill:#ffaaaa,stroke:#c82828,color:#000000
    class gw,auth,orders,search,pay c1
```
