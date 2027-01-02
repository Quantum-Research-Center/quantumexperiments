# Quantum experiments — a frontier map

An interactive map of what is known, partly known and still open about **designing quantum experiments
with graphs**: which entangled states of light can be created, how experiments that create them are
represented as graphs, how computers search for new setups, and where theory proves the search must fail.

Live site: https://quantumresearch.center/quantumexperiments/

This is the map the other frontier maps are modelled on. `index.html` has two maps of the same nodes:
a round map that places each one by branch and by the year of its earliest source, and a status map that
shows what is settled and what is open. Each node also has a generated page with the problem, what is
known, what is open, how the question got where it is, and research directions to take next.

## Branches

| Branch | What it covers |
| --- | --- |
| **Representations** | Entanglement by path identity, the bijection between experiments and graphs, weighted, coloured and hypergraph extensions, complex weights as interference, set-ups beyond photonics |
| **Target states** | GHZ, W and Dicke states, high-dimensional and asymmetric Schmidt-rank-vector states, heralded Bell and GHZ states, states for quantum simulation, state families still unsolved |
| **Limits & complexity** | Which states graphs can and cannot produce, the Krenn–Gu conjecture and the cases proved so far, \#P- and NP-hardness results, the GHZ limit in linear optics, design cost and fidelity–probability trade-offs |
| **Design algorithms** | MELVIN and random search, reinforcement-learning and projective-simulation agents, THESEUS and topological optimisation, deep dreaming, meta-design through code, AI agents as designers |
| **Extracted concepts** | Ideas drawn from computer-designed experiments: multiphoton frustrated creation, the Halo, known gadgets rediscovered in minimal graphs, and why some states cannot be produced |
| **Ancilla project** | Whether every state can be made with enough ancillas, how many are needed, qudits, and the four-qubit case |

## Statuses

| Mark | Status | Meaning |
| --- | --- | --- |
| ● | Established | Proved, derived or demonstrated, with a source |
| ◐ | Partial | Settled in some cases only |
| ◌ | Conjectured | Stated as a conjecture, not proved in general |
| ○ | Open | Posed as an unresolved question |
| ◇ | Claimed | A proposal or recent result, not yet independently confirmed (or contested) |
| ✕ | No-go | Shown impossible, or the naive statement is false |

Marks in colour (conjectured, open, claimed) are the frontier.

## Repository layout

```
index.html            the two maps, no libraries; its inline DATA is generated from claims.json
claims.json           papers and nodes: id, title, label, status, category, known, unknown, papers, evidence, related
trajectories.json     per node: overview, dated steps (precursor → origin → … → where it stands), outlook
directions.json       per node: summary and research directions
roadmap.json          the ancilla project's roadmap: its goal, stages and questions
build_problems.py     validates the data and generates problems/ and the map's DATA
problems/             generated pages — do not edit by hand
build_branches.py     lists the active git branches and their pages, with the roadmap, in branches/
branches/             branches/index.html and branches/roadmap.html are generated; the pages of branch X go in branches/X/
paper/                the ancilla paper, "Universality of quantum graphs with ancillas" (LaTeX, bibliography and PDF)
assets/               the center's logo, icon and logo font
project.json          what this project says about itself on the center's research pages
questions.md          scratch list of questions not yet on the map
.github/workflows/    GitHub Pages deployment
```

## Building

Python 3 only, no dependencies:

```bash
python3 build_problems.py
```

It checks the data, then rebuilds `problems/` from scratch and refreshes the data embedded in
`index.html`. Open `index.html` in a browser, or serve the folder (for example `python3 -m http.server`).

`python3 build_branches.py` refreshes the list of active branches from `origin` and writes the roadmap
page. The deployment runs it too.

The paper builds with `pdflatex ancilla; bibtex ancilla; pdflatex ancilla; pdflatex ancilla` in `paper/`.

## Adding or changing a node

1. Add any new sources to `papers` in `claims.json` (key, title, authors, year, venue, url, summary, short).
2. Add the node to `claims` with an `id` that is unique, one of the six branch keys in `category`
   (`representation`, `states`, `limits`, `design`, `understanding`, `ancilla`) and one of the six statuses.
3. Add its trajectory to `trajectories.json` and its research directions to `directions.json`, keyed by the node id.
   Every node needs at least one paper, because the round map places it by year.
4. Run `python3 build_problems.py` and commit the data together with the regenerated files.

Statuses are judged from each source's abstract, results and outlook and from later work; nothing here
re-derives proofs or re-runs experiments. Research directions are suggestions, not results.

## Maths

Formulas and variables in the JSON files are TeX between `\\(` and `\\)` (the backslash is doubled in JSON),
and MathJax sets them on every page. The build stops at maths outside TeX.

## Licence

See [LICENSE](LICENSE).
