# -*- coding: utf-8 -*-
"""Régénère data/ksm-project-plan/dag.md après le raffinement (E11 + annexes).

Source : relecture API (verify_refine.json : 127 issues + liens GET) + enregistrements
de création (convention POST : source = item bloqué, cible = bloquant) — original
state.json pour E1–T, dépendances E11 reconstruites depuis annex_data (déterministes).
Même structure et mêmes algorithmes que data/ksm-workitems/make_dag.py.
"""
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timezone

sys.path.insert(0, "/Users/p.corteel/firstmate/data/ksm-workitems")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from labels_data import LABELS
from epics_data import EPICS, US_DEPS
from features_data import FEATURES
from us_data_1 import US_PART_1
from us_data_2 import US_PART_2
from us_data_3 import US_PART_3
from us_data_4 import US_PART_4
from annex_data import E11_EPIC, E11_FEATURES, E11_US, E11_US_DEPS

USS = US_PART_1 + US_PART_2 + US_PART_3 + US_PART_4
PROJECT_URL = "https://gitlab.neosoft.fr/p.corteel/ksm"
OUT = "/Users/p.corteel/firstmate/data/ksm-project-plan/dag.md"

REFINE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(REFINE, "verify_refine.json"), encoding="utf-8") as fh:
    verify = json.load(fh)
with open("/Users/p.corteel/firstmate/data/ksm-workitems/state.json", encoding="utf-8") as fh:
    state = json.load(fh)
mapping = verify["mapping"]

issues = verify["issues"]
by_iid = {i["iid"]: i for i in issues}
assert len(issues) == 127, f"{len(issues)} issues relues, attendu 127"

epics_map = dict(state["epics"]); epics_map["E11"] = mapping["epics"]["E11"]
features_map = dict(state["features"]); features_map.update({f["code"]: mapping["features"][f["code"]] for f in E11_FEATURES})
us_map = dict(state["us"]); us_map.update({u["code"]: mapping["us"][u["code"]] for u in E11_US})

code_by_iid = {}
for c, iid in epics_map.items():
    code_by_iid[iid] = c
for c, iid in features_map.items():
    code_by_iid[iid] = c
for c, iid in us_map.items():
    code_by_iid[iid] = "US " + c
title_by_iid = {i["iid"]: i["title"] for i in issues}

# --- Dépendances (sens des POST) : originales + E11 ---
ALL_EPICS = list(EPICS) + [{"code": "E11", "slug": "e11-mcp", "title": E11_EPIC["title"], "deps": ["E1"]}]
ALL_US = USS + E11_US
ALL_US_DEPS = dict(US_DEPS)
ALL_US_DEPS.update(E11_US_DEPS)

blocked_by = defaultdict(list)
for rec in state["links"]:
    if rec["source"] not in blocked_by.get(rec["source"], []) or rec["target"] not in blocked_by[rec["source"]]:
        if rec["target"] not in blocked_by[rec["source"]]:
            blocked_by[rec["source"]].append(rec["target"])

def resolve_dep(d):
    return us_map[d[3:]] if d.startswith("US ") else epics_map[d]

e11_pairs = [(epics_map["E11"], epics_map["E1"])]
for code, deps in E11_US_DEPS.items():
    for d in deps:
        e11_pairs.append((us_map[code], resolve_dep(d)))
for src, tgt in e11_pairs:
    if tgt not in blocked_by[src]:
        blocked_by[src].append(tgt)

# Cohérence croisée GET/POST : chaque paire doit apparaître dans les liens relus.
get_pairs = set()
for iid_str, lst in verify["links"].items():
    for other in lst:
        get_pairs.add((int(iid_str), other["iid"]))
missing = [(s, t) for s in blocked_by for t in blocked_by[s] if (s, t) not in get_pairs and (t, s) not in get_pairs]
extra = [(s, t) for (s, t) in get_pairs if t not in blocked_by.get(s, []) and s not in blocked_by.get(t, [])]
if missing or extra:
    print("ANOMALIE liens — manquants:", missing, "— en trop:", extra)
    sys.exit(1)
n_links = sum(len(v) for v in blocked_by.values())
print(f"Liens cohérents : {n_links} dépendances, aucune divergence GET/POST.")

epic_of_iid = {}
for e in ALL_EPICS:
    epic_of_iid[epics_map[e["code"]]] = e["code"]
for f in FEATURES + E11_FEATURES:
    epic_of_iid[features_map[f["code"]]] = f.get("epic", "E11")
for u in ALL_US:
    epic_of_iid[us_map[u["code"]]] = u["epic"]
epic_code_by_letter = {e["code"]: e for e in ALL_EPICS}

def ref(iid):
    return f"{code_by_iid[iid]} (#{iid})"

epic_iids = set(epics_map.values())
epic_edges_solid = set()
epic_edges_dashed = set()
for blocked_iid, blockers in blocked_by.items():
    bep = epic_of_iid[blocked_iid]
    for b in blockers:
        bep2 = epic_of_iid[b]
        if bep == bep2:
            continue
        if blocked_iid in epic_iids:
            epic_edges_solid.add((bep2, bep))
        else:
            epic_edges_dashed.add((bep2, bep))
