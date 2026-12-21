# KSM — Work items GitLab et DAG de dépendances

**Projet :** https://gitlab.neosoft.fr/p.corteel/ksm (id 1092, privé)
**Source :** plan validé `data/ksm-project-plan/report.md` (§6 découpage, §7 décisions Q1–Q9 rendues) +
raffinement du 21/12/2026 (§8 annexes techniques par US, §9 épic E11 MCP).
**Généré le :** 2026-12-21 18:30 UTC — graphe et table **calculés depuis GitLab** (relecture API des 127 issues
et de tous les liens après le raffinement ; sens des dépendances issu des enregistrements POST de
GitLab, convention : source = item bloqué, cible = item bloquant).
**Dates de création des items :** 2026-12-21 → 2026-12-21.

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
| `type::epic` | `#6e49cb` | Épic du plan projet KSM (E1–E10, T). Un seul par work item. |
| `type::feature` | `#1f75cb` | Feature du plan projet KSM (F.x.y). Un seul par work item. |
| `type::us` | `#108548` | User story du plan projet KSM (US x.y.z). Un seul par work item. |
| `area::e1-foundations` | `#054d69` | Épic E1 — Fondations techniques et socle |
| `area::e2-referential` | `#69ad4c` | Épic E2 — Référentiels et back-office |
| `area::e3-projects` | `#e08300` | Épic E3 — Projets et compétences cibles |
| `area::e4-people` | `#c21e56` | Épic E4 — Collaborateurs et affectations |
| `area::e5-skills` | `#803a96` | Épic E5 — Évaluations Skills et périodicité |
| `area::e6-onboarding-templates` | `#0e7a8a` | Épic E6 — Onboarding : modèles de parcours |
| `area::e7-onboarding-tracking` | `#14804a` | Épic E7 — Onboarding : suivi individuel et jalons |
| `area::e8-dashboards` | `#a88700` | Épic E8 — Dashboards (Cabinet, ESN, Manager) |
| `area::e9-reports` | `#4054b2` | Épic E9 — Rapports |
| `area::e10-data` | `#5c3a21` | Épic E10 — Import/Export et migration des données |
| `area::t-transverse` | `#5e548e` | Transverse T — Conformité RGAA et documentation |
| `backend` | `#475569` | Domaine : backend (.NET, services, API) |
| `frontend` | `#475569` | Domaine : frontend (React, UI) |
| `infra` | `#475569` | Domaine : infrastructure (CI/CD, build, provisioning) |
| `security` | `#475569` | Domaine : sécurité (authentification, permissions, secrets) |
| `a11y` | `#475569` | Domaine : accessibilité RGAA 4.1 / axe |
| `data` | `#475569` | Domaine : données (modèle, migration, export/import) |
| `status::blocked` | `#d1282e` | Travaillable seulement après résolution d'un bloquant externe |
| `status::needs-decision` | `#c17d10` | En attente d'une décision du capitaine |
| `area::e11-mcp` | `#664fff` | Épic E11 — MCP tooling : serveur MCP KSM pour assistants IA (lecture seule) |

## 2. Limitation plateforme : liens de dépendance en `relates_to`

L'instance est **GitLab 19.6.2 en plan Free** : les types de liens natifs `blocks` / `is_blocked_by`
sont des fonctions Premium et sont **rejetés par l'API** (HTTP 400 « link_type does not have a valid
value » — vérifié par sondes sur `blocks`, `is_blocked_by` et `relates_to`).

Conséquence assumée : les 44 dépendances du plan sont posées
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

- **E1** : aucune dépendance directe.
- **E2** bloquée par : E1
- **E3** bloquée par : E2
- **E4** bloquée par : E2, E3
- **E5** bloquée par : E2, E3, E4
- **E6** bloquée par : E3
- **E7** bloquée par : E4, E6
- **E8** bloquée par : E4, E5, E7
- **E9** bloquée par : E5, E7
- **E10** bloquée par : E2, E3, E4, E5, E6, E7
- **T** : aucune dépendance directe.
- **E11** bloquée par : E1

