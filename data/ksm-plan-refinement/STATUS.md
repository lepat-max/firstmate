# KSM plan refinement — livraison du 21/12/2026

Tâche : raffiner le plan validé (annexes techniques par US + épic MCP) et refléter le tout dans
les work items GitLab de p.corteel/ksm et dans le DAG.

## Livrables

1. **Plan raffiné** : `data/ksm-project-plan/report.md` (dans le home firstmate) — insertion
   additive avant la conclusion, sans modification des sections validées :
   - **§8 — Décomposition technique par user story** : annexe API / Database / Backend / Frontend
     pour les **73 US** du §6 (E1–E10 + T), avec préambule de conventions (services Q4, contrats
     inter-services sans FK, permissions `ksm.<area>.<action>`, projections CQRS-light, frontend).
   - **§9 — Épic E11 MCP tooling** : mission, 3 features, 9 US avec DoR + traçabilité + annexes,
     dépendances ; **impact Q4 : 7e image (6 → 7)**.
2. **GitLab p.corteel/ksm (id 1092)** :
   - 1 label créé : `area::e11-mcp` (#664fff) — 23 labels au total.
   - **73 US issues mises à jour** (#42–#114) : section « ## Décomposition technique » ajoutée
     en fin de corps, corps existant préservé.
   - **13 issues créées** : épic E11 (#115), features F11.1–F11.3 (#116–#118), US 11.1.1–11.3.2
     (#119–#127), chacune avec description + annexe technique + labels.
   - **12 liens de dépendance** `relates_to` (convention source = bloqué, cible = bloquant) :
     E11→E1, US 11.1.1/11.1.2→E1, US 11.2.1→E2, 11.2.2→E3, 11.2.3→E4, 11.2.4→E5,
     11.2.5→E6 et E7, US 11.3.1→E1 et →US 11.1.1, US 11.3.2→US 11.1.1.
   - Descriptions parents (E11, features) et US dépendantes mises à jour avec #iid.
   - Total projet : **127 issues ouvertes, 44 liens** (32 d'origine + 12).
3. **DAG régénéré depuis GitLab** : `data/ksm-project-plan/dag.md` — relecture API des 127 issues
   et de tous les liens (cohérence GET/POST vérifiée, 44 dépendances), labels E11, dépendances
   E11, graphe Mermaid (E1→E11 plein ; E2–E7 -.-> E11 pointillés), chemin critique inchangé
   (6 épics, 9 chaînes) + paragraphe E11, table des 127 issues, répartition et traçabilité
   mises à jour.

## Sources minées (MCP)

MagicCV : `src/Tools/MagicCv.Mcp` (Program, DependencyInjection, EurekaTools, McpEntraOptions,
EurekaApiClient, csproj), `docs/technical/mcp-server.md`, `AGENTS.md` §MCP Integration,
`Dockerfile` (build-mcp/mcp), `.gitlab/ci/{publish,publish-development,quality-security,propose}.yml`
sections mcp, `Directory.Packages.props` (ModelContextProtocol.AspNetCore 1.3.0).

## Scripts (cette tâche)

- `annex_data.py` — source unique des annexes et de l'épic E11.
- `build_plan_sections.py` — génère et insère §8/§9 dans le rapport (idempotent, marqueurs).
- `update_gitlab.py` — label + annexes + E11 + liens + dump vérification.
- `regen_dag.py` — régénère dag.md depuis GitLab.
- `verify_refine.json` / `mapping.json` / `refine.log` — preuves de relecture API.
