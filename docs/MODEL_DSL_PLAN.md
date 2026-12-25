# Plan: model formulas in Gython

Status: steps 1-5 built 2026-12-24 (option A with option B), plus
`constraints=` written as a formula and `offset(term)` in object form from
step 6. Step 6's operator terms (F, S, Symmetrize, Sum, interactions,
field expressions) built 2026-12-24; Prod and step 7 are not started. See
"Built" at the end.

## Why

R's model formulas (`net ~ edges + nodematch("club")`) are objects: they
can be edited (`update`), reused (`summary`, `simulate`, `gof`), nested in
operators (`F()`, `a:b`) and checked when written. GUESS takes a string,
`ergm("edges + nodematch(club)")`: typos show up only when the fit runs,
the editor can't help inside the quotes, renaming a field doesn't follow
into formulas, and nothing can be built from pieces.

Gython already has the advantage around the model (fields are bare names,
subgraphs are one expression, results land on the drawing). Formulas as
objects would give it R's advantage too, and the same objects can serve
every modeling command, not just ERGM.

## What it looks like

```python
f = ergm(edges + mutual + nodematch(club, diff=true) + gwesp(0.5))
f2 = ergm(f.model + nodecov(age))             # extend, as R's update()
f3 = ergm(f.model - mutual)                   # drop a term
ergmStats(edges + triangle)                   # summary(net ~ ...)
m = model(edges + nodematch(club))            # a formula kept for later
simulateERGM(m, coef=[-3, 2], count=10)
tergm(form=edges + nodematch(club), persist=edges, states=["w1", "w2"])
ergm("edges + gwesp(0.5)")                    # strings keep working
```

Errors point at the term: `nodematch(clb)` gives "no node field 'clb'"
when the line is compiled, with the term underlined. The editor
autocompletes term names inside model calls, and the `…` panel lists a
term's options (`diff=`, `levels=`, `type=`).

## The name collision problem

Term names are ordinary words. Today, with the sample graphs and the
cookbook data loaded, two collide with existing names: `degree` (a node
field on every graph) and `density` (a command). Any user field can add
more: a field called `triangle`, `balance`, `cycle`, `sender`, `isolates`
or `concurrent` is plausible. And term arguments must stay fields:
`nodecov(degree)` means the degree *field*.

### Option A: scoped names inside model calls (recommended)

Gython's compiler (`py/guess/compiler.py`) already rewrites the syntax
tree. Add one rule: in the formula argument of a modeling command, and in
`model(...)`, a name in *term position* means the term:

- term position = a bare name or a call at the top of a `+`/`-` chain, or
  inside an operator term (`F(...)`, `Sum(...)`, `offset(...)`)