### Au niveau des US

- **US 3.3.2** (#63) bloquée par : US 5.3.1 (#80)
- **US 5.3.2** (#81) bloquée par : US 5.3.1 (#80)
- **US T.4** (#114) bloquée par : E1 (#1), E2 (#2), E3 (#3), E4 (#4), E5 (#5), E6 (#6), E7 (#7), E8 (#8), E9 (#9)
- **US 11.1.1** (#119) bloquée par : E1 (#1)
- **US 11.1.2** (#120) bloquée par : E1 (#1)
- **US 11.2.1** (#121) bloquée par : E2 (#2)
- **US 11.2.2** (#122) bloquée par : E3 (#3)
- **US 11.2.3** (#123) bloquée par : E4 (#4)
- **US 11.2.4** (#124) bloquée par : E5 (#5)
- **US 11.2.5** (#125) bloquée par : E6 (#6), E7 (#7)
- **US 11.3.1** (#126) bloquée par : E1 (#1), US 11.1.1 (#119)
- **US 11.3.2** (#127) bloquée par : US 11.1.1 (#119)

Rappel : une issue sans « bloquée par » est démarable dès que les décisions du plan sont rendues
(toutes résolues) et que son épic est ouverte.

## 4. Graphe des épics (Mermaid)

Arêtes **pleines** = dépendances d'épic du plan §6/§9. Arêtes **pointillées** = dépendances portées par
une US précise (T.4 dépend de toutes les épics ; US 3.3.2 et 5.3.2 dépendent des snapshots de l'US 5.3.1 ;
les US d'outils MCP de E11 dépendent de l'épic de leur domaine — chaque outil MCP est un GET sur une API
livrée par ce domaine).

```mermaid
flowchart LR
  E1["E1 Fondations"]
  E2["E2 Référentiels"]
  E3["E3 Projets"]
  E4["E4 Collaborateurs"]
  E5["E5 Skills"]
  E6["E6 Onboarding templates"]
  E7["E7 Onboarding suivi"]
  E8["E8 Dashboards"]
  E9["E9 Rapports"]
  E10["E10 Import/Export"]
  T["T RGAA transverse"]
  E11["E11 MCP tooling"]
  E1 --> E11
  E1 --> E2
  E2 --> E10
  E2 --> E3
  E2 --> E4
  E2 --> E5
  E3 --> E10
  E3 --> E4
  E3 --> E5
  E3 --> E6
  E4 --> E10
  E4 --> E5
  E4 --> E7
  E4 --> E8
  E5 --> E10
  E5 --> E8
  E5 --> E9
  E6 --> E10
  E6 --> E7
  E7 --> E10
  E7 --> E8
  E7 --> E9
  E1 -.-> T
  E2 -.-> E11
  E2 -.-> T
  E3 -.-> E11
  E3 -.-> T
  E4 -.-> E11
  E4 -.-> T
  E5 -.-> E11
  E5 -.-> E3
  E5 -.-> T
  E6 -.-> E11
  E6 -.-> T
  E7 -.-> E11
  E7 -.-> T
  E8 -.-> T
  E9 -.-> T
```

## 5. Chemin critique (prose)

Le graphe des épics admet un chemin critique de **6 épics** ; 9 chaînes de longueur
maximale coexistent (calculées depuis les liens GitLab) :

- E1 → E2 → E3 → E4 → E5 → E10
- E1 → E2 → E3 → E4 → E5 → E8
- E1 → E2 → E3 → E4 → E5 → E9
- E1 → E2 → E3 → E4 → E7 → E10
- E1 → E2 → E3 → E4 → E7 → E8
- E1 → E2 → E3 → E4 → E7 → E9
- E1 → E2 → E3 → E6 → E7 → E10
- E1 → E2 → E3 → E6 → E7 → E8
- E1 → E2 → E3 → E6 → E7 → E9

Lecture : toute chaîne critique passe par **E1 → E2 → E3** (fondations → référentiels → projets), puis
se scinde en branches de même longueur — via E4 (collaborateurs/affectations) puis E5 (skills) ou
E7 (suivi onboarding), ou via E6 (modèles de parcours) puis E7 — avant de converger vers E8
(dashboards), E9 (rapports) ou E10 (migration). **E10** ferme la marche (dépend de E2–E7). **T**
court de bout en bout ; son US T.4 (audit RGAA final, #114) dépend explicitement des
9 épics E1–E9.

**E11 (MCP tooling, #115)** n'allonge pas le chemin critique : bloquée par E1 seulement au
niveau épic, elle est une branche terminale (rien ne dépend d'elle) ; ses US d'outils suivent les
épics de leur domaine (E2–E7) — le service MCP et son image CI (F11.1/F11.3) peuvent se livrer dès
E1, les outils domaine (F11.2) au fil de la livraison de chaque domaine.

## 6. Table de toutes les issues (127)

| ID | Titre | Labels | Bloquée par |
|---|---|---|---|
| [#1](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/1) | E1 — Fondations techniques et socle | area::e1-foundations, type::epic | — (démarre dès que son épic est démarée) |
| [#2](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/2) | E2 — Référentiels et back-office | area::e2-referential, type::epic | E1 (#1) |
| [#3](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/3) | E3 — Projets et compétences cibles | area::e3-projects, type::epic | E2 (#2) |
| [#4](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/4) | E4 — Collaborateurs et affectations | area::e4-people, type::epic | E2 (#2), E3 (#3) |
| [#5](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/5) | E5 — Évaluations Skills et périodicité | area::e5-skills, type::epic | E2 (#2), E3 (#3), E4 (#4) |
| [#6](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/6) | E6 — Onboarding : modèles de parcours | area::e6-onboarding-templates, type::epic | E3 (#3) |
| [#7](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/7) | E7 — Onboarding : suivi individuel et jalons | area::e7-onboarding-tracking, type::epic | E4 (#4), E6 (#6) |
| [#8](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/8) | E8 — Dashboards (Cabinet, ESN, Manager) | area::e8-dashboards, type::epic | E4 (#4), E5 (#5), E7 (#7) |
| [#9](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/9) | E9 — Rapports | area::e9-reports, type::epic | E5 (#5), E7 (#7) |
| [#10](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/10) | E10 — Import/Export et migration des données | area::e10-data, type::epic | E2 (#2), E3 (#3), E4 (#4), E5 (#5), E6 (#6), E7 (#7) |
| [#11](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/11) | T — Transverse : conformité RGAA et documentation | area::t-transverse, type::epic | — (démarre dès que son épic est démarée) |
| [#12](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/12) | F1.1 — Squelette solution et conventions | area::e1-foundations, type::feature | — (démarre dès que son épic est démarée) |
| [#13](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/13) | F1.2 — Authentification, session et rôles | area::e1-foundations, type::feature | — (démarre dès que son épic est démarée) |
| [#14](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/14) | F1.3 — Persistance et migrations | area::e1-foundations, type::feature | — (démarre dès que son épic est démarée) |
| [#15](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/15) | F1.4 — Qualité et observabilité | area::e1-foundations, type::feature | — (démarre dès que son épic est démarée) |
| [#16](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/16) | F1.5 — Coque applicative et design system | area::e1-foundations, type::feature | — (démarre dès que son épic est démarée) |
| [#17](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/17) | F2.1 — API des référentiels | area::e2-referential, type::feature | — (démarre dès que son épic est démarée) |
| [#18](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/18) | F2.2 — Écran Back-office des référentiels | area::e2-referential, type::feature | — (démarre dès que son épic est démarée) |
| [#19](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/19) | F2.3 — Exposition des référentiels aux formulaires | area::e2-referential, type::feature | — (démarre dès que son épic est démarée) |
| [#20](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/20) | F3.1 — Gestion des projets | area::e3-projects, type::feature | — (démarre dès que son épic est démarée) |
| [#21](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/21) | F3.2 — Compétences cibles par profil | area::e3-projects, type::feature | — (démarre dès que son épic est démarée) |
| [#22](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/22) | F3.3 — Consultation des projets | area::e3-projects, type::feature | — (démarre dès que son épic est démarée) |
| [#23](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/23) | F4.1 — Gestion des consultants | area::e4-people, type::feature | — (démarre dès que son épic est démarée) |
| [#24](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/24) | F4.2 — Liste des consultants | area::e4-people, type::feature | — (démarre dès que son épic est démarée) |
| [#25](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/25) | F4.3 — Affectations | area::e4-people, type::feature | — (démarre dès que son épic est démarée) |
| [#26](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/26) | F5.1 — Saisie d'une évaluation skills | area::e5-skills, type::feature | — (démarre dès que son épic est démarée) |
| [#27](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/27) | F5.2 — Périodicité et réévaluation | area::e5-skills, type::feature | — (démarre dès que son épic est démarée) |
| [#28](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/28) | F5.3 — Snapshots et historiques | area::e5-skills, type::feature | — (démarre dès que son épic est démarée) |
| [#29](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/29) | F6.1 — Parcours de formation | area::e6-onboarding-templates, type::feature | — (démarre dès que son épic est démarée) |
| [#30](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/30) | F6.2 — Configuration des jalons J1–J5 | area::e6-onboarding-templates, type::feature | — (démarre dès que son épic est démarée) |
| [#31](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/31) | F6.3 — Synchronisation des templates | area::e6-onboarding-templates, type::feature | — (démarre dès que son épic est démarée) |
| [#32](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/32) | F7.1 — Création du parcours individuel | area::e7-onboarding-tracking, type::feature | — (démarre dès que son épic est démarée) |
| [#33](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/33) | F7.2 — Évaluation des jalons | area::e7-onboarding-tracking, type::feature | — (démarre dès que son épic est démarée) |
| [#34](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/34) | F7.3 — Détail onboarding en fiche consultant | area::e7-onboarding-tracking, type::feature | — (démarre dès que son épic est démarée) |
| [#35](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/35) | F8.1 — Dashboard Cabinet | area::e8-dashboards, type::feature | — (démarre dès que son épic est démarée) |
| [#36](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/36) | F8.2 — Dashboard ESN | area::e8-dashboards, type::feature | — (démarre dès que son épic est démarée) |
| [#37](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/37) | F8.3 — Dashboard Manager | area::e8-dashboards, type::feature | — (démarre dès que son épic est démarée) |
| [#38](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/38) | F9.1 — Génération des rapports | area::e9-reports, type::feature | — (démarre dès que son épic est démarée) |
| [#39](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/39) | F9.2 — Export des rapports | area::e9-reports, type::feature | — (démarre dès que son épic est démarée) |
| [#40](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/40) | F10.1 — Backup JSON versionné | area::e10-data, type::feature | — (démarre dès que son épic est démarée) |
| [#41](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/41) | F10.2 — Migration HTML → PostgreSQL | area::e10-data, type::feature | — (démarre dès que son épic est démarée) |
| [#42](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/42) | US 1.1.1 — Initialiser la solution technique KSM | area::e1-foundations, backend, infra, type::us | — (démarre dès que son épic est démarée) |
| [#43](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/43) | US 1.1.2 — Rédiger AGENTS.md, PRODUCT.md et conventions Git KSM | area::e1-foundations, infra, type::us | — (démarre dès que son épic est démarée) |
| [#44](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/44) | US 1.1.3 — Mettre en place la CI/CD KSM | area::e1-foundations, infra, type::us | — (démarre dès que son épic est démarée) |
| [#45](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/45) | US 1.2.1 — Provisionner les app registrations Entra KSM | area::e1-foundations, infra, security, type::us | — (démarre dès que son épic est démarée) |
| [#46](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/46) | US 1.2.2 — Brancher le BFF de session | area::e1-foundations, backend, security, type::us | — (démarre dès que son épic est démarée) |
| [#47](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/47) | US 1.2.3 — Intégrer Identity et les rôles KSM | area::e1-foundations, backend, security, type::us | — (démarre dès que son épic est démarée) |
| [#48](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/48) | US 1.2.4 — Garde de session côté SPA | area::e1-foundations, frontend, security, type::us | — (démarre dès que son épic est démarée) |
| [#49](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/49) | US 1.3.1 — Provisionner PostgreSQL et le job de migrations | area::e1-foundations, backend, data, infra, type::us | — (démarre dès que son épic est démarée) |
| [#50](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/50) | US 1.4.1 — Socle qualité | area::e1-foundations, infra, type::us | — (démarre dès que son épic est démarée) |
| [#51](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/51) | US 1.4.2 — Observabilité | area::e1-foundations, backend, frontend, infra, type::us | — (démarre dès que son épic est démarée) |
| [#52](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/52) | US 1.5.1 — Porter tokens et coque Blueprint | area::e1-foundations, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#53](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/53) | US 1.5.2 — Bibliothèque graphique accessible | a11y, area::e1-foundations, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#54](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/54) | US 2.1.1 — API CRUD des 5 référentiels | area::e2-referential, backend, data, type::us | — (démarre dès que son épic est démarée) |
| [#55](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/55) | US 2.2.1 — Écran Back-office des référentiels | a11y, area::e2-referential, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#56](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/56) | US 2.3.1 — Exposition aux formulaires | area::e2-referential, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#57](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/57) | US 3.1.1 — Créer un projet | area::e3-projects, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#58](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/58) | US 3.1.2 — Modifier un projet | area::e3-projects, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#59](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/59) | US 3.1.3 — Désactiver/réactiver un projet | area::e3-projects, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#60](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/60) | US 3.2.1 — Définir la matrice de compétences d'un profil | area::e3-projects, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#61](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/61) | US 3.2.2 — Ajouter une compétence cible depuis les détails projet | area::e3-projects, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#62](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/62) | US 3.3.1 — Liste des projets | area::e3-projects, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#63](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/63) | US 3.3.2 — Détails projet | area::e3-projects, frontend, type::us | US 5.3.1 (#80) |
| [#64](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/64) | US 4.1.1 — Créer/modifier un consultant | area::e4-people, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#65](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/65) | US 4.1.2 — Désactiver/réactiver un consultant | area::e4-people, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#66](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/66) | US 4.1.3 — Politique de suppression | area::e4-people, backend, type::us | — (démarre dès que son épic est démarée) |
| [#67](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/67) | US 4.1.4 — Export CSV de la liste | area::e4-people, data, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#68](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/68) | US 4.2.1 — Liste des consultants | area::e4-people, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#69](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/69) | US 4.3.1 — Picker d'affectation | area::e4-people, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#70](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/70) | US 4.3.2 — Créer une affectation | area::e4-people, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#71](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/71) | US 4.3.3 — Modifier une affectation | area::e4-people, backend, type::us | — (démarre dès que son épic est démarée) |
| [#72](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/72) | US 4.3.4 — Sortie d'affectation | area::e4-people, backend, type::us | — (démarre dès que son épic est démarée) |
| [#73](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/73) | US 4.3.5 — Sync des parcours dérivés sur les fiches | area::e4-people, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#74](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/74) | US 5.1.1 — Démarrer une évaluation Skills | area::e5-skills, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#75](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/75) | US 5.1.2 — Saisir les notes | area::e5-skills, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#76](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/76) | US 5.1.3 — Plans de progression obligatoires | area::e5-skills, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#77](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/77) | US 5.1.4 — Enregistrer une évaluation | area::e5-skills, backend, type::us | — (démarre dès que son épic est démarée) |
| [#78](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/78) | US 5.2.1 — Ancres de périodicité | area::e5-skills, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#79](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/79) | US 5.2.2 — Modale de réévaluation | area::e5-skills, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#80](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/80) | US 5.3.1 — Snapshots par projet + date | area::e5-skills, backend, data, type::us | — (démarre dès que son épic est démarée) |
| [#81](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/81) | US 5.3.2 — Historique graphique par compétence | area::e5-skills, frontend, type::us | US 5.3.1 (#80) |
| [#82](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/82) | US 6.1.1 — Créer un parcours | area::e6-onboarding-templates, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#83](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/83) | US 6.1.2 — Supprimer un parcours | area::e6-onboarding-templates, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#84](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/84) | US 6.2.1 — Configurer les jalons J1–J5 | area::e6-onboarding-templates, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#85](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/85) | US 6.2.2 — Génération automatique J2 et J4 | area::e6-onboarding-templates, backend, type::us | — (démarre dès que son épic est démarée) |
| [#86](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/86) | US 6.3.1 — Synchronisation des templates à la sauvegarde projet | area::e6-onboarding-templates, backend, type::us | — (démarre dès que son épic est démarée) |
| [#87](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/87) | US 7.1.1 — Créer le parcours individuel à l'affectation | area::e7-onboarding-tracking, backend, type::us | — (démarre dès que son épic est démarée) |
| [#88](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/88) | US 7.1.2 — Backfill des parcours manquants | area::e7-onboarding-tracking, backend, data, type::us | — (démarre dès que son épic est démarée) |
| [#89](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/89) | US 7.2.1 — Évaluer un jalon J1–J5 | area::e7-onboarding-tracking, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#90](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/90) | US 7.2.2 — J5 : permis d'opérer | area::e7-onboarding-tracking, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#91](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/91) | US 7.2.3 — Journal d'événements onboarding | area::e7-onboarding-tracking, backend, type::us | — (démarre dès que son épic est démarée) |
| [#92](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/92) | US 7.3.1 — Détail du jalon dans la fiche consultant | area::e7-onboarding-tracking, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#93](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/93) | US 8.1.1 — Cabinet : pills et progressions | area::e8-dashboards, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#94](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/94) | US 8.1.2 — Cabinet : KPI de synthèse | area::e8-dashboards, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#95](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/95) | US 8.1.3 — Cabinet : activité récente | area::e8-dashboards, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#96](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/96) | US 8.2.1 — ESN : 4 KPI cliquables + détail | area::e8-dashboards, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#97](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/97) | US 8.2.2 — ESN : 3 donuts | area::e8-dashboards, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#98](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/98) | US 8.3.1 — Manager : KPI Onboarding | area::e8-dashboards, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#99](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/99) | US 8.3.2 — Manager : KPI Compétences | area::e8-dashboards, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#100](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/100) | US 8.3.3 — Manager : KPI Réversibilité | area::e8-dashboards, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#101](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/101) | US 8.3.4 — Recalcul sur le modèle unifié KSM | area::e8-dashboards, backend, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#102](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/102) | US 9.1.1 — Sélecteur de rapport | area::e9-reports, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#103](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/103) | US 9.1.2 — Top 5/10 | area::e9-reports, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#104](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/104) | US 9.1.3 — Radar de compétences | area::e9-reports, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#105](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/105) | US 9.1.4 — Analyse par modules | area::e9-reports, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#106](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/106) | US 9.1.5 — Rapports libres | area::e9-reports, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#107](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/107) | US 9.2.1 — Export des rapports | area::e9-reports, data, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#108](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/108) | US 10.1.1 — Export JSON versionné | area::e10-data, backend, data, type::us | — (démarre dès que son épic est démarée) |
| [#109](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/109) | US 10.1.2 — Import JSON validé | area::e10-data, backend, data, type::us | — (démarre dès que son épic est démarée) |
| [#110](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/110) | US 10.2.1 — Outil de migration one-shot HTML → PostgreSQL | area::e10-data, backend, data, type::us | — (démarre dès que son épic est démarée) |
| [#111](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/111) | US T.1 — Tests axe bloquants par page | a11y, area::t-transverse, frontend, type::us | — (démarre dès que son épic est démarée) |
| [#112](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/112) | US T.2 — Checklist RGAA par composant | a11y, area::t-transverse, type::us | — (démarre dès que son épic est démarée) |
| [#113](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/113) | US T.3 — Recette clavier + lecteur d'écran par épic | a11y, area::t-transverse, type::us | — (démarre dès que son épic est démarée) |
| [#114](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/114) | US T.4 — Audit RGAA final V1 | a11y, area::t-transverse, type::us | E1 (#1), E2 (#2), E3 (#3), E4 (#4), E5 (#5), E6 (#6), E7 (#7), E8 (#8), E9 (#9) |
| [#115](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/115) | E11 — MCP tooling : serveur MCP KSM pour assistants IA | area::e11-mcp, type::epic | E1 (#1) |
| [#116](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/116) | F11.1 — Service MCP KSM : squelette et sécurité | area::e11-mcp, type::feature | — (démarre dès que son épic est démarée) |
| [#117](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/117) | F11.2 — Catalogue d'outils MCP par domaine | area::e11-mcp, type::feature | — (démarre dès que son épic est démarée) |
| [#118](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/118) | F11.3 — Livraison, CI/CD et documentation | area::e11-mcp, type::feature | — (démarre dès que son épic est démarée) |
| [#119](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/119) | US 11.1.1 — Créer le service Ksm.Mcp (squelette read-only) | area::e11-mcp, backend, infra, type::us | E1 (#1) |
| [#120](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/120) | US 11.1.2 — Authentifier le MCP : Entra délégué + OBO | area::e11-mcp, backend, security, type::us | E1 (#1) |
| [#121](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/121) | US 11.2.1 — Outils MCP : identité et référentiels | area::e11-mcp, backend, type::us | E2 (#2) |
| [#122](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/122) | US 11.2.2 — Outils MCP : projets et compétences cibles | area::e11-mcp, backend, type::us | E3 (#3) |
| [#123](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/123) | US 11.2.3 — Outils MCP : collaborateurs et affectations | area::e11-mcp, backend, type::us | E4 (#4) |
| [#124](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/124) | US 11.2.4 — Outils MCP : évaluations skills | area::e11-mcp, backend, type::us | E5 (#5) |
| [#125](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/125) | US 11.2.5 — Outils MCP : onboarding (templates et parcours) | area::e11-mcp, backend, type::us | E6 (#6), E7 (#7) |
| [#126](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/126) | US 11.3.1 — Intégrer l'image MCP à la CI/CD et au GitOps (7e image) | area::e11-mcp, infra, type::us | E1 (#1), US 11.1.1 (#119) |
| [#127](https://gitlab.neosoft.fr/p.corteel/ksm/-/work_items/127) | US 11.3.2 — Documenter le serveur MCP et poser les règles MCP d'AGENTS.md | area::e11-mcp, backend, infra, type::us | US 11.1.1 (#119) |

## 7. Répartition

- Épics : 12 (E1–E10 + transverse T + E11 MCP) — issues #1–#11 et #115
- Features : 33 — F1.1 à F10.2, plus F11.1 à F11.3
- User stories : 82 (dont 5 avec dépendances US explicites : 3.3.2, 5.3.2, T.4, 11.3.1, 11.3.2)
- Total : 127 issues, 44 liens de dépendance
- Labels : 23 sur le projet
- Chaque US (82) porte une section « Décomposition technique » (API / Database / Backend / Frontend)
  ajoutée le 21/12/2026 (73 US d'origine + 9 US E11 créées avec leur annexe).

## 8. Traçabilité de la génération

- Création initiale : `data/ksm-workitems/create_workitems.py` (reprise sur interruption via `state.json`),
  données `data/ksm-workitems/*_data.py`, vérification `data/ksm-workitems/verify.json`.
- Raffinement 21/12/2026 : `data/ksm-plan-refinement/annex_data.py` (source unique des annexes techniques
  et de l'épic E11), `data/ksm-plan-refinement/build_plan_sections.py` (§8/§9 du rapport),
  `data/ksm-plan-refinement/update_gitlab.py` (label, annexes sur 73 US, E11 + liens),
  `data/ksm-plan-refinement/regen_dag.py` (présent document) ;
  vérification `data/ksm-plan-refinement/verify_refine.json` (127 issues + liens relus depuis l'API).
