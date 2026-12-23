"""Organization-design measures on an ORA meta-network (see metanet), written
from the formulas CMU CASOS published for ORA:

    congruence()           needs/waste congruence (agent, task, organization), strict, communication,
                           social-technical and individual congruence
    workload()             actual and potential workload, cognitive demand, personnel cost
    exclusivity()          knowledge/resource/task exclusivity, knowledge/resource access index
    taskCompletion()       task completion, negotiation, under-supply (knowledge, resource, overall)
    situationAwareness()   shared situation awareness: dyad, node and network level
    potentialErrors()      agent pairs who share tasks or knowledge but are not linked
    keyEntities()          the top nodes of each class by the measures that matter for it

Sources: Carley & Reminga (2004) "ORA: Organization Risk Analyzer", CMU-ISRI-04-106,
Appendix A ("ORA 2004" below); Carley et al. (2013) "ORA User's Guide 2013",
CMU-ISR-13-108 ("ORA 2013"); Carley et al. (2020) "ORA User's Guide 2020",
CMU-ISR-20-110, measures chapter ("ORA 2020").

Notation as in those reports: AA agent x agent, AT agent x task, AK agent x
knowledge, AR agent x resource, KT = AK-like knowledge x task (the transpose
of metanet's TK block), RT likewise, TT task x task; ~X is "X == 0". Every
block is used binary (any tie = 1). A ratio whose denominator is 0 is 0.

relation= picks ties by their relation field: one value for every block
(relation="advice"), or by block (relation={"AA": "advice"}: only advice
between agents, all the agent-task, agent-knowledge, ... ties).
"""
import numpy as np

from . import igr
from .algorithms import _nx
from .metanet import block, blocks, class_field, class_order
from .model import DOUBLE, INT, GuessError

CLASS_ARGS = ("agent", "task", "knowledge", "resource")


# ---- helpers ------------------------------------------------------------------

def _div(a, b):
    """a / b elementwise, 0 where b == 0."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return np.divide(a, b, out=np.zeros(np.broadcast(a, b).shape), where=b != 0)


def _offdiag(M):
    M = np.array(M, float)
    np.fill_diagonal(M, 0)
    return M


def _get(session, agent, task, knowledge, resource, relation, need=("A",)):
    """Binary blocks, KT and RT the usual way round, and the node lists."""
    B, N = blocks(session, agent, task, knowledge, resource, relation)
    names = dict(zip("ATKR", (agent, task, knowledge, resource)))
    for k in need:
        if not N[k]:
            f = class_field(session)
            raise GuessError(f"no nodes of class {names[k]!r} (classes: {', '.join(map(repr, class_order(f.distinct)))}); "
                             f"name yours with {dict(A='agent', T='task', K='knowledge', R='resource')[k]}=")
    b = {k: (v > 0).astype(float) for k, v in B.items()}
    b["AA"] = _offdiag(b["AA"])
    b["TT"] = _offdiag(b["TT"])
    b["KT"], b["RT"] = b["TK"].T, b["TR"].T
    return b, N


def _has(*ms):
    return all(m.size and m.any() for m in ms)


def _eig(M):
    """Eigenvector centrality of a square matrix: power iteration on M' + I, unit length (as networkx)."""
    n = len(M)
    x = np.full(n, 1.0 / n) if n else np.zeros(0)
    for _ in range(1000):
        y = x + M.T @ x
        y /= np.linalg.norm(y) or 1
        if np.abs(y - x).sum() < n * 1e-10:
            return y
        x = y
    return x


# ---- the measures (pure: blocks in, numbers out) ------------------------------