epic_edges_dashed -= epic_edges_solid  # pas de doublon plein+pointillé même sens

short = {
    "E1": "E1 Fondations", "E2": "E2 Référentiels", "E3": "E3 Projets",
    "E4": "E4 Collaborateurs", "E5": "E5 Skills", "E6": "E6 Onboarding templates",
    "E7": "E7 Onboarding suivi", "E8": "E8 Dashboards", "E9": "E9 Rapports",
    "E10": "E10 Import/Export", "E11": "E11 MCP tooling", "T": "T RGAA transverse",
}

adj = defaultdict(list)
for a, b in epic_edges_solid:
    adj[a].append(b)
length = {}
def depth(node):
    if node in length:
        return length[node]
    best = 1
    for nxt in adj[node]:
        best = max(best, 1 + depth(nxt))
    length[node] = best
    return best
for e in epic_code_by_letter:
    depth(e)
maxlen = max(length.values())
crits = []
def walk(node, path):
    if length[node] == 1:
        if len(path) == maxlen:
            crits.append(" → ".join(path))
        return
    for nxt in sorted(adj[node]):
        if 1 + length[nxt] == length[node]:
            walk(nxt, path + [nxt])
for e in sorted(epic_code_by_letter):
    if length[e] == maxlen:
        walk(e, [e])
crits = sorted(crits)

mer = ["flowchart LR"]
for e in ALL_EPICS:
    mer.append(f'  {e["code"]}["{short[e["code"]]}"]')
for a, b in sorted(epic_edges_solid):
    mer.append(f"  {a} --> {b}")
for a, b in sorted(epic_edges_dashed):
    mer.append(f"  {a} -.-> {b}")
mermaid = "\n".join(mer)

def esc(t):
    return t.replace("|", "\\|")

rows = []
for iid in sorted(by_iid):
    iss = by_iid[iid]
    labels = ", ".join(iss["labels"])
    blockers = blocked_by.get(iid, [])
    bl = ", ".join(ref(b) for b in blockers) if blockers else "— (démarre dès que son épic est démarée)"
    rows.append(f"| [#{iid}]({iss['web_url']}) | {esc(iss['title'])} | {esc(labels)} | {esc(bl)} |")
table = "\n".join(rows)

n_epic = len(epics_map)
n_feat = len(features_map)
n_us = len(us_map)
created_min = min(i["created_at"] for i in issues)[:10]
created_max = max(i["created_at"] for i in issues)[:10]

label_rows = list(LABELS) + [("area::e11-mcp", "#664fff",
                              "Épic E11 — MCP tooling : serveur MCP KSM pour assistants IA (lecture seule)")]
label_table = "\n".join(f"| `{n}` | `{c}` | {d} |" for n, c, d in label_rows)

deps_epics = []
for e in ALL_EPICS:
    if e["deps"]:
        deps_epics.append(f"- **{e['code']}** bloquée par : " + ", ".join(e["deps"]))
    else:
        deps_epics.append(f"- **{e['code']}** : aucune dépendance directe.")
deps_us = []
for code, deps in ALL_US_DEPS.items():
    iid = us_map[code]
    deps_us.append(f"- **US {code}** (#{iid}) bloquée par : "
                   + ", ".join(ref(resolve_dep(d)) for d in deps))

gen_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
e11_iid = epics_map["E11"]

