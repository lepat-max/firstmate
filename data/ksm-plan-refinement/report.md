# KSM — Plan de projet complet (rapport de cadrage)

**Projet cible :** https://gitlab.neosoft.fr/p.corteel/ksm
**Produit :** KSM Pro — *Knowledge & Skills Management* (acronyme confirmé par l'interface : en-tête du tableau de bord Cabinet, `KSM_V4.1.8.57_CORRIGE.html` ligne 271 : « Knowledge & Skills Management » ; ni le HTML ni la spécification fonctionnelle ne donnent une autre signification — « KSM Pro » est le nom commercial).
**Projet de référence technique :** MagicCV / produit « Eureka » — https://gitlab.neosoft.fr/dt/oss/magiccv (clone local : `/Users/p.corteel/firstmate/projects/magiccv`). *Correction de cadrage du 21/12/2026 : la référence est MagicCV, pas Eureka-codebase ; MagicCV EST le produit commercialisé sous le nom Eureka.*
**Sources produit (lecture intégrale, en lecture seule) :**
- `KSM_V4.1.8.57_CORRIGE.html` — application HTML autonome, vérité terrain UI/UX (7 261 lignes, lues intégralement) ;
- `KSM_Specification_Fonctionnelle_Pro_V4.1.8.57.pdf` — spécification fonctionnelle KSM Pro V4.1.8.57_CORRIGE du 21/12/2026 (528 lignes extraites via `pdftotext -layout`, lues intégralement).

**Nature du document :** plan de projet décisionnel — le capitaine valide ce plan AVANT toute création de work items et tout calcul de dépendances (DAG). Aucun dépôt, aucune backlog, aucun pipeline n'a été créés.

---

## Méthode et preuves (ce qui a été fait)

1. **Spécification PDF extraite puis lue en intégralité** : `pdftotext -layout 'KSM_Specification_Fonctionnelle_Pro_V4.1.8.57.pdf' -` → 528 lignes, 19 sections. Notes structurées : `scratch/ksm-pdf-notes.md`.
2. **HTML d'application lu en intégralité** (8 fenêtres de 900 lignes + extraits ciblés) : les 14 pages, 10 modales, le modèle de données complet (15 collections localStorage), les règles métier (évaluations skills/onboarding, jalons J1–J5, affectations, snapshots, rapports). Notes structurées : `scratch/ksm-html-notes.md`.
3. **MagicCV miné directement** (jamais de version devinée) : `global.json`, `Directory.Build.props`, `Directory.Packages.props`, `src/Ui/webApp/package.json`, `eslint.config.js`, `AGENTS.md`, `.gitmessage`, `mise.toml`, `.gitlab-ci.yml` + les 5 includes `.gitlab/ci/`, `Dockerfile`, `docs/technical/authentication.md` (683 l.), `docs/technical/authorization.md` (758 l., extraits structurants), `docs/technical/frontend-bff-communication.md` (174 l., intégral), `DESIGN.md` (extraits charter + tokens + typographie), `src/Ui/webApp/README.md` (intégral). Notes : `scratch/magiccv-notes.md`.
4. **Vérification explicite des zones d'ombre** : usage réel de `vitest-axe` recherché par grep dans `src/Ui/webApp/src` → **aucun appel axe trouvé** (package installé, non exploité) — constat repris en §3.

Chaque affirmation majeure de ce rapport cite son fichier (chemin + section ou ligne quand c'est pertinent).

---

# 1. Résumé exécutif

**Le produit.** KSM Pro est l'application Néosoft de gestion des compétences, projets, affectations et parcours d'intégration des consultants. Aujourd'hui elle existe sous forme d'un **fichier HTML autonome** (données dans le navigateur, sauvegarde par export/import JSON, aucun compte utilisateur) : tableaux de bord Cabinet / ESN / Manager, gestion des projets et des clients, référentiels (agences, profils, clients, Delivery, périodicités), affectations projet, **matrices de compétences cibles par projet/profil avec criticité**, **évaluations skills** (auto + manager + plan de progression), **parcours d'onboarding** paramétrables (modules + jalons J1–J5 avec échéances relatives et suivi individuel déclenché par l'affectation), rapports (top, radar, analyse par module, rapports libres) et back-office de sauvegarde. La spécification fonctionnelle V4.1.8.57 (21/12/2026) décrit le même périmètre et liste ses points à valider métier.

**L'ambition de ce plan.** Reprendre ce périmètre fonctionnel tel quel et le reconstruire en application web d'entreprise, **sur le socle technique du produit MagicCV/Eureka** : backend .NET 10 en microservices Clean Architecture (EF Core + PostgreSQL), frontend React 19 + TypeScript + Bun, BFF YARP avec SSO Entra ID et RBAC permissions, pipeline GitLab CI/CD avec publication ACR + propositions GitOps, design system « Blueprint » Néosoft. L'objectif est que KSM soit **indistinguable en pratique d'un service MagicCV de plus** : mêmes conventions, même qualité, même ergonomie d'exploitation.

**Forme du plan (7 sections).**
- **§2** : le socle technique concret miné de MagicCV (versions exactes), l'architecture KSM proposée (2 services + BFF + migrations), les conventions à reprendre, et les trois sujets d'intégration demandés en pilotage : **CI/CD**, **SSO**, **BFF** — avec ce que KSM réutilise et ce qu'il doit reprovisionner.
- **§3** : plan de conformité **RGAA 4.1** (outillage axe-core + ESLint jsx-a11y + process de test + checklists par composant), adossé aux pratiques a11y réelles de MagicCV et à ses manques identifiés.
- **§4** : design system dérivé de MagicCV (tokens deux niveaux, Chillax/Montserrat, règles nommées), répartition réutilisé / adapté / nouveau au vu des écrans KSM.
- **§5** : **spécification détaillée du périmètre** — les 14 écrans et 10 modales de l'application HTML passés en revue de façon exhaustive (écrans, états, interactions), chaque élément recoupé à la spec PDF, **écarts et contradictions entre les deux documents explicitement listés**.
- **§6** : découpage **épics → features → user stories** avec traceabilité vers les sources (écran HTML et/ou section PDF), définition de « Prêt quand » (DoR) par US, et dépendances entre épics/features **en prose** (pas de DAG calculé — validé par le capitaine au §7 d'abord).
- **§7** : questions ouvertes au capitaine, chacune avec un **défaut proposé** (9 décisions).

**Recommandation de séquencement (aperçu).** Socle technique + référentiels + projets/collaborateurs d'abord (découpage §6, épic E1–E3), puis compétences + évaluations skills (E4–E5), puis onboarding complet (E6–E7), puis dashboards/rapports (E8–E9), l'import/export (E10) et la conformité a11y étant transverses et continus. Le périmètre HTML est **conservé intégralement** (la spec PDF l'exige : « ne pas supprimer les pages ou comportements existants sans décision fonctionnelle ») ; les seules évolutions structurelles proposées — authentification SSO, persistance PostgreSQL, gestion des droits — sont explicitement hors périmètre de la spec actuelle et sont donc traitées comme des décisions capitales en §7 (Q1–Q3).

---

# 2. Socle technique et conformité MagicCV

## 2.1 Stack de référence minée de MagicCV (versions exactes)

### Backend (.NET)

| Élément | Version / choix | Preuve |
|---|---|---|
| SDK .NET | **10.0.400** (`rollForward: latestFeature`) | `global.json` |
| C# / langage | `net10.0`, **C# 14** (`LangVersion 14`), Nullable enable, `TreatWarningsAsErrors` + `EnforceCodeStyleInBuild` | `Directory.Build.props` |
| ORM / DB | **EF Core 10.0.14** + **Npgsql 10.0.3** (PostgreSQL) ; abstractions DbContext dans `Application`, provider concret dans `Infrastructure` | `Directory.Packages.props` ; `AGENTS.md` §Persistence |
| Orchestration locale | **.NET Aspire 13.6.5** (AppHost + ServiceDefaults : health checks, OTel, résilience, service discovery) | `Directory.Packages.props` ; `AGENTS.md` §Architecture |
| Passerelle | **Yarp.ReverseProxy 2.3.0** (+ `Microsoft.Extensions.ServiceDiscovery.Yarp 10.11.0`) — BFF `MagicCv.Bff` | `Directory.Packages.props` ; `AGENTS.md` |
| Authentification | **Microsoft.Identity.Web 4.16.1** (BFF uniquement) ; validation partagée `AddEntraApiAuthentication` dans `BuildingBlocks.Web` | `docs/technical/authentication.md` |
| OpenAPI | `Microsoft.AspNetCore.OpenApi 10.0.14` / `Microsoft.OpenApi 2.12.2` (+ génération contrôlée, docs committées vérifiées non périmées par `generate-api-docs.ps1 -Check`) | `mise.toml` task `verify-dotnet` |
| Logging | **Serilog 10.0.0** (console uniquement via provider OpenTelemetry, corrélation id) | `AGENTS.md` Open decisions |
| Validation | FluentValidation 12.2.0 (précédent en interne : handlers ICommandHandler/IQueryHandler + FluentValidation) | `Directory.Packages.props` ; `AGENTS.md` D3 |
| Tests | **xUnit v4 4.0.2 sur Microsoft.Testing.Platform** (PAS VSTest), Shouldly, Moq, ArchUnitNET, code coverage `Microsoft.Testing.Extensions.CodeCoverage` | `global.json` (`test.runner`) ; `AGENTS.md` §Tech stack |
| Couverture | **70 % de lignes par projet de test** en Release, porte de MR bloquante | `AGENTS.md` §Coverage gate ; `mise.toml` `verify-sonarqube` |

### Frontend (src/Ui/webApp)

| Élément | Version / choix | Preuve |
|---|---|---|
| Gestionnaire de paquets | **Bun 1.3.14** (`packageManager`, `engines.bun >= 1.3.14`) — jamais npm/yarn/pnpm | `src/Ui/webApp/package.json` ; `AGENTS.md` |
| Framework | **React 19.2.1** + react-dom 19.2.1, **react-router ^8.3.0**, Vite **^8.3.8**, TypeScript **~5.9.3** | `package.json` |
| État / réseau | **Redux Toolkit ^2.12 + RTK Query** (react-redux 9.3) — décision explicite contre TanStack Query | `docs/technical/frontend-bff-communication.md` (note terminologique JR54) |
| i18n | i18next ^26.4 + react-i18next ^17 ; français seul livré (`fallbackLng: 'fr'`), clés typées (erreur de compilation si clé manquante) | `AGENTS.md` §TypeScript/React |
| Tests | Vitest ^4.1.10 + @vitest/coverage-v8 + Testing Library + jsdom ^29 ; vitest-axe ^0.1.0 installé (non exploité — voir §3) | `package.json` ; grep `src/Ui/webApp/src` |
| Lint | ESLint ^9.39 **type-aware** (`strictTypeChecked`), typescript-eslint ^8.48, eslint-plugin-react-hooks ^5.2, import ^2.32, **jsx-a11y ^6.10**, check-file ^3.3 (kebab-case), eslint-config-prettier ; **Stylelint ^17 + stylelint-config-standard** ; Prettier ^3.9 | `eslint.config.js` ; `package.json` scripts |
| Observabilité navigateur | Grafana Faro web SDK 2.12.1 (+ tracing) | `package.json` ; `docs/technical/browser-rum.md` |
| Divers | @dnd-kit 0.5.3, jszip, docx-preview, html-to-image | `package.json` |

### Outils transverses

`mise.toml` : dotnet 10.0.401, bun 1.3.14, node 22.23.2, PowerShell 7.6.8 (scripts) ; tâches `verify-dotnet` / `verify-frontend` / `verify-sonarqube` (reprises telles quelles par la CI, §2.4). Scripts PowerShell à la racine : `verify.ps1` (tout : build Release, format, tests, les deux stacks — obligatoire avant MR ; `-Fast` pour l'itération), `Show-Coverage.ps1 -Threshold 70`, `stop-dev-processes.ps1`.

## 2.2 Architecture KSM proposée (moulée sur MagicCV)

```
ksm/
  src/
    Aspire/            Ksm.AppHost + Ksm.ServiceDefaults          (copie du pattern MagicCv)
    BuildingBlocks/    Ksm.BuildingBlocks.{Web,Application,...}    (auth Entra partagée, Serilog, problèmes transverses)
    Gateway/           Ksm.Bff                                     (session OIDC + YARP proxy — §2.6)
    Services/
      Referential/     Ksm.Referential.{Domain,Application,Infrastructure,API}   (référentiels + clients)
      People/          Ksm.People.{...}                             (collaborateurs + affectations)
      Projects/        Ksm.Projects.{...}                           (projets + compétences cibles + affectations projet)
      Skills/          Ksm.Skills.{...}                             (évaluations skills + snapshots + plans de progression)
      Onboarding/      Ksm.Onboarding.{...}                         (templates, parcours individuels, jalons J1–J5, historique)
    Tools/
      Ksm.Migrations   (job unique composant les Infrastructure de chaque service — pattern MagicCv)
    Ui/webApp/         SPA React (§2.2-bis)
  tests/               miroir de src/ (TestKit, Architecture.Tests, un projet <cible>.Tests par service)
```

**Découpage fin au service de la simplicité.** MagicCV démarre avec Identity + Referential + Resume. KSM a un périmètre métier plus large mais plus homogène (données fortement liées). Proposition : **4 services métier** (Referential, People, Projects, Onboarding) + Skills intégré à Projects ou séparé selon la volumétrie — décision à trancher en §7 (Q4). Règle intangible (reprise d'`AGENTS.md`) : `Domain <- Application <- Infrastructure <- API`, jamais l'inverse ; `Domain` ne référence rien ; un service ne consomme un autre service **que par contrat d'API versionné** (testé par ArchUnitNET) ; un seul job `Migrations` ; pas de `TargetFramework`/`Nullable`/`LangVersion` dans un `.csproj` (hérités de `Directory.Build.props`) ; versions de paquets uniquement dans `Directory.Packages.props` (CPM).

**Schéma de données (trace : collections localStorage du HTML + §15 du PDF).** Entités principales : `Referential` (clients, agences/centres, profils, delivery, périodicités), `People` (collaborateurs, affectations), `Projects` (projets, profils projet, compétences cibles par profil avec criticité, membres), `Skills` (évaluations skills {items: auto, manager, comment, plan}, snapshots par projet+date, plans de progression), `Onboarding` (templates par projet+profil avec milestones J1–J5, parcours individuels, historique d'événements), `Evaluations` onboarding (tentatives par parcours). Les identités utilisateurs et les rôles restent dans le service **Identity** (réutilisé, §2.5).

**Frontend : mêmes couches que MagicCV.** `shared <- features <- pages <- app` ( ESLint `no-restricted-imports` généré depuis le disque, `@/` alias obligatoire, kebab-case) ; RTK Query injecté dans un `baseApi` unique ; routes sous `RootLayout` avec garde de session ; i18next fr ; `paths.ts` unique ; `React.lazy`. Features KSM prévues : `dashboard-cabinet`, `dashboard-esn`, `dashboard-manager`, `projects`, `consultants`, `onboarding`, `evaluation`, `reports`, `backoffice`, `auth` (session), `referential`.

## 2.3 Conventions de contribution à reprendre (contenu d'`AGENTS.md` du dépôt KSM)

Le dépôt KSM recevra un `AGENTS.md` structurellement identique à celui de MagicCV (principe repris : *single source of truth, adaptateurs d'outils minces*), adapté au périmètre KSM. Contenu attendu :

1. **Contexte produit** (équivalent PRODUCT.md) : KSM Pro, objet, sources (HTML + spec PDF), lien MagicCV/Eureka.
2. **Stack** (tableaux §2.1) + avertissement **MTP** (« `dotnet test` tourne sous Microsoft.Testing.Platform ; Rider nécessite `UseMicrosoftTestingPlatformRunner` »).
3. **Architecture** (arbre §2.2, règle de dépendances, exceptions `Migrations`/`Jobs` si retenues).
4. **Tests** : miroir `tests/`, traits `[UnitTest]`/`[IntegrationTest]` via TestKit, filtre MTP `-- --filter-trait "Category=Unit"`, nommage `Subject_ExpectedBehaviour_WhenCondition`, un fichier par type testé, harness dans `tests/Directory.Build.props`.
5. **Standards C#** : file-scoped namespaces, usings dans le namespace, `Async` suffix, pas de `#region`, C# 14 (primary constructors, collection expressions, `field`, records) ; **anti-patterns complets** (TimeProvider, IHttpClientFactory, TypedResults, DTO, pas de bare catch, logging structuré, pas de versions inline, pas d'endpoints dans Program.cs, migrations EF intouchables à la main).
6. **Standards TS/React** : kebab-case, couches, i18next obligatoire, imports type-only, `paths.ts`.
7. **Git** : branches `<type>/<ticket>-<slug>`, commits `type(ticket): sujet` (`.gitmessage` fourni), **MR en draft vers `dev` par défaut**, merge humain.
8. **Commandes** : `pwsh ./scripts/verify.ps1` (+ `-Fast`), couverture 70 %, migrations EF via script.
9. **Règles MCP** (Jira/GitLab) : reprises telles quelles si KSM adopte Jira — sinon section réduite à GitLab (cf. §7 Q9).

## 2.4 Intégration CI/CD (pilotage, demande 1)

**Pipeline MagicCV (source : `.gitlab-ci.yml` + `.gitlab/ci/*.yml`).**

- **Stages : `[verify, publish, security-images, propose]`**.
- **Entrées du pipeline** (spéc inputs) : `development-fast-delivery` (dev uniquement : publication + déploiement SANS tests/scans, pipeline complet après acceptation fonctionnelle) et `production-delivery` (livraison production manuelle sur branche par défaut protégée, déclenchée web/api seulement).
- **Verify** : 3 jobs via le composant plateforme `mise-project-tests@2` (runner `innovation-prd-sandbox`, ressources k8s bornées 1–2 CPU / 2–3 Gi) : `verify-dotnet` (restore + `Verify-DotNet.ps1` + `generate-api-docs.ps1 -Check` ; 30 min ; **porte de couverture 70 % pour les MR logicielles, y compris vers `dev`**) ; `verify-frontend` (`bun install --frozen-lockfile`, lint, `test:coverage` avec rapports junit + cobertura, build complet) ; `verify-sonarqube` (branche par défaut, `allow_failure`, scanner natif .NET + fusion cobertura). Pipelines de push classifiés « code / non-code » (regex excluant docs, `.gitlab/`, skills) pour ne pas relancer les vérifications sur de la prose.
- **Security-images** : gitleaks (template to-be-continuous, image épinglée par digest), **Trivy SCA** filesystem (`--include-dev-deps --list-all-pkgs`), **Trivy IaC**, scanning conteneurs GitLab sur les 7 images (variants production + développement, auth ACR par composant plateforme).
- **Publish** : composant `azure-acr-buildah-publication@2` construit **7 images** depuis les targets du `Dockerfile` multi-stage (web=BFF, identity, resume, referential, migrations, jobs, mcp) → `acrneoinnovpltcoremain.azurecr.io/projects/magiccv/production/<nom>:$CI_COMMIT_SHORT_SHA`, **authentification Azure par OIDC fédéré** (audience `https://gitlab.neosoft.fr`, `AZURE_CLIENT_ID`, resource groups par image — aucun secret stocké) ; digests exportés en variables ; **barrière de publication** (`needs: null`) attendant toutes les vérifications.
- **Propose** : composant `gitops-kustomize-release-proposal@2` ouvre des **MR auto-mergeables dans un dépôt GitOps séparé** (`azure-forges-innovation-gitops-magiccv`, branche `master`), qui mettent à jour les manifests kustomize `environments/production/kubernetes/workloads/<workload>/deployment.yaml` avec les digests publiés (9 workloads dont 3 jobs de migrations). Le déploiement effectif est donc **GitOps** : la CI ne déploie jamais directement.
- **Releases** : trunk-based (main toujours livrable), images taggées par SHA de commit, pas de tag sémantique applicatif dans la CI ;livraison dev séparée (`publish-development.yml`/`propose-development.yml` → chemins ACR + environnement GitOps `dev`).

**Ce que KSM réplique sur gitlab.neosoft.fr/p.corteel/ksm :**

| Élément | Reprise KSM |
|---|---|
| Structure `.gitlab-ci.yml` (spec inputs + workflow rules + classification code/non-code) | À l'identique, noms `KSM_*` |
| Jobs verify via composant `mise-project-tests@2` | Identique (runner sandbox, mêmes tâches mise adaptées : `verify-dotnet`, `verify-frontend`, `verify-sonarqube`) |
| Gitleaks + Trivy SCA/IaC + container scanning | Identique (templates épinglés par digest) |
| Publication ACR + OIDC fédéré | Identique ; chemins `acrneoinnovpltcoremain.azurecr.io/projects/ksm/{production,development}/<image>` ; **nb d'images selon découpage §7 Q4** (5–8 : bff + services + migrations + mcp si retenu) |
| Propositions GitOps auto-merge | Identique si le capitaine fournit un dépôt GitOps KSM (Q7) ; sinon proposition : démarrer avec le même composant et un dépôt `azure-forges-innovation-gitops-ksm` à créer |
| Branche par défaut protégée + dev, MR draft → dev | Identique |
| SonarQube | Nouveau projet SonarQube à créer (clé `ksm`) + token projet — à provisionner (Q7) |
| Cache/registre NuGet interne | Identique (feed GitLab + `CI_JOB_TOKEN`) |

**Écarts KSM vs MagicCV proposés :** aucun sur la mécanique ; le périmètre d'images change (§7 Q4) et l'environnement de dev déployé peut être facultatif au début (§7 Q7).

## 2.5 Intégration SSO (pilotage, demande 2)

**Modèle MagicCV (source : `docs/technical/authentication.md`, `authorization.md`, `AGENTS.md`).**

- **Deux app registrations Entra ID** : `MagicCV – BFF` (client web confidentiel = la passerelle : sign-in OIDC, redirect URIs, client credential, session, acquisition de tokens) et `MagicCV – API` (ressource API **partagée par tous les services** : URI `api://<api-client-id>`, scope délégué `access_as_user`, app roles, audience).
- **Flux** : SPA → `GET /api/auth/sso/login?returnUrl=` → challenge OIDC (code + PKCE, scopes `openid profile email offline_access` + `access_as_user`) → callback → Microsoft.Identity.Web échange le code → **tokens côté serveur uniquement** (cache distribué : PostgreSQL chiffré via Data Protection, keyring Azure Blob + Key Vault ; jamais dans le cookie, `SaveTokens=false`) → `POST /api/me/sign-in` → cookie de session `__Host-forges-auth-session-magiccv` (HttpOnly, Secure, host-only, path `/` ; IdleTimeout 1 h glissant, MaxLifetime 8 h absolu).
- **CSRF** : `X-CSRF: 1` obligatoire sur tout `/api/**` (middleware dédié) ; `SameSite=Lax` en seconde couche seulement.
- **Garde** : SPA — une route layout sans chemin `RequireSession` protège tout sauf `/login` et `/privacy` (re-vérification sur focus/reconnexion, 401 ⇒ purge localStorage + rechargement complet vers `/login?error=session_expired`) ; passerelle — routes YARP avec `AuthorizationPolicy: default` (cookie de session), **aucun schéma bearer à la passerelle** ; services — groupe `/api` avec `.RequireAuthorization()` (fail-closed, seuls health/status anonymes).
- **Validation par chaque service** (`AddEntraApiAuthentication`, BuildingBlocks partagé) : signature RS256, émetteur exact du tenant v2.0, audience, durée, `scp=access_as_user`, `azp` ∈ AllowedClientIds (seul le BFF), `roles` si configuré. Claims bruts (`MapInboundClaims=false`).
- **Rôles et permissions (RBAC)** : « Entra authentifie, Eureka autorise ». **Les permissions sont du code** (constantes `area.resource.action`, catalogue exposé par `GET /api/identity/permissions`), **les rôles sont des données** (tables `roles`/`role_permissions`/`user_roles`/`role_assignment_rules` dans Identity), 7 rôles intégrés + rôles custom ; règles groupe Entra → rôle réappliquées **à chaque sign-in** ; endpoints vérifient avec `.RequirePermission(...)`, jamais des noms de rôle ; fail-closed (403). Les app roles Entra ne servent que de garde d'infrastructure optionnelle.
- **Déconnexion** : fin de session OIDC + éviction du cache de tokens, redirection vers l'endpoint Entra end-session **supprimée** (l'utilisateur reste connecté à Microsoft, comme toute app d'entreprise).
- **Surface de configuration** : instance Entra, client ids, scopes, AllowedClientIds, RequiredRoles, `Authentication:Session` (CookieName/IdleTimeout/MaxLifetime) dans appsettings — **rien de secret ni de tenant-spécifique committé** ; secrets via Key Vault (+ registry Windows HKCU\Environment en dev) ; workload identity pour les pods.

**Ce que KSM réutilise vs reprovisionne :**

| Aspect | Reuse | Re-provision |
|---|---|---|
| Code d'auth (BuildingBlocks.Web `AddEntraApiAuthentication`, middleware CSRF, garde RequireSession, baseQuery 401) | **Réutilisé tel quel** (copie/évolution du BuildingBlock) | — |
| BFF KSM | Même pattern (Microsoft.Identity.Web) | Nouvelle app registration **`KSM – BFF`** (redirect URIs de l'environnement KSM, client credential) |
| Ressource API | Même pattern d'URI | Nouvelle app registration **`KSM – API`** (scope `access_as_user`) — ou ajout du scope à l'API MagicCV existante si le capitaine préfère mutualiser (déconseillé : isolation des audiences) |
| Identity (comptes + RBAC) | **Service réutilisé** si le capitaine choisit l'Identity mutualisée de MagicCV (les comptes sont génériques : provider/tenant/object id) ; sinon copie du service Identity | Groupes Entra → règles de rôles KSM ; rôles métier KSM (§7 Q2 : proposition **Administrateur, Manager, Consultant** en lecture/édition selon périmètre) |
| Appels `Referential` de MagicCV depuis KSM | Optionnel (si KSM doit lire les catalogues Eureka) | App role + AllowedClientId dédiés (pattern `magiccv.referential.mirror.read` déjà documenté) |

**Recommandation.** Réutiliser le **code** (BuildingBlocks + BFF) et provisionner **deux nouvelles app registrations + rôles KSM** ; décision Identity mutualisée vs copiée en §7 Q2 (défaut proposé : réutiliser l'Identity de MagicCV, les comptes étant déjà synchronisés Entra).

## 2.6 Intégration BFF (pilotage, demande 3)

**Le BFF est central chez MagicCV** (`src/Gateway/MagicCv.Bff`) — ce n'est pas une option décorative :

1. **Session + tokens** : seul détenteur du cookie de session, de l'acquisition OIDC et du cache de tokens ; **aucun token n'atteint le navigateur** (auth §2).
2. **Proxy YARP** : routes `identity-api`, `resume-api`, `referential-api` avec `AuthorizationPolicy: default` ; **détache toute Authorization entrante** et attach le token de l'utilisateur depuis le cache (rafraîchi si dû) ; `drops any inbound Authorization` (auth §2 workflow).
3. **Contrat front** (docs/technical/frontend-bff-communication.md) : le SPA appelle **uniquement le même origine `/api`** ; une seule instance RTK Query (`baseApi`) ; **un `*-api.ts` par feature injecté dans baseApi** ; tags de cache centralisés (`shared/api/tags.ts`) ; URL de base centralisée (`/api` via proxy Vite en dev, `VITE_APP_API_HOST` en prod).
4. **Résilience partagée** : timeout **5 s par tentative** (surchargeable par appel — ex. IA 30 s, upload CV 240 s), **3 tentatives** max, backoff exponentiel avec jitter, uniquement erreurs réseau/timeout/5xx et méthodes idempotentes (POST/PATCH jamais retentés), `maxRetries: 0` pour les endpoints pollés ; pire cas ≈ 16 s.
5. **Erreurs** : 401 = fin de session (confirmation partagée via `/api/auth/session` avant redirection) ; 403 = permission manquante, l'utilisateur reste sur place ; codes d'erreur typés côté front.
6. **Aggregation** : MagicCV n'agrège pas côté BFF au sens « backend for frontend qui compose des DTOs » — les services exposent des DTOs finaux et YARP proxifie. Le BFF ajoute : session, CSRF, forwarded headers (`gateway-forwarded-headers.md`), retour d'auth, rate-limit sur login.

**Pour KSM : adopter le même BFF (recommandation forte).** Il est **requis** par le modèle SSO retenu (§2.5) et il supprime la question CORS. Aucune agrégation DTO n'est nécessaire au démarrage (services + YARP suffisent, comme MagicCV) ; si un écran de dashboard (Cabinet/ESN/Manager) devait nécessiter plusieurs sources en un appel, préférer d'abord un endpoint de projection **dans un service** (pattern CQRS-light de MagicCV) avant d'ajouter une couche d'agrégation BFF. Convention d'erreurs KSM : codes `ksm.<area>.<reason>` alignés sur le style MagicCV.

## 2.7 Écarts KSM ↔ MagicCV à assumer (et pourquoi)

1. **Domaine métier différent** : KSM n'a pas d'IA d'extraction ni de génération de CV — pas de Neogen, pas de jobs CV. En revanche KSM a un vrai moteur de règles (jalons onboarding, périodicités de réévaluation) qui n'a pas d'équivalent MagicCV : à tester au niveau Domain/Application (pure functions testables, TimeProvider injecté).
2. **Volumétrie d'écrans analytiques** (dashboards, rapports, radars) : MagicCV n'a pas d'équivalent radar canvas — KSM utilisera le même toolkit (Composants React + CSS, graphiques en canvas/SVG maison ou librairie légère à choisir, §7 Q6).
3. **Pas de MCP server** pour KSM au lancement (outillage MagicCV optionnel) — item backlog secondaire.
4. **Identité** : si Identity est mutualisée (Q2), KSM n'a pas son propre service Identity — écart assumé, la gestion des rôles KSM se fait dans l'admin de l'Identity mutualisée.
5. **i18n** : KSM est français-first comme MagicCV ; la spec PDF est française ; aucun écart.

---

# 3. Plan de conformité RGAA 4.1

## 3.1 Objectif et cadre

**RGAA 4.1** (Référentiel Général d'Amélioration de l'Accessibilité, version 4.1) : 106 critères de conformité répartis en 13 thématiques (images, cadres, couleurs, multimédia, tableaux, liens, scripts, éléments obligatoires, structuration de l'information, présentation de l'information, navigation, formulaires, consultation), transposition opérationnelle de WCAG 2.1 niveau AA. KSM vise la **conformité AA** sur l'ensemble des parcours. Note de cadrage honnête : un outil de gestion interne n'est pas automatiquement soumis à l'obligation légale RGAA (qui vise les services publics et les sites/applications destinés au public) ; la conformité est ici une **exigence qualité produit** portée par le capitaine et une préparation aux obligations futures (European Accessibility Act). Le plan n'en dépend pas : il s'exécute tel quel.

## 3.2 Outillage (installé dans le projet dès E1)

| Outil | Rôle | Intégration |
|---|---|---|
| `eslint-plugin-jsx-a11y` ^6.10 (config `recommended` + `aria-role`/`no-autofocus` `ignoreNonDOM`) | Lint statique WCAG de base (noms, rôles, clavier) | **Bloquant** dans `bun run lint` — configuration reprise à l'identique de `src/Ui/webApp/eslint.config.js` MagicCV |
| `vitest-axe` ^0.1.0 + `axe-core` | Audit runtime axe sur chaque page/composant rendu | Tests Vitest bloquants : `expect(await axe(container)).toHaveNoViolations()` sur les pages principales. **Écart MagicCV comblé** : le package est installé chez MagicCV mais aucun appel `axe()`/`toHaveNoViolations` n'existe dans `src/` (grep vérifié, §Méthode point 4) |
| axe DevTools / débogage a11y navigateur (Chrome DevTools MCP, skill `a11y-debugging`) | Recette manuelle par écran | Passages de recette avant chaque fin d'épic |
| Lecteur d'écran (VoiceOver macOS / NVDA Windows) + navigation clavier pure | Validation des parcours critiques | Les 4 scénarios PDF §17 (A staffer un projet, B évaluer, C suivre l'onboarding, D piloter l'ESN) |
| Grille RGAA 4.1 officielle (106 critères) | Audit final V1 | Grille remplie + taux de conformité, corrections tracées |

## 3.3 Checklist par composant type (critères clés)

| Composant KSM | Thématiques RGAA | Critères clés | Exigences de mise en œuvre |
|---|---|---|---|
| Coque + navigation latérale (3 sections : Tableau de Bord / ACTIVITES / Administration) | 9, 12 | 9.1, 9.2, 12.x | landmarks `header`/`nav`/`main`, lien d'évitement, `aria-current="page"` sur l'onglet actif, focus visible partout (token `--focus-ring`) |
| Tableaux de données (consultants, projets, historiques, matrices de compétences, critères de validation) | 5 | 5.1–5.7 | `<table>` avec `caption`, en-têtes `th` + `scope`, pas de table de mise en page ; les matrices (Compétence/Cible/Criticité/Notes) sont de vraies tables |
| Formulaires (projet, consultant, évaluation, référentiels, jalons) | 11 | 11.1–11.13 | label explicite par champ, `fieldset` pour groupes (profils, éléments de validation), messages d'erreur reliés (`aria-describedby`), aide contextuelle, validation jamais par la couleur seule |
| Modales (10, §5.3) | 7, 9, 12 | 7.3, 9.2, 12.x | `role="dialog"` + `aria-modal` + `aria-labelledby`, focus initial dans la modale, boucle de focus, fermeture Échap, restitution du focus au déclencheur. Le HTML de référence le fait déjà sur `esnDetailModal` — à généraliser |
| Graphiques (radars, donuts ESN, barres empilées, line charts) | 1, 3, 8 | 1.1, 3.1 | alternative textuelle complète = **tableau de données équivalent** sous chaque graphique (cible vs obtenu par compétence), `aria-label` résumé, information jamais portée par la couleur seule |
| KPI et statuts colorés (taux vert/orange/rouge, badges Validé/Non validé/En cours, alertes) | 3 | 3.1, 3.2 | icône + libellé textuel en plus de la couleur (le HTML de référence le fait déjà avec ⚠️/✅/🔴 — conservé), chiffres toujours textuels |
| Toasts/notifications (succès/erreur/info) | 7 | 7.3 | `role="status"` (info/succès) / `role="alert"` (erreur), non bloquants, temporisation suffisante |
| Tooltips | 1, 10 | 1.3, 10.x | réutiliser le layer MagicCV (déjà conforme WCAG 1.4.13 : `aria-hidden`, Échap, top layer, placement borné — `DESIGN.md`) |
| Notes /5, seuils, pourcentages | 3, 10 | 3.1 | chiffres toujours lisibles (figures tabulaires), jamais un code couleur seul |

**Contrastes** : la règle *Readable-Accent* de MagicCV (texte sur accent = tokens `-ink` dédiés) est reprise ; chaque couple est vérifié par axe en recette. Exemple critique connu : le coral `#ff5252` sur fond blanc ≈ 3,3:1 — insuffisant pour du texte normal AA → réservé aux accents graphiques et aux gros textes, le texte porté par `--on-accent-alt`/tokens `-ink`.

## 3.4 Process de validation (qui valide quoi)

| Phase | Qui | Quoi | Critère de sortie |
|---|---|---|---|
| Conception composant | Développement | checklist §3.3 du composant appliquée dès la création | checklist cochée dans la MR |
| Merge request | CI | jsx-a11y + tests axe par page (bloquants) | pipeline vert |
| Recette par écran | Dév/recette | parcours clavier seul + lecteur d'écran + zoom 200 % sur les scénarios PDF §17 | 0 anomalie bloquante ouverte |
| Audit V1 | Agent dédié + relecture capitaine | grille RGAA 4.1 complète (106 critères, échantillonnage par composant type) | taux de conformité ≥ objectif fixé (proposition : 100 % des critères applicables aux parcours principaux, corrections mineures tracées) |
| Documentation | — | déclaration d'accessibilité (modèle RGAA) si le produit est exposé hors intranet | publiée avec la V1 |

## 3.5 Héritage des pratiques MagicCV et de la maquette

- **Repris tels quels de MagicCV** : `eslint-plugin-jsx-a11y` recommended (même config), patterns `aria-*` dans les composants (aria-labels vérifiés par grep), token `--focus-ring`, tooltip layer conforme WCAG 1.4.13, structure de couches.
- **Écart MagicCV comblé par KSM** : vitest-axe installé mais non exploité (aucun appel axe dans le code — preuve en Méthode) → KSM rend les tests axe bloquants dès la première page.
- **Bonnes pratiques de la maquette HTML à préserver** : KPI ESN en boutons avec `aria-label` + `:focus-visible` visible, modale `role="dialog"` `aria-modal`, feedback jamais uniquement couleur (✅/❌/⚠️/🔴), contrastes de statuts doublés de textes.

---

# 4. Design system

## 4.1 Inventaire MagicCV (source : `DESIGN.md`, 1 359 lignes)

**Palette charte Néosoft** (teintes de base, plus aucun dérivé autorisé hors `color-mix()` de ces tokens) : Dark blue `#051742` (`--color-blueprint-navy`), Electric blue `#0055ff` (`--color-signal-blue`, accent unique), Light blue `#ccdeff`, Violet `#664fff` (réservé au contenu produit par IA — sans objet pour KSM), Coral `#ff5252` (attention/destructif), Beige `#e8c8bc` ; dérivés nommés (`--color-ink-navy`, `--color-draft-blue`, `--color-chalk`, `--color-periwinkle-mist`, `--color-paper`, `--color-paper-shade`, `--color-slate-ink`, `--color-signal-coral-deep`).

**Typographie** : Chillax (display — titres, en-têtes, wordmark ; 500–600, sentence case, interlignage ≈1, titre de page 2.125rem) / Montserrat (texte, 500) / Arial **uniquement pour les documents exportés** (rapports KSM exportés) ; plancher de lisibilité 0.75rem (caption) ; majuscules réservées aux titres de cartes/labels (0.75rem, 700, tracking 0.06em) ; figures tabulaires pour les chiffres ; polices WOFF2 auto-hébergées.

**Tokens à deux niveaux** : primitives `--color-*` + rôles sémantiques (`--surface`, `--surface-lift/deep/accent`, `--text`, `--text-muted`, `--hairline/-strong`, `--field-border`, `--accent` + `--accent-ink` + `--on-accent`, `--accent-alt` + `--on-accent-alt`, `--accent-wash`, `--success/--warning/--danger` + tints, `--header-bar/--on-header`, `--tooltip-bg/ink`, `--focus-ring` ; espacements `--space-2xs` 0.4rem → `--space-xl` 3.5rem ; rayons `--radius-field/block/card/sheet/pill` ; `--shadow-card/--shadow-sheet`, `--veil`, `--page-padding-*`).

**Règles nommées** : Token-First (un token pour chaque couleur/taille/espacement ; hex brut interdit en composant) ; Readable-Accent (`-ink` pour texte/icônes sur accent) ; Tinted-Ink (muted = teinte navy, jamais de gris pur) ; One-Display ; Sentence-Case ; un seul bouton bleu plein par écran (action primaire) ; identification/sélection en ink, jamais en accent ; pills pour actions/badges/tags ; champs 1.5px ; dialogues = feuilles blanches sur voile navy ; onglets segmentés avec compteurs ; layer tooltip unique ; header navy + logo + wordmark ; breakpoints 40/48/56/60/64/80 rem, mobile-first ; frames fixes (header + contenu qui défile dans sa colonne) dès 48 rem × 34 rem.

**Composants existants** : boutons, pills/badges, cards avec bandeau « Rubrique », dialogs sheets, champs, tables, tooltips, onglets segmentés, échelle de score (une seule teinte bleue du fort au partiel + coral pour le faible, valeur toujours lisible sans couleur). **Thèmes** : clair par défaut, sombre (`prefers-color-scheme` + `data-theme` sauvegardé par compte), navigation top bar par défaut ou sidebar navy (choix sauvegardé).

## 4.2 Ce que KSM réutilise tel quel

Tokens complets (primitives + sémantiques), polices, boutons/pills/cards/dialogs/champs/tables/tooltip/onglets, coque de navigation (top bar ou sidebar navy), schéma sombre, toutes les règles nommées ci-dessus, conventions CSS (fonts déclarées dans `index.css`, Stylelint standard, Prettier). L'objectif reste celui du §1 : un écran KSM doit être indiscernable d'un écran MagicCV.

## 4.3 Ce que KSM adapte

| Élément KSM | Adaptation du socle Blueprint |
|---|---|
| Échelle de notes /5 (auto vs manager vs cible) | Règle « score scale » reprise : conforme (note ≥ cible) = bleu fort ; partiellement = bleu moyen ; sous la cible = coral ; la valeur numérique reste toujours affichée |
| Statuts onboarding (Validé / Non validé / En cours / À reprendre) | Mapping sur `--success`/`--danger`/`--warning` + libellé + icône (jamais la couleur seule, §3.3) |
| Criticité (À définir / Faible / Modérée / Élevée / Bloquante) | Pills à 4 niveaux en nuances dérivées des tokens (aucune teinte nouvelle) ; Bloquante = coral fort |
| Titres de cartes des dashboards (« Progression par Profil », « Répartition des effectifs »…) | Caption uppercase 700 conformément à la règle majuscules |
| Émoji de la maquette (🏛️🏢🧭🗂️👥📚✅📈⚙️🌿♻️⚡🌱🍃🌏) | Remplacés par un set d'icônes propre — **Lucide** recommandé : `DESIGN.md` §POC a explicitement écarté les émoji (« own icon set instead ») ; correspondance sémantique 1:1 (nav §5.1) |

## 4.4 Ce que KSM ajoute (inexistant chez MagicCV, piloté par les écrans HTML)

- **Bibliothèque graphique** (`shared/components/charts/`) : `RadarChart` (cible vs obtenu, 5 niveaux, vmax 5 — la maquette le dessine en canvas : polygone cible gris, polygone scores bleu ; réécrit en **SVG accessible** + tableau de données équivalent, §3.3), `DonutChart` (répartitions ESN), `StackedProgressBar` (progression Validé/Non validé/Non évalué par profil/agence/parcours/global), `LineChartSkills` (historique par compétence, ≤12 séries, palette dérivée des tokens), `ModuleBars` (analyse par modules % validé/non validé).
- **Composants métier** : `SkillMatrixTable` (compétence/cible/criticité/notes), `JalonTimeline` (J1–J5 avec échéances J+n et statuts), `MilestoneChecklist` (items booléen/seuil/décision avec statuts), `FormationCard`, `KpiPill` (stat pills du dashboard), `StatusBadge`, `CriticalityPill`, `ScoreBadge`, `AssignmentList`, `ExportButton` (CSV/JSON).
- Les dashboards denses (Cabinet/ESN/Manager) composent la grille de cards Blueprint existante (bandeau « Rubrique ») — aucun nouveau layout de page.

## 4.5 Plan de fichiers tokens/thème

```
src/Ui/webApp/src/shared/styles/
  tokens.css        primitives + rôles sémantiques (copie des tokens MagicCV)
  theme.css         schéma sombre + override data-theme
  fonts.css         Chillax + Montserrat WOFF2 auto-hébergées
shared/components/ui/     boutons, pills, cards, dialogs, champs, tables, tooltip (portés de MagicCV)
shared/components/charts/ radar.tsx donut.tsx stacked-bar.tsx line-chart.tsx module-bars.tsx (+ tests axe)
```

Documentation : un `DESIGN.md` à la racine du dépôt KSM, adapté du DESIGN.md MagicCV (mêmes règles ; sections CVthèque retirées — sans objet ; sections scores/criticité/jalons/graphiques ajoutées). Pas de Storybook (MagicCV n'en a pas) : la référence reste DESIGN.md + les tests.

## 4.6 Point de décision branding (renvoi §7 Q5)

La maquette HTML porte une identité « éco » (vert `#16a34a`, émoji nature 🌿♻️, nom historique EcoSkills — fichiers de backup encore nommés `ecoskills-backup-*`, préfixe de stockage `ecoskills/v1/`) incompatible avec le Blueprint. Proposition : adopter Blueprint intégralement (KSM devient visuellement un produit de la gamme Eureka), conserver le nom commercial « KSM Pro », remplacer les émoji, renommer le format de backup (`ksm-backup-*`). Décision en §7 Q5.

---

# 5. Spécification détaillée du périmètre (vérité terrain d'acceptation)

**Conventions de citation.** `[HTML p.<id>]` désigne la page d'identifiant `<id>` dans `KSM_V4.1.8.57_CORRIGE.html` (les pages et modales sont identifiables par leurs `id` et fonctions JS ; les règles métier sont citées par leur fonction JS exacte). `[PDF §N]` désigne la section de la spécification fonctionnelle. Cette section est la **référence d'acceptation** : tout écart de comportement entre la future application web et ce périmètre doit être une décision tracée (§7), pas une régression silencieuse. Le PDF lui-même pose le principe : « ne pas supprimer les pages ou comportements existants sans décision fonctionnelle » [PDF §16].

## 5.1 Coque applicative et navigation

- **En-tête** : titre « Knowledge & Skills Management », sous-titre « Pilotage de la montée en compétences de nos consultants », logo Néosoft, icônes décoratives éco (🌿♻️⚡🌱🍃🌏) [HTML ligne 271]. *C'est la source qui établit l'acronyme : KSM = Knowledge & Skills Management.*
- **Navigation latérale** (trois sections) [HTML lignes 251–265] :
  - *Tableau de Bord* : 🏛️ Cabinet · 🏢 ESN · 🧭 Manager · 📈 Analytics (masqué, placeholder) ;
  - *ACTIVITES* : 🗂️ Projets · 👥 Consultants · 📚 Onboarding · ✅ Évaluation ;
  - *Administration* : 📈 Rapports · ⚙️ Back-office.
- **Toasts** : `showNotification(message, success|error|info)` — toast bas d'écran, ✅/⛔/ℹ️, erreur 5,5 s sinon 2,6 s.
- **Évolutions web proposées** (au-delà de la maquette mono-utilisateur, tracées §7 Q1–Q3) : garde de session (toutes les routes sauf `/login`), rôles affichés dans la coque, vues filtrées par rôle (§2.5).
- **Page Analytics** : placeholder statique masqué (3 cartes aux valeurs codées en dur). Hors périmètre V1 — écart documenté §5.6-3, arbitrage §7 Q8.

## 5.2 Écrans

### 5.2.1 Tableau de bord Cabinet `[HTML p.dashboard]` · `[PDF §3]`

| Zone | Contenu détaillé |
|---|---|
| Stat pills (4) | Consultants (actifs) · Parcours (formations) · Modules (total) · Agences — compteurs calculés |
| Progression par Profil / par Agence / par Activité / Globale (4 cartes) | Barres empilées par couple consultant × parcours (dernière évaluation du couple, consultants actifs) : Validé (vert) / Non validé (rouge) / Non évalué (gris) |
| Taux de Réussite Global | validé/(validé+non validé) ; couleur <50 % rouge `#ef4444`, ≤80 % orange `#f59e0b`, sinon vert `#16a34a` ; + note moyenne /5 en bleu |
| Temps Moyen de Formation | moyenne `formations.duree` (défaut 20 h ; la maquette affiche une valeur d'exemple « 28h » codée dans le markup — voir écart §5.6-1) |
| Référents | meilleur consultant par formation (note moyenne max ; départage : nombre de notes desc, puis ordre alphabétique) |
| Activité Récente | flux des actions récentes (`updateRecentActivity` : « Système initialisé », « Nouveau projet : X », « Affectation projet : … », « Évaluation enregistrée : … ») |

PDF §3 : « conservé », indicateurs historiques collaborateurs/agences, « n'est pas remplacée par la vue ESN ».

### 5.2.2 Vue ESN `[HTML p.esn]` · `[PDF §4]`

- **4 KPI cliquables** (boutons avec `aria-label` et `:focus-visible`) : Clients actifs · Projets actifs · Collaborateurs · Centres de services. Chaque KPI ouvre `esnDetailModal` qui liste la population correspondante.
- **3 diagrammes circulaires** : effectifs par profil (somme des **affectations actives sur projets actifs** — « et non simplement à partir des profils déclarés dans la fiche projet » [PDF §4]) ; ressources par centre de services (agence de rattachement du consultant) ; ressources par type de Delivery (du projet).
- **Règle de comptage validée** [PDF §4.3] : 1 affectation = 1 ressource ; un collaborateur multi-projets compte plusieurs fois ; mesure = charge/allocation, pas un décompte de personnes uniques (2 dev sur A + 5 dev sur B = 7).
- **Données manquantes** : traitées de manière transparente, jamais attribuées arbitrairement [PDF §4.3, §14] — la catégorie « Non renseigné » (affichée ou exclue) est un point ouvert [PDF §18], arbitrage §7 Q8.
- Définitions à valider [PDF §18] : « client actif » et KPI « Centres de services » (la maquette compte respectivement les clients du référentiel et les agences distinctes) — arbitrage §7 Q8.

### 5.2.3 Vue Manager `[HTML p.manager]` · `[PDF §11]`

Filtres : Agence / Profil / Mission (projet). 4 cartes KPI, chacune avec bascule « + de détails » (table top 10) :

1. **Onboarding** : % onboardés + alerte « ⚠️ N consultant(s) en retard de jalon » ou « ✅ Aucun retard » ; table : Consultant, Profil, Jalon (J+n), Progression %, Manquants (top 2 compétences manquantes « nom (niveau/cible) »).
2. **Compétences** : couverture des compétences critiques (`critique=true`, cible onboarding) ; risque 🟢 ≥80 % / 🟠 ≥50 % / 🔴 <50 % (seuils configurables `settings.manager_dashboard`) ; alerte « 🔴 Top compétence fragile : X (n %) ».
3. **Réversibilité** : score moyen /100 par projet, seuil 70. **Absent de la spec PDF** (écart §5.6-13).
4. **Documentation** : KPI + alerte. Source de données peu définie (héritage V2) — écart §5.6-13.

**Écart structurel majeur** : dans la maquette, cette vue lit un modèle « unifié V2 » (schema 2.1, champs `c.Agence`/`c.Profil` capitalisés, profils avec jalons [15,30,60]) différent du modèle V1 du reste de l'application ; si le JSON est absent, tous les KPI affichent « — » avec l'invite « Importer le JSON unifié (schema 2.1) via Back-office » (écart §5.6-2). Le rebuild **recalcule** ces KPI depuis le modèle unifié KSM.

### 5.2.4 Projets — liste `[HTML p.projects]` · `[PDF §6]`

Table Nom / Delivery / Agence / Status / Profils / Actions ; recherche par nom ; bouton « ➕ Nouveau Projet ». Actions par ligne : **Détails** (`projectDetailsModal`) · **Modifier** (`editProject`) · **Désactiver/Réactiver** (drapeau `active` ; un projet désactivé est exclu des évaluations, affectations et dashboards).

### 5.2.5 Projets — création `[HTML p.newProject]` · `[PDF §6, §9, §10]`

Champs : **Nom*** · Description courte (textarea) · Client (select) · Delivery (select) · Périodicité matrice (select Mensuel/Trimestriel/Semestriel/Annuel, défaut Mensuel) · Agence (facturation) (select) · Date de démarrage (date) · Date de fin (date) · **Profils** (cases à cocher du référentiel des profils).

Chaque profil coché expose deux boutons d'enrichissement (`__ensureProfileEnhancements`) : **« Compétences »** (modale `projectSkillsModal` : matrice de compétences cibles du profil) et **« Onboarding »** (import/création du parcours). Boutons Créer / Annuler.

Règles de sauvegarde (`saveProjectUnified`) : nom requis ; copie profonde de `skillTargetsByProfile` ; synchronisation des templates d'onboarding (`__syncOnboardingTemplatesForProject`) : création/rafraîchissement du template (projet, profil) — `sourceModules`/`criticalSkills`/`active`/`version++` **sans écraser** la configuration des jalons ; templates dont le profil n'est plus sur le projet → `active=false`.

### 5.2.6 Projets — modification `[HTML p.editProject]`

Mêmes champs (Delivery/Agence de facturation groupés), mêmes cases profils, mêmes synchronisations. La modification ne casse jamais les parcours existants (sync conservatrice).

### 5.2.7 Projets — détails `[HTML projectDetailsModal + p.projectDetails]` · `[PDF §6, §9]`

- Filtres Profil + Analyse (Skills/Onboarding).
- **« Matrice cible (projet) »** : Compétence / Cible / Moyenne équipe / Écart / Statut (cible vs moyenne équipe, date de snapshot sélectionnable).
- **Radar cible vs moyenne équipe** avec sélecteur de date (snapshots reconstitués `rebuildSkillSnapshots`).
- **« ➕ Ajouter compétence cible »** inline : Compétence*, Cible* (number, min 0, pas 0.5).
- **Historique** : Date / Consultant / Compétences (dernières évaluations skills par consultant). La page dédiée `p.projectDetails` porte le même contenu + carte Historique.

### 5.2.8 Consultants — liste `[HTML p.consultants]` · `[PDF §7]`

Table Consultant (nom + email) / Agence / Profil / Projets / STATUS / Actions ; recherche ; bouton **Exporter** (CSV) ; « ➕ Nouveau Consultant ». Actions par ligne : 📊 **Détails** (`detailsModal`) · ✏️ **Modifier** · ✅ **Évaluation** (redirige vers l'écran d'évaluation prérempli en mode skills) · ➕ **Affectation** (`consultantAssignmentPickerModal`) · ⏸️/▶️ **Désactiver/Réactiver** (`active=false` : ligne grisée « — Désactivé », exclus des dashboards/rapports/évaluations). Le STATUS est dérivé des couples parcours (pas un champ stocké).

### 5.2.9 Consultants — création `[HTML p.newConsultant]` · `[PDF §7]`

Nom* · Prénom* · Email* · Profil (select du référentiel) · Agence (select). Les cases « Parcours » sont masquées depuis V4 : les parcours dérivent des affectations. Règles : champs requis ; statut initial « En cours » ; `active` par défaut.

### 5.2.10 Consultants — modification `[HTML p.editConsultant]` · `[PDF §7]`

Mêmes champs + bloc lecture seule « 🗂️ Projets Affectés » (`renderConsultantAssignmentsInfo` : projet — profil, dates d'entrée/sortie, parcours associés). Les parcours ne sont plus cochables manuellement ; synchronisation `syncConsultantParcoursFromAssignments`.

**Suppression** : `confirm()` irréversible ; cascade vers les évaluations **uniquement** — affectations, parcours individuels et évaluations skills deviennent orphelins (écart §5.6-4 ; PDF §7 demande « vigilance sur les données liées » et §18 une politique de suppression formalisée). Arbitrage §7 Q8.

### 5.2.11 Onboarding — parcours `[HTML p.formations]` · `[PDF §10, §10.3]`

- Grille de cartes « Création des Parcours » + modale **« ➕ Nouveau Parcours »** (`formationModal`) : Projet* · Nom auto-généré « Projet — Profil » · Description auto (readonly) · **Profils** (multi-sélection parmi les profils du projet) · durée (masquée, 20 h — alimente le KPI « Temps Moyen de Formation ») · **Import d'un onboarding existant** (parcours sources d'autres projets avec le même profil ; cases à cocher des modules ; modules déjà présents désactivés « (déjà présent) » ; ajout sans doublon) · **Modules** (lignes Nom + Note cible 1–5, ajout/suppression, défaut 3).
- **🎯 Configuration des jalons** par (Projet, Profil) — éditeur embarqué : 5 cartes J1..J5 avec libellé, échéance **J+0..365 jours**, éléments de validation :
  - **J2 auto-généré** : « Les éléments de validation seront générés automatiquement à partir des modules et de leurs notes cibles » ;
  - **J4 auto-généré** : « …à partir des compétences de criticité “Élevée” ou “Bloquante” » ;
  - J1/J3/J5 : éléments manuels (libellé, type **Oui/Non** ou **Seuil chiffré** avec cible, case Obligatoire, suppression, ajout) ; note J5 sur le suivi non opérationnel.
  - Sauvegarde → `version++` du template.
- Suppression d'un parcours : `confirm()` ; retire le parcours de `consultants.parcours`.

### 5.2.12 Évaluation `[HTML p.evaluation]` · `[PDF §9, §10]`

**Carte « 🔍 Nouvelle Évaluation »** : Type (Skills par défaut / Onboarding) · Consultant (recherche autocomplete avec suggestions + select masqué) · Date (défaut aujourd'hui).
- Filtres Skills : Projet (uniquement les projets avec **affectation active** du consultant) · Profil détecté (readonly = grade du consultant) · ligne d'aide périodicité.
- Filtres Onboarding : Projet/Parcours (« Projet — Profil (Terminé|En cours) » ou parcours legacy) · Jalon J1–J5 (libellés : J1 Accueil et accès ; J2 Validation des modules ; J3 Première autonomie ; J4 Maîtrise des compétences critiques ; J5 Validation de l'Onboarding – Permis d'opérer).

**Cartes d'items** (`modulesStep`) :
- **Skills** : badge « Plan de progression requis » (si note manager < cible) ; Auto-évaluation (0–5, pas 0.1) ; Note Manager (0–5, pas 0.1) ; Commentaire Manager ; **Plan de progression** (bloc orange) obligatoire quand manager < cible : Action + Type (Formation/Mentoring/Pratique projet) + Échéance — les trois requis.
- **Onboarding J2** (parcours) : « Résultat du test / Note Manager » + Commentaire ; encadré live : ✅ « Au niveau cible » / ❌ « Sous la cible ».
- **Jalons J1/J3/J4/J5** (parcours individuel) : contrôle selon le type d'item (Oui/Non pour boolean/manager_decision ; « Résultat (cible: N) » pour threshold ; note /5 pour module_result/skill_assessment) + « Commentaire / preuve / observation ». J5 ajoute la carte de suivi : Éléments manquants, Plan d'action, Date de réévaluation + note « Le refus ne clôture pas le parcours : il crée un suivi complémentaire ».

**Carte de synthèse** : statut et détail —
- jalons : « ⏳ EN ATTENTE — Complète les critères obligatoires » / « ⚠️ Jalon à reprendre — certains critères ne sont pas validés » / « 🎉 Jalon prêt à être validé » + compteurs ;
- skills/J2 : « ⏳ EN ATTENTE - Complétez toutes les notes » / « ⚠️ VALIDATION IMPOSSIBLE - Plans requis incomplets » / « ✅ … prête - avec plans de progression » / « 🎉 … prête - aucun écart » ;
- « 📐 Note moyenne retenue : X.XX / 5 » (moyenne des notes manager).

Boutons : 💾 Enregistrer l'Évaluation · 🔄 Recommencer. Carte « 📊 Historique des Évaluations ». Modale de confirmation de réévaluation (`skillsReevaluationStartModal`) quand une évaluation active existe.

### 5.2.13 Rapports `[HTML p.rapports]` · `[PDF §12]`

Carte « 🎯 Performance » : Périmètre (Onboarding / Skills) · Rapport (**Top 5/10** · **Radar de Compétences** · **Analyse par Modules** · **Rapports Libres**) · filtres dynamiques (Projet, Profil, Top N 5/10, Agence « Toutes », Statut Validé/Non validé/En cours) · bouton « 📊 Lancer » · zone de résultats.

- **Top 5/10** : consultants triés par score moyen desc — Rang / Consultant (email) / Agence / Grade / Score /5 (vert).
- **Radar de Compétences** : moyenne par module/compétence vs cibles, canvas radar, filtre agence.
- **Analyse par Modules** : par module, % Validé (barre verte) vs % Non validé (barre rouge) + badge %.
- **Rapports Libres** : liste filtrée par statut + agence — Consultant / Agence / Grade / Formation ou Projet / Statut / Score.
- Statuts dérivés : En cours (aucune évaluation) / Validé (toutes compétences ≥ cible, dernière évaluation) / Non validé.
- États vides : « Sélectionnez un projet et un profil » / « Aucune évaluation disponible… ».
- Export : le HTML exporte la liste des consultants en CSV ; le PDF §12 mentionne « lancement + export » des rapports — le périmètre exact de l'export est un point ouvert (§7 Q8).

### 5.2.14 Back-office `[HTML p.backoffice]` · `[PDF §5, §13, §18]`

- **« ⚙️ Back-office — Référentiels »** : 5 listes CRUD en chips — 🏢 Agences · 🎓 Profils · 👥 Clients · ♻️ Delivery · 🗓️ Périodicité (défaut Mensuel/Trimestriel/Semestriel/Annuel). Validation : nom 2–60 caractères, unicité (comparaison normalisée), erreurs en toast.
- **« 💾 Sauvegarde & Restauration »** : modèle de nom de fichier (`ecoskills-backup-{date}-{time}.json`, variables {date}=AAAAMMJJ {time}=HHmm — rebranding §7 Q5) ; 📥 Exporter (téléchargement) ; 📂 Exporter (choisir l'emplacement — File System Access API avec fallback) ; 📤 Importer (fichier JSON ; raccourci Alt+I ; ligne de statut « Import : en attente » → « lecture du fichier… » → message KO en cas d'erreur ; repli 1,2 s si aucun retour) ; bloc d'aide. L'import réinitialise puis re-rend toutes les vues.
- PDF §13 : sérialisation, payload, export fichier et avec destination, import global, statut d'opération + notifications, **compatibilité du format entre versions** ; vigilances : pas de sync cloud, pas de sauvegarde auto externe, pas de base multi-utilisateur (§16) — dans l'application web ces vigilances sont satisfaites par la persistance PostgreSQL (§7 Q3) et l'export/import devient un mécanisme de migration/backup utilisateur (épic E10).

## 5.3 Modales (10)

1. **`detailsModal`** (fiche consultant) — titre « Détails — Prénom Nom » ; sélecteur Analyse (Onboarding défaut / Skills).
   *Onboarding* : Projet/Parcours + Jalon J1–J5 → carte de détail du jalon (code — libellé, pill de statut, projet • profil • date d'entrée, Échéance, Date de validation, Décision J5 Opérationnel/Non opérationnel, table « Critères de validation » — J2 : Parcours/Module/Cible/Note obtenue/Statut ; J4 : Compétence critique/Criticité/Cible/Note obtenue/Statut ; autres : libellé + Oui/Non ou « N / M attendu(s) » + statut + marqueur (facultatif) ; carte orange de suivi non opérationnel pour J5 refusé ; Commentaire) + **radar** (note obtenue vs cible, 5 niveaux) + « tentative N du <date> ». Un radar par formation est aussi accessible via le sélecteur `detailsFormationSelect`.
   *Skills* : Projet + Affichage (**Matrice** : ligne par compétence Cible vs score ✅/❌ + radar · **Graphique** : line chart par compétence sur toutes les évaluations — tri par date métier + heure de création pour distinguer les évaluations d'un même jour, palette 12 couleurs, légende multi-lignes, « N compétence(s) — historique complet (M évaluation(s)) »).
2. **`projectDetailsModal`** — contenu §5.2.7.
3. **`skillTargetModal`** (héritage) — Compétence*, Cible* (pas 0.5) : cible mono-profil legacy `skillTargets[]`. À consolider avec `skillTargetsByProfile` (écart §5.6-5).
4. **`projectSkillsModal`** (par profil, depuis création/édition projet) — « Définir les compétences — <profil> » ; import depuis un autre projet (copie, sans mutation croisée) ; Compétence*, Cible (select 1–5, défaut 3), Criticité (À définir/Faible/Modérée/Élevée/Bloquante) ; ➕ Ajouter ; table Compétence/Cible/Criticité/Actions (édition/suppression) ; 💾 Enregistrer.
5. **`esnDetailModal`** — liste générique de détail des KPI ESN (lignes main + sub).
6. **`skillsReevaluationStartModal`** — confirmation « Nouvelle évaluation Skills » + « Démarrer la réévaluation ».
7. **`consultantAssignmentPickerModal`** — « Affectation Projet » : consultant + profil ; candidats = projets actifs dont les profils incluent le grade du consultant (comparaison insensible à la casse) et sans affectation active existante ; carte par projet (nom, client • profil, badge « Déjà affecté » ou bouton « Affecter », badges « Consultants présents sur le projet »).
8. **`projectAffectationModal`** — « Affectation projet » (sous-titre projet • consultant • profil) ; carte gauche : Date d'entrée (défaut aujourd'hui) ; carte droite : « Consultants sur le projet » (nom • profil • Entrée : date). Validation : date ≥ date de démarrage du projet ; pas de doublon d'affectation active. À la sauvegarde (`saveProjectAffectation`) : création du **parcours individuel** d'onboarding depuis le template snapshot + toast « Affectation enregistrée. Le parcours individuel a été créé. » → réouverture du picker. Journal d'activité « Affectation projet : X / Profil ».
9. **`formationModal`** — création de parcours + éditeur de jalons (§5.2.11).
10. **Éditeur de jalons** (embarqué dans `formationModal`, par Projet+Profil) — compté ici comme fenêtre modale à part entière.

(+) Confirmations natives (`confirm()`) pour suppressions — à remplacer par des dialogues Blueprint accessibles.

## 5.4 Modèle de données (collections de la maquette → entités cibles)

Collections localStorage `ecoskills/v1/*` [HTML] → entités services (§2.2) :

| Collection (HTML) | Champs principaux | Entité cible |
|---|---|---|
| `consultants` | id, nom, prenom, email, grade, agence, parcours[], status, active | `People.Collaborateur` |
| `projects` | id, nom, description, client, periodicity, delivery, agenceFacturation, startDate, endDate, profils[], skillTargetsByProfile{profil:[{skill,target,criticality?}]}, active | `Projects.Projet` + `Projects.CompetenceCible` |
| `formations` (parcours) | id, projectId, profils[], nom, description, duree (défaut 20), modules[{nom, noteCible}] | `Onboarding.TemplateParcours` (partie modules) |
| `evaluations` (onboarding) | id, type:'onboarding', consultantId, formationId, projectId, date, createdAt/updatedAt, attempt (n par consultant+formation), notes[] (par module), items[], valide | `Onboarding.EvaluationModules` (jalon J2) |
| `skillEvaluations` | id, type:'skills', consultantId, projectId, profile, date, createdAt/updatedAt, **active** (dernière true, archivées false), conclusive (tous manager ≥ cible), periodicityAnchor, periodicity, versionGroup "consultant_projet_profil", items[{skill,target,auto,manager,comment,plan{action,type:formation|mentoring|pratique,deadline}}] | `Skills.EvaluationSkills` |
| `skillSnapshots` | rebuilt (`rebuildSkillSnapshots`) : projectId, date, values{skill: moyenne manager} | `Skills.Snapshot` (projet + date) |
| `skillTargets` (legacy) | id 'st_*', projectId, skill, target | consolidé dans CompetenceCible (§5.6-5) |
| `projectMembers` (affectations) | id, projectId, consultantId, profile (=grade), startDate (≥ start projet), endDate, **active** ; unicité de l'affectation active par (projet, consultant) | `People.Affectation` |
| `onboardingTemplates` | par (projectId, profile) : milestones[{code J1..J5, label, deadlineDays, validationItems}], sourceModules, sourceSkills/criticalSkills, active, version, updatedAt | `Onboarding.Template` |
| `onboardingJourneys` | par affectation : templateSnapshot, milestones[{code, label, status pending|in_progress|validated|failed, validationItems[{id, code, label, type boolean|threshold|manager_decision|module_result|skill_assessment, target, required, value, comment, status, validatedAt, validatedBy:'manager'}], dueDate=start+deadlineDays, decision yes|no|null, missingElements, actionPlan, nextAssessmentDate, validatedAt}], status | `Onboarding.ParcoursIndividuel` |
| `onboardingHistory` | journal d'audit (milestone_evaluated, assignment_start_date_changed, journey created…) | `Onboarding.HistoriqueEvenement` |
| `referentials` | agences[], grades[] (Profils), clients[], deliverys[], periodicities[] (défaut Mensuel/Trimestriel/Semestriel/Annuel) | `Referential.*` |
| `settings` | {fileTemplate} | configuration |

Formats d'export existants : « unified » schemaVersion 2.1 (référentiel + projets + formations + évaluations + membres + skills + onboarding + settings) et `ksm-backup` 4.0 (8 collections). L'import V2 est **réellement consommé** par la vue Manager (§5.2.3).

## 5.5 Règles métier transverses

- **R1 — Référentiels** : listes alimentées par le back-office ; validation nom 2–60, unicité normalisée [PDF §5, §14].
- **R2 — Projets** : sync conservatrice des templates d'onboarding à chaque sauvegarde (§5.2.5) ; désactivation ≠ suppression ; profils = cases du référentiel.
- **R3 — Affectations** : date d'entrée ≥ date de démarrage projet (toast sinon) ; **une seule affectation active** par (projet, consultant) ; `active` = statut actif **et** absence de date de fin [PDF §8, règle structurante] ; la création déclenche le parcours individuel (snapshot du template, dueDate = entrée + deadlineDays) ; la modification de la date d'entrée n'est permise que si le parcours est vierge (tous jalons pending) — rebuild des jalons + journal [PDF §8 « sync parcours/onboarding »].
- **R4 — Évaluation Skills** : auto + manager requis (0–5) ; **plan de progression obligatoire** pour chaque compétence manager < cible (la synthèse bloque la sauvegarde sinon) ; à chaque sauvegarde, la dernière évaluation active (consultant, projet, profil) est archivée (`active=false`) ; `conclusive` = tous manager ≥ cible ; **périodicité** : jours par projet — Mensuel 30 / Trimestriel 91 / Semestriel 182 / Annuel 365 (valeur entière custom admise) ; si conclusive et ancrage existant et échéance non due → confirmation « prendre cette évaluation comme nouvelle référence de périodicité ? » (oui → `periodicityAnchor=true` ; non → confirmation de sauvegarde sans reset ou abandon) ; ligne d'aide : « Première évaluation de référence. » / « Réévaluation périodique due. » / « Réévaluation non encore due : prochaine échéance dans environ N jour(s). Une réévaluation volontaire reste possible. » [PDF §9 « réévaluation selon périodicité paramétrée »].
- **R5 — Snapshots** : reconstruits après chaque sauvegarde skills (moyenne manager par compétence, groupés projet+date) ; alimentent le radar projet par date [PDF §9 « snapshots reconstitués pour comparer dans le temps »].
- **R6 — Jalons onboarding** : items `required` non nuls ⇒ jalon complet ; statut jalon = `validated` (critères passés) / `failed` (complet mais non passé) / `in_progress` (requis en attente) ; règle par type : boolean/decision → vrai ; threshold/skill/module → valeur ≥ cible ; **J5** : décision du manager — oui ⇒ parcours terminé (si jalon validé) ; non ⇒ parcours reste en cours + `missingElements` + `actionPlan` + `nextAssessmentDate` obligatoires (toast d'erreur sinon) + affichage du suivi ; journal à chaque sauvegarde [PDF §10.3 ; « Les règles exactes d'échéance et les critères de validation sont à confirmer dans le paramétrage métier » — points ouverts PDF §18, arbitrage §7 Q8].
- **R7 — Dashboards & comptage** : ESN compte par affectation (§5.2.2) ; Cabinet dérive ses couples consultant×parcours des données réelles ; consultants/projets désactivés exclus ; KPI dérivés « sans valeurs fictives codées en dur » [PDF §14].
- **R8 — Rapports** : statuts dérivés (§5.2.13) ; aucune donnée seedée.
- **R9 — Import/Export** : formats versionnés et compatibles entre versions [PDF §13, §16, §18] ; import validé ou rejeté avec retour utilisateur.
- **R10 — Données transverses** : cohérence des dates + alertes ; actifs vs inactifs distingués partout [PDF §14] ; suppression avec politique formalisée (Q8).

## 5.6 Écarts et contradictions entre les deux documents

1. **Valeurs d'exemple codées en dur (Cabinet)** : la maquette affiche « 85 % » et « 28h » par défaut dans le markup avant toute donnée, alors que le PDF §14 exige des KPI « dérivés des données sans valeurs fictives codées en dur ». → Rebuild : calculs réels + états vides explicites.
2. **Manager sur modèle « unifié V2 »** : la vue Manager consomme un schéma V2 (champs `c.Agence`/`c.Profil`, jalons [15,30,60]) incompatible avec le modèle V1 du reste de l'app ; le PDF §11 la décrit sur les données standard. → Rebuild : recalcule sur le modèle unifié KSM.
3. **Page Analytics** : placeholder statique masqué (valeurs figées), absente du PDF. → Hors périmètre V1 (arbitrage §7 Q8).
4. **Suppression consultant** : cascade évaluations uniquement (affectations/parcours/évaluations skills orphelins) ; le PDF §7/§18 demande une politique formalisée. → Arbitrage §7 Q8 (défaut : cascade complète confirmée, blocage si affectations actives).
5. **Double modèle de cibles** : `skillTargets[]` (legacy mono-profil) coexiste avec `skillTargetsByProfile` (par profil) ; le PDF §9 décrit un seul modèle « compétences cibles par projet/profil ». → Consolidation sur le modèle par (projet, profil).
6. **Durée de formation cachée** : `formations.duree` (défaut 20 h) n'est pas saisissable mais alimente « Temps Moyen de Formation » ; ni le HTML ni le PDF ne définissent la saisie. → Arbitrage §7 Q8 (défaut : champ visible optionnel).
7. **« Profil détecté » vs filtre projet** : l'évaluation skills force le profil = grade du consultant et n'offre que les projets avec affectation active ; le PDF §9 dit « choisir collaborateur/projet/profil/contexte ». → Cohérent en pratique ; contrainte documentée telle quelle.
8. **Définitions KPI ESN ouvertes** : « client actif », « Centres de services », comptage par Delivery vs personnes uniques, traitement des affectations multiples [PDF §18] — la maquette compte les référentiels et applique la règle par affectation. → Arbitrage §7 Q8 (défaut : conserver la règle validée PDF §4.3 + catégorie « Non renseigné » affichée).
9. **Périodicités en jours** : la maquette fixe 30/91/182/365 (+ custom) ; le PDF parle de « cycles paramétrés » sans valeurs. → Défaut : conserver les valeurs maquette.
10. **Statut consultant dérivé** : STATUS dérivé des couples parcours ; le PDF §7 parle de « statuts compétences et onboarding par projet ». → Cohérent ; à expliciter dans la fiche (détail par projet).
11. **KPI « Documentation » et « Réversibilité » du Manager** : présents dans le HTML (héritage V2, seuil 70 pour la réversibilité) mais **absents de la spec PDF** (§11 ne cite que l'onboarding). → Arbitrage §7 Q8 (défaut : réversibilité conservée avec formule documentée, Documentation retirée).
12. **Nom de backup historique** : `ecoskills-backup-*` (nom EcoSkills) vs produit « KSM Pro ». → Rebranding §7 Q5.
13. **Évaluation J2 double voie** : la page d'évaluation accepte à la fois les parcours « formation » (J2 = notes de modules) et les parcours individuels J1–J5 ; le PDF §10 décrit les deux niveaux sans trancher la cohabitation. → Défaut : conserver les deux (formations = modules + J2 ; parcours individuels = J1–J5), comme la maquette ; consolidation future possible.
14. **Périmètre d'export** : le HTML exporte les consultants en CSV + le JSON de backup ; le PDF §12 mentionne l'export des rapports sans préciser le format. → Arbitrage §7 Q8 (défaut : CSV partout).

---

# 6. Découpage projet : épics → features → user stories

**Conventions de cette section.** Chaque épic porte une mission courte ; chaque feature un périmètre ; chaque user story (US) un titre, une description opérationnelle, un **« Prêt quand »** (DoR adjacente à l'acceptation, comme demandé au brief : « maquettes référencées, critères d'acceptation rédigés, dépendances levées… ») et une **traçabilité** vers ses sources : `[HTML …]` écran/modale/fonction de la maquette, `[PDF §N]` section de la spécification, `[REF MagicCV …]` élément du code de référence, `[Rapport §N]` section du présent rapport. Les dépendances sont décrites **en prose** uniquement (aucune création de work items ni de DAG — la validation du capitaine précède, §7). Les décisions capitales (Q1–Q9) conditionnent explicitement les épics concernés.

**Vision de séquencement.** E1 (fondations) → E2 (référentiels) → E3/E4 (projets, collaborateurs, affectations) → E5 (évaluations skills) → E6/E7 (onboarding complet) → E8 (dashboards) → E9 (rapports) → E10 (import/export & migration). RGAA (T) et documentation sont transverses de bout en bout.

## E1 — Fondations techniques et socle

**Mission.** Livrer le squelette KSM (monorepo .NET + Aspire, BFF, webApp React) conforme MagicCV, avec CI/CD, authentification SSO, rôles, persistance PostgreSQL et coque applicative design-system opérationnels **avant** toute feature métier.

### F1.1 Squelette solution et conventions
- **US 1.1.1 — Initialiser la solution technique KSM.** Créer l'arborescence §2.2 (Aspire AppHost + ServiceDefaults, Gateway BFF, BuildingBlocks, Tools/Migrations, un service vierge, Ui/webApp, tests miroir), `global.json`/`Directory.Build.props`/`Directory.Packages.props` (CPM), `mise.toml`, `verify.ps1`, Dockerfile multi-stage. *Prêt quand :* arborescence validée, `pwsh ./scripts/verify.ps1` vert, conventions codées (interdits `.csproj`, C# 14, TimeProvider…). *Trace :* `[REF MagicCV AGENTS.md/Directory.*]` `[Rapport §2.2]`.
- **US 1.1.2 — Rédiger AGENTS.md, PRODUCT.md et conventions Git KSM.** Contexte produit (sources HTML/PDF, lien Eureka/MagicCV), stack, architecture, tests, anti-patterns, commandes, `.gitmessage`, branches `<type>/<ticket>-<slug>`, MR draft → `dev`. *Prêt quand :* documents revus par le capitaine. *Trace :* `[REF MagicCV AGENTS.md/CONTRIBUTING.md/.gitmessage]` `[Rapport §2.3]`.
- **US 1.1.3 — Mettre en place la CI/CD KSM.** `.gitlab-ci.yml` + includes (stages verify/publish/security-images/propose, jobs `mise-project-tests@2`, gitleaks + Trivy SCA/IaC + container scanning, publication ACR OIDC fédéré, propositions GitOps). *Prêt quand :* pipeline vert sur une MR de test, images publiées sous `projects/ksm/`, SonarQube `ksm` provisionné (Q7). *Trace :* `[REF MagicCV .gitlab-ci.yml + .gitlab/ci/*]` `[Rapport §2.4]` `[Décision Q7]`.

### F1.2 Authentification, session et rôles *(conditionnée par Q1/Q2)*
- **US 1.2.1 — Provisionner les app registrations Entra KSM.** `KSM – BFF` (client web confidentiel) + `KSM – API` (ressource, scope `access_as_user`) ; appsettings (instance, client ids, scopes) sans secret committé. *Prêt quand :* flux login/callback en local validé. *Trace :* `[Rapport §2.5]` `[Décision Q1]`.
- **US 1.2.2 — Brancher le BFF de session.** Cookie `__Host-…`, IdleTimeout 1 h / MaxLifetime 8 h, middleware `X-CSRF: 1`, endpoints `/api/auth/sso/*`, `/api/auth/session`, `/api/auth/logout`, rate-limit login, cache de tokens serveur (PostgreSQL + Data Protection). *Prêt quand :* session + déconnexion testés, aucun token côté navigateur. *Trace :* `[Rapport §2.5/§2.6]` `[REF MagicCV docs/technical/authentication.md]`.
- **US 1.2.3 — Intégrer Identity et les rôles KSM.** Comptes (provider/tenant/object id), `GET /api/me`, catalogue de permissions `ksm.<area>.<resource>.<action>` (constantes), rôles intégrés Administrateur / Manager / Consultant, règles groupes Entra → rôles réappliquées à chaque sign-in, vérification `.RequirePermission(...)` fail-closed. *Prêt quand :* un utilisateur sans rôle est bloqué (403), les 3 rôles couvrent le périmètre des écrans. *Trace :* `[Rapport §2.5]` `[REF MagicCV docs/technical/authorization.md]` `[Décision Q2]`.
- **US 1.2.4 — Garde de session côté SPA.** Route layout sans chemin `RequireSession` protège tout sauf `/login`, re-vérification sur focus/reconnexion, 401 ⇒ purge localStorage + redirection `/login?error=session_expired`, garde de travail non sauvegardé. *Prêt quand :* scénario d'expiration testé. *Trace :* `[Rapport §2.5]` `[REF MagicCV auth §2]`.

### F1.3 Persistance et migrations *(conditionnée par Q3)*
- **US 1.3.1 — Provisionner PostgreSQL et le job de migrations.** Bases Aspire (dev), contexts EF par service (abstractions dans `Application`, provider Npgsql dans `Infrastructure`), un seul job `Ksm.Migrations` composant les Infrastructure, migrations EF jamais éditées à la main. *Prêt quand :* `migrations` s'applique depuis zéro sur une base vide, pipeline vert. *Trace :* `[Rapport §2.2]` `[REF MagicCV AGENTS.md §Persistence]` `[Décision Q3]`.

### F1.4 Qualité et observabilité
- **US 1.4.1 — Socle qualité.** TestKit (`[UnitTest]`/`[IntegrationTest]`), couverture 70 % par projet de test (MR bloquante), ArchUnitNET (règles de dépendances), ESLint type-aware + Stylelint + Prettier + check-file, Vitest + Testing Library. *Prêt quand :* `verify.ps1` et les 3 jobs verify vert sur le squelette. *Trace :* `[Rapport §2.1/§2.3]` `[REF MagicCV AGENTS.md §Tests]`.
- **US 1.4.2 — Observabilité.** Serilog console (ServiceDefaults), corrélation id, health checks, Grafana Faro côté SPA. *Prêt quand :* logs corrélés + RUM reçu. *Trace :* `[Rapport §2.1]` `[REF MagicCV ServiceDefaults/docs browser-rum.md]`.

### F1.5 Coque applicative et design system *(conditionnée par Q5)*
- **US 1.5.1 — Porter tokens et coque Blueprint.** `tokens.css`/`theme.css`/`fonts.css`, composants UI de base (boutons, pills, cards, dialogs, champs, tables, tooltip), navigation 3 sections (Tableau de Bord / ACTIVITES / Administration), header navy + wordmark KSM, toasts, schéma sombre, icônes Lucide. *Prêt quand :* coque conforme DESIGN.md, dark mode actif, tests axe verts. *Trace :* `[Rapport §4.1–4.5]` `[HTML lignes 251–271]` `[Décision Q5]`.
- **US 1.5.2 — Bibliothèque graphique accessible.** `RadarChart`, `DonutChart`, `StackedProgressBar`, `LineChartSkills`, `ModuleBars` en SVG + tableau de données équivalent + tests axe. *Prêt quand :* chaque chart passe axe et rend une alternative tabulaire. *Trace :* `[Rapport §3.3/§4.4]` `[HTML drawRadar/drawSkillsHistoryChart/esn pies]`.

## E2 — Référentiels et back-office

**Mission.** Administrer les listes de référence (Agences, Profils, Clients, Delivery, Périodicités) qui alimentent tous les écrans et affectations.

- **US 2.1.1 — API CRUD des 5 référentiels.** Validation nom 2–60 caractères, unicité normalisée, périodicités pré-remplies (Mensuel/Trimestriel/Semestriel/Annuel). *Prêt quand :* règles R1 testées (unit + intégration). *Trace :* `[HTML p.backoffice]` `[PDF §5]` `[Rapport R1]`.
- **US 2.2.1 — Écran Back-office des référentiels.** 5 listes chips CRUD avec toasts d'erreur/succès, états vides, suppression avec confirmation. *Prêt quand :* CRUD complet au clavier + axe vert. *Trace :* `[HTML p.backoffice]` `[PDF §5]`.
- **US 2.3.1 — Exposition aux formulaires.** Sélecteurs Client/Delivery/Périodicité/Agence (projets) et Profil/Agence (consultants) alimentés par les référentiels, jamais codés en dur. *Prêt quand :* toutes les listes dérivent du back-office. *Trace :* `[HTML p.newProject/p.newConsultant]` `[PDF §14]`.

## E3 — Projets et compétences cibles

**Mission.** Gérer le portefeuille de projets, leurs profils et la matrice de compétences cibles par profil avec criticité — le cœur du référentiel de compétences.

- **US 3.1.1 — Créer un projet.** Tous les champs §5.2.5, cases profils du référentiel, périodicité défaut Mensuel, dates de démarrage/fin, création + sync des templates onboarding par profil. *Prêt quand :* validation (nom requis) + sync R2 testées. *Trace :* `[HTML p.newProject, saveProjectUnified]` `[PDF §6]`.
- **US 3.1.2 — Modifier un projet.** Mêmes champs ; sync conservatrice (config jalons jamais écrasée) ; profil retiré ⇒ template désactivé ; parcours existants intacts. *Prêt quand :* scénario « profil retiré puis ré-ajouté » ne perd aucune configuration. *Trace :* `[HTML p.editProject, __syncOnboardingTemplatesForProject]` `[Rapport R2]`.
- **US 3.1.3 — Désactiver/réactiver un projet.** Toggle `active` : projet désactivé exclu des évaluations, affectations et dashboards, réactivation sans perte. *Prêt quand :* exclusions vérifiées sur les 3 dashboards. *Trace :* `[HTML p.projects]` `[PDF §6 « états »]`.
- **US 3.2.1 — Définir la matrice de compétences d'un profil.** Modale par profil : CRUD (Compétence, Cible 1–5 défaut 3, Criticité À définir/Faible/Modérée/Élevée/Bloquante), import depuis un autre projet (copie sans mutation croisée), édition/suppression. *Prêt quand :* import sans doublon + J4 auto-généré reflète la criticité (test R6). *Trace :* `[HTML projectSkillsModal]` `[PDF §9]`.
- **US 3.2.2 — Ajouter une compétence cible depuis les détails projet.** Forme inline (Compétence*, Cible* pas 0.5). *Prêt quand :* cohérence avec la matrice par profil. *Trace :* `[HTML projectDetailsModal]` `[PDF §9]`.
- **US 3.3.1 — Liste des projets.** Table Nom/Delivery/Agence/Status/Profils + recherche + actions Détails/Modifier/Désactiver. *Prêt quand :* recherche + actions au clavier. *Trace :* `[HTML p.projects]`.
- **US 3.3.2 — Détails projet.** Filtres Profil/Analyse, matrice cible vs moyenne équipe (statut), radar par date de snapshot, historique des évaluations par consultant. *Prêt quand :* dépend des snapshots (US 5.3.1) — critères rédigés une fois la matrice existante. *Trace :* `[HTML projectDetailsModal/p.projectDetails]` `[PDF §6/§9]`.

## E4 — Collaborateurs et affectations

**Mission.** Gérer les consultants et les affectations projet — le point de déclenchement des parcours d'onboarding.

- **US 4.1.1 — Créer/modifier un consultant.** Champs §5.2.9/5.2.10, profil et agence issus du référentiel, bloc lecture seule « Projets Affectés », parcours dérivés des affectations (jamais cochés à la main). *Prêt quand :* sync parcours testée. *Trace :* `[HTML p.newConsultant/p.editConsultant, syncConsultantParcoursFromAssignments]` `[PDF §7]`.
- **US 4.1.2 — Désactiver/réactiver un consultant.** Ligne grisée « — Désactivé », exclus des dashboards/rapports/évaluations, réactivation complète. *Prêt quand :* exclusions vérifiées partout. *Trace :* `[HTML p.consultants]` `[PDF §7]`.
- **US 4.1.3 — Politique de suppression.** *(Décision Q8.)* Défaut proposé : confirmation explicite listant les données liées ; blocage tant qu'une affectation est active ; cascade tracée (évaluations, affectations, parcours, évaluations skills). *Prêt quand :* décision Q8 rendue + tests de cascade. *Trace :* `[Rapport §5.6-4]` `[PDF §7/§18]`.
- **US 4.1.4 — Export CSV de la liste.** Export des colonnes affichées. *Prêt quand :* fichier conforme, accents corrects. *Trace :* `[HTML p.consultants Exporter]`.
- **US 4.2.1 — Liste des consultants.** Table Consultant/Agence/Profil/Projets/STATUS + recherche + statuts dérivés par parcours. *Prêt quand :* statuts cohérents avec les données. *Trace :* `[HTML p.consultants]` `[PDF §7]`.
- **US 4.3.1 — Picker d'affectation.** Candidats = projets actifs dont les profils incluent le grade (insensible à la casse), sans affectation active ; badges d'équipe présente ; badge « Déjà affecté ». *Prêt quand :* filtrage exact testé. *Trace :* `[HTML consultantAssignmentPickerModal]` `[PDF §8]`.
- **US 4.3.2 — Créer une affectation.** Date d'entrée (défaut aujourd'hui, ≥ start projet, toast d'erreur sinon), unicité de l'affectation active par (projet, consultant), équipe affichée, **création du parcours individuel** + toast dédié. *Prêt quand :* les 3 règles R3 testées + parcours créé. *Trace :* `[HTML projectAffectationModal, saveProjectAffectation]` `[PDF §8/§10]`.
- **US 4.3.3 — Modifier une affectation.** Date d'entrée modifiable **seulement si le parcours est vierge** (tous jalons pending) ; rebuild des jalons + journal. *Prêt quand :* refus propre si jalons engagés. *Trace :* `[Rapport R3]` `[HTML onboardingHistory]` `[PDF §8]`.
- **US 4.3.4 — Sortie d'affectation.** Date de fin ⇒ affectation terminée (`active=false`) ; l'équipe et les compteurs ESN se recalculent. *Prêt quand :* comptages à jour. *Trace :* `[Rapport R3/§5.2.2]` `[PDF §8 « fin/sortie, actives vs terminées »]`.
- **US 4.3.5 — Sync des parcours dérivés sur les fiches.** Toute modification d'affectation se reflète dans « Projets Affectés » et les parcours listés. *Prêt quand :* cohérence après chaque opération R3. *Trace :* `[Rapport R3]` `[PDF §8 « sync parcours/onboarding »]`.

## E5 — Évaluations Skills et périodicité

**Mission.** Évaluer les consultants sur les compétences cibles (auto + manager), gérer les plans de progression, les snapshots et les cycles de réévaluation périodique.

- **US 5.1.1 — Démarrer une évaluation Skills.** Consultant par autocomplete, Projet limité aux affectations actives, Profil détecté readonly (= grade), date défaut aujourd'hui, confirmation de réévaluation si une évaluation active existe. *Prêt quand :* filtrage des projets correct. *Trace :* `[HTML p.evaluation, skillsReevaluationStartModal]` `[PDF §9]`.
- **US 5.1.2 — Saisir les notes.** Auto-évaluation + Note Manager (0–5, pas 0.1) + commentaire par compétence ; synthèse en attente/prête ; « 📐 Note moyenne retenue ». *Prêt quand :* validation des bornes + synthèse correctes. *Trace :* `[HTML p.evaluation]` `[PDF §9]`.
- **US 5.1.3 — Plans de progression obligatoires.** Pour chaque compétence manager < cible : Action + Type (Formation/Mentoring/Pratique projet) + Échéance requis ; badge « Plan de progression requis » ; blocage de la sauvegarde sinon. *Prêt quand :* règle R4 testée (blocage + acceptation). *Trace :* `[HTML p.evaluation]` `[Rapport R4]`.
- **US 5.1.4 — Enregistrer une évaluation.** Archivage de la dernière évaluation active (consultant, projet, profil), calcul `conclusive`. *Prêt quand :* une nouvelle évaluation archive bien la précédente. *Trace :* `[Rapport R4]` `[HTML skillEvaluations.active]`.
- **US 5.2.1 — Ancres de périodicité.** Jours par projet (30/91/182/365 + custom), ligne d'aide (première référence / due / non due + N jours), confirmation « nouvelle référence de périodicité ? » quand conclusive et non due. *Prêt quand :* les 3 états d'aide + confirmations testés. *Trace :* `[Rapport R4]` `[PDF §9]`.
- **US 5.2.2 — Modale de réévaluation.** Confirmation avant de démarrer alors qu'une évaluation active existe. *Prêt quand :* flux complet réévaluation testé. *Trace :* `[HTML skillsReevaluationStartModal]`.
- **US 5.3.1 — Snapshots par projet + date.** Reconstruction après chaque sauvegarde (moyenne manager par compétence), alimentation du radar projet par date. *Prêt quand :* snapshots stables après N sauvegardes. *Trace :* `[Rapport R5, rebuildSkillSnapshots]` `[PDF §9]`.
- **US 5.3.2 — Historique graphique par compétence.** Line chart multi-séries (≤12 couleurs tokens) dans la fiche consultant, distinction même-jour par heure de création. *Prêt quand :* légende + alternative tabulaire. *Trace :* `[HTML detailsModal Skills/Graphique, drawSkillsHistoryChart]` `[PDF §9 « historique graphique »]`.

## E6 — Onboarding : modèles de parcours

**Mission.** Paramétrer les parcours de formation (modules) et les jalons J1–J5 par projet + profil — les templates qui seront instanciés à chaque affectation.

- **US 6.1.1 — Créer un parcours.** Projet*, profils multi-sélection (profils du projet), nom auto « Projet — Profil », modules (Nom + Note cible 1–5, défaut 3), import d'un parcours existant du même profil sans doublon. *Prêt quand :* import sans doublon testé. *Trace :* `[HTML p.formations, formationModal]` `[PDF §10]`.
- **US 6.1.2 — Supprimer un parcours.** Confirmation ; retrait des parcours listés sur les fiches consultants. *Prêt quand :* retrait propre. *Trace :* `[HTML p.formations]`.
- **US 6.2.1 — Configurer les jalons J1–J5.** Éditeur par (Projet, Profil) : libellés, échéances J+0..365, éléments manuels J1/J3/J5 (label, type Oui/Non ou Seuil chiffré avec cible, Obligatoire), note J5 sur le suivi non opérationnel, version++ à la sauvegarde. *Prêt quand :* édition complète + version incrémentée. *Trace :* `[HTML p.formations éditeur jalons]` `[PDF §10.3]`.
- **US 6.2.2 — Génération automatique J2 et J4.** J2 = éléments depuis les modules et notes cibles ; J4 = éléments depuis les compétences de criticité Élevée/Bloquante. *Prêt quand :* régénération à chaque modification de modules/compétences cibles. *Trace :* `[HTML p.formations notes J2/J4]` `[Rapport R6]`.
- **US 6.3.1 — Synchronisation des templates à la sauvegarde projet.** Création/refresh (sourceModules, criticalSkills, version) sans écraser la config des jalons ; profil retiré ⇒ template désactivé. *Prêt quand :* test « éditer jalons puis resauvegarder le projet ne perd rien ». *Trace :* `[Rapport R2/§5.2.5]`.

## E7 — Onboarding : suivi individuel et jalons

**Mission.** Dérouler le parcours individuel de chaque consultant affecté : création depuis l'affectation, évaluation des jalons J1–J5, permis d'opérer J5, suivi non opérationnel.

- **US 7.1.1 — Créer le parcours individuel à l'affectation.** Snapshot du template, jalons clonés avec dueDate = entrée + deadlineDays. *Prêt quand :* parcours complet créé et visible sur la fiche. *Trace :* `[Rapport R3]` `[PDF §10 « suivi individuel créé/synchronisé depuis l'affectation »]`.
- **US 7.1.2 — Backfill des parcours manquants.** À la migration/chaleur initiale, créer les parcours manquants pour les affectations existantes. *Prêt quand :* aucune affectation active sans parcours. *Trace :* `[HTML __backfillOnboardingJourneys]`.
- **US 7.2.1 — Évaluer un jalon J1–J5.** Contrôles par type d'item (Oui/Non ; « Résultat (cible: N) » ; note /5), commentaire/preuve, synthèse (EN ATTENTE / PRÊT / À REPRENDRE + compteurs), statuts jalon validated/failed/in_progress. *Prêt quand :* les 3 statuts + règles par type testées. *Trace :* `[HTML p.evaluation jalons]` `[Rapport R6]`.
- **US 7.2.2 — J5 : permis d'opérer.** Décision manager : oui ⇒ parcours terminé (si jalon validé) ; non ⇒ parcours reste en cours + Éléments manquants + Plan d'action + Date de réévaluation obligatoires (erreur sinon) + « Le refus ne clôture pas le parcours ». *Prêt quand :* les 2 branches testées + suivi ré-évaluable. *Trace :* `[HTML p.evaluation J5]` `[Rapport R6]`.
- **US 7.2.3 — Journal d'événements onboarding.** milestone_evaluated, changement de date d'affectation, création de parcours… consultable. *Prêt quand :* chaque action R3/R6 journalisée. *Trace :* `[HTML onboardingHistory]` `[PDF §10 « historique jalons + évaluations »]`.
- **US 7.3.1 — Détail du jalon dans la fiche consultant.** Statut, dates, décision J5, table des critères (J2 modules / J4 compétences critiques / autres), carte de suivi non opérationnel, radar, « tentative N ». *Prêt quand :* parité avec `detailsModal` vérifiée écran par écran. *Trace :* `[HTML detailsModal Onboarding]`.

## E8 — Dashboards (Cabinet, ESN, Manager)

**Mission.** Fournir les trois vues de pilotage, calculées intégralement depuis le modèle unifié KSM (aucune valeur seedée, aucune dépendance au schéma V2).

- **US 8.1.1 — Cabinet : pills et progressions.** 4 stat pills + 4 barres empilées (par Profil/Agence/Activité/Globale ; Validé/Non validé/Non évalué par couple consultant×parcours). *Prêt quand :* compteurs = données réelles ; état vide explicite. *Trace :* `[HTML p.dashboard]` `[PDF §3]`.
- **US 8.1.2 — Cabinet : KPI de synthèse.** Taux de réussite global (seuils couleur <50 %/≤80 %) + note moyenne, temps moyen de formation (champ `duree` visible — écart 5.6-6, Q8), Référents (règle de départage). *Prêt quand :* calculs vérifiés sur jeu de test. *Trace :* `[HTML p.dashboard]` `[PDF §3]` `[Écart 5.6-1]`.
- **US 8.1.3 — Cabinet : activité récente.** Flux des actions (projets, affectations, évaluations, imports). *Prêt quand :* journal alimenté par les opérations réelles. *Trace :* `[HTML p.dashboard, updateRecentActivity]`.
- **US 8.2.1 — ESN : 4 KPI cliquables + détail.** Clients actifs / Projets actifs / Collaborateurs / Centres de services, chaque KPI ouvre la liste de sa population. *Prêt quand :* définitions Q8 appliquées. *Trace :* `[HTML p.esn, esnDetailModal]` `[PDF §4]`.
- **US 8.2.2 — ESN : 3 donuts.** Effectifs par profil / centres de services / type de Delivery, **comptage par affectation** (règle PDF §4.3 validée), catégorie « Non renseigné » affichée (Q8). *Prêt quand :* comptages conformes à l'exemple PDF (2+5=7). *Trace :* `[HTML p.esn]` `[PDF §4.3/§18]` `[Q8]`.
- **US 8.3.1 — Manager : KPI Onboarding.** % onboardés, alerte retard de jalon, table top 10 (jalon, progression, manquants). *Prêt quand :* alertes correctes sur jeu de test. *Trace :* `[HTML p.manager]` `[PDF §11]`.
- **US 8.3.2 — Manager : KPI Compétences.** Couverture des compétences critiques, seuils 🟢/🟠/🔴 configurables, alerte « Top compétence fragile ». *Prêt quand :* seuils configurés + alerte correcte. *Trace :* `[HTML p.manager]` `[PDF §11]`.
- **US 8.3.3 — Manager : KPI Réversibilité.** *(Décision Q8 — absent du PDF.)* Défaut proposé : conservé avec formule documentée (score moyen /100 par projet, seuil 70). *Prêt quand :* formule validée par le métier. *Trace :* `[HTML p.manager]` `[Écart 5.6-13]`.
- **US 8.3.4 — Recalcul sur le modèle unifié KSM.** La vue Manager ne dépend plus du JSON V2 : KPI recalculés depuis les données de l'application. *Prêt quand :* aucun import préalable requis. *Trace :* `[Écart 5.6-2]` `[PDF §11]`.

## E9 — Rapports

**Mission.** Générer les 4 rapports Onboarding/Skills avec filtres dynamiques et export.

- **US 9.1.1 — Sélecteur de rapport.** Périmètre (Onboarding/Skills), type (Top 5/10, Radar, Analyse par Modules, Rapports Libres), filtres dynamiques (Projet, Profil, Top N, Agence, Statut), bouton Lancer, états vides. *Prêt quand :* filtres corrects pour les 4 types. *Trace :* `[HTML p.rapports]` `[PDF §12]`.
- **US 9.1.2 — Top 5/10.** Classement par score moyen desc (Rang/Consultant/Agence/Grade/Score). *Prêt quand :* tri exact. *Trace :* `[HTML p.rapports]` `[PDF §12]`.
- **US 9.1.3 — Radar de compétences.** Moyenne par module/compétence vs cibles, filtre agence. *Prêt quand :* cohérence avec les radars de détail. *Trace :* `[HTML p.rapports]` `[PDF §12]`.
- **US 9.1.4 — Analyse par modules.** % Validé vs % Non validé par module + badges. *Prêt quand :* pourcentages corrects. *Trace :* `[HTML p.rapports]` `[PDF §12]`.
- **US 9.1.5 — Rapports libres.** Liste filtrée par statut + agence. *Prêt quand :* statuts dérivés cohérents (R8). *Trace :* `[HTML p.rapports]` `[PDF §12]`.
- **US 9.2.1 — Export des rapports.** *(Décision Q8 sur le format.)* Défaut proposé : CSV (aligné avec l'export consultants), PDF si le capitaine le souhaite. *Prêt quand :* export conforme + accents. *Trace :* `[PDF §12 « lancement + export »]` `[Q8]`.

## E10 — Import/Export et migration des données

**Mission.** Garantir la préservation des données : export/import JSON versionné (héritage de l'application autonome) et migration initiale des données historiques vers PostgreSQL.

- **US 10.1.1 — Export JSON versionné.** Toutes les collections métier dans un fichier `ksm-backup-…json` (schéma versionné, métadonnées d'export). *Prêt quand :* export ré-importable à l'identique. *Trace :* `[HTML p.backoffice]` `[PDF §13/§16]`.
- **US 10.1.2 — Import JSON validé.** Contrôle schéma + version, rejet explicite avec retour utilisateur, statuts d'opération, compatibilité entre versions. *Prêt quand :* un fichier corrompu est rejeté proprement, un fichier V-N importé. *Trace :* `[HTML p.backoffice]` `[PDF §13/§18]`.
- **US 10.2.1 — Outil de migration one-shot HTML → PostgreSQL.** Import des backups existants (format unified 2.1 / ksm-backup 4.0) vers la base : référentiels, projets, consultants, affectations, évaluations, templates, parcours. *Prêt quand :* jeu de données réel migré et vérifié par comptages. *Trace :* `[Rapport §5.4]` `[Décision Q3]` `[PDF §13]`.

## Transverse T — Conformité RGAA et documentation

- **US T.1 — Tests axe bloquants par page.** Chaque page livrée embarque ses tests axe (vitest-axe) dans la MR. *Prêt quand :* pipeline a11y vert. *Trace :* `[Rapport §3.2]`.
- **US T.2 — Checklist RGAA par composant.** La checklist §3.3 est appliquée à chaque composant créé et cochée en MR. *Trace :* `[Rapport §3.3/§3.4]`.
- **US T.3 — Recette clavier + lecteur d'écran par épic.** Scénarios PDF §17 passés au clavier seul et au lecteur d'écran à la fin de chaque épic. *Trace :* `[Rapport §3.4]` `[PDF §17]`.
- **US T.4 — Audit RGAA final V1.** Grille 106 critères, taux de conformité, corrections tracées, déclaration d'accessibilité le cas échéant. *Prêt quand :* toutes les épics livrées. *Trace :* `[Rapport §3.4]`.

## Dépendances entre épics/features (prose — pas de DAG)

**Chaîne technique.** E1 précède tout : la coque (F1.5) est requise par chaque écran, l'authentification/rôles (F1.2) par chaque API, la persistance (F1.3) par chaque service, la CI (F1.1.3) par chaque MR. E1 est lui-même **conditionné par les décisions Q1–Q4 et Q7** (SSO, Identity/rôles, découpage services, provisioning) et F1.5 par **Q5** (branding/design system) — aucune US de E1 n'est démarée avant que ces décisions soient rendues (ou validées par défaut).

**Chaîne de référentiels.** E2 alimente directement E3 (les champs Client/Delivery/Périodicité/Agence des fiches projet dérivent du back-office) et E4 (Profil/Agence des consultants), ainsi que les compteurs de E8 (Agences, Centres de services). Sans E2, aucune fiche n'est saisissable : E2 démarre dès la coque prête.

**Chaîne projets/collaborateurs.** E3 et E4 se construisent après E2 ; E3 précède E5 (les évaluations skills exigent des compétences cibles) et E6 (les parcours sont rattachés à un projet et à ses profils). E4 dépend de E3 pour les affectations (un candidat = projet actif dont le profil inclut le grade) et déclenche E7 (l'affectation crée le parcours individuel) : la feature F4.3 « Affectations » est le **pivot** entre la partie référentiel/projet et tout le monde onboarding.

**Chaîne évaluations.** E5 exige E3 (matrices cibles) et E4 (contexte consultant + affectation active) ainsi que E2 (périodicités). E6 exige E3 (profils + compétences cibles pour la génération J4) ; E7 exige E6 (templates) et E4 (affectation déclenchante). Les détails projet « radar par snapshot » (US 3.3.2) et les historiques graphiques (US 5.3.2) dépendent des snapshots de E5 — ils se livrent avec E5, pas avant.

**Chaîne pilotage.** E8 nécessite les données de E4 (effectifs, affectations), E5 (taux, couverture compétences) et E7 (retards de jalon, onboarding) ; E9 nécessite E5 et E7 (données d'évaluation). C'est pourquoi dashboards et rapports arrivent en fin de séquence, même si leur construction peut commencer en parallèle dès que les données sous-jacentes existent. E10 ferme la marche : export/import après stabilisation du modèle (E2–E7), migration one-shot en dernier, sur un jeu de données réel.

**Transverse.** T (RGAA) court de bout en bout : les US T.1/T.2 s'appliquent à chaque MR de E1 à E9, T.3 clôture chaque épic, T.4 clôture la V1. La documentation (`AGENTS.md`, `docs/technical/`) évolue avec chaque épic, comme chez MagicCV.

**Gates de décision.** Q1–Q4/Q7 → E1 ; Q5 → F1.5 (et le format de backup, US 10.1.1) ; Q8 → US 4.1.3 (suppression), 8.2.1/8.2.2 (définitions ESN), 8.3.3 (réversibilité), 9.2.1 (format d'export) et l'arbitrage « Non renseigné » ; Q6 → US 1.5.2 (technique des charts) ; Q9 → le contenu de la section Git/MCP d'AGENTS.md (US 1.1.2).

---

# 7. Questions ouvertes pour le capitaine (9 décisions)

Chaque question porte un **défaut proposé** : si le capitaine répond « ok défauts », le plan est directement exécutable et les épics peuvent être découpés en work items.

## Q1 — Authentification SSO : l'ajouter alors que la spec ne la prévoit pas ?

La spec PDF §1 est explicite : la version examinée n'a **ni authentification ni permissions** (« Les fonctions sont accessibles depuis l'interface locale »). L'architecture web cible (pattern MagicCV) impose OIDC Entra + session BFF. C'est la plus grosse évolution structurelle du plan.
**Défaut proposé :** OUI — SSO Entra ID via le BFF (§2.5), `dev-login` pour le développement local, rôles KSM appliqués à chaque endpoint. *Alternative :* lancer sans auth (déconseillé : les garde-fous seraient à re-coudre après coup sur toute la surface d'API).

## Q2 — Identity : service mutualisé de MagicCV ou copie KSM ?

**Défaut proposé :** réutiliser le service **Identity de MagicCV** (les comptes sont génériques : provider/tenant/object id, déjà synchronisés Entra) et y créer les **rôles KSM** — Administrateur, Manager, Consultant — avec un catalogue de permissions `ksm.*` séparé du catalogue `magiccv.*`. *Alternative :* copie `Ksm.Identity` autonome (isolation totale, mais duplication d'exploitation et de provisioning). Si mutualisation : les groupes Entra → rôles KSM sont configurés dans l'admin de l'Identity partagée.

## Q3 — Persistance : PostgreSQL + migration des données existantes ?

**Défaut proposé :** PostgreSQL + EF Core (imposé par l'architecture cible §2.2) ; l'export/import JSON reste un **backup utilisateur** versionné (E10.1) ; un outil de migration one-shot importe les backups HTML existants (unified 2.1 / ksm-backup 4.0) vers la base (US 10.2.1). Les vigilances PDF §13/§16 (pas de sync cloud, pas de multi-utilisateur) deviennent caduques côté stockage et sont remplacées par les sauvegardes plateforme. *Alternative :* aucun stockage serveur — incompatible avec une application web multi-utilisateur, non retenu.

## Q4 — Découpage des services et nombre d'images

**Défaut proposé :** **4 services métier** — Referential, People, Projects (**Skills intégré**), Onboarding — soit **6 images** (bff, referential, people, projects, onboarding, migrations). Raison : données fortement liées, dashboards multi-sources ; moins de services = moins de contrats inter-services au démarrage. *Alternative :* 5 services avec `Ksm.Skills` séparé (7 images) — éclater plus tard si la volumétrie d'évaluations l'exige ; le découpage Domain/Application/Infrastructure/API par service reste identique dans les deux cas.

## Q5 — Branding et design system

**Défaut proposé :** adopter le **Blueprint intégral** (§4) : tokens navy/signal blue, Chillax/Montserrat, icônes Lucide (émoji remplacés), nom commercial « KSM Pro », format de backup renommé `ksm-backup-*`. KSM devient visuellement un produit de la gamme Eureka. Écarts arbitrés par la même décision : champ « durée » de formation visible (écart 5.6-6) ; page Analytics hors périmètre V1 (écart 5.6-3). *Alternative :* conserver l'identité « éco » de la maquette (déconseillé : incohérent avec la gamme et avec DESIGN.md).

## Q6 — Technique graphique (radars, donuts, historiques)

**Défaut proposé :** composants **SVG maison accessibles** (`shared/components/charts/`, §4.4) + tableau de données équivalent — aucune librairie de charts n'est présente chez MagicCV, le contrôle tokens/a11y est total. *Alternative :* librairie légère (type Recharts) si le nombre de graphiques explose — ajout via dépendance contrôlée, jamais de nouvelle teinte hors charte.

## Q7 — Provisioning plateforme (GitOps, SonarQube, Entra)

**Défaut proposé :** créer (par qui ? plateforme Néosoft ou capitaine — à préciser lors de la réponse) : le dépôt GitOps `azure-forges-innovation-gitops-ksm` (même mécanique de propositions auto-merge), le **projet SonarQube `ksm`** + token projet, les **deux app registrations Entra** (KSM – BFF, KSM – API) et les resource groups ACR par image. **Environnement GitOps `dev` facultatif au lancement** : la livraison production-delivery suffit au départ, le chemin dev peut suivre. *Alternative :* tout provisionner d'emblée (coût de setup initial plus élevé).

## Q8 — Arbitrage des écarts constatés entre les deux documents (§5.6)

| Écart | Défaut proposé |
|---|---|
| 5.6-1 Valeurs seedées du Cabinet (85 %/28 h) | Calculs réels + états vides explicites (PDF §14) |
| 5.6-2 Manager sur JSON « unifié V2 » | Recalcul sur le modèle unifié KSM (plus d'import préalable) |
| 5.6-3 Page Analytics placeholder | Hors périmètre V1 (route gardée en réserve) |
| 5.6-4 Suppression consultant | Confirmation listant les données liées + **blocage tant qu'une affectation est active** + cascade tracée |
| 5.6-5 Double modèle de cibles | Consolidation sur les cibles par (projet, profil) |
| 5.6-6 Durée de formation cachée | Champ visible optionnel (défaut 20 h) |
| 5.6-8 Définitions ESN ouvertes | « Client actif » = client référencé par au moins un projet actif ; « Centres de services » = agences du référentiel ; règle de comptage par affectation conservée (PDF §4.3) ; catégorie « Non renseigné » affichée |
| 5.6-9 Durées de périodicité | 30/91/182/365 jours + valeur entière custom (valeurs maquette) |
| 5.6-11 Réversibilité / Documentation (absents du PDF) | Réversibilité **conservée** avec formule documentée (moyenne /100 par projet, seuil 70) ; KPI Documentation **retiré** (source V2 obsolète) |
| 5.6-13 Double voie d'évaluation J2 | Conserver les deux (formations = modules + J2 ; parcours individuels = J1–J5) |
| 5.6-14 Format d'export | CSV partout (rapports + consultants) |

## Q9 — Outil de tickets et conventions de contribution

**Défaut proposé :** **GitLab issues** (le projet vit sur `gitlab.neosoft.fr/p.corteel/ksm`) ; la section « Règles MCP » d'AGENTS.md est réduite à GitLab (MR draft vers `dev`, merge humain). *Alternative :* si le capitaine dote KSM d'un projet **Jira**, reprendre telle quelle la section Jira+GitLab MCP de MagicCV (ticket obligatoire, branche `<type>/<ticket>`, jamais de merge par agent).

---

<!-- raffinement-2026-12-21:begin -->

## 8. Décomposition technique par user story (raffinement du 21/12/2026)

Raffinement **additif** validé par le capitaine : chaque US du §6 reçoit une annexe technique en quatre sous-sections fixes (**API / Database / Backend / Frontend**), minée de l'architecture (§2), du modèle de données (§5.4) et des sources HTML/PDF. Le même contenu est posé en section « ## Décomposition technique » sur chaque issue GitLab (mêmes sources, une seule rédaction).

**Conventions transverses de la décomposition :**

- **Services (Q4)** : Referential, People, Projects (Skills intégré), Onboarding — 4 contexts EF, 6 images (bff, referential, people, projects, onboarding, migrations) ; E11 ajoute la 7e (`mcp`). Identity reste mutualisée MagicCV (Q2) : KSM n'a pas de service Identity.
- **Couches** : `Domain <- Application <- Infrastructure <- API` par service (ArchUnitNET) ; validation FluentValidation ; DTO dans la couche API ; erreurs typées `ksm.<area>.<reason>` (§2.6).
- **Frontières** : les FK ne traversent jamais les contexts EF — toute référence inter-service est un id simple, validé par un **contrat d'API versionné** (ex. Projects valide les ids référentiels via Referential ; l'affectation crée le parcours via Onboarding). Les index uniques partiels portent les règles « une seule ligne active ».
- **Permissions** : catalogue constant `ksm.<area>.<action>` (`read`/`write`/`admin`), vérifié par `.RequirePermission(...)` fail-closed ; rôles intégrés Administrateur / Manager / Consultant (Q2) : Administrateur = tout + back-office/backup ; Manager = lecture globale + écriture évaluations, onboarding, affectations ; Consultant = lecture de son périmètre et des dashboards.
- **Dashboards et rapports** : chaque service expose ses projections CQRS-light (`/api/dashboard/*`, `/api/reports/*`) dans son domaine ; le SPA compose via RTK Query — aucune agrégation BFF (§2.6).
- **Frontend** : `features/<domaine>/{api,pages,components}` ; un `*-api.ts` par feature injecté dans le `baseApi` unique ; tags centralisés (`shared/api/tags.ts`) ; i18next `fr` ; charts `shared/components/charts` (SVG accessibles) ; tests axe bloquants par page (T.1).

### E1 — Fondations techniques et socle

#### US 1.1.1 — Initialiser la solution technique KSM

**API**
- Squelette sans endpoint métier : uniquement `GET /health` (liveness/readiness) et `GET /status` anonymes par service (ServiceDefaults) ; OpenAPI générée et docs committées (`generate-api-docs.ps1 -Check`).

**Database**
- Aucune table. Aspire provisione la ressource PostgreSQL `ksm` (dev) et les noms de connexion par service ; job `Ksm.Migrations` en place (compose les Infrastructure, s'applique au démarrage, zéro migration au départ).

**Backend**
- Arborescence §2.2 : `Aspire` (Ksm.AppHost + Ksm.ServiceDefaults), `BuildingBlocks.{Web,Application}`, `Gateway/Ksm.Bff` (YARP squelette), `Services/{Referential,People,Projects,Onboarding}.{Domain,Application,Infrastructure,API}` (Q4 : Skills intégré à Projects), `Tools/Ksm.Migrations`, `tests/` miroir. `global.json` (10.0.400), `Directory.Build.props` (C# 14, nullable, TreatWarningsAsErrors), `Directory.Packages.props` (CPM : EF Core 10.0.14, Npgsql 10.0.3, Yarp 2.3.0, Serilog 10.0.0, FluentValidation 12.2.0, xUnit v4 4.0.2…), `mise.toml`, `verify.ps1`, Dockerfile multi-stage (targets bff, referential, people, projects, onboarding, migrations).

**Frontend**
- `src/Ui/webApp` : Bun 1.3.14, React 19.2.1 + react-router ^8.3.0, Vite ^8.3.8, TS ~5.9.3, `baseApi` RTK Query vide, `paths.ts`, i18next `fr`, ESLint strictTypeChecked + jsx-a11y + check-file kebab-case, Stylelint, Prettier, Vitest + Testing Library. Aucune page.

#### US 1.1.2 — Rédiger AGENTS.md, PRODUCT.md et conventions Git KSM

**API**
- Sans objet (documentation).

**Database**
- Sans objet.

**Backend**
- Livrables texte : `AGENTS.md` KSM (contexte produit, stack §2.1, architecture §2.2 + règle `Domain <- Application <- Infrastructure <- API` + exceptions `Migrations`, tests MTP + traits, anti-patterns C# complets, commandes `verify.ps1`), `PRODUCT.md` (KSM Pro, sources HTML/PDF, lien gamme Eureka), `.gitmessage`, conventions Git (`<type>/<ticket>-<slug>`, MR draft → `dev`, merge humain). Section « Règles MCP » d'AGENTS.md réduite à GitLab (Q9) ; la documentation du serveur MCP produit arrive à l'US 11.3.2 (E11).

**Frontend**
- Standards TS/React documentés : kebab-case, couches `shared <- features <- pages <- app`, i18next obligatoire, imports type-only, `paths.ts` unique.

#### US 1.1.3 — Mettre en place la CI/CD KSM

**API**
- Sans objet (pipeline).

**Database**
- Container scanning couvre l'image `migrations` ; aucune base dans la CI.

**Backend**
- `.gitlab-ci.yml` + `.gitlab/ci/*` : stages `verify, publish, security-images, propose` ; inputs `development-fast-delivery` / `production-delivery` ; jobs `mise-project-tests@2` (`verify-dotnet` 30 min avec porte de couverture 70 %, `verify-frontend`, `verify-sonarqube` allow_failure) ; gitleaks + Trivy SCA/IaC + container scanning ; publication ACR OIDC fédérée `acrneoinnovpltcoremain.azurecr.io/projects/ksm/{production,development}/<image>` (6 images au sens Q4 ; la 7e `mcp` s'ajoute à l'US 11.3.1) ; propositions GitOps vers `azure-forges-innovation-gitops-ksm` (Q7).

**Frontend**
- Classification code/non-code du pipeline (exclut docs, `.gitlab/`, skills) pour ne pas relancer les vérifications sur de la prose.

#### US 1.2.1 — Provisionner les app registrations Entra KSM

**API**
- Sans objet (provisioning Entra).

**Database**
- Le stockage du cache de tokens est traité à l'US 1.2.2.

**Backend**
- App registrations : **KSM – BFF** (client web confidentiel : redirect URIs des environnements KSM, credential confidentiel, session) et **KSM – API** (ressource `api://<client-id>`, scope délégué `access_as_user`, app roles optionnels). `appsettings` : `Authentication:Entra` (Instance, TenantId, ClientId, Audience, scopes) — rien de secret ni de tenant-spécifique committé ; secrets via Key Vault (+ `HKCU\Environment` en dev). `dev-login` local pour le développement (Q1).

**Frontend**
- Sans objet.

#### US 1.2.2 — Brancher le BFF de session

**API**
- BFF : `GET /api/auth/sso/login?returnUrl=` (challenge OIDC code + PKCE, scopes `openid profile email offline_access access_as_user`), `GET /api/auth/sso/callback`, `GET /api/auth/session` (état de session, confirmé avant toute redirection 401), `POST /api/auth/logout` (fin de session OIDC, sans end-session Entra), `POST /api/me/sign-in` (réapplication des règles de rôles), `GET /api/me` (identité + rôles + permissions via Identity). CSRF : `X-CSRF: 1` obligatoire sur tout `/api/**` (middleware).

**Database**
- Cache de tokens côté serveur : cache distribué PostgreSQL chiffré via Data Protection (keyring), jamais dans le cookie (`SaveTokens=false`).

**Backend**
- `Ksm.Bff` : Microsoft.Identity.Web 4.16.1 ; cookie `__Host-forges-auth-session-ksm` (HttpOnly, Secure, host-only, path `/`, SameSite=Lax ; IdleTimeout 1 h glissant, MaxLifetime 8 h absolu) ; YARP routes `{identity,referential,people,projects,onboarding}-api` avec `AuthorizationPolicy: default`, détache toute `Authorization` entrante et attache le token utilisateur du cache (rafraîchi si dû) ; rate-limit sur login ; forwarded headers.

**Frontend**
- Feature `auth` : page `/login`, `baseApi` injecte `X-CSRF: 1`, baseQuery 401 (confirmation `/api/auth/session` avant redirection), purge localStorage + reload complet vers `/login?error=session_expired` (US 1.2.4).

#### US 1.2.3 — Intégrer Identity et les rôles KSM

**API**
- Identity mutualisée (Q2, contrat versionné) : `GET /api/me` (identité + rôles), `GET /api/identity/permissions` (catalogue `ksm.*`), `POST /api/me/sign-in` (règles groupes Entra → rôles réappliquées à chaque sign-in). Chaque service KSM valide le token (`AddEntraApiAuthentication` : RS256, issuer tenant v2.0, audience `api://KSM-API`, `scp=access_as_user`, `azp` ∈ AllowedClientIds) puis `.RequirePermission("ksm.<area>.<action>")` fail-closed.

**Database**
- Aucune table nouvelle côté services KSM. Dans l'Identity mutualisée : lignes supplémentaires dans `roles` / `role_permissions` / `user_roles` / `role_assignment_rules` (rôles Administrateur, Manager, Consultant + catalogue `ksm.*` + règles groupes Entra).

**Backend**
- `BuildingBlocks.Web` : constantes de permissions `ksm.referential.read/admin`, `ksm.people.read/write`, `ksm.projects.read/write`, `ksm.skills.read/write`, `ksm.onboarding.read/write`, `ksm.reports.read`, `ksm.backup.admin` ; politique `RequirePermission` (403 fail-closed, code `ksm.auth.forbidden`) ; test ArchUnitNET : aucun endpoint métier sans permission.

**Frontend**
- Rôle affiché dans la coque ; hook `usePermissions` pour masquer/filtrer (vues Manager vs Consultant) ; masquage ≠ sécurité (toujours serveur).

#### US 1.2.4 — Garde de session côté SPA

**API**
- Réutilise `GET /api/auth/session` (confirmation avant redirection).

**Database**
- Sans objet.

**Backend**
- Sans objet (comportement BFF livré à l'US 1.2.2) ; règle : 401 ⇒ purge localStorage + rechargement complet vers `/login?error=session_expired`.

**Frontend**
- Route layout sans chemin `RequireSession` protège tout sauf `/login` (et `/privacy`) ; re-vérification sur focus/reconnexion ; garde « travail non sauvegardé » (avis avant redirection si état sale) ; tests du scénario d'expiration.

#### US 1.3.1 — Provisionner PostgreSQL et le job de migrations

**API**
- Sans objet.

**Database**
- Contexts EF par service (`ReferentialDbContext`, `PeopleDbContext`, `ProjectsDbContext`, `OnboardingDbContext` ; abstractions dans `Application`, provider Npgsql dans `Infrastructure`) ; **un seul** job `Ksm.Migrations` composant les 4 Infrastructure ; migrations générées par tooling, jamais éditées à la main ; application depuis zéro sur base vide.

**Backend**
- Aspire : ressource PostgreSQL + paramètres de connexion ; health checks DB ; conventions : tables snake_case, index/contraintes déclarés dans les `IEntityTypeConfiguration` ; les FK ne traversent jamais les contexts — références inter-services = ids simples validés par contrat (§8 préambule).

**Frontend**
- Sans objet.

#### US 1.4.1 — Socle qualité

**API**
- Sans objet.

**Database**
- TestKit intégration : `WebApplicationFactory` + PostgreSQL éphémère (Testcontainers) par service ; base migrée depuis zéro dans les tests d'intégration.

**Backend**
- `tests/` miroir : TestKit (`[UnitTest]` / `[IntegrationTest]`), `Architecture.Tests` (ArchUnitNET : couches, CPM, pas de versions inline, pas d'endpoints dans Program.cs), couverture 70 % par projet de test (porte MR Release), nommage `Subject_ExpectedBehaviour_WhenCondition`, filtre MTP `-- --filter-trait "Category=Unit"`.

**Frontend**
- ESLint type-aware + jsx-a11y `recommended` + check-file + Stylelint + Prettier ; Vitest + Testing Library + coverage v8 ; `bun run test:coverage` (junit + cobertura) bloquant en CI.

#### US 1.4.2 — Observabilité

**API**
- `GET /health` (liveness + readiness DB/downstream), `GET /status` par service.

**Database**
- Sans objet.

**Backend**
- Serilog console via OTel (ServiceDefaults), corrélation id propagée (traceparent), health checks (DB, services aval), traces OTel vers le collecteur plateforme.

**Frontend**
- Grafana Faro web SDK (RUM + tracing), config `VITE_APP_*` par environnement, aucune PII.

#### US 1.5.1 — Porter tokens et coque Blueprint

**API**
- Sans objet.

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- `shared/styles/{tokens,theme,fonts}.css` (copie tokens MagicCV + adaptations §4.3) ; `shared/components/ui` (boutons, pills, cards, dialogs sheets, champs, tables, tooltip, toasts `role=status/alert`) ; `RootLayout` : header navy + wordmark KSM, nav 3 sections (Tableau de Bord / ACTIVITES / Administration) avec `aria-current="page"`, lien d'évitement, focus ring visible ; schéma sombre (`prefers-color-scheme` + `data-theme`) ; icônes Lucide (émoji remplacés) ; routes placeholder des 9 pages ; tests axe verts sur la coque.

#### US 1.5.2 — Bibliothèque graphique accessible

**API**
- Sans objet.

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- `shared/components/charts/` : `RadarChart` (cible vs obtenu, vmax 5), `DonutChart`, `StackedProgressBar` (Validé/Non validé/Non évalué), `LineChartSkills` (≤ 12 séries, palette dérivée des tokens), `ModuleBars` — tous en **SVG accessible** + tableau de données équivalent + `aria-label` résumé + information jamais portée par la couleur seule ; tests axe par composant (Q6 : SVG maison, aucune librairie).

### E2 — Référentiels et back-office

#### US 2.1.1 — API CRUD des 5 référentiels

**API**
- Service `Referential` (route BFF `referential-api`) : `GET /api/agencies | /api/profiles | /api/clients | /api/delivery-types | /api/periodicities` (`?search=&page=&pageSize=` ≤ 50) — `ksm.referential.read` ; `POST/PUT/DELETE /api/{catalogue}/{id}` — `ksm.referential.admin` ; `GET /api/overview` (tailles par catalogue, réutilisé par MCP E11). Réponse : `{id, name}` (+ `days` pour périodicités). Erreurs : `ksm.referential.validation` (nom 2–60 caractères, unicité normalisée trim + casefold).

**Database**
- Tables `agencies`, `profiles`, `clients`, `delivery_types`, `periodicities` (id, name, created_at, updated_at — `ReferentialDbContext`) ; index unique fonctionnel `lower(name)` par table ; périodicités seedées Mensuel 30 / Trimestriel 91 / Semestriel 182 / Annuel 365, valeur entière custom admise (Q8 5.6-9).

**Backend**
- Domain (entités + invariant nom 2–60) ; Application (handlers CRUD + recherche paginée + unicité normalisée, FluentValidation) ; Infrastructure (context + `IEntityTypeConfiguration` + index) ; API (endpoints TypedResults, DTO, `RequirePermission`).

**Frontend**
- Feature `referential` : `referentialApi` RTK Query (une query par catalogue, tag `Referential`) ; pas d'écran ici — consommé par le back-office (2.2.1) et les formulaires (2.3.1).

#### US 2.2.1 — Écran Back-office des référentiels

**API**
- Réutilise US 2.1.1 (aucune nouvelle route).

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- Feature `backoffice` : page Back-office (5 listes chips CRUD : Agences, Profils, Clients, Delivery, Périodicité), modale de confirmation de suppression (dialog Blueprint — jamais `confirm()`), toasts succès/erreur, états vides ; a11y : labels explicites, erreurs `aria-describedby`, chips focusables, modale `role=dialog` + `aria-modal` + focus trap + Échap ; tests axe.

#### US 2.3.1 — Exposition aux formulaires

**API**
- Réutilise les `GET` catalogues (listes complètes pour les selects, cache long).

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- Composant `ReferentialSelect` (catalogue paramétrable) : Client/Delivery/Périodicité/Agence pour les projets, Profil/Agence pour les consultants ; tags `Referential` invalidés après un CRUD admin ; jamais de valeur codée en dur ; a11y : label lié au champ.

### E3 — Projets et compétences cibles

#### US 3.1.1 — Créer un projet

**API**
- Service `Projects` (route `projects-api`) : `POST /api/projects` — `ksm.projects.write`. Body : `{name*, description, clientId, deliveryId, periodicityId, billingAgencyId, startDate, endDate, profileIds[], skillTargetsByProfile?[{profileId, skill, target, criticality}]}` → 201 `{id}`. Erreurs : `ksm.projects.validation` (nom requis, dates cohérentes), `ksm.referential.notfound` (ids référentiels validés par contrat).

**Database**
- `projects` (id, name, description, client_id, delivery_type_id, periodicity_id, billing_agency_id, start_date, end_date, active, timestamps — `ProjectsDbContext`) ; `project_profiles` (project_id, profile_id, PK composée) ; `skill_targets` (id, project_id FK, profile_id, skill, target numeric(3,1) 1–5, criticality enum À définir/Faible/Modérée/Élevée/Bloquante). FK uniquement internes au context ; ids référentiels sans FK (contrat).

**Backend**
- Domain (`Project`, `SkillTarget` : cible 1–5 pas 0.5, criticité) ; Application (`CreateProject` : validation + délégation de la création/refresh des templates onboarding au contrat Onboarding `POST /api/internal/templates/sync` (US 6.3.1)) ; Infrastructure ; API.

**Frontend**
- Feature `projects` : page `NewProject` (tous les champs §5.2.5, cases profils du référentiel, boutons « Compétences » / « Onboarding » par profil coché), modale `projectSkills` (US 3.2.1), toasts ; a11y : fieldset profils, erreurs reliées (RGAA 11).

#### US 3.1.2 — Modifier un projet

**API**
- `PUT /api/projects/{id}` — `ksm.projects.write` ; même payload ; sync conservatrice.

**Database**
- `UPDATE projects` ; diff `project_profiles` (ajout/retrait) ; `skill_targets` préservés ; profil retiré ⇒ template désactivé via contrat Onboarding (jamais supprimé).

**Backend**
- `UpdateProject` : diff profils → contrat Onboarding `POST /api/internal/templates/sync` (conservateur R2 : configuration des jalons jamais écrasée) ; parcours existants intacts.

**Frontend**
- Page `EditProject` (formulaire pré-rempli) ; scénario de recette « profil retiré puis ré-ajouté sans perte ».

#### US 3.1.3 — Désactiver/réactiver un projet

**API**
- `PATCH /api/projects/{id}/active` `{active: bool}` — `ksm.projects.write`.

**Database**
- `UPDATE projects.active` ; index partiel utile sur les requêtes « projets actifs » ; désactivation ≠ suppression.

**Backend**
- `SetProjectActive` ; helpers de requête « projets actifs » centralisés — un projet désactivé est exclu des évaluations, affectations et dashboards (R7).

**Frontend**
- Liste : toggle par ligne avec confirmation (impact dashboards) ; badge « Désactivé » visible.

#### US 3.2.1 — Définir la matrice de compétences d'un profil

**API**
- `GET /api/projects/{id}/skill-targets?profileId=` — `ksm.projects.read` ; `POST /api/projects/{id}/skill-targets` (bulk par profil) — `ksm.projects.write` ; `PUT/DELETE /api/projects/{id}/skill-targets/{targetId}` ; `POST /api/projects/{id}/skill-targets/import` `{sourceProjectId, profileId}` (copie sans mutation croisée).

**Database**
- `skill_targets` (cf. 3.1.1) ; unique `(project_id, profile_id, lower(skill))` ; index `(project_id, profile_id)`.

**Backend**
- Handlers `SkillTarget` : skill non vide, cible 1–5, criticité enum ; import = copie en masse avec déduplication ; changement de criticité ⇒ régénération du jalon J4 via contrat Onboarding (R6, US 6.2.2).

**Frontend**
- Modale `projectSkills` par profil : table Compétence/Cible/Criticité/Actions, cible select 1–5 (défaut 3), criticité pills 4 niveaux (Bloquante = coral fort), import depuis un autre projet (modules « (déjà présent) » désactivés) ; a11y : table RGAA 5 + modale RGAA 7/9/12.

#### US 3.2.2 — Ajouter une compétence cible depuis les détails projet

**API**
- Réutilise `POST /api/projects/{id}/skill-targets` (payload unitaire) — `ksm.projects.write`.

**Database**
- Idem 3.2.1.

**Backend**
- Handler commun ; cible requise (pas 0.5, borné 1–5), criticité défaut « À définir ».

**Frontend**
- Page détails projet : formulaire inline « ➕ Ajouter compétence cible » (Compétence*, Cible*), validation live ; a11y formulaire.

#### US 3.3.1 — Liste des projets

**API**
- `GET /api/projects?search=&page=&pageSize=&includeInactive=` — `ksm.projects.read` ; item : `{id, name, delivery, agency, status, profiles[], active}`.

**Database**
- Index `projects.name` (recherche), `(active)`.

**Backend**
- `SearchProjects` : pagination, recherche par nom, actifs par défaut.

**Frontend**
- Page `ProjectsList` : table Nom/Delivery/Agence/Status/Profils + actions Détails/Modifier/Désactiver, recherche serveur, actions au clavier ; a11y : table + `aria-label` sur boutons icônes.

#### US 3.3.2 — Détails projet

**API**
- `GET /api/projects/{id}` (fiche + profils + cibles) — `ksm.projects.read` ; `GET /api/projects/{id}/matrix?profileId=&snapshotDate=` (cible vs moyenne équipe + statut) — `ksm.skills.read` ; `GET /api/projects/{id}/snapshots` (dates disponibles) ; `GET /api/projects/{id}/evaluations-history` (dernières évaluations skills par consultant).

**Database**
- Lecture `skill_targets` + `skill_snapshots(_values)` + `skill_evaluations(_items)`.

**Backend**
- Projections CQRS-light dans Projects (§2.6 : pas d'agrégation BFF) ; statut de la matrice = écart cible ↔ moyenne équipe.

**Frontend**
- Page `ProjectDetails` + modale `projectDetailsModal` : filtres Profil/Analyse, `SkillMatrixTable`, `RadarChart` par date de snapshot (sélecteur), historique par consultant ; a11y : radar avec alternative tabulaire (RGAA 1.1/3.1).

### E4 — Collaborateurs et affectations

#### US 4.1.1 — Créer/modifier un consultant

**API**
- Service `People` (route `people-api`) : `POST /api/consultants` — `ksm.people.write`, body `{firstName*, lastName*, email*, profileId, agencyId}` ; `PUT /api/consultants/{id}` ; `GET /api/consultants/{id}` (fiche + bloc « Projets Affectés » : affectations locales + libellés projets via contrat Projects).

**Database**
- `collaborators` (id, first_name, last_name, email unique, profile_id, agency_id, active, timestamps — `PeopleDbContext`) ; `assignments` indexé par collaborator_id. Statut = dérivé (aucune colonne).

**Backend**
- `Create/UpdateConsultant` ; les parcours ne sont jamais cochés à la main : ils dérivent des affectations (`syncConsultantParcoursFromAssignments` = lecture, pas de stockage) ; contrat Projects pour les libellés.

**Frontend**
- Feature `consultants` : pages `NewConsultant` / `EditConsultant` (champs §5.2.9/5.2.10, selects référentiel), bloc lecture seule « Projets Affectés » (projet — profil, dates, parcours associés) ; a11y formulaires.

#### US 4.1.2 — Désactiver/réactiver un consultant

**API**
- `PATCH /api/consultants/{id}/active` `{active}` — `ksm.people.write`.

**Database**
- `UPDATE collaborators.active` ; les lectures dashboards/rapports/évaluations filtrent `active`.

**Backend**
- Handler + helpers « collaborateurs actifs » partagés (exclusions partout, R7) ; réactivation sans perte.

**Frontend**
- Liste : toggle avec confirmation, ligne grisée « — Désactivé ».

#### US 4.1.3 — Politique de suppression

**API**
- `DELETE /api/consultants/{id}` — `ksm.people.write` ; refus `409 ksm.people.activeAssignments` tant qu'une affectation est active (Q8) ; cascade tracée via contrats : affectations (People), parcours individuels + journal (Onboarding `DELETE /api/internal/journeys?collaboratorId=`), évaluations skills (Projects).

**Database**
- Suppression par service de ses données pour le collaborator_id ; suppression journalisée (Onboarding).

**Backend**
- `DeleteConsultant` orchestré par People : pré-vérification affectations actives → refus propre ; sinon cascade via contrats versionnés, journalisée ; compensation : toute dépendance active bloque avant la première suppression.

**Frontend**
- Modale de confirmation listant les données liées (évaluations, affectations, parcours) ; wording PDF §18.

#### US 4.1.4 — Export CSV de la liste

**API**
- `GET /api/consultants/export` (CSV UTF-8 avec BOM, séparateur `;`, en-têtes français) — `ksm.people.read`.

**Database**
- Lecture seule.

**Backend**
- CSV en streaming (`IAsyncEnumerable`), échappement, colonnes de la liste affichée.

**Frontend**
- Bouton **Exporter** : téléchargement `ksm-consultants-<date>.csv`, accents vérifiés.

#### US 4.2.1 — Liste des consultants

**API**
- `GET /api/consultants?search=&page=&pageSize=&agencyId=` — `ksm.people.read` ; statut dérivé des couples parcours : enrichissement batch via contrat Onboarding (`GET /api/internal/consultant-status?ids=`).

**Database**
- Index `collaborators (last_name, first_name)`, email, `(active)`.

**Backend**
- `SearchConsultants` + enrichissement statut via contrat Onboarding (batch, versionné).

**Frontend**
- Page `ConsultantsList` : table Consultant/Agence/Profil/Projets/STATUS + recherche + actions (Détails, Modifier, Évaluation, Affectation, Désactiver) ; a11y table + boutons icônes `aria-label`.

#### US 4.3.1 — Picker d'affectation

**API**
- `GET /api/assignments/candidates?consultantId=` — `ksm.people.read` : candidats = projets actifs dont les profils incluent le grade (insensible à la casse) et sans affectation active ; implémentation : contrat Projects (`GET /api/projects?profileId=&active=true`) + filtre local.

**Database**
- Lecture `assignments` ; projets via contrat.

**Backend**
- `AssignmentCandidates` : comparaison profil insensible à la casse ; badge « Déjà affecté » = affectation active existante.

**Frontend**
- Modale `consultantAssignmentPickerModal` : consultant + profil, carte par projet (nom, client • profil, badge « Déjà affecté » ou bouton Affecter, badges « Consultants présents sur le projet ») ; a11y modale + boutons.

#### US 4.3.2 — Créer une affectation

**API**
- `POST /api/assignments` — `ksm.people.write`, body `{consultantId, projectId, profileId, startDate}`. Règles : `startDate ≥ startDate projet` (`ksm.people.assignmentDate`), unicité de l'affectation active par (projet, consultant) (`ksm.people.assignmentDuplicate`). Effet : création du parcours individuel via contrat Onboarding `POST /api/journeys` + toast dédié.

**Database**
- `assignments` (id, project_id, collaborator_id, profile_id, start_date, end_date null, timestamps) ; **index unique partiel** `(project_id, collaborator_id) WHERE end_date IS NULL` (une seule affectation active) ; index `(collaborator_id)`.

**Backend**
- `CreateAssignment` + appel contrat Onboarding `CreateJourneyFromAssignment` (snapshot du template) ; template absent ⇒ erreur fonctionnelle retournée à People ; journal Onboarding `assignment_created`.

**Frontend**
- Modale `projectAffectationModal` : date d'entrée (défaut aujourd'hui, validation ≥ start), équipe du projet affichée, toast « Affectation enregistrée. Le parcours individuel a été créé. » ; a11y modale.

#### US 4.3.3 — Modifier une affectation

**API**
- `PUT /api/assignments/{id}` `{startDate?}` — `ksm.people.write` ; refus `409 ksm.people.journeyStarted` si le parcours n'est pas vierge (contrat Onboarding : tous jalons pending).

**Database**
- `UPDATE assignments.start_date` ; rebuild des jalons via contrat Onboarding `POST /api/journeys/{id}/rebuild` + journal `assignment_start_date_changed`.

**Backend**
- `UpdateAssignment` : vérifie le parcours vierge via contrat avant toute modification ; refus propre sinon (R3).

**Frontend**
- Édition inline de la date avec message d'erreur clair si refusée.

#### US 4.3.4 — Sortie d'affectation

**API**
- `POST /api/assignments/{id}/end` `{endDate}` — `ksm.people.write` ; l'affectation devient terminée.

**Database**
- `UPDATE assignments.end_date` (active = actif **et** sans date de fin, règle PDF §8) ; compteurs ESN recalculés à la lecture (dérivés).

**Backend**
- `EndAssignment` ; l'équipe et les compteurs ESN se recalculent sans propagation.

**Frontend**
- Action « Terminer l'affectation » (date de fin) dans la fiche ; invalidation RTK Query tags `Assignment`/`Dashboard`.

#### US 4.3.5 — Sync des parcours dérivés sur les fiches

**API**
- `GET /api/consultants/{id}/assignments` (parcours associés via contrat Onboarding `GET /api/journeys?assignmentIds=`) — `ksm.people.read`.

**Database**
- Sans objet.

**Backend**
- Projection `ConsultantAssignmentsInfo` (projet — profil, dates d'entrée/sortie, parcours associés).

**Frontend**
- Bloc « Projets Affectés » de la fiche toujours cohérent après chaque opération R3 ; tags `Assignment`/`Consultant` invalidés.

### E5 — Évaluations Skills et périodicité

#### US 5.1.1 — Démarrer une évaluation Skills

**API**
- Service `Projects` (Skills intégré, Q4) : `GET /api/skills/evaluation-context?consultantId=` — `ksm.skills.read` (projets avec affectation active via contrat People, profil détecté = grade readonly, ancre de périodicité, évaluation active existante) ; `POST /api/skills/evaluations/draft` (items pré-remplis depuis les cibles projet+profil + drapeaux première référence / due / non due) — `ksm.skills.read`.

**Database**
- Lecture `skill_targets`, `skill_evaluations` (active) ; affectations actives via contrat People `GET /api/internal/active-assignments?consultantId=`.

**Backend**
- `StartSkillEvaluation` : période (R4), réévaluation imposée si évaluation active existe (confirmation UI) ; items = cibles du (projet, profil) ; ligne d'aide calculée (première référence / due / non due + N jours).

**Frontend**
- Feature `evaluation` : carte « Nouvelle Évaluation » (type Skills par défaut), autocomplete consultant (combobox aria-compliant), date défaut aujourd'hui, modale `skillsReevaluationStartModal` si évaluation active.

#### US 5.1.2 — Saisir les notes

**API**
- Saisie **locale** (state Redux) — pas de brouillon serveur en V1 ; la validation complète s'applique au `POST` final (US 5.1.4).

**Database**
- Rien au stade de la saisie.

**Backend**
- Règles de bornes (R4) : auto + manager 0–5 pas 0.1 requis ; synthèse calculée côté client : EN ATTENTE / VALIDATION IMPOSSIBLE (plans manquants) / PRÊTE (avec ou sans écarts).

**Frontend**
- Cartes items : auto-évaluation + note manager (inputs 0–5 pas 0.1) + commentaire ; badge « Plan de progression requis » ; bloc orange plan (Action + Type + Échéance) ; synthèse live (statuts + compteurs + « 📐 Note moyenne retenue » = moyenne manager) ; `ScoreBadge` (bleu du fort au partiel, coral sous la cible, valeur toujours textuelle) ; a11y : inputs reliés, synthèse `role=status`.

#### US 5.1.3 — Plans de progression obligatoires

**API**
- Inclus dans `POST /api/skills/evaluations` : plan `{action, type: formation|mentoring|pratique_projet, deadline}` requis pour tout item manager < cible — erreur `ksm.skills.planRequired`.

**Database**
- `skill_evaluation_items.plan_action / plan_type / plan_deadline` (cf. 5.1.4).

**Backend**
- Règle R4 dans Domain/Application (pure function, testée) : blocage de la sauvegarde si un plan requis est incomplet.

**Frontend**
- Badge + bloc plan obligatoire ; bouton Enregistrer bloqué avec la liste des manques ; erreurs reliées (`aria-describedby`).

#### US 5.1.4 — Enregistrer une évaluation

**API**
- `POST /api/skills/evaluations` `{consultantId, projectId, profileId, evaluatedOn, items[]}` → 201 `{id, conclusive}` — `ksm.skills.write`.

**Database**
- `skill_evaluations` (id, collaborator_id, project_id, profile_id, evaluated_on, created_at, active, conclusive, periodicity_anchor) + `skill_evaluation_items` (id, evaluation_id FK, skill, target, self_score, manager_score, manager_comment, plan_action, plan_type, plan_deadline) ; **index unique partiel** `(collaborator_id, project_id, profile_id) WHERE active` ; la nouvelle évaluation archive la précédente (`active=false`, R4).

**Backend**
- `SaveSkillEvaluation` transactionnel : archivage + insertion + calcul `conclusive` (tous manager ≥ cible) + déclenchement du snapshot (US 5.3.1, même transaction).

**Frontend**
- Bouton Enregistrer (désactivé tant que la synthèse est bloquante), toast succès, retour à l'historique.

#### US 5.2.1 — Ancres de périodicité

**API**
- `POST /api/skills/evaluations` accepte `{takeAsNewAnchor: bool}` (confirmation « prendre cette évaluation comme nouvelle référence de périodicité ? » quand conclusive et échéance non due) — `ksm.skills.write`.

**Database**
- `skill_evaluations.periodicity_anchor` + `evaluated_on` (ancre) ; périodicité en jours lue du projet (30/91/182/365 + custom, Q8 5.6-9).

**Backend**
- Calcul d'échéance : ancre + jours ; les 3 états d'aide + les 2 confirmations (R4) testés.

**Frontend**
- Ligne d'aide sur la carte d'évaluation ; modale de confirmation (nouvelle référence / sauvegarder sans reset / abandon) ; a11y modale.

#### US 5.2.2 — Modale de réévaluation

**API**
- Réutilise `GET /api/skills/evaluation-context` (détection de l'évaluation active).

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- Modale `skillsReevaluationStartModal` : « Nouvelle évaluation Skills » + bouton « Démarrer la réévaluation » ; l'ancienne évaluation est archivée à la sauvegarde (R4) ; flux complet testé ; a11y modale focus trap.

#### US 5.3.1 — Snapshots par projet + date

**API**
- `GET /api/skills/snapshots?projectId=&date=` — `ksm.skills.read` (consommé par 3.3.2, 8.3.2, 9.1.3) ; écriture interne uniquement (aucun endpoint public d'écriture).

**Database**
- `skill_snapshots` (id, project_id, snapshot_date, **unique (project_id, snapshot_date)**) + `skill_snapshot_values` (snapshot_id FK, skill, avg_manager_score numeric(4,2)) ; index `(project_id, snapshot_date)`.

**Backend**
- `RebuildSkillSnapshots` (R5) : après chaque sauvegarde skills du projet — moyenne manager par compétence (dernière évaluation par consultant à la date), groupé projet+date ; idempotent.

**Frontend**
- Sans objet (consommé par les détails projet).

#### US 5.3.2 — Historique graphique par compétence

**API**
- `GET /api/skills/consultants/{id}/history?projectId=&profileId=` — `ksm.skills.read` : séries `{skill: [{date, score, createdAt}]}` (toutes évaluations, tri date métier puis heure de création pour distinguer un même jour).

**Database**
- Lecture `skill_evaluations(_items)` ; index `(collaborator_id, evaluated_on)`.

**Backend**
- `SkillHistory` : séries par compétence, tri `(evaluated_on, created_at)`.

**Frontend**
- `detailsModal` onglet Skills/Graphique : `LineChartSkills` multi-séries (≤ 12 couleurs tokens), légende multi-lignes, « N compétence(s) — historique complet (M évaluation(s)) », alternative tabulaire ; a11y chart RGAA 1.1/3.1.

### E6 — Onboarding : modèles de parcours

#### US 6.1.1 — Créer un parcours

**API**
- Service `Onboarding` (route `onboarding-api`) : `POST /api/templates` — `ksm.onboarding.write`, body `{projectId*, profileIds*[], modules: [{name, targetScore 1–5 défaut 3}], durationHours? défaut 20}` (nom auto « Projet — Profil », un template par (projet, profil)) ; `POST /api/templates/import` `{sourceTemplateId, profileIds}` (modules ajoutés sans doublon).

**Database**
- `onboarding_templates` (id, project_id, profile_id, name, description, duration_hours default 20, active, version, updated_at, **unique (project_id, profile_id)** — `OnboardingDbContext`) ; `template_modules` (id, template_id FK, name, target_score check 1–5).

**Backend**
- `CreateTemplate` : multi-profils ⇒ N templates ; validation modules (nom, cible 1–5) ; import sans doublon (comparaison normalisée) ; version initiale 1.

**Frontend**
- Feature `onboarding` : grille « Création des Parcours » + modale `formationModal` (Projet*, profils multi-sélection parmi les profils du projet, lignes modules Nom + Note cible, import d'un parcours existant du même profil) ; a11y modale + fieldset répétable.

#### US 6.1.2 — Supprimer un parcours

**API**
- `DELETE /api/templates/{id}` — `ksm.onboarding.write` ; confirmation obligatoire.

**Database**
- `DELETE` template + modules (cascade interne) ; les parcours individuels déjà créés restent intacts (snapshot JSONB).

**Backend**
- `DeleteTemplate` ; le retrait est répercuté sur les fiches consultants (parcours dérivés = lecture).

**Frontend**
- Bouton supprimer par carte + modale de confirmation Blueprint (jamais `confirm()`).

#### US 6.2.1 — Configurer les jalons J1–J5

**API**
- `GET /api/templates/{id}/milestones` ; `PUT /api/templates/{id}/milestones` `{milestones: [{code J1..J5, label, deadlineDays 0–365, validationItems: [{label, type boolean|threshold, target?, required}]}]}` — `ksm.onboarding.write` ; J2/J4 en lecture (générés) ; version++ à chaque sauvegarde.

**Database**
- `template_milestones` (id, template_id FK, code, label, deadline_days, validation_items JSONB typé, **unique (template_id, code)**).

**Backend**
- `UpdateMilestones` : échéances J+0..365, items manuels (label, type Oui/Non ou Seuil chiffré avec cible, Obligatoire), note J5 sur le suivi ; version++.

**Frontend**
- Éditeur de jalons embarqué dans `formationModal` : 5 cartes J1..J5 (libellé, échéance J+n, items ajout/suppression), J2/J4 readonly avec note explicative ; a11y éditeur (champs liés, boutons `aria-label`).

#### US 6.2.2 — Génération automatique J2 et J4

**API**
- `POST /api/templates/{id}/milestones/regenerate` `{codes: [J2, J4]}` — `ksm.onboarding.write` (appelé par la sync projet et l'édition) ; générations aussi déclenchées en interne.

**Database**
- `UPDATE template_milestones` J2 (items `module_result` « module — note ≥ cible » depuis `template_modules`) et J4 (items `skill_assessment` depuis `skill_targets` de criticité Élevée/Bloquante, cible = cible de la compétence).

**Backend**
- `GenerateJ2/GenerateJ4` (R6, pure functions testées) : J2 = modules + notes cibles ; J4 = compétences de criticité « Élevée » ou « Bloquante » ; régénération à chaque modification des modules ou des cibles (cibles via contrat Projects) ; version++.

**Frontend**
- Sans objet (résultats affichés readonly dans l'éditeur).

#### US 6.3.1 — Synchronisation des templates à la sauvegarde projet

**API**
- Contrat interne versionné, appelé par Projects : `POST /api/internal/templates/sync` `{projectId, profileIds[], sourceModules?, criticalSkills?}` (authentifié service, AllowedClientIds).

**Database**
- Upsert `onboarding_templates` par (project_id, profile_id) : création si absent ; refresh `source_modules`/`critical_skills`/`active`/version++ **sans écraser** la configuration des jalons ; profil retiré ⇒ `active=false` (jamais de suppression).

**Backend**
- `SyncTemplates` (conservateur R2) : test de recette « éditer les jalons puis resauvegarder le projet ne perd rien » ; déclenché depuis US 3.1.1 / 3.1.2.

**Frontend**
- Sans objet.

### E7 — Onboarding : suivi individuel et jalons

#### US 7.1.1 — Créer le parcours individuel à l'affectation

**API**
- Contrat interne (appelé par People, US 4.3.2) : `POST /api/journeys` `{assignmentId, collaboratorId, projectId, profileId, startDate}` ; consultation : `GET /api/journeys/{id}` — `ksm.onboarding.read`.

**Database**
- `journeys` (id, assignment_id **unique**, collaborator_id, project_id, profile_id, template_snapshot JSONB, start_date, status in_progress, timestamps) ; `journey_milestones` (id, journey_id FK, code, label, status pending, due_date = start_date + deadline_days, validated_at, validated_by, decision) — clonés du snapshot.

**Backend**
- `CreateJourneyFromAssignment` : snapshot du template actif (project, profile) au moment de l'affectation ; aucun template actif ⇒ erreur fonctionnelle retournée à People ; journal `journey_created`.

**Frontend**
- Fiche consultant : parcours visible (statut, jalons, échéances).

#### US 7.1.2 — Backfill des parcours manquants

**API**
- `POST /api/journeys/backfill` — `ksm.onboarding.admin` (one-shot, idempotent, rescriptable).

**Database**
- `INSERT journeys` manquants pour les affectations actives sans parcours (snapshot actuel).

**Backend**
- `BackfillJourneys` : parcourt les affectations via contrat People, crée les parcours manquants, journalise, rapport de comptages avant/après.

**Frontend**
- Sans objet (outil d'exploitation).

#### US 7.2.1 — Évaluer un jalon J1–J5

**API**
- `GET /api/journeys/{id}/milestones/{code}` (détail + items) ; `PUT /api/journeys/{id}/milestones/{code}` `{items: [{id, value, comment}], decision?}` — `ksm.onboarding.write` ; réponse : statut jalon recalculé + synthèse (EN ATTENTE / PRÊT / À REPRENDRE + compteurs).

**Database**
- `journey_milestone_items` (id, journey_milestone_id FK, label, type boolean|threshold|manager_decision|module_result|skill_assessment, target, required, value, comment, status, validated_at) ; `journey_milestones.status` (validated/failed/in_progress).

**Backend**
- `EvaluateMilestone` (R6) : règle par type — boolean/decision → vrai ; threshold/skill/module → valeur ≥ cible ; items `required` non nuls ⇒ jalon complet ; statut jalon ; chaque sauvegarde journalisée (`milestone_evaluated`).

**Frontend**
- Page Évaluation : sélection parcours + jalon J1–J5 (libellés J1 Accueil et accès … J5 Validation de l'Onboarding – Permis d'opérer), cartes items selon type (Oui/Non ; « Résultat (cible: N) » ; note /5), commentaire/preuve, synthèse live ; a11y formulaires + synthèse `role=status`.

#### US 7.2.2 — J5 : permis d'opérer

**API**
- `PUT /api/journeys/{id}/milestones/J5` `{decision: yes|no, items, missingElements?, actionPlan?, nextAssessmentDate?}` — `ksm.onboarding.write` ; erreur `ksm.onboarding.j5FollowupRequired` si refus avec suivi incomplet.

**Database**
- `journey_milestones` (J5) : decision, missing_elements JSONB, action_plan, next_assessment_date ; `journeys.status` = completed (oui + jalon validé) / reste in_progress (refus).

**Backend**
- R6 J5 : oui ⇒ parcours terminé si jalon validé ; non ⇒ parcours reste en cours + les 3 champs de suivi obligatoires ; « le refus ne clôture pas le parcours » ; réévaluation ultérieure possible (re-PUT).

**Frontend**
- Carte J5 : décision manager + carte orange de suivi (Éléments manquants, Plan d'action, Date de réévaluation) ; message « Le refus ne clôture pas le parcours : il crée un suivi complémentaire » ; les 2 branches testées ; a11y.

#### US 7.2.3 — Journal d'événements onboarding

**API**
- `GET /api/journeys/history?journeyId=&collaboratorId=&page=` — `ksm.onboarding.read`.

**Database**
- `history_events` (id, journey_id?, collaborator_id?, event_type, payload JSONB, occurred_at, actor) ; index `(occurred_at desc)`, `(journey_id)`.

**Backend**
- Journal append-only (`milestone_evaluated`, `assignment_start_date_changed`, `journey_created`, `template_synced`…) écrit à chaque opération R3/R6.

**Frontend**
- Consultation du journal (détail du parcours) : liste chronologique ; a11y table.

#### US 7.3.1 — Détail du jalon dans la fiche consultant

**API**
- Réutilise `GET /api/journeys` + détail jalon (US 7.2.1) — aucune nouvelle route.

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- `detailsModal` Onboarding : sélecteur Projet/Parcours + Jalon → carte détail (code — libellé, pill de statut, projet • profil • date d'entrée, échéance, date de validation, décision J5, table « Critères de validation » par type : J2 modules / J4 compétences critiques / autres, carte orange de suivi J5, commentaire) + `RadarChart` (obtenu vs cible) + « tentative N » ; radar par formation via sélecteur ; parité `detailsModal` vérifiée écran par écran ; a11y modale + tables + chart.

### E8 — Dashboards (Cabinet, ESN, Manager)

#### US 8.1.1 — Cabinet : pills et progressions

**API**
- Pills (composition SPA) : `GET /api/consultants?active=true` (count), `GET /api/templates?count=modules` (Onboarding : parcours + modules), `GET /api/agencies` (Referential). Progressions : `GET /api/onboarding/dashboard/cabinet/progressions?groupBy=profile|agency|activity|global` — barres empilées Validé/Non validé/Non évalué par couple consultant×parcours (dernière évaluation, consultants actifs via contrat People).

**Database**
- Projection à la demande (pas de table de dérivation en V1) : lectures Onboarding + contrats People/Referential.

**Backend**
- `DashboardCabinetProgressions` : couples consultant×parcours dérivés des données réelles (R7 : aucune valeur seedée — écart 5.6-1 corrigé).

**Frontend**
- Feature `dashboard-cabinet` : 4 `KpiPill` + 4 cards `StackedProgressBar` (par Profil / Agence / Activité / Globale) ; état vide explicite ; a11y : charts avec table équivalente, chiffres toujours textuels.

#### US 8.1.2 — Cabinet : KPI de synthèse

**API**
- `GET /api/onboarding/dashboard/cabinet/synthesis` : taux de réussite global (validé/(validé+non validé)), note moyenne /5, temps moyen de formation (moyenne `duration_hours`, défaut 20 — champ visible, Q8 5.6-6), référents (meilleur consultant par formation : note moyenne max, départage nb de notes desc puis alphabétique).

**Database**
- Lectures `module_evaluations`, `onboarding_templates.duration_hours`, consultants via contrat.

**Backend**
- Calculs R7 sans seed ; seuils de couleur décidés côté front (< 50 % rouge, ≤ 80 % orange, sinon vert) — le chiffre reste textuel.

**Frontend**
- Cartes KPI de synthèse + liste Référents ; `KpiPill` ; a11y : information jamais portée par la couleur seule.

#### US 8.1.3 — Cabinet : activité récente

**API**
- `GET /api/onboarding/activity?limit=15` — `ksm.reports.read` : flux des événements journalisés (projet créé via sync templates, affectation, parcours créé, évaluation enregistrée, import).

**Database**
- Lecture `history_events` (journal Onboarding, US 7.2.3 étendu aux événements projets via la sync).

**Backend**
- Projection des derniers événements réels (journal alimenté par les opérations, jamais simulé).

**Frontend**
- Carte « Activité Récente » : liste horodatée ; a11y liste.

#### US 8.2.1 — ESN : 4 KPI cliquables + détail

**API**
- `GET /api/people/dashboard/esn/kpis` — `ksm.reports.read` : Clients actifs (client référencé par ≥ 1 projet actif — contrat Projects, Q8 5.6-8), Projets actifs (contrat Projects), Collaborateurs (actifs), Centres de services (agences du référentiel) ; détail de population : `GET /api/people/dashboard/esn/kpis/{key}/items`.

**Database**
- Projections à la demande via contrats Projects/Referential + `assignments`.

**Backend**
- `EsnKpis` : définitions Q8 appliquées ; batch de contrats pour limiter les allers-retours.

**Frontend**
- Feature `dashboard-esn` : 4 KPI **boutons** (`aria-label`, `:focus-visible` visible — héritage maquette) ouvrant `esnDetailModal` (liste main + sub) ; a11y boutons + modale.

#### US 8.2.2 — ESN : 3 donuts

**API**
- `GET /api/people/dashboard/esn/distribution?by=profile|agency|delivery` — `ksm.reports.read` : comptage **par affectation** (1 affectation = 1 ressource, multi-projets compte plusieurs fois, projets actifs uniquement, règle PDF §4.3 validée), catégorie « Non renseigné » affichée (Q8).

**Database**
- Lecture `assignments` + contrats Projects (delivery du projet, profils) et Referential (agences).

**Backend**
- `EsnDistribution` : conforme à l'exemple PDF (2 dev sur A + 5 dev sur B = 7).

**Frontend**
- 3 `DonutChart` (effectifs par profil / centres de services / type de Delivery) + table équivalente (catégorie, nombre, %) ; a11y charts RGAA 1.1/3.1.

#### US 8.3.1 — Manager : KPI Onboarding

**API**
- `GET /api/onboarding/dashboard/manager/onboarding?agencyId=&profileId=&projectId=` — `ksm.reports.read` : % onboardés, alerte « ⚠️ N consultant(s) en retard de jalon » ou « ✅ Aucun retard », table top 10 (Consultant, Profil, Jalon J+n, Progression %, Manquants = top 2 compétences manquantes « nom (niveau/cible) »).

**Database**
- Lectures `journeys` / `journey_milestones` (retard = `due_date < today` et statut ≠ validated) ; compétences manquantes via contrat Projects (cibles critiques vs notes).

**Backend**
- `ManagerOnboardingKpi` : filtres Agence/Profil/Mission ; recalcul intégral sur le modèle unifié KSM (US 8.3.4).

**Frontend**
- Feature `dashboard-manager` : carte Onboarding avec bascule « + de détails » (table top 10) ; alertes ⚠️/✅ toujours textuelles ; a11y table.

#### US 8.3.2 — Manager : KPI Compétences

**API**
- `GET /api/projects/dashboard/manager/skills?agencyId=&profileId=&projectId=` — `ksm.reports.read` : couverture des compétences critiques (criticité Élevée/Bloquante, cible onboarding) cible vs moyenne équipe ; seuils configurables 🟢 ≥ 80 % / 🟠 ≥ 50 % / 🔴 < 50 % ; alerte « 🔴 Top compétence fragile : X (n %) ».

**Database**
- Lectures `skill_targets` + `skill_evaluations(_items)` (moyenne équipe) ; filtre agence via contrat People.

**Backend**
- `ManagerSkillsKpi` ; seuils configurables en `appsettings` (`Ksm:ManagerDashboard:Coverage…`) en V1.

**Frontend**
- Carte Compétences (KPI + table + alerte) ; a11y : couleurs doublées de textes.

#### US 8.3.3 — Manager : KPI Réversibilité

**API**
- `GET /api/projects/dashboard/manager/reversibility?agencyId=&profileId=` — `ksm.reports.read` : score moyen /100 par projet, seuil 70 ; formule documentée (moyenne des ratios manager/cible × 100 sur les compétences cibles).

**Database**
- Lectures `skill_evaluations(_items)` vs `skill_targets`.

**Backend**
- Formule documentée dans le code + doc technique ; KPI « Documentation » **retiré** (Q8 5.6-11 : source V2 obsolète).

**Frontend**
- Carte Réversibilité (score, seuil, tableau par projet) ; a11y.

#### US 8.3.4 — Recalcul sur le modèle unifié KSM

**API**
- Aucune nouvelle route : les 3 projections Manager (8.3.1/8.3.2/8.3.3) lisent le modèle unifié KSM uniquement.

**Database**
- Garde-fou : aucun seed, aucune table de dérivation figée ; tests sur jeu vide ⇒ états vides.

**Backend**
- Aucune dépendance au schéma « unifié V2 » de la maquette (jamais recréé côté web) ; l'invite « Importer le JSON unifié » disparaît.

**Frontend**
- Vue Manager 100 % données réelles ; état vide explicite si aucune donnée.

### E9 — Rapports

#### US 9.1.1 — Sélecteur de rapport

**API**
- Sélecteur : périmètre Onboarding → `GET /api/onboarding/reports/{top|modules|free}` ; périmètre Skills → `GET /api/projects/reports/{top|radar}` — `ksm.reports.read` ; filtres dynamiques (`projectId`, `profileId`, `top=5|10`, `agencyId`, `status`).

**Database**
- Lectures évaluations + contrats (agences, consultants).

**Backend**
- 4 types de rapports implémentés en projections ; statuts dérivés R8 (En cours / Validé / Non validé) ; états vides explicites.

**Frontend**
- Feature `reports` : page Rapports (carte « 🎯 Performance » : Périmètre, Rapport, filtres dynamiques, bouton « 📊 Lancer », zone résultats) ; états vides « Sélectionnez un projet et un profil » / « Aucune évaluation disponible… » ; a11y formulaires.

#### US 9.1.2 — Top 5/10

**API**
- `GET /api/{onboarding|projects}/reports/top?top=5|10&…` — `ksm.reports.read` : `{rank, consultant, email, agence, grade, score /5}` tri score moyen desc.

**Database**
- Moyennes manager (évaluations actives).

**Backend**
- Calcul score moyen par consultant avec filtres.

**Frontend**
- Table Top (Rang / Consultant / Agence / Grade / Score en vert) ; a11y table + score textuel.

#### US 9.1.3 — Radar de compétences

**API**
- `GET /api/projects/reports/radar?projectId=&profileId=&agencyId=` — `ksm.reports.read` : moyenne par module/compétence vs cibles (réutilise snapshots + cibles).

**Database**
- Lectures `skill_snapshots(_values)` + `skill_targets`.

**Backend**
- Agrégat radar (filtre agence via contrat People).

**Frontend**
- `RadarChart` (cible vs obtenu) + table équivalente ; cohérence avec les radars de détail ; a11y chart.

#### US 9.1.4 — Analyse par modules

**API**
- `GET /api/onboarding/reports/modules?projectId=&profileId=` — `ksm.reports.read` : par module, % Validé vs % Non validé + badge.

**Database**
- Lectures `module_evaluations` (J2) + items `module_result` des parcours.

**Backend**
- Agrégat par module.

**Frontend**
- `ModuleBars` (barres verte/rouge + badges %) ; pourcentages toujours textuels ; a11y.

#### US 9.1.5 — Rapports libres

**API**
- `GET /api/onboarding/reports/free?status=&agencyId=` — `ksm.reports.read` : liste Consultant / Agence / Grade / Formation ou Projet / Statut / Score.

**Database**
- Lectures évaluations + contrats.

**Backend**
- Statuts dérivés cohérents (R8).

**Frontend**
- Table filtrée par statut + agence ; a11y table.

#### US 9.2.1 — Export des rapports

**API**
- `GET /api/{scope}/reports/{type}/export?format=csv` (CSV UTF-8 BOM, séparateur `;`, colonnes du rapport) — `ksm.reports.read` (format CSV partout, Q8 5.6-14).

**Database**
- Sans objet.

**Backend**
- CSV streaming (pattern US 4.1.4) ; échappement + en-têtes français.

**Frontend**
- Bouton Export par rapport : `ksm-report-<type>-<date>.csv` ; PDF hors périmètre V1 (décision Q8).

### E10 — Import/Export et migration des données

#### US 10.1.1 — Export JSON versionné

**API**
- `GET /api/backup/export` — `ksm.backup.admin` (Administrateur) : JSON `{schemaVersion, exportedAt, data: {referential, projects, consultants, assignments, skillEvaluations, snapshots, onboardingTemplates, journeys, moduleEvaluations, settings}}` ; fichier `ksm-backup-<AAAAMMJJ>-<HHmm>.json` (rebranding Q5).

**Database**
- Lecture de toutes les contexts ; sérialisation canonique (dates ISO, ids stables) ; schéma versionné et documenté (R9 : compatible entre versions).

**Backend**
- `ExportBackup` (dans un composant dédié qui compose les Infrastructure, comme `Ksm.Migrations`) : stream fichier, métadonnées d'export.

**Frontend**
- Back-office : boutons Exporter (téléchargement) et « Exporter (choisir l'emplacement) » (File System Access API + fallback) ; statut d'opération ; a11y.

#### US 10.1.2 — Import JSON validé

**API**
- `POST /api/backup/import` (multipart) — `ksm.backup.admin` ; contrôle schéma + version ; rejet `422 ksm.backup.schema` avec retour détaillé (R9 : import validé ou rejeté).

**Database**
- Transaction globale : réinitialisation puis réinsertion dans l'ordre référentiels → projets → people → skills → onboarding ; tout échec ⇒ rollback complet.

**Backend**
- `ImportBackup` : validation (schéma, version, cohérence référentielle), application transactionnelle, statuts d'opération + notifications (ligne de statut, repli 1,2 s si aucun retour — héritage maquette).

**Frontend**
- Back-office : Importer (raccourci Alt+I), ligne de statut « en attente → lecture du fichier… → OK/KO », confirmation destructive explicite avant réinitialisation ; a11y.

#### US 10.2.1 — Outil de migration one-shot HTML → PostgreSQL

**API**
- Sans objet (outil CLI — aucun endpoint).

**Database**
- Lit les backups HTML existants (unified 2.1 / ksm-backup 4.0), écrit les contexts (référentiels, projets, consultants, affectations, évaluations, templates, parcours) selon le mapping §5.4 ; comptages de vérification avant/après.

**Backend**
- `Tools/Ksm.DataMigration` (console, `--dry-run` par défaut, `--apply`) : réutilise les Infrastructure de chaque service ; journal de migration ; exécution sur un jeu de données réel vérifié par comptages.

**Frontend**
- Sans objet.

### T — Transverse : conformité RGAA et documentation

#### US T.1 — Tests axe bloquants par page

**API**
- Sans objet.

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- Chaque page livrée embarque ses tests axe (`vitest-axe` : `expect(await axe(container)).toHaveNoViolations()` sur les pages principales) ; exécution bloquante dans `bun run test:coverage` (CI) — écart MagicCV comblé (§3.2).

#### US T.2 — Checklist RGAA par composant

**API**
- Sans objet.

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- Checklist §3.3 appliquée à chaque composant créé (tables, formulaires, modales, charts, KPI, toasts, tooltips) et cochée dans la description de MR.

#### US T.3 — Recette clavier + lecteur d'écran par épic

**API**
- Sans objet.

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- Recette clavier seul + lecteur d'écran (VoiceOver/NVDA) + zoom 200 % des scénarios PDF §17 (A staffer un projet, B évaluer, C suivre l'onboarding, D piloter l'ESN) à la fin de chaque épic ; 0 anomalie bloquante ouverte.

#### US T.4 — Audit RGAA final V1

**API**
- Sans objet.

**Database**
- Sans objet.

**Backend**
- Sans objet.

**Frontend**
- Audit final V1 : grille RGAA 4.1 (106 critères, échantillonnage par composant type), taux de conformité, corrections tracées, déclaration d'accessibilité si exposition hors intranet ; dépend de E1–E9.


---

## 9. Épic E11 — MCP tooling (raffinement du 21/12/2026)

Nouvelle épic **E11** ajoutée au découpage (§6) après minage intégral de l'implémentation MCP de MagicCV (`src/Tools/MagicCv.Mcp`, `docs/technical/mcp-server.md`, CI `publish-mcp`/`security-image-mcp`/propose `mcp`, section « Règles MCP » d'AGENTS.md). KSM expose un **serveur MCP read-only** : les assistants IA lisent KSM avec les permissions de la personne connectée, via Entra délégué + OBO vers les services — le même pattern que la gamme Eureka. **Impact décision Q4 : le serveur MCP est la 7e image (6 → 7).**

**Mission.** Exposer KSM en **lecture seule** aux assistants IA via un serveur MCP (Model Context Protocol), en répliquant le pattern MagicCV/Eureka (src/Tools/MagicCv.Mcp, docs/technical/mcp-server.md) : authentification Entra déléguée avec échange on-behalf-of vers les services KSM, catalogue d'outils read-only par domaine, rate limiting, image CI dédiée et documentation. Impact Q4 : le serveur MCP devient la **7e image** (6 → 7).

**Décisions appliquées.** Q4 : impact image 6 → 7 (mcp) — model Dockerfile/CI MagicCV repris · Q9 : section « Règles MCP » d'AGENTS.md réduite à GitLab (ticket → branche → MR draft → merge humain) · Pattern MagicCV `docs/technical/mcp-server.md` + `src/Tools/MagicCv.Mcp` miné intégralement (DependencyInjection, EurekaTools, McpEntraOptions, CI publish-mcp/security-image-mcp/propose mcp).

**Traçabilité.** [REF MagicCV src/Tools/MagicCv.Mcp + docs/technical/mcp-server.md + .gitlab/ci/publish.yml] [Rapport §2.2/§2.5/§2.6] [Décision Q4/Q9]

**Séquencement.** E11 dépend de E1 (fondations CI/CD, auth, services) ; chaque US d'outils dépend de l'épic de son domaine (E2–E7) puisque chaque outil est un GET sur une API livrée par ce domaine ; l'US CI (11.3.1) suit le squelette du service (11.1.1). Rien ne dépend de E11 : elle peut se livrer en parallèle de la fin du plan dès que son domaine source est prêt.

### F11.1 — Service MCP KSM : squelette et sécurité

**Périmètre.** Créer le service `src/Tools/Ksm.Mcp` (7e image) : transport HTTP MCP stateless sur `/mcp`, authentification Entra déléguée (scope `mcp.access`) avec OBO vers les services KSM, métadonnées RFC 9728, rate limiting par IP, clients HTTP typés par service.

#### US 11.1.1 — Créer le service Ksm.Mcp (squelette read-only)

**Description.** Créer `src/Tools/Ksm.Mcp` sur le pattern `MagicCv.Mcp` : transport HTTP MCP stateless sur `/mcp` (ModelContextProtocol.AspNetCore 1.3.0), ServerInfo `{name: "ksm", title: "KSM Pro"}` + instructions serveur, clients HTTP typés par service KSM (service discovery Aspire), rate limiting par IP, health/status.

**Prêt quand (DoR).** Le service démarre sous Aspire, `/mcp` répond (401 sans token), rate limiting et health checks verts, `verify.ps1` vert.

**Traçabilité.** [REF MagicCV src/Tools/MagicCv.Mcp/Program.cs + DependencyInjection.cs] [Rapport §2.2]

**Décisions capitales.** Q4 : 7e image (impact 6 → 7, assumé).

**Dépendances.** Bloquée par : E1.

**API**
- `POST/GET /mcp` (transport Streamable HTTP **stateless** : chaque requête authentifiée indépendamment, tout réplica répond) ; `GET /.well-known/oauth-protected-resource/mcp` (métadonnées RFC 9728 : resource, authorization_servers, scopes_supported `api://<client>/mcp.access`, bearer_methods header) ; `GET /health`, `GET /status` anonymes.

**Database**
- Aucun contexte propre (passage à travers les services) ; cache de tokens OBO en mémoire par réplica (US 11.1.2).

**Backend**
- `src/Tools/Ksm.Mcp` (Microsoft.NET.Sdk.Web) : Serilog + ServiceDefaults (health, OTel, corrélation) ; `AddKsmMcp` : options `Ksm:Services` (`https+http://referential-api`, `people-api`, `projects-api`, `onboarding-api`) + clients HTTP typés avec handler d'injection token OBO ; validation des options au démarrage (fail-fast) ; rate limiter fenêtre fixe par IP (`Ksm:RateLimiting`, 300/min défaut, 429, limité au chemin `/mcp`) ; forwarded headers de confiance (`Ksm:ForwardedHeaders`) ; `MapMcp("/mcp").RequireAuthorization()` fail-closed ; tests miroir `Tools/Ksm.Mcp.Tests` (options, rate limit, outils).

**Frontend**
- Sans objet.

#### US 11.1.2 — Authentifier le MCP : Entra délégué + OBO

**Description.** Authentification déléguée Microsoft Entra ID (pattern MagicCV) : app registration **KSM – MCP**, scope délégué `mcp.access`, challenge `WWW-Authenticate` avec resource_metadata (discovery OAuth des assistants), échange on-behalf-of vers le scope `access_as_user` des services KSM, ajout du client id MCP aux AllowedClientIds.

**Prêt quand (DoR).** Un assistant configuré (OAuth, redirect URI enregistré) découvre la ressource via le challenge, s'authentifie, et `whoami` renvoie l'identité de la personne connectée avec ses permissions ; un token sans `mcp.access` ou d'un autre tenant est refusé (401).

**Traçabilité.** [REF MagicCV McpEntraOptions.cs + EurekaAccessTokenHandler.cs + docs/technical/mcp-server.md §Authentication/Configuration] [Rapport §2.5]

**Décisions capitales.** Q1 (SSO Entra) appliqué au serveur MCP ; AllowedClientIds étendus.

**Dépendances.** Bloquée par : E1.

**API**
- Challenge `401` avec `WWW-Authenticate: Bearer resource_metadata="…/.well-known/oauth-protected-resource/mcp", scope="api://<mcp-client-id>/mcp.access"` ; `/mcp` exige : issuer tenant v2.0 correct, audience `api://<mcp-client-id>`, `scp` contient `mcp.access`, `tid` = tenant.

**Database**
- Cache de tokens OBO en mémoire (`AddInMemoryTokenCaches`) — authentification par requête, aucun état de session.

**Backend**
- App registration **KSM – MCP** (client confidentiel, credential workload fédérée pour l'échange OBO, redirect URIs des assistants) ; options `Ksm:Entra` {Instance, TenantId, ClientId, Resource (URL publique HTTPS terminant par `/mcp`), DownstreamScope `api://<ksm-api>/access_as_user`} ; `AddMicrosoftIdentityWebApi` + `EnableTokenAcquisitionToCallDownstreamApi()` ; `KsmMcpAccessTokenHandler` injecte le token OBO sur chaque appel de service ; client id MCP ajouté à `Authentication:Entra:AllowedClientIds` des 4 services ; un outil que les rôles n'ouvrent pas répond par une erreur d'outil, jamais par des données.

**Frontend**
- Sans objet.

### F11.2 — Catalogue d'outils MCP par domaine

**Périmètre.** Outils read-only (`[McpServerTool(ReadOnly = true)]`), chaque outil = un GET sur une API existante : whoami, référentiels, projets & compétences, collaborateurs & affectations, skills, onboarding. L'application des permissions reste dans les services (l'outil que les rôles n'ouvrent pas répond par une erreur d'outil, jamais par des données).

#### US 11.2.1 — Outils MCP : identité et référentiels

**Description.** Outils read-only sur les API existantes : `whoami` (Identity `GET /api/me`), `list_agencies` (Referential `GET /api/agencies`), `referential_overview` (`GET /api/overview`), `search_referential` (`GET /api/{clients|delivery-types|periodicities|profiles}?search=&page=&pageSize=`).

**Prêt quand (DoR).** Chaque outil renvoie les données dans le périmètre des permissions de l'appelant ; pagination validée (page ≥ 1, pageSize 1–50) ; catalogue inconnu ⇒ `McpException` explicite.

**Traçabilité.** [REF MagicCV EurekaTools.cs (whoami, list_agencies, referential_overview, search_referential)]

**Décisions capitales.** —

**Dépendances.** Bloquée par : E2.

**API**
- Outils (tous GET, `ReadOnly = true`, `OpenWorld = false`) : `whoami` → Identity `GET /api/me` ; `list_agencies` → `GET /api/agencies` ; `referential_overview` → `GET /api/overview` ; `search_referential(catalogue, search?, page, pageSize)` → `GET /api/{catalogue}?search=&page=&pageSize=` (whitelist : clients, delivery-types, periodicities, profiles).

**Database**
- Sans objet (lecture via services).

**Backend**
- `Tools/KsmTools` : méthodes `[McpServerTool(Name, Title, ReadOnly = true)]` + `Description` sur chaque paramètre ; validation pagination (`McpException`) ; réponses = JSON passthrough (string) ; permissions appliquées par les services (`ksm.referential.read`).

**Frontend**
- Sans objet.

#### US 11.2.2 — Outils MCP : projets et compétences cibles

**Description.** Outils read-only : `search_projects`, `get_project`, `get_project_skill_matrix` (cibles par profil avec criticité), `get_project_snapshots` (radar cible vs équipe par date).

**Prêt quand (DoR).** Pagination et ids validés ; un projet désactivé reste lisible mais marqué `active=false`.

**Traçabilité.** [REF MagicCV EurekaTools.cs (search_talents/get_talent pattern)]

**Décisions capitales.** —

**Dépendances.** Bloquée par : E3.

**API**
- Outils : `search_projects(search?, page, pageSize)` → `GET /api/projects?search=&page=&pageSize=` ; `get_project(projectId)` → `GET /api/projects/{id}` ; `get_project_skill_matrix(projectId, profileId?)` → `GET /api/projects/{id}/skill-targets?profileId=` ; `get_project_snapshots(projectId, date?)` → `GET /api/projects/{id}/snapshots`.

**Database**
- Sans objet.

**Backend**
- Idem catalogue (pagination, `McpException`, JSON passthrough) ; permissions `ksm.projects.read`/`ksm.skills.read` appliquées par le service.

**Frontend**
- Sans objet.

#### US 11.2.3 — Outils MCP : collaborateurs et affectations

**Description.** Outils read-only : `search_consultants`, `get_consultant`, `list_consultant_assignments`, `list_active_assignments`.

**Prêt quand (DoR).** Pagination validée ; les affectations actives reflètent la règle R3.

**Traçabilité.** [REF MagicCV EurekaTools.cs]

**Décisions capitales.** —

**Dépendances.** Bloquée par : E4.

**API**
- Outils : `search_consultants(search?, page, pageSize)` → `GET /api/consultants` ; `get_consultant(consultantId)` → `GET /api/consultants/{id}` ; `list_consultant_assignments(consultantId)` → `GET /api/consultants/{id}/assignments` ; `list_active_assignments(page, pageSize)` → `GET /api/assignments?active=true`.

**Database**
- Sans objet.

**Backend**
- Idem catalogue ; permissions `ksm.people.read` appliquées par le service.

**Frontend**
- Sans objet.

#### US 11.2.4 — Outils MCP : évaluations skills

**Description.** Outils read-only : `get_consultant_skill_history` (séries par compétence), `get_project_skill_snapshot` (moyennes équipe par date).

**Prêt quand (DoR).** Historique et snapshots conformes aux règles R4/R5.

**Traçabilité.** [REF MagicCV EurekaTools.cs]

**Décisions capitales.** —

**Dépendances.** Bloquée par : E5.

**API**
- Outils : `get_consultant_skill_history(consultantId, projectId?, profileId?)` → `GET /api/skills/consultants/{id}/history` ; `get_project_skill_snapshot(projectId, date?)` → `GET /api/skills/snapshots?projectId=&date=`.

**Database**
- Sans objet.

**Backend**
- Idem catalogue ; permissions `ksm.skills.read`.

**Frontend**
- Sans objet.

#### US 11.2.5 — Outils MCP : onboarding (templates et parcours)

**Description.** Outils read-only : `list_onboarding_templates`, `get_onboarding_template` (modules + jalons), `list_journeys` (par statut/projet), `get_journey` (jalons + items + suivi J5).

**Prêt quand (DoR).** Statuts de jalons et suivi J5 lisibles ; templates désactivés marqués `active=false`.

**Traçabilité.** [REF MagicCV EurekaTools.cs]

**Décisions capitales.** —

**Dépendances.** Bloquée par : E6, E7.

**API**
- Outils : `list_onboarding_templates(projectId?, page, pageSize)` → `GET /api/templates` ; `get_onboarding_template(templateId)` → `GET /api/templates/{id}` (modules + milestones) ; `list_journeys(projectId?, status?, page, pageSize)` → `GET /api/journeys` ; `get_journey(journeyId)` → `GET /api/journeys/{id}`.

**Database**
- Sans objet.

**Backend**
- Idem catalogue ; permissions `ksm.onboarding.read`.

**Frontend**
- Sans objet.

### F11.3 — Livraison, CI/CD et documentation

**Périmètre.** Intégrer l'image `mcp` au pipeline (publish, container scanning, proposition GitOps workload), documenter le serveur (docs/technical/mcp-server.md) et poser les règles MCP d'AGENTS.md (serveur produit + intégration agent GitLab).

#### US 11.3.1 — Intégrer l'image MCP à la CI/CD et au GitOps (7e image)

**Description.** Dockerfile : targets `build-mcp` + stage runtime `mcp` ; CI : jobs `publish-mcp` / `publish-development-mcp` (ACR, digest variable `MCP_IMAGE_DIGEST`), container scanning `security-image-mcp`, proposition GitOps du workload `mcp`. **Impact Q4 : 6 → 7 images** (resource groups et variables de digest ajoutés).

**Prêt quand (DoR).** Pipeline vert avec la 7e image publiée et scannée ; proposition GitOps `mcp` générée (workload `ksm-mcp`).

**Traçabilité.** [REF MagicCV Dockerfile (build-mcp/mcp) + .gitlab/ci/{publish,publish-development,quality-security,propose}.yml sections mcp]

**Décisions capitales.** Q4 : image 6 → 7 ; Q7 : GitOps KSM.

**Dépendances.** Bloquée par : E1, US 11.1.1.

**API**
- Sans objet.

**Database**
- Sans objet.

**Backend**
- Dockerfile multi-stage : target `build-mcp` (publish Release de `Ksm.Mcp.csproj`) + stage `FROM runtime AS mcp` ; CI : `publish-mcp` / `publish-development-mcp` (composant ACR, resource-group de publication, digest `MCP_IMAGE_DIGEST`), `security-image-mcp` (Trivy sur le digest), scanning conteneurs ; propose : workload `mcp` (alias `ksm-mcp`, `deployment.yaml` + digest variable) dans `azure-forges-innovation-gitops-ksm` (production ; development si l'environnement dev est retenu).

**Frontend**
- Sans objet.

#### US 11.3.2 — Documenter le serveur MCP et poser les règles MCP d'AGENTS.md

**Description.** Rédiger `docs/technical/mcp-server.md` KSM (authentification déléguée, outils, configuration `Ksm__Entra__*`, rate limiting, local Aspire `Parameters:mcp-enabled` désactivé par défaut) et la section MCP d'`AGENTS.md` : règles du serveur produit (outil = méthode `[McpServerTool]` read-only, tout outil d'écriture = décision produit à monter) + intégration agent (Q9 : GitLab uniquement — ticket → branche `<type>/<ticket>-<slug>` → MR draft vers `dev` avec lien ticket, **jamais de merge par agent**, opérations destructives interdites, tokens moindre privilège).

**Prêt quand (DoR).** Docs relues ; un nouvel outil suit la procédure documentée ; la configuration locale Aspire est désactivée par défaut.

**Traçabilité.** [REF MagicCV docs/technical/mcp-server.md + AGENTS.md §MCP Integration (réduit à GitLab, Q9)] [Décision Q9]

**Décisions capitales.** Q9 : MCP agent = GitLab only.

**Dépendances.** Bloquée par : US 11.1.1.

**API**
- Documentation des endpoints MCP (aucun code nouveau).

**Database**
- Sans objet.

**Backend**
- `docs/technical/mcp-server.md` : modèle d'authentification (délegué + OBO + AllowedClientIds), catalogue d'outils, configuration (Instance, TenantId, ClientId, Resource, DownstreamScope, RateLimiting, ForwardedHeaders), local Aspire (`Parameters:mcp-enabled=false` par défaut + client id/secret user-secrets) ; `AGENTS.md` : section « Règles MCP » (serveur produit : ajout d'outil = `[McpServerTool(ReadOnly = true)]`, écriture = décision produit ; agent : GitLab ticket → branche → MR draft → merge humain, jamais de merge/auto-merge, jamais de delete, tokens `read_api`/`api` moindre privilège).

**Frontend**
- Surface d'aide utilisateur « Connecter un assistant IA » (page Help) notée comme option post-V1 (MagicCV la porte dans Configuration > MCP + Help ; non requise pour V1 KSM).


<!-- raffinement-2026-12-21:end -->

# Conclusion du plan

**Ce qui a été fait** : lecture intégrale des deux sources produit (HTML 7 261 lignes, PDF 528 lignes extraites), minage direct du code de référence MagicCV (manifests, CI, docs techniques, design system, AGENTS.md), vérification explicite des zones d'ombre (usage réel de vitest-axe), et rédaction du plan en 7 sections avec sources citées pour chaque affirmation majeure.

**Ce qui n'a pas été fait** (conformément au brief) : aucune création de dépôt, aucun work item, aucun calcul de dépendances (DAG) — le §6 décrit les dépendances en prose et le capitaine valide d'abord les 9 décisions du §7.

**Prochaine étape recommandée** : répondre aux questions Q1–Q9 (au minimum Q1–Q5 et Q7 qui conditionnent E1) ; sur validation, le §6 se traduit en work items (épics → features → US) et le DAG de dépendances est calculé à partir des dépendances en prose, sans modification du périmètre.

**Fin du rapport.**