def needs_waste(b):
    """Needs and waste congruence (ORA 2013 pp.811-818, 951-965, 1045-1052; ORA 2020
    pp.1092-1095, 1243-1257, 1331-1334; after Lee & Carley 2004, CMU-ISRI-04-117).
    For knowledge (resources: AR, RT):
      agent i:  NK = AT*KT' (tasks of i needing k)
                needs = sum(NK(i,:) .* ~AK(i,:)) / sum(NK(i,:))
                waste = sum(AK(i,:) .* ~NK(i,:)) / sum(AK(i,:))
      task t:   S = AT'*AK (agents on t knowing k)
                needs = sum(KT'(t,:) .* ~S(t,:)) / sum(KT'(t,:))
                waste = sum(S(t,:) .* ~KT'(t,:)) / sum(S(t,:))
      organization: the same sums over all agents (tasks) before dividing.
    Reading: ORA 2020 prints agent waste over sum(NK(i,:)); we follow ORA 2013 and
    the stated description ("fraction of the total knowledge of the agent"),
    sum(AK(i,:)), which keeps it in [0,1]. NK and S are counts, as printed."""
    out = {"agent": {}, "task": {}, "org": {}}
    for x, AX, XT in (("knowledge", b["AK"], b["KT"]), ("resource", b["AR"], b["RT"])):
        NK = b["AT"] @ XT.T
        S = b["AT"].T @ AX
        out["agent"][x + "_needs"] = _div((NK * (AX == 0)).sum(1), NK.sum(1))
        out["agent"][x + "_waste"] = _div((AX * (NK == 0)).sum(1), AX.sum(1))
        out["task"][x + "_needs"] = _div((XT.T * (S == 0)).sum(1), XT.sum(0))
        out["task"][x + "_waste"] = _div((S * (XT.T == 0)).sum(1), S.sum(1))
        out["org"][f"agent {x} needs"] = float(_div((NK * (AX == 0)).sum(), NK.sum()))
        out["org"][f"agent {x} waste"] = float(_div((AX * (NK == 0)).sum(), AX.sum()))
        out["org"][f"task {x} needs"] = float(_div((XT.T * (S == 0)).sum(), XT.sum()))
        out["org"][f"task {x} waste"] = float(_div((S * (XT.T == 0)).sum(), S.sum()))
    return out


def strict(b, AX, XT):
    """Strict knowledge (resource) congruence (ORA 2004 'Knowledge Congruence' p.24;
    ORA 2020 p.1325): KAT = [AK'*AT > 0]; d = cells where KAT and KT differ,
    / (|K| |T|); congruence = 1 - d. Reading: ORA 2020 prints d alone, but says the
    measure is 1 at perfect congruence, as 1 - d is."""
    KAT = (AX.T @ b["AT"]) > 0
    return float(1 - _div((KAT != (XT > 0)).sum(), XT.size)) if XT.size else 0.0


def need_to_talk(b):
    """ORA's three reasons agents need to communicate (ORA 2004 p.24; ORA 2020 p.1146):
    handoff H = AT*TT*AT', co-assignment C = AT*AT', negotiation N = AT*Z*AR' with
    Z = [AT'*AR - RT' < 0] (likewise for knowledge; ORA 2020 uses both when both exist).
    Returns Q = [(H+H') + C + (N+N') > 0], diagonal 0."""
    AT = b["AT"]
    H = AT @ b["TT"] @ AT.T
    Q = H + H.T + AT @ AT.T
    for AX, XT in ((b["AK"], b["KT"]), (b["AR"], b["RT"])):
        if AX.size:
            Nn = AT @ ((AT.T @ AX - XT.T) < 0) @ AX.T
            Q = Q + Nn + Nn.T
    return _offdiag(Q > 0)


def congruences(b):
    """Network-level congruence and per-agent communication / individual congruence.
      communication congruence (ORA 2004 p.24; ORA 2020 p.1146): 1 - hamming(Q, AA) / (|A|(|A|-1))
      communication (ORA 2004 p.23; ORA 2020 p.1144): rowsum([AA + Q > 0]) / (|A| - 1)
      social technical congruence (ORA 2020 p.1323; Cataldo et al. 2006):
          CR = AT*TT*AT', CA = AA; sum([CR .* CA > 0]) / sum([CR > 0])
      individual congruence (ORA 2020 p.1201): S = [CR .* CA > 0], BCR = [CR > 0];
          (rowsum(S) + colsum(S)) / (rowsum(BCR) + colsum(BCR))
      weighted individual congruence (ORA 2020 p.1372): the same with S = CR .* CA.
    Reading: CR's diagonal (an agent with itself) is left out. Weighted individual
    congruence follows the printed formula, so it can exceed 1 when an agent's
    tasks depend on several of another's."""
    AA, n = b["AA"], len(b["AA"])
    Q = need_to_talk(b)
    CR = _offdiag(b["AT"] @ b["TT"] @ b["AT"].T)
    S, BCR, W = (CR * AA > 0), CR > 0, CR * AA
    out = {"communication congruence": float(1 - _div((Q != (AA > 0)).sum(), n * (n - 1))),
           "social technical congruence": float(_div(S.sum(), BCR.sum()))}
    node = {"agent_communication": _div(((AA + Q) > 0).sum(1), n - 1),
            "individual_congruence": _div(S.sum(1) + S.sum(0), BCR.sum(1) + BCR.sum(0)),
            "weighted_congruence": _div(W.sum(1) + W.sum(0), BCR.sum(1) + BCR.sum(0))}
    return out, node


