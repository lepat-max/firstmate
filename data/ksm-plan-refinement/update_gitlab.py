# -*- coding: utf-8 -*-
"""Raffinement GitLab du projet p.corteel/ksm (id 1092) — 2026-12-21.

1. Label area::e11-mcp.
2. Annexe « Décomposition technique » ajoutée aux 73 US existantes (E1–E10/T).
3. Épic E11 + 3 features + 9 US (annexes incluses) + liens relates_to (convention
   source = bloqué, cible = bloquant).
4. Mise à jour des descriptions parents E11/features.
5. Dump de vérification issues + liens relu depuis l'API → verify_refine.json.

Idempotent : relit l'état du projet (titres + sections existantes) avant chaque écriture.
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, "/Users/p.corteel/firstmate/data/ksm-workitems")

from annex_data import ANNEX, E11_EPIC, E11_FEATURES, E11_US, E11_US_DEPS
from build_plan_sections import annex_block

PROJECT_ID = 1092
BASE = f"projects/{PROJECT_ID}"
STATE = "/Users/p.corteel/firstmate/data/ksm-workitems/state.json"
VERIFY = os.path.join(HERE, "verify_refine.json")
PAYLOADS = os.path.join(HERE, "payloads")
LOG = os.path.join(HERE, "refine.log")

LABEL = ("area::e11-mcp", "#664fff",
         "Épic E11 — MCP tooling : serveur MCP KSM pour assistants IA (lecture seule)")


def log(msg):
    print(msg, flush=True)
    with open(LOG, "a", encoding="utf-8") as fh:
        fh.write(msg + "\n")


def glab(endpoint, payload=None, method=None, retries=2):
    cmd = ["glab", "api", endpoint, "--hostname", "gitlab.neosoft.fr"]
    tmpfiles = []
    if payload:
        cmd += ["--method", method or "POST"]
        for k, v in payload.items():
            if isinstance(v, str) and (len(v) > 200 or "\n" in v):
                fp = os.path.join(PAYLOADS, f"r{len(tmpfiles)}_{int(time.time() * 1000)}.md")
                with open(fp, "w", encoding="utf-8") as fh:
                    fh.write(v)
                tmpfiles.append(fp)
                cmd += ["-F", f"{k}=@{fp}"]
            else:
                cmd += ["-F", f"{k}={v}"]
    elif method:
        cmd += ["--method", method]
    last_err = ""
    try:
        for attempt in range(retries + 1):
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
            except subprocess.TimeoutExpired:
                last_err = f"timeout after 90s: {endpoint}"
                time.sleep(2)
                continue
            if r.returncode == 0:
                out = r.stdout.strip()
                return json.loads(out) if out else {}
            last_err = (r.stderr or r.stdout).strip()[:600]
            time.sleep(3 * (attempt + 1))
    finally:
        for fp in tmpfiles:
            if os.path.exists(fp):
                os.unlink(fp)
    raise RuntimeError(f"glab a échoué [{endpoint}] : {last_err}")


def all_issues():
    issues = []
    page = 1
    while True:
        chunk = glab(f"{BASE}/issues?per_page=100&page={page}&order_by=created_at&sort=asc")
        if not chunk:
            break
        issues.extend(chunk)
        page += 1
    return issues


ANNEX_HEADER = "## Décomposition technique"


def annex_section(us):
    a = us["annex"] if "annex" in us else None
    body_lines = []
    for label, key in (("API", "api"), ("Database", "db"), ("Backend", "backend"), ("Frontend", "frontend")):
        body_lines.append(f"**{label}**")
        body_lines.append(a[key].strip())
        body_lines.append("")
    return ANNEX_HEADER + "\n\n" + "\n".join(body_lines).rstrip() + "\n"


def main():
    os.makedirs(PAYLOADS, exist_ok=True)
    with open(STATE, encoding="utf-8") as fh:
        st = json.load(fh)

    issues = all_issues()
    by_title = {i["title"]: i for i in issues}
    log(f"Projet relu : {len(issues)} issues, {sum(1 for i in issues if i['state'] == 'opened')} ouvertes.")
    counts = {"labels": 0, "annexes_updated": 0, "created": 0, "links": 0}

    # --- 1. Label E11 ---
    existing_labels = {l["name"] for l in glab(f"{BASE}/labels?per_page=100")}
    if LABEL[0] not in existing_labels:
        glab(f"{BASE}/labels", {"name": LABEL[0], "color": LABEL[1], "description": LABEL[2]})
        counts["labels"] += 1
        log(f"label créé : {LABEL[0]} {LABEL[1]}")
    else:
        log(f"label déjà présent : {LABEL[0]}")

    # --- 2. Annexe technique sur les 73 US existantes ---
    for code, _ in sorted(ANNEX.items()):
        iid = st["us"].get(code)
        assert iid, f"US {code} absente de state.json"
        cur = glab(f"{BASE}/issues/{iid}")
        body = cur["description"] or ""
        block = annex_section({"annex": ANNEX[code]})
        if ANNEX_HEADER in body:
            pre = body.split(ANNEX_HEADER, 1)[0].rstrip()
            new_body = pre + "\n\n" + block
        else:
            new_body = body.rstrip() + "\n\n" + block
        if new_body != body:
            glab(f"{BASE}/issues/{iid}", {"description": new_body}, method="PUT")
            counts["annexes_updated"] += 1
            time.sleep(0.15)
    log(f"Annexes mises à jour : {counts['annexes_updated']} US.")

    # --- 3. Épic E11 ---
    def epic_desc(with_iids, mapping):
        feats = E11_FEATURES
        out = ["## Mission", "", E11_EPIC["mission"], "", "## Découpage (features)", ""]
        for f in feats:
            ref = f" — #{mapping['features'][f['code']]}" if with_iids else ""
            out.append(f"- {f['title']}{ref}")
        out += ["", "## Dépendances", "",
                f"Bloquée par : E1 — #{mapping['epics']['E1']} (fondations : CI/CD, auth SSO, services).",
                "", "## Décisions capitales appliquées", "", E11_EPIC["decisions"], "",
                f"Traçabilité : [{E11_EPIC['trace']}]"]
        return "\n".join(out)

    def feature_desc(f, with_iids, mapping):
        uss = [u for u in E11_US if u["feature"] == f["code"]]
        out = ["## Périmètre", "", f["scope"], "", "## User stories", ""]
        for u in uss:
            ref = f" — #{mapping['us'][u['code']]}" if with_iids else ""
            out.append(f"- {u['title']}{ref}")
        epic_iid = mapping["epics"]["E11"]
        ref = f" — #{epic_iid}" if with_iids else ""
        out += ["", f"Épic : {E11_EPIC['title']}{ref}", "", "Traçabilité : [Rapport §9]"]
        return "\n".join(out)

    def us_desc(u, mapping):
        deps = E11_US_DEPS.get(u["code"], [])
        out = [f"**Description.** {u['desc']}", ""]
        out.append(f"**Prêt quand (DoR).** {u['dor']}")
        out.append("")
        out.append(f"**Traçabilité.** {u['trace']}")
        out.append("")
        out.append(f"**Décisions capitales.** {u['decisions']}")
        out.append("")
        epic_iid = mapping["epics"]["E11"]
        parent = f"Épic : {E11_EPIC['title']} — #{epic_iid} · Feature : {next(f['title'] for f in E11_FEATURES if f['code'] == u['feature'])} — #{mapping['features'][u['feature']]}"
        out.append(parent)
        if deps:
            refs = []
            for d in deps:
                iid = mapping["us"].get(d[3:]) if d.startswith("US ") else mapping["epics"].get(d)
                refs.append(f"{d} — #{iid}")
            out += ["", "**Dépendances.** Bloquée par : " + ", ".join(refs) +
                    ". (Lien GitLab « relates_to » : plan Free sans type natif « blocks » ; le sens est "
                    "porté par cette section et par le DAG.)"]
        out += ["", annex_section(u).rstrip()]
        return "\n".join(out)

    mapping = {
        "epics": {"E1": st["epics"]["E1"], **{c: i for c, i in st["epics"].items()}},
        "features": dict(st["features"]),
        "us": dict(st["us"]),
    }
    mapping["epics"]["E11"] = st["epics"].get("E11") or by_title.get(E11_EPIC["title"], {}).get("iid")

    if not mapping["epics"]["E11"]:
        res = glab(f"{BASE}/issues", {"title": E11_EPIC["title"],
                                      "description": epic_desc(False, mapping),
                                      "labels": "area::e11-mcp,type::epic"})
        mapping["epics"]["E11"] = res["iid"]
        counts["created"] += 1
        log(f"épic créée : E11 → #{res['iid']}")
        time.sleep(0.2)
    else:
        log(f"épic déjà présente : E11 → #{mapping['epics']['E11']}")

    for f in E11_FEATURES:
        if f["code"] not in mapping["features"]:
            exist = by_title.get(f["title"])
            if exist:
                mapping["features"][f["code"]] = exist["iid"]
                continue
            res = glab(f"{BASE}/issues", {"title": f["title"],
                                          "description": feature_desc(f, False, mapping),
                                          "labels": "area::e11-mcp,type::feature"})
            mapping["features"][f["code"]] = res["iid"]
            counts["created"] += 1
            log(f"feature créée : {f['code']} → #{res['iid']}")
            time.sleep(0.2)

    for u in E11_US:
        if u["code"] not in mapping["us"]:
            exist = by_title.get(u["title"])
            if exist:
                mapping["us"][u["code"]] = exist["iid"]
                continue
            res = glab(f"{BASE}/issues", {"title": u["title"],
                                          "description": us_desc(u, mapping),
                                          "labels": "area::e11-mcp,type::us," + ",".join(u["domains"])})
            mapping["us"][u["code"]] = res["iid"]
            counts["created"] += 1
            log(f"US créée : {u['code']} → #{res['iid']}")
            time.sleep(0.2)

    # --- 4. Descriptions parents (lists d'enfants avec #iid) + US dépendantes ---
    glab(f"{BASE}/issues/{mapping['epics']['E11']}", {"description": epic_desc(True, mapping)}, method="PUT")
    for f in E11_FEATURES:
        glab(f"{BASE}/issues/{mapping['features'][f['code']]}",
             {"description": feature_desc(f, True, mapping)}, method="PUT")
    for code in E11_US_DEPS:
        u = next(x for x in E11_US if x["code"] == code)
        glab(f"{BASE}/issues/{mapping['us'][code]}", {"description": us_desc(u, mapping)}, method="PUT")
        time.sleep(0.15)
    log("Descriptions parents E11 mises à jour.")

    # --- 5. Liens de dépendance (relates_to ; source = bloqué, cible = bloquant) ---
    dep_pairs = []
    dep_pairs.append((mapping["epics"]["E11"], mapping["epics"]["E1"], "E11 bloquée par E1"))
    for code, deps in E11_US_DEPS.items():
        for d in deps:
            src = mapping["us"][code]
            tgt = mapping["us"].get(d[3:]) if d.startswith("US ") else mapping["epics"].get(d)
            dep_pairs.append((src, tgt, f"US {code} bloquée par {d}"))

    existing_links = {}
    for iid in {p[0] for p in dep_pairs}:
        existing_links[iid] = {l["iid"] for l in glab(f"{BASE}/issues/{iid}/links")}
        time.sleep(0.12)
    for src, tgt, label in dep_pairs:
        if tgt in existing_links.get(src, set()):
            continue
        glab(f"{BASE}/issues/{src}/links", {"target_project_id": PROJECT_ID,
                                            "target_issue_iid": tgt,
                                            "link_type": "relates_to"})
        counts["links"] += 1
        existing_links.setdefault(src, set()).add(tgt)
        log(f"lien créé : {label} (#{src} → #{tgt})")
        time.sleep(0.2)

    # --- 6. Dump de vérification (issues + liens relus) ---
    issues = all_issues()
    links = {}
    for iss in issues:
        links[str(iss["iid"])] = glab(f"{BASE}/issues/{iss['iid']}/links")
        time.sleep(0.1)
    with open(VERIFY, "w", encoding="utf-8") as fh:
        json.dump({"issues": issues, "links": links,
                   "mapping": {k: {c: i for c, i in v.items()} for k, v in mapping.items()},
                   "counts": counts}, fh, ensure_ascii=False, indent=1)
    log(f"Vérification écrite : {len(issues)} issues, liens relus → {VERIFY}")
    log(f"COMPTEURS : {json.dumps(counts, ensure_ascii=False)}")
    with open(os.path.join(HERE, "mapping.json"), "w", encoding="utf-8") as fh:
        json.dump(mapping, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