doc = f"""# KSM — Work items GitLab et DAG de dépendances

**Projet :** {PROJECT_URL} (id 1092, privé)
**Source :** plan validé `data/ksm-project-plan/report.md` (§6 découpage, §7 décisions Q1–Q9 rendues) +
raffinement du 21/12/2026 (§8 annexes techniques par US, §9 épic E11 MCP).
**Généré le :** {gen_time} — graphe et table **calculés depuis GitLab** (relecture API des 127 issues
et de tous les liens après le raffinement ; sens des dépendances issu des enregistrements POST de
GitLab, convention : source = item bloqué, cible = item bloquant).
**Dates de création des items :** {created_min} → {created_max}.

## 1. Taxonomie des labels (décision Q9)

Convention retenue : **labels en anglais** (usage outil, sans accent), **contenu des issues en français**
(fidèle aux sources HTML/PDF). Familles :

- `type::*` et `area::*` et `status::*` : noms à double `::` (forme « scoped labels » GitLab ;
  la mutualité d'exclusivité n'est active que si la licence Premium est présente — l'instance est
  en plan Free, où ce ne sont que des noms, sans perte de fonction).
- Domaines (`backend`, `frontend`, `infra`, `security`, `a11y`, `data`) : labels simples, cumulables
  (une US peut être backend + frontend), couleur commune volontaire pour la famille.
- Les épics et features portent `type::…` + `area::…` ; les US portent en plus leurs domaines.

| Label | Couleur | Rôle |
|---|---|---|
{label_table}

## 2. Limitation plateforme : liens de dépendance en `relates_to`

L'instance est **GitLab 19.6.2 en plan Free** : les types de liens natifs `blocks` / `is_blocked_by`
sont des fonctions Premium et sont **rejetés par l'API** (HTTP 400 « link_type does not have a valid
value » — vérifié par sondes sur `blocks`, `is_blocked_by` et `relates_to`).

Conséquence assumée : les {n_links} dépendances du plan sont posées
comme des liens **`relates_to`** avec une **convention de sens fixe** (source de la création = item
bloqué, cible = item bloquant). Le sens est porté par :

1. la section « ## Dépendances » de chaque issue bloquée (texte explicite « Bloquée par : … ») ;
2. les enregistrements POST de GitLab (source/target), conservés dans `verify.json` et
   `data/ksm-plan-refinement/verify_refine.json` ;
3. le présent DAG, calculé depuis ces enregistrements.

Si le projet passe un jour en licence Premium, les mêmes liens pourront être convertis en vrais
« blocked by » sans changer le graphe.

## 3. Dépendances du plan (§6 + §9, prose → liens)

### Entre épics

{chr(10).join(deps_epics)}

### Au niveau des US

{chr(10).join(deps_us)}

Rappel : une issue sans « bloquée par » est démarable dès que les décisions du plan sont rendues
(toutes résolues) et que son épic est ouverte.

## 4. Graphe des épics (Mermaid)

Arêtes **pleines** = dépendances d'épic du plan §6/§9. Arêtes **pointillées** = dépendances portées par
une US précise (T.4 dépend de toutes les épics ; US 3.3.2 et 5.3.2 dépendent des snapshots de l'US 5.3.1 ;
les US d'outils MCP de E11 dépendent de l'épic de leur domaine — chaque outil MCP est un GET sur une API
livrée par ce domaine).

```mermaid
{mermaid}
```

## 5. Chemin critique (prose)

Le graphe des épics admet un chemin critique de **{maxlen} épics** ; {len(crits)} chaînes de longueur
maximale coexistent (calculées depuis les liens GitLab) :

{chr(10).join('- ' + c for c in crits)}

Lecture : toute chaîne critique passe par **E1 → E2 → E3** (fondations → référentiels → projets), puis
se scinde en branches de même longueur — via E4 (collaborateurs/affectations) puis E5 (skills) ou
E7 (suivi onboarding), ou via E6 (modèles de parcours) puis E7 — avant de converger vers E8
(dashboards), E9 (rapports) ou E10 (migration). **E10** ferme la marche (dépend de E2–E7). **T**
court de bout en bout ; son US T.4 (audit RGAA final, #114) dépend explicitement des
{len(US_DEPS['T.4'])} épics E1–E9.

**E11 (MCP tooling, #{e11_iid})** n'allonge pas le chemin critique : bloquée par E1 seulement au
niveau épic, elle est une branche terminale (rien ne dépend d'elle) ; ses US d'outils suivent les
épics de leur domaine (E2–E7) — le service MCP et son image CI (F11.1/F11.3) peuvent se livrer dès
E1, les outils domaine (F11.2) au fil de la livraison de chaque domaine.

## 6. Table de toutes les issues ({len(issues)})

| ID | Titre | Labels | Bloquée par |
|---|---|---|---|
{table}

## 7. Répartition

- Épics : {n_epic} (E1–E10 + transverse T + E11 MCP) — issues #{min(state['epics'].values())}–#{max(state['epics'].values())} et #{e11_iid}
- Features : {n_feat} — F1.1 à F10.2, plus F11.1 à F11.3
- User stories : {n_us} (dont 5 avec dépendances US explicites : 3.3.2, 5.3.2, T.4, 11.3.1, 11.3.2)
- Total : {len(issues)} issues, {n_links} liens de dépendance
- Labels : {len(label_rows)} sur le projet
- Chaque US ({n_us}) porte une section « Décomposition technique » (API / Database / Backend / Frontend)
  ajoutée le 21/12/2026 (73 US d'origine + 9 US E11 créées avec leur annexe).

## 8. Traçabilité de la génération

- Création initiale : `data/ksm-workitems/create_workitems.py` (reprise sur interruption via `state.json`),
  données `data/ksm-workitems/*_data.py`, vérification `data/ksm-workitems/verify.json`.
- Raffinement 21/12/2026 : `data/ksm-plan-refinement/annex_data.py` (source unique des annexes techniques
  et de l'épic E11), `data/ksm-plan-refinement/build_plan_sections.py` (§8/§9 du rapport),
  `data/ksm-plan-refinement/update_gitlab.py` (label, annexes sur 73 US, E11 + liens),
  `data/ksm-plan-refinement/regen_dag.py` (présent document) ;
  vérification `data/ksm-plan-refinement/verify_refine.json` (127 issues + liens relus depuis l'API).
"""

with open(OUT, "w", encoding="utf-8") as fh:
    fh.write(doc)
print(f"OK — dag.md régénéré ({len(doc.splitlines())} lignes) : {len(issues)} issues, {n_links} liens, "
      f"{n_epic} épics, {n_feat} features, {n_us} US, chemin critique {maxlen} épics / {len(crits)} chaînes.")