def workloads(b):
    """Workload (ORA 2004 pp.18, 33; ORA 2020 pp.1091, 1217, 1226, 1280):
      actual knowledge workload  = [AK*KT*AT'](i,i) / sum(KT)
      potential knowledge workload = rowsum(AK*KT) / sum(KT)
      resource versions with AR, RT; workload / potential workload with [AK AR] and [KT; RT].
    Personnel cost (ORA 2004 p.33; ORA 2020 p.1273):
      (colsum(AA)(i) + rowsum(AK) + rowsum(AR) + rowsum(AT)) / ((|A|-1) + |K| + |R| + |T|)."""
    AT = b["AT"]
    out = {}
    for tag, AX, XT in (("knowledge_", b["AK"], b["KT"]), ("resource_", b["AR"], b["RT"]),
                        ("", np.hstack([b["AK"], b["AR"]]), np.vstack([b["KT"], b["RT"]]))):
        P = AX @ XT
        out[tag + "workload" if tag else "actual_workload"] = _div(np.einsum("it,it->i", P, AT), XT.sum())
        out[tag + "potential"] = _div(P.sum(1), XT.sum())
    out["potential_workload"] = out.pop("potential")
    n = len(b["AA"])
    out["personnel_cost"] = _div(b["AA"].sum(0) + b["AK"].sum(1) + b["AR"].sum(1) + AT.sum(1),
                                 (n - 1) + b["AK"].shape[1] + b["AR"].shape[1] + AT.shape[1])
    return out


def cognitive_demand(b):
    """Cognitive demand (ORA 2013 pp.849-850; Carley & Ren 2001; Carley 2002): the
    average of the terms whose networks exist (have a tie), x1 always:
      x1 = rowsum(AA) / (|A|-1)              x2 = rowsum(AT) / |T|
      x3 = (rowsum(ATA) - ATA(i,i)) / (|T|(|A|-1)),  ATA = AT*AT'
      x4 = rowsum(AR) / |R|                  x5 = rowsum(AK) / |K|
      x6 = rowsum(AT*RT') / (|T||R|)         x7 = rowsum(AT*KT') / (|T||K|)
      x8 = hamming(AR(i,:), [AT*RT' > 0](i,:)) / |R|      x9 likewise for knowledge
      x10 = v(i) / (|A||T|(|T|-1)),  w = colsum(AT), s = (T+T')w, v = AT*s
    The published weights are equal (a plain average). Reading: T+T' is taken
    binary (the underlying task network), which keeps x10 in [0,1]."""
    AA, AT, AK, AR, TT = b["AA"], b["AT"], b["AK"], b["AR"], b["TT"]
    nA, nT, nK, nR = len(AA), AT.shape[1], AK.shape[1], AR.shape[1]
    terms = [_div(AA.sum(1), nA - 1)]
    if _has(AT):
        ATA = AT @ AT.T
        terms += [AT.sum(1) / nT, _div(ATA.sum(1) - np.diag(ATA), nT * (nA - 1))]
    if _has(AR):
        terms.append(AR.sum(1) / nR)
    if _has(AK):
        terms.append(AK.sum(1) / nK)
    for AX, XT, n in ((AR, b["RT"], nR), (AK, b["KT"], nK)):
        if _has(AT, XT):
            ATX = AT @ XT.T
            terms.append(ATX.sum(1) / (nT * n))
    for AX, XT, n in ((AR, b["RT"], nR), (AK, b["KT"], nK)):
        if _has(AX, AT, XT):
            terms.append(((AX > 0) != (AT @ XT.T > 0)).sum(1) / n)
    if _has(AT, TT) and nT > 1:
        v = AT @ (((TT + TT.T) > 0) @ AT.sum(0))
        terms.append(v / (nA * nT * (nT - 1)))
    return np.mean(terms, axis=0)