- *argument position* (inside a term's parentheses) resolves as usual,
  fields first: `nodecov(degree)` is the degree field, `edgecov(clubs)` a
  graph or variable

This is what R does (its formulas are not evaluated as ordinary code), so
statnet users find exactly the names they know. Outside model calls
nothing changes: `degree` is still the field, `density()` still the
command.

- for: statnet's names unchanged; no prefixes; old scripts unaffected
- against: one rule of "magic" to learn; a term written *outside* a model
  call (`t = gwesp(0.5)`) needs `model(gwesp(0.5))` or option B
- edge case: a user variable holding a formula (`base = model(edges)`)
  used inside a call (`ergm(base + mutual)`) must resolve to the variable,
  not a term: in term position, a name that is a term name *and* holds a
  `Formula` value uses the value; any other value is shadowed by the term
  (with a one-line note in the output the first time, naming both)

### Option B: a namespace prefix

Terms live under one name, e.g. `t.edges + t.nodematch(club) + t.gwesp(0.5)`
(or `ergm.edges`, or `terms.edges`). No compiler rule; works anywhere;
no ambiguity at all.

- for: explicit; trivial to implement; plays well with plain Python tools
- against: noisy; unlike statnet; `t` is itself a likely variable name
  (`ergm.` is longer but safe)

### Option C: rename the colliding terms

`degree(k)` becomes `deg(k)`, `density` becomes `edgedensity`, and so on.

- for: no rule, no prefix
- against: breaks statnet names (the point of matching them is that
  workshop code and papers carry over); new user fields keep creating new
  collisions

### Option D: make colliding objects double as terms

`degree` the field becomes callable (`degree(1)` gives the term) and
`density` the function grows a `+`.

- against: brittle and surprising (`degree + 1` already means arithmetic
  on fields); rejected

### Recommendation

A, with B as the explicit spelling that always works (`ergm.edges`; the
compiler rule just inserts it). Strings stay accepted forever and go
through the same parser, so the string and object forms can't drift.

## Steps

1. **Term and formula objects** (`py/guess/formula.py`): `Term(name, args,
   kw)`, `Formula` with `+` and `-`, equality, `repr` in statnet syntax
   (so `print(f.model)` can be pasted into R or back into GUESS). The
   string parser in ergm.py produces the same objects. Fits keep
   `f.model`.
2. **Compiler rule** for option A: the list of modeling commands and
   which argument holds a formula comes from the commands themselves
   (a `formula_args` attribute set by a decorator), not a hard-coded list.
   `model(...)` is the general wrapper. `ergm.<term>` (option B) works
   everywhere.
3. **Commands take formulas**: `ergm`, `tergm` (form/persist), `ergmGOF`,
   `simulateERGM(formula, coef=, count=)`, and new `ergmStats(formula,
   states=)` (workshop gap 2 in STATNET_WORKSHOPS.md).
4. **Checking at compile time**: unknown terms, wrong argument counts,
   unknown fields and options, reported against the term's source span.
5. **Editor**: autocomplete of terms in term position and fields in
   argument position; the `…` panel for a term's options; help on a term
   (`help(gwesp)` inside a model call shows the term, not a command).
6. **Operators** (with STATNET_PLAN step 2): `F(term, filter)`,
   `Sum`/`Prod`, interactions, `offset(term)`, and a `constraints=`
   argument written the same way (`bd(maxout=3)`, `degrees`).
7. **Other models, later**: the same objects for `relationalEvents`
   (its effects), `latentSpace(covariates=)`, `qapRegression` and
   `nodeRegression`. Regression needs a left-hand side: Python has no
   binary `~`, so `nodeRegression(seniority, age + gender)` stays two
   arguments (inside a model call `age + gender` is a term list, not
   arithmetic, by the same scoping rule).

## Risks

- The scoping rule must be visible: hovering a name in a model call says
  "ERGM term" or "field", and the first shadowing prints a note.
- Field arithmetic inside term arguments (`nodecov(age / 10)`) must keep
  working as arithmetic, since argument position is ordinary code.
- Saved histories and `saveHistory()` scripts replay through the same
  compiler, so old scripts with string formulas keep running.

## Built (2026-12-24)

- `py/guess/formula.py`: `Term`, `Formula` (+, -, equality by the printed
  form, `repr` that reads back), `Ref` (a bare name), `takes_formula`
  (sets `fn.formula_args`; the compiler reads `FORMULA_COMMANDS`), and the
  runtime helpers `gterm` / `garg` the compiler calls. Strings go through
  `ergm.read_formula` into the same objects; `parse` and
  `read_constraints` only see Formulas.
- Compiler (`_Transformer._formula`): in a formula argument, a name or call
  at the top of a +/- chain or inside `offset`/`B`/`Dyads(fix=, vary=)` is
  `__gterm__(kind, name, lambda: name, src, *args)`; bare names inside a
  term's parentheses are `__garg__(name, lambda: name)` (the value, or the
  name when nothing has it, as a string formula would read it); anything
  else is ordinary code. A term name holding a Formula/Term (bare) uses the
  variable; otherwise the term wins with a one-line note the first time
  (`degree` the field, `density` the command; builtins such as `sum`
  aren't noted). A name that isn't a term is the variable (a formula, a
  fit for `ergmGOF(f)`), or "unknown term 'x'; did you mean ...". A
  keyword a term doesn't take is a compile error at its column.
- Commands: `ergm` (formula, constraints), `tergm` (both), `ergmGOF` and
  `simulateERGM` (a fit, or a formula with `coef=`), `ergmStats(formula,
  states=, response=, bipartite=)`, `model(formula)` (not a protected
  name, so scripts keep their own `model = ...`). `ergm.<term>` is a Term
  anywhere (`help(ergm.gwesp)` shows what it counts). Fits keep
  `fit.model` (ergm and, since 2026-12-24, tergm: `Form(...) + Persist(...)`;
  `fit.formulas` stays as the operators' inner formulas).
- 2026-12-24 (STATNET_PLAN step 4): tergm's operators `Form`, `Persist`,
  `Diss`, `Cross`, `Change` are term wrappers (`formula.TERGM_OPS`; their
  argument is a formula), so `tergm(Form(edges + mutual) + Persist(edges))`
  scopes as a model; `simulateTERGM(fit, monitor=)` takes formulas in both
  arguments.
- 2026-12-24 (step 6): operator terms `F(terms, filter)`, `S(terms, nodes)`
  / `S(terms, tails, heads)`, `Symmetrize(terms, rule)`, `Sum(terms, label,
  weights=)`, interactions `a:b` and `a*b`, and field expressions as term
  arguments (`nodecov(wealth^2)`). In code, the token stage writes `:` inside
  a model command's parentheses as `**` (outside a lambda, list or dict), so
  `a:b` is `Term.__pow__`; `a*b` is `a + b + a:b`. A comparison or `not` in
  term position is `__gcmp__` (F's filter, a Term named `==`, `not`, ...); an
  expression in argument position is `__gexpr__`, an `Expr` (worked out per
  node) when it reads a field or an unbound name, else its value. Strings
  take R's spellings (`:`, `!`, `~` before an argument) through the same
  objects. Terms in ergm.py: `Filtered`, `Symmetrized`, `Sub`, `Summed`
  (interactions are a `Dyadic`).
- Editor: `Session.completions` offers terms in term position and node
  fields (edge fields for edgecov/dyadcov/fixallbut), then the term's
  options, inside a term's parentheses; `command_docs` adds `ergm.<term>`
  entries and `__formula_commands__`, which console.ts uses so hover and
  signature help inside a model call show the term, not a command.

Left:

- step 6: `Prod`, `Sum` with a weight matrix (several statistics), R's
  two-sided `S(terms, tails ~ heads)` (written `S(terms, tails, heads)`),
  interactions of dyad-dependent terms (statnet's `interact.dependent=`);
  step 7.
- the `…` argument panel doesn't list a term's options yet (completion
  does).
- errors raised when the line runs (unknown terms, fields) point at the
  line, not the term's columns; only unknown options are found at compile
  time with a column.
- ~~`simulateERGM(formula, coef=)` draws one network (no `count=`)~~:
  `count=` done 2026-12-24 (a statistics table; `save=` keeps the draws as
  states).
- ~~arithmetic on a field in a term's argument (`nodecov(age / 10)`) fails~~: done
  2026-12-24, it's a field expression worked out node by node.
- the shadowing note is once per process, not per session.
