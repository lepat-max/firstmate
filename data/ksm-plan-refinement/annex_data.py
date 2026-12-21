# -*- coding: utf-8 -*-
"""Annexes techniques par US (raffinement 2026-12-21) — source unique.

Un dictionnaire ANNEX[code_us] = {"api": md, "db": md, "backend": md, "frontend": md}.
Contenu markdown en français, rendu tel quel dans le rapport (§8/§9) et dans les
issues GitLab (section « Décomposition technique »). Les titres des US proviennent
des modules us_data_* du générateur initial (aucune duplication).
"""

ANNEX = {}

# ---------------------------------------------------------------- E1 — Fondations
ANNEX["1.1.1"] = {
    "api": "- Squelette sans endpoint métier : uniquement `GET /health` (liveness/readiness) et `GET /status` anonymes par service (ServiceDefaults) ; OpenAPI générée et docs committées (`generate-api-docs.ps1 -Check`).",
    "db": "- Aucune table. Aspire provisione la ressource PostgreSQL `ksm` (dev) et les noms de connexion par service ; job `Ksm.Migrations` en place (compose les Infrastructure, s'applique au démarrage, zéro migration au départ).",
    "backend": "- Arborescence §2.2 : `Aspire` (Ksm.AppHost + Ksm.ServiceDefaults), `BuildingBlocks.{Web,Application}`, `Gateway/Ksm.Bff` (YARP squelette), `Services/{Referential,People,Projects,Onboarding}.{Domain,Application,Infrastructure,API}` (Q4 : Skills intégré à Projects), `Tools/Ksm.Migrations`, `tests/` miroir. `global.json` (10.0.400), `Directory.Build.props` (C# 14, nullable, TreatWarningsAsErrors), `Directory.Packages.props` (CPM : EF Core 10.0.14, Npgsql 10.0.3, Yarp 2.3.0, Serilog 10.0.0, FluentValidation 12.2.0, xUnit v4 4.0.2…), `mise.toml`, `verify.ps1`, Dockerfile multi-stage (targets bff, referential, people, projects, onboarding, migrations).",
    "frontend": "- `src/Ui/webApp` : Bun 1.3.14, React 19.2.1 + react-router ^8.3.0, Vite ^8.3.8, TS ~5.9.3, `baseApi` RTK Query vide, `paths.ts`, i18next `fr`, ESLint strictTypeChecked + jsx-a11y + check-file kebab-case, Stylelint, Prettier, Vitest + Testing Library. Aucune page.",
}
ANNEX["1.1.2"] = {
    "api": "- Sans objet (documentation).",
    "db": "- Sans objet.",
    "backend": "- Livrables texte : `AGENTS.md` KSM (contexte produit, stack §2.1, architecture §2.2 + règle `Domain <- Application <- Infrastructure <- API` + exceptions `Migrations`, tests MTP + traits, anti-patterns C# complets, commandes `verify.ps1`), `PRODUCT.md` (KSM Pro, sources HTML/PDF, lien gamme Eureka), `.gitmessage`, conventions Git (`<type>/<ticket>-<slug>`, MR draft → `dev`, merge humain). Section « Règles MCP » d'AGENTS.md réduite à GitLab (Q9) ; la documentation du serveur MCP produit arrive à l'US 11.3.2 (E11).",
    "frontend": "- Standards TS/React documentés : kebab-case, couches `shared <- features <- pages <- app`, i18next obligatoire, imports type-only, `paths.ts` unique.",
}
ANNEX["1.1.3"] = {
    "api": "- Sans objet (pipeline).",
    "db": "- Container scanning couvre l'image `migrations` ; aucune base dans la CI.",
    "backend": "- `.gitlab-ci.yml` + `.gitlab/ci/*` : stages `verify, publish, security-images, propose` ; inputs `development-fast-delivery` / `production-delivery` ; jobs `mise-project-tests@2` (`verify-dotnet` 30 min avec porte de couverture 70 %, `verify-frontend`, `verify-sonarqube` allow_failure) ; gitleaks + Trivy SCA/IaC + container scanning ; publication ACR OIDC fédérée `acrneoinnovpltcoremain.azurecr.io/projects/ksm/{production,development}/<image>` (6 images au sens Q4 ; la 7e `mcp` s'ajoute à l'US 11.3.1) ; propositions GitOps vers `azure-forges-innovation-gitops-ksm` (Q7).",
    "frontend": "- Classification code/non-code du pipeline (exclut docs, `.gitlab/`, skills) pour ne pas relancer les vérifications sur de la prose.",
}
ANNEX["1.2.1"] = {
    "api": "- Sans objet (provisioning Entra).",
    "db": "- Le stockage du cache de tokens est traité à l'US 1.2.2.",
    "backend": "- App registrations : **KSM – BFF** (client web confidentiel : redirect URIs des environnements KSM, credential confidentiel, session) et **KSM – API** (ressource `api://<client-id>`, scope délégué `access_as_user`, app roles optionnels). `appsettings` : `Authentication:Entra` (Instance, TenantId, ClientId, Audience, scopes) — rien de secret ni de tenant-spécifique committé ; secrets via Key Vault (+ `HKCU\\Environment` en dev). `dev-login` local pour le développement (Q1).",
    "frontend": "- Sans objet.",
}
ANNEX["1.2.2"] = {
    "api": "- BFF : `GET /api/auth/sso/login?returnUrl=` (challenge OIDC code + PKCE, scopes `openid profile email offline_access access_as_user`), `GET /api/auth/sso/callback`, `GET /api/auth/session` (état de session, confirmé avant toute redirection 401), `POST /api/auth/logout` (fin de session OIDC, sans end-session Entra), `POST /api/me/sign-in` (réapplication des règles de rôles), `GET /api/me` (identité + rôles + permissions via Identity). CSRF : `X-CSRF: 1` obligatoire sur tout `/api/**` (middleware).",
    "db": "- Cache de tokens côté serveur : cache distribué PostgreSQL chiffré via Data Protection (keyring), jamais dans le cookie (`SaveTokens=false`).",
    "backend": "- `Ksm.Bff` : Microsoft.Identity.Web 4.16.1 ; cookie `__Host-forges-auth-session-ksm` (HttpOnly, Secure, host-only, path `/`, SameSite=Lax ; IdleTimeout 1 h glissant, MaxLifetime 8 h absolu) ; YARP routes `{identity,referential,people,projects,onboarding}-api` avec `AuthorizationPolicy: default`, détache toute `Authorization` entrante et attache le token utilisateur du cache (rafraîchi si dû) ; rate-limit sur login ; forwarded headers.",
    "frontend": "- Feature `auth` : page `/login`, `baseApi` injecte `X-CSRF: 1`, baseQuery 401 (confirmation `/api/auth/session` avant redirection), purge localStorage + reload complet vers `/login?error=session_expired` (US 1.2.4).",
}
ANNEX["1.2.3"] = {
    "api": "- Identity mutualisée (Q2, contrat versionné) : `GET /api/me` (identité + rôles), `GET /api/identity/permissions` (catalogue `ksm.*`), `POST /api/me/sign-in` (règles groupes Entra → rôles réappliquées à chaque sign-in). Chaque service KSM valide le token (`AddEntraApiAuthentication` : RS256, issuer tenant v2.0, audience `api://KSM-API`, `scp=access_as_user`, `azp` ∈ AllowedClientIds) puis `.RequirePermission(\"ksm.<area>.<action>\")` fail-closed.",
    "db": "- Aucune table nouvelle côté services KSM. Dans l'Identity mutualisée : lignes supplémentaires dans `roles` / `role_permissions` / `user_roles` / `role_assignment_rules` (rôles Administrateur, Manager, Consultant + catalogue `ksm.*` + règles groupes Entra).",
    "backend": "- `BuildingBlocks.Web` : constantes de permissions `ksm.referential.read/admin`, `ksm.people.read/write`, `ksm.projects.read/write`, `ksm.skills.read/write`, `ksm.onboarding.read/write`, `ksm.reports.read`, `ksm.backup.admin` ; politique `RequirePermission` (403 fail-closed, code `ksm.auth.forbidden`) ; test ArchUnitNET : aucun endpoint métier sans permission.",
    "frontend": "- Rôle affiché dans la coque ; hook `usePermissions` pour masquer/filtrer (vues Manager vs Consultant) ; masquage ≠ sécurité (toujours serveur).",
}
ANNEX["1.2.4"] = {
    "api": "- Réutilise `GET /api/auth/session` (confirmation avant redirection).",
    "db": "- Sans objet.",
    "backend": "- Sans objet (comportement BFF livré à l'US 1.2.2) ; règle : 401 ⇒ purge localStorage + rechargement complet vers `/login?error=session_expired`.",
    "frontend": "- Route layout sans chemin `RequireSession` protège tout sauf `/login` (et `/privacy`) ; re-vérification sur focus/reconnexion ; garde « travail non sauvegardé » (avis avant redirection si état sale) ; tests du scénario d'expiration.",
}
ANNEX["1.3.1"] = {
    "api": "- Sans objet.",
    "db": "- Contexts EF par service (`ReferentialDbContext`, `PeopleDbContext`, `ProjectsDbContext`, `OnboardingDbContext` ; abstractions dans `Application`, provider Npgsql dans `Infrastructure`) ; **un seul** job `Ksm.Migrations` composant les 4 Infrastructure ; migrations générées par tooling, jamais éditées à la main ; application depuis zéro sur base vide.",
    "backend": "- Aspire : ressource PostgreSQL + paramètres de connexion ; health checks DB ; conventions : tables snake_case, index/contraintes déclarés dans les `IEntityTypeConfiguration` ; les FK ne traversent jamais les contexts — références inter-services = ids simples validés par contrat (§8 préambule).",
    "frontend": "- Sans objet.",
}
ANNEX["1.4.1"] = {
    "api": "- Sans objet.",
    "db": "- TestKit intégration : `WebApplicationFactory` + PostgreSQL éphémère (Testcontainers) par service ; base migrée depuis zéro dans les tests d'intégration.",
    "backend": "- `tests/` miroir : TestKit (`[UnitTest]` / `[IntegrationTest]`), `Architecture.Tests` (ArchUnitNET : couches, CPM, pas de versions inline, pas d'endpoints dans Program.cs), couverture 70 % par projet de test (porte MR Release), nommage `Subject_ExpectedBehaviour_WhenCondition`, filtre MTP `-- --filter-trait \"Category=Unit\"`.",
    "frontend": "- ESLint type-aware + jsx-a11y `recommended` + check-file + Stylelint + Prettier ; Vitest + Testing Library + coverage v8 ; `bun run test:coverage` (junit + cobertura) bloquant en CI.",
}
ANNEX["1.4.2"] = {
    "api": "- `GET /health` (liveness + readiness DB/downstream), `GET /status` par service.",
    "db": "- Sans objet.",
    "backend": "- Serilog console via OTel (ServiceDefaults), corrélation id propagée (traceparent), health checks (DB, services aval), traces OTel vers le collecteur plateforme.",
    "frontend": "- Grafana Faro web SDK (RUM + tracing), config `VITE_APP_*` par environnement, aucune PII.",
}
ANNEX["1.5.1"] = {
    "api": "- Sans objet.",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- `shared/styles/{tokens,theme,fonts}.css` (copie tokens MagicCV + adaptations §4.3) ; `shared/components/ui` (boutons, pills, cards, dialogs sheets, champs, tables, tooltip, toasts `role=status/alert`) ; `RootLayout` : header navy + wordmark KSM, nav 3 sections (Tableau de Bord / ACTIVITES / Administration) avec `aria-current=\"page\"`, lien d'évitement, focus ring visible ; schéma sombre (`prefers-color-scheme` + `data-theme`) ; icônes Lucide (émoji remplacés) ; routes placeholder des 9 pages ; tests axe verts sur la coque.",
}
ANNEX["1.5.2"] = {
    "api": "- Sans objet.",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- `shared/components/charts/` : `RadarChart` (cible vs obtenu, vmax 5), `DonutChart`, `StackedProgressBar` (Validé/Non validé/Non évalué), `LineChartSkills` (≤ 12 séries, palette dérivée des tokens), `ModuleBars` — tous en **SVG accessible** + tableau de données équivalent + `aria-label` résumé + information jamais portée par la couleur seule ; tests axe par composant (Q6 : SVG maison, aucune librairie).",
}
# ------------------------------------------------- E2 — Référentiels et back-office
ANNEX["2.1.1"] = {
    "api": "- Service `Referential` (route BFF `referential-api`) : `GET /api/agencies | /api/profiles | /api/clients | /api/delivery-types | /api/periodicities` (`?search=&page=&pageSize=` ≤ 50) — `ksm.referential.read` ; `POST/PUT/DELETE /api/{catalogue}/{id}` — `ksm.referential.admin` ; `GET /api/overview` (tailles par catalogue, réutilisé par MCP E11). Réponse : `{id, name}` (+ `days` pour périodicités). Erreurs : `ksm.referential.validation` (nom 2–60 caractères, unicité normalisée trim + casefold).",
    "db": "- Tables `agencies`, `profiles`, `clients`, `delivery_types`, `periodicities` (id, name, created_at, updated_at — `ReferentialDbContext`) ; index unique fonctionnel `lower(name)` par table ; périodicités seedées Mensuel 30 / Trimestriel 91 / Semestriel 182 / Annuel 365, valeur entière custom admise (Q8 5.6-9).",
    "backend": "- Domain (entités + invariant nom 2–60) ; Application (handlers CRUD + recherche paginée + unicité normalisée, FluentValidation) ; Infrastructure (context + `IEntityTypeConfiguration` + index) ; API (endpoints TypedResults, DTO, `RequirePermission`).",
    "frontend": "- Feature `referential` : `referentialApi` RTK Query (une query par catalogue, tag `Referential`) ; pas d'écran ici — consommé par le back-office (2.2.1) et les formulaires (2.3.1).",
}
ANNEX["2.2.1"] = {
    "api": "- Réutilise US 2.1.1 (aucune nouvelle route).",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- Feature `backoffice` : page Back-office (5 listes chips CRUD : Agences, Profils, Clients, Delivery, Périodicité), modale de confirmation de suppression (dialog Blueprint — jamais `confirm()`), toasts succès/erreur, états vides ; a11y : labels explicites, erreurs `aria-describedby`, chips focusables, modale `role=dialog` + `aria-modal` + focus trap + Échap ; tests axe.",
}
ANNEX["2.3.1"] = {
    "api": "- Réutilise les `GET` catalogues (listes complètes pour les selects, cache long).",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- Composant `ReferentialSelect` (catalogue paramétrable) : Client/Delivery/Périodicité/Agence pour les projets, Profil/Agence pour les consultants ; tags `Referential` invalidés après un CRUD admin ; jamais de valeur codée en dur ; a11y : label lié au champ.",
}
# ---------------------------------------------------------------- E3 — Projets
ANNEX["3.1.1"] = {
    "api": "- Service `Projects` (route `projects-api`) : `POST /api/projects` — `ksm.projects.write`. Body : `{name*, description, clientId, deliveryId, periodicityId, billingAgencyId, startDate, endDate, profileIds[], skillTargetsByProfile?[{profileId, skill, target, criticality}]}` → 201 `{id}`. Erreurs : `ksm.projects.validation` (nom requis, dates cohérentes), `ksm.referential.notfound` (ids référentiels validés par contrat).",
    "db": "- `projects` (id, name, description, client_id, delivery_type_id, periodicity_id, billing_agency_id, start_date, end_date, active, timestamps — `ProjectsDbContext`) ; `project_profiles` (project_id, profile_id, PK composée) ; `skill_targets` (id, project_id FK, profile_id, skill, target numeric(3,1) 1–5, criticality enum À définir/Faible/Modérée/Élevée/Bloquante). FK uniquement internes au context ; ids référentiels sans FK (contrat).",
    "backend": "- Domain (`Project`, `SkillTarget` : cible 1–5 pas 0.5, criticité) ; Application (`CreateProject` : validation + délégation de la création/refresh des templates onboarding au contrat Onboarding `POST /api/internal/templates/sync` (US 6.3.1)) ; Infrastructure ; API.",
    "frontend": "- Feature `projects` : page `NewProject` (tous les champs §5.2.5, cases profils du référentiel, boutons « Compétences » / « Onboarding » par profil coché), modale `projectSkills` (US 3.2.1), toasts ; a11y : fieldset profils, erreurs reliées (RGAA 11).",
}
ANNEX["3.1.2"] = {
    "api": "- `PUT /api/projects/{id}` — `ksm.projects.write` ; même payload ; sync conservatrice.",
    "db": "- `UPDATE projects` ; diff `project_profiles` (ajout/retrait) ; `skill_targets` préservés ; profil retiré ⇒ template désactivé via contrat Onboarding (jamais supprimé).",
    "backend": "- `UpdateProject` : diff profils → contrat Onboarding `POST /api/internal/templates/sync` (conservateur R2 : configuration des jalons jamais écrasée) ; parcours existants intacts.",
    "frontend": "- Page `EditProject` (formulaire pré-rempli) ; scénario de recette « profil retiré puis ré-ajouté sans perte ».",
}
ANNEX["3.1.3"] = {
    "api": "- `PATCH /api/projects/{id}/active` `{active: bool}` — `ksm.projects.write`.",
    "db": "- `UPDATE projects.active` ; index partiel utile sur les requêtes « projets actifs » ; désactivation ≠ suppression.",
    "backend": "- `SetProjectActive` ; helpers de requête « projets actifs » centralisés — un projet désactivé est exclu des évaluations, affectations et dashboards (R7).",
    "frontend": "- Liste : toggle par ligne avec confirmation (impact dashboards) ; badge « Désactivé » visible.",
}
ANNEX["3.2.1"] = {
    "api": "- `GET /api/projects/{id}/skill-targets?profileId=` — `ksm.projects.read` ; `POST /api/projects/{id}/skill-targets` (bulk par profil) — `ksm.projects.write` ; `PUT/DELETE /api/projects/{id}/skill-targets/{targetId}` ; `POST /api/projects/{id}/skill-targets/import` `{sourceProjectId, profileId}` (copie sans mutation croisée).",
    "db": "- `skill_targets` (cf. 3.1.1) ; unique `(project_id, profile_id, lower(skill))` ; index `(project_id, profile_id)`.",
    "backend": "- Handlers `SkillTarget` : skill non vide, cible 1–5, criticité enum ; import = copie en masse avec déduplication ; changement de criticité ⇒ régénération du jalon J4 via contrat Onboarding (R6, US 6.2.2).",
    "frontend": "- Modale `projectSkills` par profil : table Compétence/Cible/Criticité/Actions, cible select 1–5 (défaut 3), criticité pills 4 niveaux (Bloquante = coral fort), import depuis un autre projet (modules « (déjà présent) » désactivés) ; a11y : table RGAA 5 + modale RGAA 7/9/12.",
}
ANNEX["3.2.2"] = {
    "api": "- Réutilise `POST /api/projects/{id}/skill-targets` (payload unitaire) — `ksm.projects.write`.",
    "db": "- Idem 3.2.1.",
    "backend": "- Handler commun ; cible requise (pas 0.5, borné 1–5), criticité défaut « À définir ».",
    "frontend": "- Page détails projet : formulaire inline « ➕ Ajouter compétence cible » (Compétence*, Cible*), validation live ; a11y formulaire.",
}
ANNEX["3.3.1"] = {
    "api": "- `GET /api/projects?search=&page=&pageSize=&includeInactive=` — `ksm.projects.read` ; item : `{id, name, delivery, agency, status, profiles[], active}`.",
    "db": "- Index `projects.name` (recherche), `(active)`.",
    "backend": "- `SearchProjects` : pagination, recherche par nom, actifs par défaut.",
    "frontend": "- Page `ProjectsList` : table Nom/Delivery/Agence/Status/Profils + actions Détails/Modifier/Désactiver, recherche serveur, actions au clavier ; a11y : table + `aria-label` sur boutons icônes.",
}
ANNEX["3.3.2"] = {
    "api": "- `GET /api/projects/{id}` (fiche + profils + cibles) — `ksm.projects.read` ; `GET /api/projects/{id}/matrix?profileId=&snapshotDate=` (cible vs moyenne équipe + statut) — `ksm.skills.read` ; `GET /api/projects/{id}/snapshots` (dates disponibles) ; `GET /api/projects/{id}/evaluations-history` (dernières évaluations skills par consultant).",
    "db": "- Lecture `skill_targets` + `skill_snapshots(_values)` + `skill_evaluations(_items)`.",
    "backend": "- Projections CQRS-light dans Projects (§2.6 : pas d'agrégation BFF) ; statut de la matrice = écart cible ↔ moyenne équipe.",
    "frontend": "- Page `ProjectDetails` + modale `projectDetailsModal` : filtres Profil/Analyse, `SkillMatrixTable`, `RadarChart` par date de snapshot (sélecteur), historique par consultant ; a11y : radar avec alternative tabulaire (RGAA 1.1/3.1).",
}
# ------------------------------------------------------------ E4 — Collaborateurs
ANNEX["4.1.1"] = {
    "api": "- Service `People` (route `people-api`) : `POST /api/consultants` — `ksm.people.write`, body `{firstName*, lastName*, email*, profileId, agencyId}` ; `PUT /api/consultants/{id}` ; `GET /api/consultants/{id}` (fiche + bloc « Projets Affectés » : affectations locales + libellés projets via contrat Projects).",
    "db": "- `collaborators` (id, first_name, last_name, email unique, profile_id, agency_id, active, timestamps — `PeopleDbContext`) ; `assignments` indexé par collaborator_id. Statut = dérivé (aucune colonne).",
    "backend": "- `Create/UpdateConsultant` ; les parcours ne sont jamais cochés à la main : ils dérivent des affectations (`syncConsultantParcoursFromAssignments` = lecture, pas de stockage) ; contrat Projects pour les libellés.",
    "frontend": "- Feature `consultants` : pages `NewConsultant` / `EditConsultant` (champs §5.2.9/5.2.10, selects référentiel), bloc lecture seule « Projets Affectés » (projet — profil, dates, parcours associés) ; a11y formulaires.",
}
ANNEX["4.1.2"] = {
    "api": "- `PATCH /api/consultants/{id}/active` `{active}` — `ksm.people.write`.",
    "db": "- `UPDATE collaborators.active` ; les lectures dashboards/rapports/évaluations filtrent `active`.",
    "backend": "- Handler + helpers « collaborateurs actifs » partagés (exclusions partout, R7) ; réactivation sans perte.",
    "frontend": "- Liste : toggle avec confirmation, ligne grisée « — Désactivé ».",
}
ANNEX["4.1.3"] = {
    "api": "- `DELETE /api/consultants/{id}` — `ksm.people.write` ; refus `409 ksm.people.activeAssignments` tant qu'une affectation est active (Q8) ; cascade tracée via contrats : affectations (People), parcours individuels + journal (Onboarding `DELETE /api/internal/journeys?collaboratorId=`), évaluations skills (Projects).",
    "db": "- Suppression par service de ses données pour le collaborator_id ; suppression journalisée (Onboarding).",
    "backend": "- `DeleteConsultant` orchestré par People : pré-vérification affectations actives → refus propre ; sinon cascade via contrats versionnés, journalisée ; compensation : toute dépendance active bloque avant la première suppression.",
    "frontend": "- Modale de confirmation listant les données liées (évaluations, affectations, parcours) ; wording PDF §18.",
}
ANNEX["4.1.4"] = {
    "api": "- `GET /api/consultants/export` (CSV UTF-8 avec BOM, séparateur `;`, en-têtes français) — `ksm.people.read`.",
    "db": "- Lecture seule.",
    "backend": "- CSV en streaming (`IAsyncEnumerable`), échappement, colonnes de la liste affichée.",
    "frontend": "- Bouton **Exporter** : téléchargement `ksm-consultants-<date>.csv`, accents vérifiés.",
}
ANNEX["4.2.1"] = {
    "api": "- `GET /api/consultants?search=&page=&pageSize=&agencyId=` — `ksm.people.read` ; statut dérivé des couples parcours : enrichissement batch via contrat Onboarding (`GET /api/internal/consultant-status?ids=`).",
    "db": "- Index `collaborators (last_name, first_name)`, email, `(active)`.",
    "backend": "- `SearchConsultants` + enrichissement statut via contrat Onboarding (batch, versionné).",
    "frontend": "- Page `ConsultantsList` : table Consultant/Agence/Profil/Projets/STATUS + recherche + actions (Détails, Modifier, Évaluation, Affectation, Désactiver) ; a11y table + boutons icônes `aria-label`.",
}
ANNEX["4.3.1"] = {
    "api": "- `GET /api/assignments/candidates?consultantId=` — `ksm.people.read` : candidats = projets actifs dont les profils incluent le grade (insensible à la casse) et sans affectation active ; implémentation : contrat Projects (`GET /api/projects?profileId=&active=true`) + filtre local.",
    "db": "- Lecture `assignments` ; projets via contrat.",
    "backend": "- `AssignmentCandidates` : comparaison profil insensible à la casse ; badge « Déjà affecté » = affectation active existante.",
    "frontend": "- Modale `consultantAssignmentPickerModal` : consultant + profil, carte par projet (nom, client • profil, badge « Déjà affecté » ou bouton Affecter, badges « Consultants présents sur le projet ») ; a11y modale + boutons.",
}
ANNEX["4.3.2"] = {
    "api": "- `POST /api/assignments` — `ksm.people.write`, body `{consultantId, projectId, profileId, startDate}`. Règles : `startDate ≥ startDate projet` (`ksm.people.assignmentDate`), unicité de l'affectation active par (projet, consultant) (`ksm.people.assignmentDuplicate`). Effet : création du parcours individuel via contrat Onboarding `POST /api/journeys` + toast dédié.",
    "db": "- `assignments` (id, project_id, collaborator_id, profile_id, start_date, end_date null, timestamps) ; **index unique partiel** `(project_id, collaborator_id) WHERE end_date IS NULL` (une seule affectation active) ; index `(collaborator_id)`.",
    "backend": "- `CreateAssignment` + appel contrat Onboarding `CreateJourneyFromAssignment` (snapshot du template) ; template absent ⇒ erreur fonctionnelle retournée à People ; journal Onboarding `assignment_created`.",
    "frontend": "- Modale `projectAffectationModal` : date d'entrée (défaut aujourd'hui, validation ≥ start), équipe du projet affichée, toast « Affectation enregistrée. Le parcours individuel a été créé. » ; a11y modale.",
}
ANNEX["4.3.3"] = {
    "api": "- `PUT /api/assignments/{id}` `{startDate?}` — `ksm.people.write` ; refus `409 ksm.people.journeyStarted` si le parcours n'est pas vierge (contrat Onboarding : tous jalons pending).",
    "db": "- `UPDATE assignments.start_date` ; rebuild des jalons via contrat Onboarding `POST /api/journeys/{id}/rebuild` + journal `assignment_start_date_changed`.",
    "backend": "- `UpdateAssignment` : vérifie le parcours vierge via contrat avant toute modification ; refus propre sinon (R3).",
    "frontend": "- Édition inline de la date avec message d'erreur clair si refusée.",
}
ANNEX["4.3.4"] = {
    "api": "- `POST /api/assignments/{id}/end` `{endDate}` — `ksm.people.write` ; l'affectation devient terminée.",
    "db": "- `UPDATE assignments.end_date` (active = actif **et** sans date de fin, règle PDF §8) ; compteurs ESN recalculés à la lecture (dérivés).",
    "backend": "- `EndAssignment` ; l'équipe et les compteurs ESN se recalculent sans propagation.",
    "frontend": "- Action « Terminer l'affectation » (date de fin) dans la fiche ; invalidation RTK Query tags `Assignment`/`Dashboard`.",
}
ANNEX["4.3.5"] = {
    "api": "- `GET /api/consultants/{id}/assignments` (parcours associés via contrat Onboarding `GET /api/journeys?assignmentIds=`) — `ksm.people.read`.",
    "db": "- Sans objet.",
    "backend": "- Projection `ConsultantAssignmentsInfo` (projet — profil, dates d'entrée/sortie, parcours associés).",
    "frontend": "- Bloc « Projets Affectés » de la fiche toujours cohérent après chaque opération R3 ; tags `Assignment`/`Consultant` invalidés.",
}
# ------------------------------------------------- E5 — Évaluations Skills (service Projects)
ANNEX["5.1.1"] = {
    "api": "- Service `Projects` (Skills intégré, Q4) : `GET /api/skills/evaluation-context?consultantId=` — `ksm.skills.read` (projets avec affectation active via contrat People, profil détecté = grade readonly, ancre de périodicité, évaluation active existante) ; `POST /api/skills/evaluations/draft` (items pré-remplis depuis les cibles projet+profil + drapeaux première référence / due / non due) — `ksm.skills.read`.",
    "db": "- Lecture `skill_targets`, `skill_evaluations` (active) ; affectations actives via contrat People `GET /api/internal/active-assignments?consultantId=`.",
    "backend": "- `StartSkillEvaluation` : période (R4), réévaluation imposée si évaluation active existe (confirmation UI) ; items = cibles du (projet, profil) ; ligne d'aide calculée (première référence / due / non due + N jours).",
    "frontend": "- Feature `evaluation` : carte « Nouvelle Évaluation » (type Skills par défaut), autocomplete consultant (combobox aria-compliant), date défaut aujourd'hui, modale `skillsReevaluationStartModal` si évaluation active.",
}
ANNEX["5.1.2"] = {
    "api": "- Saisie **locale** (state Redux) — pas de brouillon serveur en V1 ; la validation complète s'applique au `POST` final (US 5.1.4).",
    "db": "- Rien au stade de la saisie.",
    "backend": "- Règles de bornes (R4) : auto + manager 0–5 pas 0.1 requis ; synthèse calculée côté client : EN ATTENTE / VALIDATION IMPOSSIBLE (plans manquants) / PRÊTE (avec ou sans écarts).",
    "frontend": "- Cartes items : auto-évaluation + note manager (inputs 0–5 pas 0.1) + commentaire ; badge « Plan de progression requis » ; bloc orange plan (Action + Type + Échéance) ; synthèse live (statuts + compteurs + « 📐 Note moyenne retenue » = moyenne manager) ; `ScoreBadge` (bleu du fort au partiel, coral sous la cible, valeur toujours textuelle) ; a11y : inputs reliés, synthèse `role=status`.",
}
ANNEX["5.1.3"] = {
    "api": "- Inclus dans `POST /api/skills/evaluations` : plan `{action, type: formation|mentoring|pratique_projet, deadline}` requis pour tout item manager < cible — erreur `ksm.skills.planRequired`.",
    "db": "- `skill_evaluation_items.plan_action / plan_type / plan_deadline` (cf. 5.1.4).",
    "backend": "- Règle R4 dans Domain/Application (pure function, testée) : blocage de la sauvegarde si un plan requis est incomplet.",
    "frontend": "- Badge + bloc plan obligatoire ; bouton Enregistrer bloqué avec la liste des manques ; erreurs reliées (`aria-describedby`).",
}
ANNEX["5.1.4"] = {
    "api": "- `POST /api/skills/evaluations` `{consultantId, projectId, profileId, evaluatedOn, items[]}` → 201 `{id, conclusive}` — `ksm.skills.write`.",
    "db": "- `skill_evaluations` (id, collaborator_id, project_id, profile_id, evaluated_on, created_at, active, conclusive, periodicity_anchor) + `skill_evaluation_items` (id, evaluation_id FK, skill, target, self_score, manager_score, manager_comment, plan_action, plan_type, plan_deadline) ; **index unique partiel** `(collaborator_id, project_id, profile_id) WHERE active` ; la nouvelle évaluation archive la précédente (`active=false`, R4).",
    "backend": "- `SaveSkillEvaluation` transactionnel : archivage + insertion + calcul `conclusive` (tous manager ≥ cible) + déclenchement du snapshot (US 5.3.1, même transaction).",
    "frontend": "- Bouton Enregistrer (désactivé tant que la synthèse est bloquante), toast succès, retour à l'historique.",
}
ANNEX["5.2.1"] = {
    "api": "- `POST /api/skills/evaluations` accepte `{takeAsNewAnchor: bool}` (confirmation « prendre cette évaluation comme nouvelle référence de périodicité ? » quand conclusive et échéance non due) — `ksm.skills.write`.",
    "db": "- `skill_evaluations.periodicity_anchor` + `evaluated_on` (ancre) ; périodicité en jours lue du projet (30/91/182/365 + custom, Q8 5.6-9).",
    "backend": "- Calcul d'échéance : ancre + jours ; les 3 états d'aide + les 2 confirmations (R4) testés.",
    "frontend": "- Ligne d'aide sur la carte d'évaluation ; modale de confirmation (nouvelle référence / sauvegarder sans reset / abandon) ; a11y modale.",
}
ANNEX["5.2.2"] = {
    "api": "- Réutilise `GET /api/skills/evaluation-context` (détection de l'évaluation active).",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- Modale `skillsReevaluationStartModal` : « Nouvelle évaluation Skills » + bouton « Démarrer la réévaluation » ; l'ancienne évaluation est archivée à la sauvegarde (R4) ; flux complet testé ; a11y modale focus trap.",
}
ANNEX["5.3.1"] = {
    "api": "- `GET /api/skills/snapshots?projectId=&date=` — `ksm.skills.read` (consommé par 3.3.2, 8.3.2, 9.1.3) ; écriture interne uniquement (aucun endpoint public d'écriture).",
    "db": "- `skill_snapshots` (id, project_id, snapshot_date, **unique (project_id, snapshot_date)**) + `skill_snapshot_values` (snapshot_id FK, skill, avg_manager_score numeric(4,2)) ; index `(project_id, snapshot_date)`.",
    "backend": "- `RebuildSkillSnapshots` (R5) : après chaque sauvegarde skills du projet — moyenne manager par compétence (dernière évaluation par consultant à la date), groupé projet+date ; idempotent.",
    "frontend": "- Sans objet (consommé par les détails projet).",
}
ANNEX["5.3.2"] = {
    "api": "- `GET /api/skills/consultants/{id}/history?projectId=&profileId=` — `ksm.skills.read` : séries `{skill: [{date, score, createdAt}]}` (toutes évaluations, tri date métier puis heure de création pour distinguer un même jour).",
    "db": "- Lecture `skill_evaluations(_items)` ; index `(collaborator_id, evaluated_on)`.",
    "backend": "- `SkillHistory` : séries par compétence, tri `(evaluated_on, created_at)`.",
    "frontend": "- `detailsModal` onglet Skills/Graphique : `LineChartSkills` multi-séries (≤ 12 couleurs tokens), légende multi-lignes, « N compétence(s) — historique complet (M évaluation(s)) », alternative tabulaire ; a11y chart RGAA 1.1/3.1.",
}
# ------------------------------------------------------------ E6 — Templates onboarding
ANNEX["6.1.1"] = {
    "api": "- Service `Onboarding` (route `onboarding-api`) : `POST /api/templates` — `ksm.onboarding.write`, body `{projectId*, profileIds*[], modules: [{name, targetScore 1–5 défaut 3}], durationHours? défaut 20}` (nom auto « Projet — Profil », un template par (projet, profil)) ; `POST /api/templates/import` `{sourceTemplateId, profileIds}` (modules ajoutés sans doublon).",
    "db": "- `onboarding_templates` (id, project_id, profile_id, name, description, duration_hours default 20, active, version, updated_at, **unique (project_id, profile_id)** — `OnboardingDbContext`) ; `template_modules` (id, template_id FK, name, target_score check 1–5).",
    "backend": "- `CreateTemplate` : multi-profils ⇒ N templates ; validation modules (nom, cible 1–5) ; import sans doublon (comparaison normalisée) ; version initiale 1.",
    "frontend": "- Feature `onboarding` : grille « Création des Parcours » + modale `formationModal` (Projet*, profils multi-sélection parmi les profils du projet, lignes modules Nom + Note cible, import d'un parcours existant du même profil) ; a11y modale + fieldset répétable.",
}
ANNEX["6.1.2"] = {
    "api": "- `DELETE /api/templates/{id}` — `ksm.onboarding.write` ; confirmation obligatoire.",
    "db": "- `DELETE` template + modules (cascade interne) ; les parcours individuels déjà créés restent intacts (snapshot JSONB).",
    "backend": "- `DeleteTemplate` ; le retrait est répercuté sur les fiches consultants (parcours dérivés = lecture).",
    "frontend": "- Bouton supprimer par carte + modale de confirmation Blueprint (jamais `confirm()`).",
}
ANNEX["6.2.1"] = {
    "api": "- `GET /api/templates/{id}/milestones` ; `PUT /api/templates/{id}/milestones` `{milestones: [{code J1..J5, label, deadlineDays 0–365, validationItems: [{label, type boolean|threshold, target?, required}]}]}` — `ksm.onboarding.write` ; J2/J4 en lecture (générés) ; version++ à chaque sauvegarde.",
    "db": "- `template_milestones` (id, template_id FK, code, label, deadline_days, validation_items JSONB typé, **unique (template_id, code)**).",
    "backend": "- `UpdateMilestones` : échéances J+0..365, items manuels (label, type Oui/Non ou Seuil chiffré avec cible, Obligatoire), note J5 sur le suivi ; version++.",
    "frontend": "- Éditeur de jalons embarqué dans `formationModal` : 5 cartes J1..J5 (libellé, échéance J+n, items ajout/suppression), J2/J4 readonly avec note explicative ; a11y éditeur (champs liés, boutons `aria-label`).",
}
ANNEX["6.2.2"] = {
    "api": "- `POST /api/templates/{id}/milestones/regenerate` `{codes: [J2, J4]}` — `ksm.onboarding.write` (appelé par la sync projet et l'édition) ; générations aussi déclenchées en interne.",
    "db": "- `UPDATE template_milestones` J2 (items `module_result` « module — note ≥ cible » depuis `template_modules`) et J4 (items `skill_assessment` depuis `skill_targets` de criticité Élevée/Bloquante, cible = cible de la compétence).",
    "backend": "- `GenerateJ2/GenerateJ4` (R6, pure functions testées) : J2 = modules + notes cibles ; J4 = compétences de criticité « Élevée » ou « Bloquante » ; régénération à chaque modification des modules ou des cibles (cibles via contrat Projects) ; version++.",
    "frontend": "- Sans objet (résultats affichés readonly dans l'éditeur).",
}
ANNEX["6.3.1"] = {
    "api": "- Contrat interne versionné, appelé par Projects : `POST /api/internal/templates/sync` `{projectId, profileIds[], sourceModules?, criticalSkills?}` (authentifié service, AllowedClientIds).",
    "db": "- Upsert `onboarding_templates` par (project_id, profile_id) : création si absent ; refresh `source_modules`/`critical_skills`/`active`/version++ **sans écraser** la configuration des jalons ; profil retiré ⇒ `active=false` (jamais de suppression).",
    "backend": "- `SyncTemplates` (conservateur R2) : test de recette « éditer les jalons puis resauvegarder le projet ne perd rien » ; déclenché depuis US 3.1.1 / 3.1.2.",
    "frontend": "- Sans objet.",
}
# ------------------------------------------------------------ E7 — Suivi individuel
ANNEX["7.1.1"] = {
    "api": "- Contrat interne (appelé par People, US 4.3.2) : `POST /api/journeys` `{assignmentId, collaboratorId, projectId, profileId, startDate}` ; consultation : `GET /api/journeys/{id}` — `ksm.onboarding.read`.",
    "db": "- `journeys` (id, assignment_id **unique**, collaborator_id, project_id, profile_id, template_snapshot JSONB, start_date, status in_progress, timestamps) ; `journey_milestones` (id, journey_id FK, code, label, status pending, due_date = start_date + deadline_days, validated_at, validated_by, decision) — clonés du snapshot.",
    "backend": "- `CreateJourneyFromAssignment` : snapshot du template actif (project, profile) au moment de l'affectation ; aucun template actif ⇒ erreur fonctionnelle retournée à People ; journal `journey_created`.",
    "frontend": "- Fiche consultant : parcours visible (statut, jalons, échéances).",
}
ANNEX["7.1.2"] = {
    "api": "- `POST /api/journeys/backfill` — `ksm.onboarding.admin` (one-shot, idempotent, rescriptable).",
    "db": "- `INSERT journeys` manquants pour les affectations actives sans parcours (snapshot actuel).",
    "backend": "- `BackfillJourneys` : parcourt les affectations via contrat People, crée les parcours manquants, journalise, rapport de comptages avant/après.",
    "frontend": "- Sans objet (outil d'exploitation).",
}
ANNEX["7.2.1"] = {
    "api": "- `GET /api/journeys/{id}/milestones/{code}` (détail + items) ; `PUT /api/journeys/{id}/milestones/{code}` `{items: [{id, value, comment}], decision?}` — `ksm.onboarding.write` ; réponse : statut jalon recalculé + synthèse (EN ATTENTE / PRÊT / À REPRENDRE + compteurs).",
    "db": "- `journey_milestone_items` (id, journey_milestone_id FK, label, type boolean|threshold|manager_decision|module_result|skill_assessment, target, required, value, comment, status, validated_at) ; `journey_milestones.status` (validated/failed/in_progress).",
    "backend": "- `EvaluateMilestone` (R6) : règle par type — boolean/decision → vrai ; threshold/skill/module → valeur ≥ cible ; items `required` non nuls ⇒ jalon complet ; statut jalon ; chaque sauvegarde journalisée (`milestone_evaluated`).",
    "frontend": "- Page Évaluation : sélection parcours + jalon J1–J5 (libellés J1 Accueil et accès … J5 Validation de l'Onboarding – Permis d'opérer), cartes items selon type (Oui/Non ; « Résultat (cible: N) » ; note /5), commentaire/preuve, synthèse live ; a11y formulaires + synthèse `role=status`.",
}
ANNEX["7.2.2"] = {
    "api": "- `PUT /api/journeys/{id}/milestones/J5` `{decision: yes|no, items, missingElements?, actionPlan?, nextAssessmentDate?}` — `ksm.onboarding.write` ; erreur `ksm.onboarding.j5FollowupRequired` si refus avec suivi incomplet.",
    "db": "- `journey_milestones` (J5) : decision, missing_elements JSONB, action_plan, next_assessment_date ; `journeys.status` = completed (oui + jalon validé) / reste in_progress (refus).",
    "backend": "- R6 J5 : oui ⇒ parcours terminé si jalon validé ; non ⇒ parcours reste en cours + les 3 champs de suivi obligatoires ; « le refus ne clôture pas le parcours » ; réévaluation ultérieure possible (re-PUT).",
    "frontend": "- Carte J5 : décision manager + carte orange de suivi (Éléments manquants, Plan d'action, Date de réévaluation) ; message « Le refus ne clôture pas le parcours : il crée un suivi complémentaire » ; les 2 branches testées ; a11y.",
}
ANNEX["7.2.3"] = {
    "api": "- `GET /api/journeys/history?journeyId=&collaboratorId=&page=` — `ksm.onboarding.read`.",
    "db": "- `history_events` (id, journey_id?, collaborator_id?, event_type, payload JSONB, occurred_at, actor) ; index `(occurred_at desc)`, `(journey_id)`.",
    "backend": "- Journal append-only (`milestone_evaluated`, `assignment_start_date_changed`, `journey_created`, `template_synced`…) écrit à chaque opération R3/R6.",
    "frontend": "- Consultation du journal (détail du parcours) : liste chronologique ; a11y table.",
}
ANNEX["7.3.1"] = {
    "api": "- Réutilise `GET /api/journeys` + détail jalon (US 7.2.1) — aucune nouvelle route.",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- `detailsModal` Onboarding : sélecteur Projet/Parcours + Jalon → carte détail (code — libellé, pill de statut, projet • profil • date d'entrée, échéance, date de validation, décision J5, table « Critères de validation » par type : J2 modules / J4 compétences critiques / autres, carte orange de suivi J5, commentaire) + `RadarChart` (obtenu vs cible) + « tentative N » ; radar par formation via sélecteur ; parité `detailsModal` vérifiée écran par écran ; a11y modale + tables + chart.",
}
# ------------------------------------------------------------ E8 — Dashboards
# Convention dashboards/rapports (§2.6) : chaque service expose ses propres projections
# CQRS-light sous /api/dashboard/* et /api/reports/* dans son domaine ; le SPA compose
# (RTK Query) — aucune agrégation BFF. Permission commune ksm.reports.read.
ANNEX["8.1.1"] = {
    "api": "- Pills (composition SPA) : `GET /api/consultants?active=true` (count), `GET /api/templates?count=modules` (Onboarding : parcours + modules), `GET /api/agencies` (Referential). Progressions : `GET /api/onboarding/dashboard/cabinet/progressions?groupBy=profile|agency|activity|global` — barres empilées Validé/Non validé/Non évalué par couple consultant×parcours (dernière évaluation, consultants actifs via contrat People).",
    "db": "- Projection à la demande (pas de table de dérivation en V1) : lectures Onboarding + contrats People/Referential.",
    "backend": "- `DashboardCabinetProgressions` : couples consultant×parcours dérivés des données réelles (R7 : aucune valeur seedée — écart 5.6-1 corrigé).",
    "frontend": "- Feature `dashboard-cabinet` : 4 `KpiPill` + 4 cards `StackedProgressBar` (par Profil / Agence / Activité / Globale) ; état vide explicite ; a11y : charts avec table équivalente, chiffres toujours textuels.",
}
ANNEX["8.1.2"] = {
    "api": "- `GET /api/onboarding/dashboard/cabinet/synthesis` : taux de réussite global (validé/(validé+non validé)), note moyenne /5, temps moyen de formation (moyenne `duration_hours`, défaut 20 — champ visible, Q8 5.6-6), référents (meilleur consultant par formation : note moyenne max, départage nb de notes desc puis alphabétique).",
    "db": "- Lectures `module_evaluations`, `onboarding_templates.duration_hours`, consultants via contrat.",
    "backend": "- Calculs R7 sans seed ; seuils de couleur décidés côté front (< 50 % rouge, ≤ 80 % orange, sinon vert) — le chiffre reste textuel.",
    "frontend": "- Cartes KPI de synthèse + liste Référents ; `KpiPill` ; a11y : information jamais portée par la couleur seule.",
}
ANNEX["8.1.3"] = {
    "api": "- `GET /api/onboarding/activity?limit=15` — `ksm.reports.read` : flux des événements journalisés (projet créé via sync templates, affectation, parcours créé, évaluation enregistrée, import).",
    "db": "- Lecture `history_events` (journal Onboarding, US 7.2.3 étendu aux événements projets via la sync).",
    "backend": "- Projection des derniers événements réels (journal alimenté par les opérations, jamais simulé).",
    "frontend": "- Carte « Activité Récente » : liste horodatée ; a11y liste.",
}
ANNEX["8.2.1"] = {
    "api": "- `GET /api/people/dashboard/esn/kpis` — `ksm.reports.read` : Clients actifs (client référencé par ≥ 1 projet actif — contrat Projects, Q8 5.6-8), Projets actifs (contrat Projects), Collaborateurs (actifs), Centres de services (agences du référentiel) ; détail de population : `GET /api/people/dashboard/esn/kpis/{key}/items`.",
    "db": "- Projections à la demande via contrats Projects/Referential + `assignments`.",
    "backend": "- `EsnKpis` : définitions Q8 appliquées ; batch de contrats pour limiter les allers-retours.",
    "frontend": "- Feature `dashboard-esn` : 4 KPI **boutons** (`aria-label`, `:focus-visible` visible — héritage maquette) ouvrant `esnDetailModal` (liste main + sub) ; a11y boutons + modale.",
}
ANNEX["8.2.2"] = {
    "api": "- `GET /api/people/dashboard/esn/distribution?by=profile|agency|delivery` — `ksm.reports.read` : comptage **par affectation** (1 affectation = 1 ressource, multi-projets compte plusieurs fois, projets actifs uniquement, règle PDF §4.3 validée), catégorie « Non renseigné » affichée (Q8).",
    "db": "- Lecture `assignments` + contrats Projects (delivery du projet, profils) et Referential (agences).",
    "backend": "- `EsnDistribution` : conforme à l'exemple PDF (2 dev sur A + 5 dev sur B = 7).",
    "frontend": "- 3 `DonutChart` (effectifs par profil / centres de services / type de Delivery) + table équivalente (catégorie, nombre, %) ; a11y charts RGAA 1.1/3.1.",
}
ANNEX["8.3.1"] = {
    "api": "- `GET /api/onboarding/dashboard/manager/onboarding?agencyId=&profileId=&projectId=` — `ksm.reports.read` : % onboardés, alerte « ⚠️ N consultant(s) en retard de jalon » ou « ✅ Aucun retard », table top 10 (Consultant, Profil, Jalon J+n, Progression %, Manquants = top 2 compétences manquantes « nom (niveau/cible) »).",
    "db": "- Lectures `journeys` / `journey_milestones` (retard = `due_date < today` et statut ≠ validated) ; compétences manquantes via contrat Projects (cibles critiques vs notes).",
    "backend": "- `ManagerOnboardingKpi` : filtres Agence/Profil/Mission ; recalcul intégral sur le modèle unifié KSM (US 8.3.4).",
    "frontend": "- Feature `dashboard-manager` : carte Onboarding avec bascule « + de détails » (table top 10) ; alertes ⚠️/✅ toujours textuelles ; a11y table.",
}
ANNEX["8.3.2"] = {
    "api": "- `GET /api/projects/dashboard/manager/skills?agencyId=&profileId=&projectId=` — `ksm.reports.read` : couverture des compétences critiques (criticité Élevée/Bloquante, cible onboarding) cible vs moyenne équipe ; seuils configurables 🟢 ≥ 80 % / 🟠 ≥ 50 % / 🔴 < 50 % ; alerte « 🔴 Top compétence fragile : X (n %) ».",
    "db": "- Lectures `skill_targets` + `skill_evaluations(_items)` (moyenne équipe) ; filtre agence via contrat People.",
    "backend": "- `ManagerSkillsKpi` ; seuils configurables en `appsettings` (`Ksm:ManagerDashboard:Coverage…`) en V1.",
    "frontend": "- Carte Compétences (KPI + table + alerte) ; a11y : couleurs doublées de textes.",
}
ANNEX["8.3.3"] = {
    "api": "- `GET /api/projects/dashboard/manager/reversibility?agencyId=&profileId=` — `ksm.reports.read` : score moyen /100 par projet, seuil 70 ; formule documentée (moyenne des ratios manager/cible × 100 sur les compétences cibles).",
    "db": "- Lectures `skill_evaluations(_items)` vs `skill_targets`.",
    "backend": "- Formule documentée dans le code + doc technique ; KPI « Documentation » **retiré** (Q8 5.6-11 : source V2 obsolète).",
    "frontend": "- Carte Réversibilité (score, seuil, tableau par projet) ; a11y.",
}
ANNEX["8.3.4"] = {
    "api": "- Aucune nouvelle route : les 3 projections Manager (8.3.1/8.3.2/8.3.3) lisent le modèle unifié KSM uniquement.",
    "db": "- Garde-fou : aucun seed, aucune table de dérivation figée ; tests sur jeu vide ⇒ états vides.",
    "backend": "- Aucune dépendance au schéma « unifié V2 » de la maquette (jamais recréé côté web) ; l'invite « Importer le JSON unifié » disparaît.",
    "frontend": "- Vue Manager 100 % données réelles ; état vide explicite si aucune donnée.",
}
# ------------------------------------------------------------ E9 — Rapports
ANNEX["9.1.1"] = {
    "api": "- Sélecteur : périmètre Onboarding → `GET /api/onboarding/reports/{top|modules|free}` ; périmètre Skills → `GET /api/projects/reports/{top|radar}` — `ksm.reports.read` ; filtres dynamiques (`projectId`, `profileId`, `top=5|10`, `agencyId`, `status`).",
    "db": "- Lectures évaluations + contrats (agences, consultants).",
    "backend": "- 4 types de rapports implémentés en projections ; statuts dérivés R8 (En cours / Validé / Non validé) ; états vides explicites.",
    "frontend": "- Feature `reports` : page Rapports (carte « 🎯 Performance » : Périmètre, Rapport, filtres dynamiques, bouton « 📊 Lancer », zone résultats) ; états vides « Sélectionnez un projet et un profil » / « Aucune évaluation disponible… » ; a11y formulaires.",
}
ANNEX["9.1.2"] = {
    "api": "- `GET /api/{onboarding|projects}/reports/top?top=5|10&…` — `ksm.reports.read` : `{rank, consultant, email, agence, grade, score /5}` tri score moyen desc.",
    "db": "- Moyennes manager (évaluations actives).",
    "backend": "- Calcul score moyen par consultant avec filtres.",
    "frontend": "- Table Top (Rang / Consultant / Agence / Grade / Score en vert) ; a11y table + score textuel.",
}
ANNEX["9.1.3"] = {
    "api": "- `GET /api/projects/reports/radar?projectId=&profileId=&agencyId=` — `ksm.reports.read` : moyenne par module/compétence vs cibles (réutilise snapshots + cibles).",
    "db": "- Lectures `skill_snapshots(_values)` + `skill_targets`.",
    "backend": "- Agrégat radar (filtre agence via contrat People).",
    "frontend": "- `RadarChart` (cible vs obtenu) + table équivalente ; cohérence avec les radars de détail ; a11y chart.",
}
ANNEX["9.1.4"] = {
    "api": "- `GET /api/onboarding/reports/modules?projectId=&profileId=` — `ksm.reports.read` : par module, % Validé vs % Non validé + badge.",
    "db": "- Lectures `module_evaluations` (J2) + items `module_result` des parcours.",
    "backend": "- Agrégat par module.",
    "frontend": "- `ModuleBars` (barres verte/rouge + badges %) ; pourcentages toujours textuels ; a11y.",
}
ANNEX["9.1.5"] = {
    "api": "- `GET /api/onboarding/reports/free?status=&agencyId=` — `ksm.reports.read` : liste Consultant / Agence / Grade / Formation ou Projet / Statut / Score.",
    "db": "- Lectures évaluations + contrats.",
    "backend": "- Statuts dérivés cohérents (R8).",
    "frontend": "- Table filtrée par statut + agence ; a11y table.",
}
ANNEX["9.2.1"] = {
    "api": "- `GET /api/{scope}/reports/{type}/export?format=csv` (CSV UTF-8 BOM, séparateur `;`, colonnes du rapport) — `ksm.reports.read` (format CSV partout, Q8 5.6-14).",
    "db": "- Sans objet.",
    "backend": "- CSV streaming (pattern US 4.1.4) ; échappement + en-têtes français.",
    "frontend": "- Bouton Export par rapport : `ksm-report-<type>-<date>.csv` ; PDF hors périmètre V1 (décision Q8).",
}
# ------------------------------------------------------------ E10 — Import/Export
ANNEX["10.1.1"] = {
    "api": "- `GET /api/backup/export` — `ksm.backup.admin` (Administrateur) : JSON `{schemaVersion, exportedAt, data: {referential, projects, consultants, assignments, skillEvaluations, snapshots, onboardingTemplates, journeys, moduleEvaluations, settings}}` ; fichier `ksm-backup-<AAAAMMJJ>-<HHmm>.json` (rebranding Q5).",
    "db": "- Lecture de toutes les contexts ; sérialisation canonique (dates ISO, ids stables) ; schéma versionné et documenté (R9 : compatible entre versions).",
    "backend": "- `ExportBackup` (dans un composant dédié qui compose les Infrastructure, comme `Ksm.Migrations`) : stream fichier, métadonnées d'export.",
    "frontend": "- Back-office : boutons Exporter (téléchargement) et « Exporter (choisir l'emplacement) » (File System Access API + fallback) ; statut d'opération ; a11y.",
}
ANNEX["10.1.2"] = {
    "api": "- `POST /api/backup/import` (multipart) — `ksm.backup.admin` ; contrôle schéma + version ; rejet `422 ksm.backup.schema` avec retour détaillé (R9 : import validé ou rejeté).",
    "db": "- Transaction globale : réinitialisation puis réinsertion dans l'ordre référentiels → projets → people → skills → onboarding ; tout échec ⇒ rollback complet.",
    "backend": "- `ImportBackup` : validation (schéma, version, cohérence référentielle), application transactionnelle, statuts d'opération + notifications (ligne de statut, repli 1,2 s si aucun retour — héritage maquette).",
    "frontend": "- Back-office : Importer (raccourci Alt+I), ligne de statut « en attente → lecture du fichier… → OK/KO », confirmation destructive explicite avant réinitialisation ; a11y.",
}
ANNEX["10.2.1"] = {
    "api": "- Sans objet (outil CLI — aucun endpoint).",
    "db": "- Lit les backups HTML existants (unified 2.1 / ksm-backup 4.0), écrit les contexts (référentiels, projets, consultants, affectations, évaluations, templates, parcours) selon le mapping §5.4 ; comptages de vérification avant/après.",
    "backend": "- `Tools/Ksm.DataMigration` (console, `--dry-run` par défaut, `--apply`) : réutilise les Infrastructure de chaque service ; journal de migration ; exécution sur un jeu de données réel vérifié par comptages.",
    "frontend": "- Sans objet.",
}
# ------------------------------------------------------------ T — Transverse RGAA
ANNEX["T.1"] = {
    "api": "- Sans objet.",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- Chaque page livrée embarque ses tests axe (`vitest-axe` : `expect(await axe(container)).toHaveNoViolations()` sur les pages principales) ; exécution bloquante dans `bun run test:coverage` (CI) — écart MagicCV comblé (§3.2).",
}
ANNEX["T.2"] = {
    "api": "- Sans objet.",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- Checklist §3.3 appliquée à chaque composant créé (tables, formulaires, modales, charts, KPI, toasts, tooltips) et cochée dans la description de MR.",
}
ANNEX["T.3"] = {
    "api": "- Sans objet.",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- Recette clavier seul + lecteur d'écran (VoiceOver/NVDA) + zoom 200 % des scénarios PDF §17 (A staffer un projet, B évaluer, C suivre l'onboarding, D piloter l'ESN) à la fin de chaque épic ; 0 anomalie bloquante ouverte.",
}
ANNEX["T.4"] = {
    "api": "- Sans objet.",
    "db": "- Sans objet.",
    "backend": "- Sans objet.",
    "frontend": "- Audit final V1 : grille RGAA 4.1 (106 critères, échantillonnage par composant type), taux de conformité, corrections tracées, déclaration d'accessibilité si exposition hors intranet ; dépend de E1–E9.",
}
# END_T

# ================================================================ E11 — MCP tooling
E11_EPIC = {
    "code": "E11",
    "slug": "e11-mcp",
    "title": "E11 — MCP tooling : serveur MCP KSM pour assistants IA",
    "mission": "Exposer KSM en **lecture seule** aux assistants IA via un serveur MCP (Model Context Protocol), en répliquant le pattern MagicCV/Eureka (src/Tools/MagicCv.Mcp, docs/technical/mcp-server.md) : authentification Entra déléguée avec échange on-behalf-of vers les services KSM, catalogue d'outils read-only par domaine, rate limiting, image CI dédiée et documentation. Impact Q4 : le serveur MCP devient la **7e image** (6 → 7).",
    "deps": ["E1"],
    "decisions": "Q4 : impact image 6 → 7 (mcp) — model Dockerfile/CI MagicCV repris · Q9 : section « Règles MCP » d'AGENTS.md réduite à GitLab (ticket → branche → MR draft → merge humain) · Pattern MagicCV `docs/technical/mcp-server.md` + `src/Tools/MagicCv.Mcp` miné intégralement (DependencyInjection, EurekaTools, McpEntraOptions, CI publish-mcp/security-image-mcp/propose mcp).",
    "trace": "[REF MagicCV src/Tools/MagicCv.Mcp + docs/technical/mcp-server.md + .gitlab/ci/publish.yml] [Rapport §2.2/§2.5/§2.6] [Décision Q4/Q9]",
}

E11_FEATURES = [
    {
        "code": "F11.1",
        "title": "F11.1 — Service MCP KSM : squelette et sécurité",
        "scope": "Créer le service `src/Tools/Ksm.Mcp` (7e image) : transport HTTP MCP stateless sur `/mcp`, authentification Entra déléguée (scope `mcp.access`) avec OBO vers les services KSM, métadonnées RFC 9728, rate limiting par IP, clients HTTP typés par service.",
    },
    {
        "code": "F11.2",
        "title": "F11.2 — Catalogue d'outils MCP par domaine",
        "scope": "Outils read-only (`[McpServerTool(ReadOnly = true)]`), chaque outil = un GET sur une API existante : whoami, référentiels, projets & compétences, collaborateurs & affectations, skills, onboarding. L'application des permissions reste dans les services (l'outil que les rôles n'ouvrent pas répond par une erreur d'outil, jamais par des données).",
    },
    {
        "code": "F11.3",
        "title": "F11.3 — Livraison, CI/CD et documentation",
        "scope": "Intégrer l'image `mcp` au pipeline (publish, container scanning, proposition GitOps workload), documenter le serveur (docs/technical/mcp-server.md) et poser les règles MCP d'AGENTS.md (serveur produit + intégration agent GitLab).",
    },
]

E11_US = [
    {
        "code": "11.1.1",
        "epic": "E11",
        "feature": "F11.1",
        "title": "US 11.1.1 — Créer le service Ksm.Mcp (squelette read-only)",
        "desc": "Créer `src/Tools/Ksm.Mcp` sur le pattern `MagicCv.Mcp` : transport HTTP MCP stateless sur `/mcp` (ModelContextProtocol.AspNetCore 1.3.0), ServerInfo `{name: \"ksm\", title: \"KSM Pro\"}` + instructions serveur, clients HTTP typés par service KSM (service discovery Aspire), rate limiting par IP, health/status.",
        "dor": "Le service démarre sous Aspire, `/mcp` répond (401 sans token), rate limiting et health checks verts, `verify.ps1` vert.",
        "trace": "[REF MagicCV src/Tools/MagicCv.Mcp/Program.cs + DependencyInjection.cs] [Rapport §2.2]",
        "decisions": "Q4 : 7e image (impact 6 → 7, assumé).",
        "domains": ["backend", "infra"],
        "annex": {
            "api": "- `POST/GET /mcp` (transport Streamable HTTP **stateless** : chaque requête authentifiée indépendamment, tout réplica répond) ; `GET /.well-known/oauth-protected-resource/mcp` (métadonnées RFC 9728 : resource, authorization_servers, scopes_supported `api://<client>/mcp.access`, bearer_methods header) ; `GET /health`, `GET /status` anonymes.",
            "db": "- Aucun contexte propre (passage à travers les services) ; cache de tokens OBO en mémoire par réplica (US 11.1.2).",
            "backend": "- `src/Tools/Ksm.Mcp` (Microsoft.NET.Sdk.Web) : Serilog + ServiceDefaults (health, OTel, corrélation) ; `AddKsmMcp` : options `Ksm:Services` (`https+http://referential-api`, `people-api`, `projects-api`, `onboarding-api`) + clients HTTP typés avec handler d'injection token OBO ; validation des options au démarrage (fail-fast) ; rate limiter fenêtre fixe par IP (`Ksm:RateLimiting`, 300/min défaut, 429, limité au chemin `/mcp`) ; forwarded headers de confiance (`Ksm:ForwardedHeaders`) ; `MapMcp(\"/mcp\").RequireAuthorization()` fail-closed ; tests miroir `Tools/Ksm.Mcp.Tests` (options, rate limit, outils).",
            "frontend": "- Sans objet.",
        },
    },
    {
        "code": "11.1.2",
        "epic": "E11",
        "feature": "F11.1",
        "title": "US 11.1.2 — Authentifier le MCP : Entra délégué + OBO",
        "desc": "Authentification déléguée Microsoft Entra ID (pattern MagicCV) : app registration **KSM – MCP**, scope délégué `mcp.access`, challenge `WWW-Authenticate` avec resource_metadata (discovery OAuth des assistants), échange on-behalf-of vers le scope `access_as_user` des services KSM, ajout du client id MCP aux AllowedClientIds.",
        "dor": "Un assistant configuré (OAuth, redirect URI enregistré) découvre la ressource via le challenge, s'authentifie, et `whoami` renvoie l'identité de la personne connectée avec ses permissions ; un token sans `mcp.access` ou d'un autre tenant est refusé (401).",
        "trace": "[REF MagicCV McpEntraOptions.cs + EurekaAccessTokenHandler.cs + docs/technical/mcp-server.md §Authentication/Configuration] [Rapport §2.5]",
        "decisions": "Q1 (SSO Entra) appliqué au serveur MCP ; AllowedClientIds étendus.",
        "domains": ["backend", "security"],
        "annex": {
            "api": "- Challenge `401` avec `WWW-Authenticate: Bearer resource_metadata=\"…/.well-known/oauth-protected-resource/mcp\", scope=\"api://<mcp-client-id>/mcp.access\"` ; `/mcp` exige : issuer tenant v2.0 correct, audience `api://<mcp-client-id>`, `scp` contient `mcp.access`, `tid` = tenant.",
            "db": "- Cache de tokens OBO en mémoire (`AddInMemoryTokenCaches`) — authentification par requête, aucun état de session.",
            "backend": "- App registration **KSM – MCP** (client confidentiel, credential workload fédérée pour l'échange OBO, redirect URIs des assistants) ; options `Ksm:Entra` {Instance, TenantId, ClientId, Resource (URL publique HTTPS terminant par `/mcp`), DownstreamScope `api://<ksm-api>/access_as_user`} ; `AddMicrosoftIdentityWebApi` + `EnableTokenAcquisitionToCallDownstreamApi()` ; `KsmMcpAccessTokenHandler` injecte le token OBO sur chaque appel de service ; client id MCP ajouté à `Authentication:Entra:AllowedClientIds` des 4 services ; un outil que les rôles n'ouvrent pas répond par une erreur d'outil, jamais par des données.",
            "frontend": "- Sans objet.",
        },
    },
    {
        "code": "11.2.1",
        "epic": "E11",
        "feature": "F11.2",
        "title": "US 11.2.1 — Outils MCP : identité et référentiels",
        "desc": "Outils read-only sur les API existantes : `whoami` (Identity `GET /api/me`), `list_agencies` (Referential `GET /api/agencies`), `referential_overview` (`GET /api/overview`), `search_referential` (`GET /api/{clients|delivery-types|periodicities|profiles}?search=&page=&pageSize=`).",
        "dor": "Chaque outil renvoie les données dans le périmètre des permissions de l'appelant ; pagination validée (page ≥ 1, pageSize 1–50) ; catalogue inconnu ⇒ `McpException` explicite.",
        "trace": "[REF MagicCV EurekaTools.cs (whoami, list_agencies, referential_overview, search_referential)]",
        "decisions": "—",
        "domains": ["backend"],
        "annex": {
            "api": "- Outils (tous GET, `ReadOnly = true`, `OpenWorld = false`) : `whoami` → Identity `GET /api/me` ; `list_agencies` → `GET /api/agencies` ; `referential_overview` → `GET /api/overview` ; `search_referential(catalogue, search?, page, pageSize)` → `GET /api/{catalogue}?search=&page=&pageSize=` (whitelist : clients, delivery-types, periodicities, profiles).",
            "db": "- Sans objet (lecture via services).",
            "backend": "- `Tools/KsmTools` : méthodes `[McpServerTool(Name, Title, ReadOnly = true)]` + `Description` sur chaque paramètre ; validation pagination (`McpException`) ; réponses = JSON passthrough (string) ; permissions appliquées par les services (`ksm.referential.read`).",
            "frontend": "- Sans objet.",
        },
    },
    {
        "code": "11.2.2",
        "epic": "E11",
        "feature": "F11.2",
        "title": "US 11.2.2 — Outils MCP : projets et compétences cibles",
        "desc": "Outils read-only : `search_projects`, `get_project`, `get_project_skill_matrix` (cibles par profil avec criticité), `get_project_snapshots` (radar cible vs équipe par date).",
        "dor": "Pagination et ids validés ; un projet désactivé reste lisible mais marqué `active=false`.",
        "trace": "[REF MagicCV EurekaTools.cs (search_talents/get_talent pattern)]",
        "decisions": "—",
        "domains": ["backend"],
        "annex": {
            "api": "- Outils : `search_projects(search?, page, pageSize)` → `GET /api/projects?search=&page=&pageSize=` ; `get_project(projectId)` → `GET /api/projects/{id}` ; `get_project_skill_matrix(projectId, profileId?)` → `GET /api/projects/{id}/skill-targets?profileId=` ; `get_project_snapshots(projectId, date?)` → `GET /api/projects/{id}/snapshots`.",
            "db": "- Sans objet.",
            "backend": "- Idem catalogue (pagination, `McpException`, JSON passthrough) ; permissions `ksm.projects.read`/`ksm.skills.read` appliquées par le service.",
            "frontend": "- Sans objet.",
        },
    },
    {
        "code": "11.2.3",
        "epic": "E11",
        "feature": "F11.2",
        "title": "US 11.2.3 — Outils MCP : collaborateurs et affectations",
        "desc": "Outils read-only : `search_consultants`, `get_consultant`, `list_consultant_assignments`, `list_active_assignments`.",
        "dor": "Pagination validée ; les affectations actives reflètent la règle R3.",
        "trace": "[REF MagicCV EurekaTools.cs]",
        "decisions": "—",
        "domains": ["backend"],
        "annex": {
            "api": "- Outils : `search_consultants(search?, page, pageSize)` → `GET /api/consultants` ; `get_consultant(consultantId)` → `GET /api/consultants/{id}` ; `list_consultant_assignments(consultantId)` → `GET /api/consultants/{id}/assignments` ; `list_active_assignments(page, pageSize)` → `GET /api/assignments?active=true`.",
            "db": "- Sans objet.",
            "backend": "- Idem catalogue ; permissions `ksm.people.read` appliquées par le service.",
            "frontend": "- Sans objet.",
        },
    },
    {
        "code": "11.2.4",
        "epic": "E11",
        "feature": "F11.2",
        "title": "US 11.2.4 — Outils MCP : évaluations skills",
        "desc": "Outils read-only : `get_consultant_skill_history` (séries par compétence), `get_project_skill_snapshot` (moyennes équipe par date).",
        "dor": "Historique et snapshots conformes aux règles R4/R5.",
        "trace": "[REF MagicCV EurekaTools.cs]",
        "decisions": "—",
        "domains": ["backend"],
        "annex": {
            "api": "- Outils : `get_consultant_skill_history(consultantId, projectId?, profileId?)` → `GET /api/skills/consultants/{id}/history` ; `get_project_skill_snapshot(projectId, date?)` → `GET /api/skills/snapshots?projectId=&date=`.",
            "db": "- Sans objet.",
            "backend": "- Idem catalogue ; permissions `ksm.skills.read`.",
            "frontend": "- Sans objet.",
        },
    },
    {
        "code": "11.2.5",
        "epic": "E11",
        "feature": "F11.2",
        "title": "US 11.2.5 — Outils MCP : onboarding (templates et parcours)",
        "desc": "Outils read-only : `list_onboarding_templates`, `get_onboarding_template` (modules + jalons), `list_journeys` (par statut/projet), `get_journey` (jalons + items + suivi J5).",
        "dor": "Statuts de jalons et suivi J5 lisibles ; templates désactivés marqués `active=false`.",
        "trace": "[REF MagicCV EurekaTools.cs]",
        "decisions": "—",
        "domains": ["backend"],
        "annex": {
            "api": "- Outils : `list_onboarding_templates(projectId?, page, pageSize)` → `GET /api/templates` ; `get_onboarding_template(templateId)` → `GET /api/templates/{id}` (modules + milestones) ; `list_journeys(projectId?, status?, page, pageSize)` → `GET /api/journeys` ; `get_journey(journeyId)` → `GET /api/journeys/{id}`.",
            "db": "- Sans objet.",
            "backend": "- Idem catalogue ; permissions `ksm.onboarding.read`.",
            "frontend": "- Sans objet.",
        },
    },
    {
        "code": "11.3.1",
        "epic": "E11",
        "feature": "F11.3",
        "title": "US 11.3.1 — Intégrer l'image MCP à la CI/CD et au GitOps (7e image)",
        "desc": "Dockerfile : targets `build-mcp` + stage runtime `mcp` ; CI : jobs `publish-mcp` / `publish-development-mcp` (ACR, digest variable `MCP_IMAGE_DIGEST`), container scanning `security-image-mcp`, proposition GitOps du workload `mcp`. **Impact Q4 : 6 → 7 images** (resource groups et variables de digest ajoutés).",
        "dor": "Pipeline vert avec la 7e image publiée et scannée ; proposition GitOps `mcp` générée (workload `ksm-mcp`).",
        "trace": "[REF MagicCV Dockerfile (build-mcp/mcp) + .gitlab/ci/{publish,publish-development,quality-security,propose}.yml sections mcp]",
        "decisions": "Q4 : image 6 → 7 ; Q7 : GitOps KSM.",
        "domains": ["infra"],
        "annex": {
            "api": "- Sans objet.",
            "db": "- Sans objet.",
            "backend": "- Dockerfile multi-stage : target `build-mcp` (publish Release de `Ksm.Mcp.csproj`) + stage `FROM runtime AS mcp` ; CI : `publish-mcp` / `publish-development-mcp` (composant ACR, resource-group de publication, digest `MCP_IMAGE_DIGEST`), `security-image-mcp` (Trivy sur le digest), scanning conteneurs ; propose : workload `mcp` (alias `ksm-mcp`, `deployment.yaml` + digest variable) dans `azure-forges-innovation-gitops-ksm` (production ; development si l'environnement dev est retenu).",
            "frontend": "- Sans objet.",
        },
    },
    {
        "code": "11.3.2",
        "epic": "E11",
        "feature": "F11.3",
        "title": "US 11.3.2 — Documenter le serveur MCP et poser les règles MCP d'AGENTS.md",
        "desc": "Rédiger `docs/technical/mcp-server.md` KSM (authentification déléguée, outils, configuration `Ksm__Entra__*`, rate limiting, local Aspire `Parameters:mcp-enabled` désactivé par défaut) et la section MCP d'`AGENTS.md` : règles du serveur produit (outil = méthode `[McpServerTool]` read-only, tout outil d'écriture = décision produit à monter) + intégration agent (Q9 : GitLab uniquement — ticket → branche `<type>/<ticket>-<slug>` → MR draft vers `dev` avec lien ticket, **jamais de merge par agent**, opérations destructives interdites, tokens moindre privilège).",
        "dor": "Docs relues ; un nouvel outil suit la procédure documentée ; la configuration locale Aspire est désactivée par défaut.",
        "trace": "[REF MagicCV docs/technical/mcp-server.md + AGENTS.md §MCP Integration (réduit à GitLab, Q9)] [Décision Q9]",
        "decisions": "Q9 : MCP agent = GitLab only.",
        "domains": ["backend", "infra"],
        "annex": {
            "api": "- Documentation des endpoints MCP (aucun code nouveau).",
            "db": "- Sans objet.",
            "backend": "- `docs/technical/mcp-server.md` : modèle d'authentification (délegué + OBO + AllowedClientIds), catalogue d'outils, configuration (Instance, TenantId, ClientId, Resource, DownstreamScope, RateLimiting, ForwardedHeaders), local Aspire (`Parameters:mcp-enabled=false` par défaut + client id/secret user-secrets) ; `AGENTS.md` : section « Règles MCP » (serveur produit : ajout d'outil = `[McpServerTool(ReadOnly = true)]`, écriture = décision produit ; agent : GitLab ticket → branche → MR draft → merge humain, jamais de merge/auto-merge, jamais de delete, tokens `read_api`/`api` moindre privilège).",
            "frontend": "- Surface d'aide utilisateur « Connecter un assistant IA » (page Help) notée comme option post-V1 (MagicCV la porte dans Configuration > MCP + Help ; non requise pour V1 KSM).",
        },
    },
]

# Dépendances US de E11 : code -> liste de deps ("E2" epic ou "US 11.1.1")
E11_US_DEPS = {
    "11.1.1": ["E1"],
    "11.1.2": ["E1"],
    "11.2.1": ["E2"],
    "11.2.2": ["E3"],
    "11.2.3": ["E4"],
    "11.2.4": ["E5"],
    "11.2.5": ["E6", "E7"],
    "11.3.1": ["E1", "US 11.1.1"],
    "11.3.2": ["US 11.1.1"],
}