def exclusivities(b):
    """Exclusivity and access index (Ashworth & Carley 2003; ORA 2004 pp.18, 28; ORA 2020
    pp.1218, 1308):
      knowledge exclusivity(i) = sum_k AK(i,k) exp(1 - colsum(AK)(k))   (resource: AR, task: AT)
      knowledge access index(i) = 1 if K_i or some j with K_j has AA(j,i), where
          K_i = agent i alone knows some k (colsum(AK)(k) = 1) and rowsum(AA)(i) = 1.
    Exclusivity is a sum, not bounded by 1."""
    out = {}
    for x, M in (("knowledge", b["AK"]), ("resource", b["AR"]), ("task", b["AT"])):
        out[x + "_exclusivity"] = (M * np.exp(1 - M.sum(0))).sum(1) if M.size else np.zeros(len(M))
    AA = b["AA"]
    for x, M in (("knowledge", b["AK"]), ("resource", b["AR"])):
        K = ((M * (M.sum(0) == 1)).sum(1) > 0) & (AA.sum(1) == 1) if M.size else np.zeros(len(AA), bool)
        out[x + "_access"] = (K | ((AA * K[:, None]).sum(0) > 0)).astype(int)
    return out


def completion(b):
    """Task completion, negotiation, under-supply (ORA 2004 pp.29, 35-36; ORA 2020
    pp.1221-1228, 1265). Need = AT'*AK - KT'; I = tasks with some Need < 0:
      knowledge task completion = (|T| - |I|) / |T|; knowledge negotiation = |I| / |T|
      knowledge under supply = sum over tasks of #{k: Need(t,k) < 0} / |T|  (ORA 2004;
          ORA 2020's printed formula does not type-check, so not used)
      resource versions with AR, RT; overall task completion = mean of those defined.
    A version is defined when its blocks have ties."""
    out = {}
    nT = b["AT"].shape[1]
    for x, AX, XT in (("knowledge", b["AK"], b["KT"]), ("resource", b["AR"], b["RT"])):
        if not (nT and _has(AX, XT)):
            continue
        short = (b["AT"].T @ AX - XT.T) < 0
        bad = short.any(1).sum()
        out[f"{x} task completion"] = (nT - bad) / nT
        out[f"{x} negotiation"] = bad / nT
        out[f"{x} under supply"] = short.sum() / nT
    done = [out[k] for k in ("knowledge task completion", "resource task completion") if k in out]
    if done:
        out["overall task completion"] = float(np.mean(done))
    return {k: float(v) for k, v in out.items()}


def ssa(AA, P, S, alpha=1.0, beta=1.0, delta=1.0, gamma=1.0, mu=1.0):
    """Shared situation awareness (ORA 2013 p.1028; ORA 2020 p.1318; Graham 2005):
      SSA(i,j) = alpha e(i) e(j) + beta P(i,j) + delta S(i,j) / (gamma G(i,j)) + mu A(i,j) A(j,i)
    e = eigenvector centrality and G = geodesic distance on A (interaction), P
    proximity and S social similarity networks. Node: rowsum(SSA) / max; network:
    mean of the node values. Reading: i = j is left out; an unreachable pair's
    distance term is 0; the weights are not published (default 1); e is unit length."""
    n = len(AA)
    e = _eig(AA)
    nx = _nx()
    G = igr.distance_matrix(nx.from_numpy_array(AA, create_using=nx.DiGraph), nodes=range(n))
    D = _offdiag(alpha * np.outer(e, e) + beta * P + _div(delta * S, np.where(np.isinf(G), 0, gamma * G))
                 + mu * AA * AA.T)
    node = _div(D.sum(1), D.sum(1).max() if n else 0)
    return D, node, float(node.mean()) if n else 0.0


