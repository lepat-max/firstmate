# -*- coding: utf-8 -*-
"""Génère les sections §8 (annexes techniques E1–E10/T) et §9 (épic E11) du rapport
et les insère dans data/ksm-project-plan/report.md avant « # Conclusion du plan ».
Idempotent : remplace une insertion précédente (bornée par des marqueurs).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, "/Users/p.corteel/firstmate/data/ksm-workitems")

from annex_data import ANNEX, E11_EPIC, E11_FEATURES, E11_US, E11_US_DEPS
from us_data_1 import US_PART_1
from us_data_2 import US_PART_2
from us_data_3 import US_PART_3
from us_data_4 import US_PART_4
from epics_data import EPICS
from features_data import FEATURES

USS = US_PART_1 + US_PART_2 + US_PART_3 + US_PART_4
USS_BY_CODE = {u["code"]: u for u in USS}

REPORT = "/Users/p.corteel/firstmate/data/ksm-project-plan/report.md"
BEGIN = "<!-- raffinement-2026-12-21:begin -->"
END = "<!-- raffinement-2026-12-21:end -->"


def annex_block(us_code, indent="", annex=None):
    a = annex or ANNEX[us_code]
    lines = []
    for label, key in (("API", "api"), ("Database", "db"), ("Backend", "backend"), ("Frontend", "frontend")):
        body = a[key].strip()
        lines.append(f"{indent}**{label}**")
        for ln in body.splitlines():
            lines.append(f"{indent}{ln}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def build_section_8():
    out = []
    out.append("## 8. Décomposition technique par user story (raffinement du 21/12/2026)\n")
    out.append(
        "Raffinement **additif** validé par le capitaine : chaque US du §6 reçoit une annexe technique "
        "en quatre sous-sections fixes (**API / Database / Backend / Frontend**), minée de l'architecture (§2), "
        "du modèle de données (§5.4) et des sources HTML/PDF. Le même contenu est posé en section "
        "« ## Décomposition technique » sur chaque issue GitLab (mêmes sources, une seule rédaction).\n"
    )
    out.append("**Conventions transverses de la décomposition :**\n")
    out.append(
        "- **Services (Q4)** : Referential, People, Projects (Skills intégré), Onboarding — 4 contexts EF, "
        "6 images (bff, referential, people, projects, onboarding, migrations) ; E11 ajoute la 7e (`mcp`). "
        "Identity reste mutualisée MagicCV (Q2) : KSM n'a pas de service Identity.\n"
        "- **Couches** : `Domain <- Application <- Infrastructure <- API` par service (ArchUnitNET) ; "
        "validation FluentValidation ; DTO dans la couche API ; erreurs typées `ksm.<area>.<reason>` (§2.6).\n"
        "- **Frontières** : les FK ne traversent jamais les contexts EF — toute référence inter-service est un id "
        "simple, validé par un **contrat d'API versionné** (ex. Projects valide les ids référentiels via Referential ; "
        "l'affectation crée le parcours via Onboarding). Les index uniques partiels portent les règles "
        "« une seule ligne active ».\n"
        "- **Permissions** : catalogue constant `ksm.<area>.<action>` (`read`/`write`/`admin`), vérifié par "
        "`.RequirePermission(...)` fail-closed ; rôles intégrés Administrateur / Manager / Consultant (Q2) : "
        "Administrateur = tout + back-office/backup ; Manager = lecture globale + écriture évaluations, onboarding, affectations ; "
        "Consultant = lecture de son périmètre et des dashboards.\n"
        "- **Dashboards et rapports** : chaque service expose ses projections CQRS-light (`/api/dashboard/*`, `/api/reports/*`) "
        "dans son domaine ; le SPA compose via RTK Query — aucune agrégation BFF (§2.6).\n"
        "- **Frontend** : `features/<domaine>/{api,pages,components}` ; un `*-api.ts` par feature injecté dans le `baseApi` "
        "unique ; tags centralisés (`shared/api/tags.ts`) ; i18next `fr` ; charts `shared/components/charts` (SVG accessibles) ; "
        "tests axe bloquants par page (T.1).\n"
    )
    epics_order = ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9", "E10", "T"]
    for epc in epics_order:
        ep = next(e for e in EPICS if e["code"] == epc)
        out.append(f"### {ep['code']} — {ep['title'].split('— ', 1)[-1]}\n")
        uss = [u for u in USS if u["epic"] == epc]
        for u in uss:
            out.append(f"#### US {u['code']} — {u['title'].split('— ', 1)[-1]}\n")
            out.append(annex_block(u["code"]))
    return "\n".join(out) + "\n"


def build_section_9():
    out = []
    out.append("## 9. Épic E11 — MCP tooling (raffinement du 21/12/2026)\n")
    out.append(
        "Nouvelle épic **E11** ajoutée au découpage (§6) après minage intégral de l'implémentation MCP de MagicCV "
        "(`src/Tools/MagicCv.Mcp`, `docs/technical/mcp-server.md`, CI `publish-mcp`/`security-image-mcp`/propose `mcp`, "
        "section « Règles MCP » d'AGENTS.md). KSM expose un **serveur MCP read-only** : les assistants IA lisent KSM "
        "avec les permissions de la personne connectée, via Entra délégué + OBO vers les services — le même pattern que "
        "la gamme Eureka. **Impact décision Q4 : le serveur MCP est la 7e image (6 → 7).**\n"
    )
    out.append(f"**Mission.** {E11_EPIC['mission']}\n")
    out.append(f"**Décisions appliquées.** {E11_EPIC['decisions']}\n")
    out.append(f"**Traçabilité.** {E11_EPIC['trace']}\n")
    out.append("**Séquencement.** E11 dépend de E1 (fondations CI/CD, auth, services) ; chaque US d'outils dépend de "
               "l'épic de son domaine (E2–E7) puisque chaque outil est un GET sur une API livrée par ce domaine ; "
               "l'US CI (11.3.1) suit le squelette du service (11.1.1). Rien ne dépend de E11 : elle peut se livrer "
               "en parallèle de la fin du plan dès que son domaine source est prêt.\n")
    for f in E11_FEATURES:
        out.append(f"### {f['title']}\n")
        out.append(f"**Périmètre.** {f['scope']}\n")
        uss = [u for u in E11_US if u["feature"] == f["code"]]
        for u in uss:
            deps = E11_US_DEPS.get(u["code"], [])
            dep_txt = ", ".join(deps) if deps else "aucune (démarre dès que E1 est livrée)"
            out.append(f"#### US {u['code']} — {u['title'].split('— ', 1)[-1]}\n")
            out.append(f"**Description.** {u['desc']}\n")
            out.append(f"**Prêt quand (DoR).** {u['dor']}\n")
            out.append(f"**Traçabilité.** {u['trace']}\n")
            out.append(f"**Décisions capitales.** {u['decisions']}\n")
            out.append(f"**Dépendances.** Bloquée par : {dep_txt}.\n")
            out.append(annex_block(u["code"], annex=u["annex"]))
    return "\n".join(out) + "\n"


def main():
    with open(REPORT, encoding="utf-8") as fh:
        text = fh.read()
    if BEGIN in text:
        text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + "\n?", "", text, flags=re.S)
    marker = "# Conclusion du plan"
    assert marker in text, "marqueur conclusion introuvable"
    section = (BEGIN + "\n\n" + build_section_8() + "\n---\n\n" + build_section_9() + "\n" + END + "\n\n")
    text = text.replace(marker, section + marker, 1)
    with open(REPORT, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"OK — sections insérées avant « {marker} » ; rapport = {len(text.splitlines())} lignes")


if __name__ == "__main__":
    main()