def similar_pairs(b, similarity=0.5):
    """Agent pairs expected to interact but not linked in AA (either way)."""
    AK, AT, AA = b["AK"], b["AT"], b["AA"]
    C = AT @ AT.T
    common = AK @ AK.T
    k = AK.sum(1)
    jac = _div(common, k[:, None] + k[None, :] - common)
    exp = _div((AK == 0).astype(float) @ AK.T, (AK.shape[1] - k)[:, None])   # CE(i,j): j knows what i lacks
    out = []
    for i in range(len(AA)):
        for j in range(i + 1, len(AA)):
            if not (AA[i, j] or AA[j, i]) and (C[i, j] > 0 or (k[i] and k[j] and jac[i, j] >= similarity)):
                out.append((i, j, int(C[i, j]), float(jac[i, j]), float(exp[i, j]), float(exp[j, i])))
    return sorted(out, key=lambda r: (-r[2], -r[3]))


def _agent_centrality(AA):
    nx = _nx()
    n = len(AA)
    G = nx.from_numpy_array(AA)
    bc = igr.nx_betweenness(G, normalized=True) if n else {}
    return {"degree": _div(((AA + AA.T) > 0).sum(1), n - 1),
            "betweenness": np.array([bc[i] for i in range(n)]), "eigenvector": _eig(((AA + AA.T) > 0) * 1.0)}


def key_measures(session, agent, task, knowledge, resource, relation):
    """{class: {measure: {node: value}}} for keyEntities."""
    b, N = _get(session, agent, task, knowledge, resource, relation, need=())
    out = {}
    if N["A"]:
        m = _agent_centrality(b["AA"])
        m["cognitive demand"] = cognitive_demand(b)
        m["workload"] = workloads(b)["actual_workload"]
        ex = exclusivities(b)
        for x in ("knowledge", "resource", "task"):
            m[f"{x} exclusivity"] = ex[x + "_exclusivity"]
        out[agent] = {k: dict(zip(N["A"], v)) for k, v in m.items()}
    nA, nT = max(len(N["A"]), 1), max(len(N["T"]), 1)
    for key, cls, AX, XT in (("K", knowledge, b["AK"], b["KT"]), ("R", resource, b["AR"], b["RT"])):
        if N[key]:
            lacking = ((b["AT"].T @ AX - XT.T) < 0).sum(0) if N["T"] else np.zeros(len(N[key]))
            out[cls] = {"agents": dict(zip(N[key], AX.sum(0) / nA)), "tasks": dict(zip(N[key], XT.sum(1) / nT)),
                        "sole holder": dict(zip(N[key], (AX.sum(0) == 1).astype(float))),
                        "shortfall": dict(zip(N[key], lacking / nT))}
    if N["T"]:
        nw = needs_waste(b)["task"]
        out[task] = {"agents": dict(zip(N["T"], b["AT"].sum(0) / nA)),
                     "knowledge needs": dict(zip(N["T"], nw["knowledge_needs"])),
                     "resource needs": dict(zip(N["T"], nw["resource_needs"])),
                     "precedence": dict(zip(N["T"], _div(b["TT"].sum(1), len(N["T"]) - 1)))}
    f = class_field(session)
    gr = session.graph
    for cls in class_order(f.distinct):
        if cls in out:
            continue
        ns = [x for x in gr._nodes_list() if f.get(x) == cls]
        out[cls] = {"degree": {x: len(x._inc) / max(len(gr._nodes_list()) - 1, 1) for x in ns}}
    return out


# ---- commands -----------------------------------------------------------------

def install(session):
    def cmd(fn):
        session.register_command(fn.__name__, fn)
        return fn

    def store(nodes, values, ftype=DOUBLE):
        gr = session.graph
        for name, vals in values.items():
            f = gr.node_schema.get(name) or gr.addNodeField(name, ftype, 0 if ftype == INT else 0.0)
            for v, x in zip(nodes, vals):
                f.set(v, int(x) if ftype == INT else float(x))

    def r(x):
        return round(float(x), 4)

    def show(nodes, values, count=10):
        cols = list(values)
        order = sorted(range(len(nodes)), key=lambda i: -values[cols[0]][i])[:count]
        more = f" (top {count} of {len(nodes)} by {cols[0]})" if len(nodes) > count else ""
        session.say_table(["node"] + cols, [[nodes[i]] + [r(values[c][i]) for c in cols] for i in order], more or None)

    def pairs(d, title=None):
        session.say_table(["measure", "value"], [[k, r(v)] for k, v in d.items()], title)

    @cmd
    def congruence(agent="agent", task="task", knowledge="knowledge", resource="resource", relation=None):
        """Measures how well who-knows-what and who-has-what match
        what the tasks need, as ORA does on a meta-network (see metaNetwork):
          node fields, on agents and on tasks:
            knowledge_needs   share of the knowledge needed (by an agent's tasks;
                              by a task) that is missing (0 = nothing missing)
            knowledge_waste   share of the knowledge held (by an agent; brought to
                              a task by its agents) that is not needed
            resource_needs, resource_waste   the same for resources
          node fields on agents:
            agent_communication   share of other agents it talks to or must (handoff,
                                  shared task, negotiation)
            individual_congruence, weighted_congruence   share of its coordination
                              needs (AT*TT*AT') met by an actual tie
        Returns and prints the network values: the organization's needs and
        waste (agent and task views), strict knowledge/resource congruence
        (1 = knowledge supplied to tasks exactly when needed), communication
        congruence and social technical congruence.
        Formulas from ORA's technical reports (CMU-ISRI-04-106, CMU-ISR-13-108,
        CMU-ISR-20-110); help in the module orgdesign for each formula.

        Arguments:
            agent      the class name of agents (the value of the
                       meta-network's class field)
            task       the class name of tasks
            knowledge  the class name of knowledge
            resource   the class name of resources
            relation   only ties with this relation value count, or a dict by
                       block, e.g. {"AA": "advice"} (A agent, T task, K
                       knowledge, R resource: only advice ties between agents,
                       every tie in the other blocks); default: every tie"""
        b, N = _get(session, agent, task, knowledge, resource, relation, need=("A", "T"))
        nw = needs_waste(b)
        store(N["A"], nw["agent"])
        store(N["T"], nw["task"])
        net, node = congruences(b)
        store(N["A"], node)
        out = dict(nw["org"])
        out["strict knowledge congruence"] = strict(b, b["AK"], b["KT"])
        out["strict resource congruence"] = strict(b, b["AR"], b["RT"])
        out.update(net)
        pairs(out, "congruence")
        return out

    @cmd
    def workload(agent="agent", task="task", knowledge="knowledge", resource="resource", relation=None, count=10):
        """Gives each agent of a meta-network (see metaNetwork) ORA's
        load measures as node fields:
          actual_workload, knowledge_workload, resource_workload   the knowledge and
              resources its tasks use, / all the task requirements
          potential_workload, knowledge_potential, resource_potential   the same
              if it did every task
          cognitive_demand   ORA's emergent-leader score: the average of up to
              ten normalized terms (contacts, tasks, co-workers, resources,
              knowledge, what its tasks need, what it must negotiate for,
              task dependencies)
          personnel_cost     ties from agents + its knowledge, resources and
              tasks, / the most it could have
        Prints the top agents by cognitive demand and returns the
        cognitive_demand field.

        Arguments:
            agent      the class name of agents (the value of the
                       meta-network's class field)
            task       the class name of tasks
            knowledge  the class name of knowledge
            resource   the class name of resources
            relation   only ties with this relation value count, or a dict by
                       block, e.g. {"AA": "advice"} (A agent, T task, K
                       knowledge, R resource: only advice ties between agents,
                       every tie in the other blocks); default: every tie
            count      how many agents to print"""
        b, N = _get(session, agent, task, knowledge, resource, relation)
        vals = {"cognitive_demand": cognitive_demand(b), **workloads(b)}
        store(N["A"], vals)
        show(N["A"], vals, int(count))
        return session.graph.node_schema["cognitive_demand"]

    @cmd
    def exclusivity(agent="agent", task="task", knowledge="knowledge", resource="resource", relation=None, count=10):
        """Finds single points of failure among the agents of a
        meta-network (see metaNetwork), as node fields:
          knowledge_exclusivity, resource_exclusivity, task_exclusivity
              sum over its items of exp(1 - how many agents have that item):
              1 for each item only it has, less the more others share it
          knowledge_access, resource_access   1 if it alone has some item and
              has a single contact, and for that contact (the access index)
        Prints the top agents and returns the knowledge_exclusivity field.

        Arguments:
            agent      the class name of agents (the value of the
                       meta-network's class field)
            task       the class name of tasks
            knowledge  the class name of knowledge
            resource   the class name of resources
            relation   only ties with this relation value count, or a dict by
                       block, e.g. {"AA": "advice"} (A agent, T task, K
                       knowledge, R resource: only advice ties between agents,
                       every tie in the other blocks); default: every tie
            count      how many agents to print"""
        b, N = _get(session, agent, task, knowledge, resource, relation)
        vals = exclusivities(b)
        store(N["A"], {k: v for k, v in vals.items() if k.endswith("exclusivity")})
        store(N["A"], {k: v for k, v in vals.items() if k.endswith("access")}, INT)
        show(N["A"], vals, int(count))
        return session.graph.node_schema["knowledge_exclusivity"]

    @cmd
    def taskCompletion(agent="agent", task="task", knowledge="knowledge", resource="resource", relation=None):
        """Asks whether the agents on each task of a
        meta-network (see metaNetwork) have what it needs. Returns and prints:
          knowledge (resource) task completion   share of tasks whose agents
              have all the knowledge (resources) they need
          overall task completion   the mean of those two
          knowledge (resource) negotiation   share of tasks that must borrow
              some (1 - completion)
          knowledge (resource) under supply   missing items per task
        A version is left out when its networks have no ties.

        Arguments:
            agent      the class name of agents (the value of the
                       meta-network's class field)
            task       the class name of tasks
            knowledge  the class name of knowledge
            resource   the class name of resources
            relation   only ties with this relation value count, or a dict by
                       block, e.g. {"AA": "advice"} (A agent, T task, K
                       knowledge, R resource: only advice ties between agents,
                       every tie in the other blocks); default: every tie"""
        b, _ = _get(session, agent, task, knowledge, resource, relation, need=("A", "T"))
        out = completion(b)
        if not out:
            raise GuessError(f"taskCompletion needs {task}-{knowledge} or {task}-{resource} ties, and the agents'")
        pairs(out, "task completion")
        return out

    @cmd
    def situationAwareness(interaction=None, proximity=None, similarity=None, alpha=1.0, beta=1.0,
                           delta=1.0, gamma=1.0, mu=1.0, agent="agent", name="awareness"):
        """ORA's shared situation awareness (Graham 2005): for each pair of agents
          SSA(i,j) = alpha e(i)e(j) + beta P(i,j) + delta S(i,j)/(gamma d(i,j)) + mu [i and j both ways linked]
        e eigenvector centrality and d distance in the interaction network, P
        and S the proximity and similarity ties. Each agent's row sum / the
        largest goes into a node field; returns {"network": mean awareness,
        "dyad": matrix, "agents": nodes}. ORA does not publish default
        weights: they are 1.

        Arguments:
            interaction  the relation value of the agent ties that make the
                         interaction network (default: every agent tie)
            proximity    the relation value of proximity ties (default: none)
            similarity   the relation value of similarity ties (default: none)
            alpha        weight of the eigenvector term
            beta         weight of the proximity term
            delta        weight of the similarity term
            gamma        divisor on distance in the similarity term
            mu           weight of the mutual-tie term
            agent        the class name of agents (the value of the
                         meta-network's class field)
            name         the node field for each agent's awareness"""
        A, nodes, _ = block(session, agent, agent, interaction)
        A = _offdiag(A > 0)
        P = _offdiag(block(session, agent, agent, proximity)[0] > 0) if proximity is not None else 0 * A
        S = _offdiag(block(session, agent, agent, similarity)[0] > 0) if similarity is not None else 0 * A
        D, node, net = ssa(A, P, S, alpha, beta, delta, gamma, mu)
        store(nodes, {str(name): node})
        print(f"shared situation awareness {r(net)} (node field {name})")
        return {"network": net, "dyad": D, "agents": nodes}

    @cmd
    def potentialErrors(similarity=0.5, agent="agent", task="task", knowledge="knowledge", relation=None):
        """Lists agent pairs of a meta-network (see
        metaNetwork) who would be expected to interact - they share a task,
        or their knowledge overlaps enough - but
        have no tie, where coordination may fail. Each row shows the shared
        tasks, the knowledge similarity and the expertise each could get from
        the other (share of what one lacks that the other knows), the
        measures ORA's Potential Errors report uses. Returns a list of dicts.

        Arguments:
            similarity  the smallest Jaccard similarity of two agents'
                        knowledge that counts as overlapping
            agent       the class name of agents (the value of the
                        meta-network's class field)
            task        the class name of tasks
            knowledge   the class name of knowledge
            relation    only ties with this relation value count, or a dict by
                        block, e.g. {"AA": "advice"} (A agent, T task, K
                        knowledge, R resource: only advice ties between agents,
                        every tie in the other blocks); default: every tie"""
        b, N = _get(session, agent, task, knowledge, "resource", relation)
        A = N["A"]
        rows = similar_pairs(b, float(similarity))
        out = [{"agents": (A[i], A[j]), "shared tasks": c, "knowledge similarity": s, "expertise": (e1, e2)}
               for i, j, c, s, e1, e2 in rows]
        session.say_table(["agent", "agent", "shared tasks", "knowledge similarity", "expertise", "back"],
                          [[A[i], A[j], c, r(s), r(e1), r(e2)] for i, j, c, s, e1, e2 in rows],
                          f"{len(rows)} unlinked pairs expected to interact")
        return out

    @cmd
    def keyEntities(count=5, compare=None, agent="agent", task="task", knowledge="knowledge",
                    resource="resource", relation=None):
        """ORA's Key Entities report for a meta-network (see metaNetwork): for
        each class, the top nodes by the measures that matter for it -
          agents      degree, betweenness, eigenvector (agent ties), cognitive
                      demand, workload, knowledge/resource/task exclusivity
          knowledge, resources   share of agents holding it, share of tasks
                      needing it, sole holder (1 if one agent has it),
                      shortfall (share of tasks needing it whose agents lack it)
          tasks       share of agents on it, knowledge and resource needs,
                      precedence ties
          other classes   degree
        A value more than 1 sd above its class's mean is marked "+". Returns
        {class: {measure: [{"node", "value", "high", "before", "change"}]}}.

        Arguments:
            count      how many top nodes per measure
            compare    a saved state (saveState): recomputes everything
                       there and adds the value then and the change
            agent      the class name of agents (the value of the
                       meta-network's class field)
            task       the class name of tasks
            knowledge  the class name of knowledge
            resource   the class name of resources
            relation   only ties with this relation value count, or a dict by
                       block, e.g. {"AA": "advice"} (A agent, T task, K
                       knowledge, R resource: only advice ties between agents,
                       every tie in the other blocks); default: every tie"""
        args = (agent, task, knowledge, resource, relation)
        before = None
        if compare is not None:
            states = getattr(session.graph, "states", {})
            if compare not in states:
                raise GuessError(f"no saved state {compare!r} (saved: {', '.join(map(repr, states)) or 'none'})")
            tmp = "__keyEntities_now"                   # a private state key, deleted below
            session.ns["saveState"](tmp)
            try:
                session.ns["loadState"](compare)
                before = key_measures(session, *args)
            finally:
                session.ns["loadState"](tmp)
                del states[tmp]
        now = key_measures(session, *args)
        out = {}
        for cls, ms in now.items():
            out[cls] = {}
            for m, vals in ms.items():
                x = np.array(list(vals.values()), float)
                hi = x.mean() + x.std() if len(x) else 0
                old = (before or {}).get(cls, {}).get(m, {})
                top = sorted(vals, key=lambda v: (-vals[v], v._id))[:int(count)]
                out[cls][m] = [{"node": v, "value": float(vals[v]), "high": bool(vals[v] > hi + 1e-12),
                                "before": (float(old[v]) if v in old else None) if before is not None else None,
                                "change": (float(vals[v] - old[v]) if v in old else None) if before is not None else None}
                               for v in top]
            ms_names = list(out[cls])
            cols = ["rank"] + ms_names
            rows = []
            for k in range(min(int(count), len(next(iter(ms.values()))))):
                row = [k + 1]
                for m in ms_names:
                    e = out[cls][m][k]
                    cell = f"{e['node']._vals.get('label') or e['node']._name} {r(e['value'])}" + (" +" if e["high"] else "")
                    if before is not None:
                        cell += " (new)" if e["before"] is None else f" ({e['change']:+.3g})"
                    row.append((cell, [e["node"]]))
                rows.append(row)
            session.say_table(cols, rows, f"key entities: {cls}" + (f" vs state {compare!r}" if before is not None else ""))
        return out
