#!/usr/bin/env python3
"""build_sota_deck.py — SOTA deck-spec.json -> composed deck via the motif library.

The SOTA build path: spec -> motif library -> QA gate (lint_geometry +
qa_gate) -> validate. Loads the SOTA template package (patched layouts baked
in: 32 pt title block at the charte anchor, 14 pt blue subtitle placeholder,
0.83 in grid furniture, confidentiality footer on the content layouts, no
cover form fields), composes every spec slide from scratch with the
parametric motif builders, and drops the template's unused example slides.

Spec (full schema: sota-deck-spec.schema.json next to the template):
{
  "template": "<path>",          # optional: $PPTX_SOTA_TEMPLATE, else the
                                 # skill-bundled copy (template/sota-template
                                 # .pptx), else the canonical template under
                                 # ~/firstmate/data/pptx-templates/sota-v3/
  "output": "out/deck.pptx",
  "icons_dir": "<path>",         # optional: lucide-<name>-navy.{svg,png}
  "slides": [
    {"pattern": "cover", "title": ["Ligne 1", "Ligne 2"], "subtitle": ...,
     "meta": ..., "date": ..., "visual": "<png or null>"},
    {"pattern": "spine_cards", "title": ..., "subtitle": ...,
     "cards": [{"num": "01", "title": ..., "body": ...}, ...], "lead": ...},
    {"pattern": "phase_columns", ..., "columns": [{"kicker", "title",
     "bullets": [...]}, ...], "lead": ..., "chevrons": [...],
     "invert_last": true},
    {"pattern": "kicker_columns", ..., "columns": [{"kicker", "bullets"}],
     "band": {"lead": ..., "body": ...}},
    {"pattern": "kpi_cards", ..., "kpis": [{"value", "caption"}], "lead": ...,
     "chevrons": [...], "band": {"lead", "body"}},
    {"pattern": "header_cards", ..., "cards": [{"title", "body"}],
     "lead": ..., "chevrons": [...], "close": {"lead", "body"}},
    {"pattern": "badge_steps", ..., "lead": ...,
     "steps": [{"num", "label", "subs": [...]}], "band": {"lead", "body"}},
    {"pattern": "navy_columns", ..., "columns": [{"kicker", "bullets"}],
     "band": {"lead", "body"}},
    {"pattern": "containers", ..., "containers": [{"heading", "icon",
     "cards": [...]}], "pill": ...},
    {"pattern": "summary", ..., "intro": ...,
     "rows": [{"num", "title", "body"}], "next": {"lead", "body"},
     "backdrop": "<jpg or 'template:assets/backdrop-navy.jpg'>"},
    {"pattern": "closing", "heading": ..., "subtitle": ...,
     "blocks": [[paragraph strings], [paragraph strings]]},
    {"pattern": "styled_table", "headers": [...], "rows": [[...], ...],
     "col_widths": [...], "lead": ...},
    {"pattern": "takeaway", "rows": [{"lead", "body"}, ...],
     "band": {"lead", "body"}},
    {"pattern": "chevron_badges", "chevrons": [...], "lead": ...,
     "close": {"lead", "body"}},
    {"pattern": "compose", "title": ..., "subtitle": ...,
     "blocks": [
        {"primitive": "lead_in", "slot": "top", "text": ...},
        {"primitive": "kpi_card", "region_in": {"x", "y", "w", "h"},
         "cols": 4, "col": 0, "value": ..., "caption": ...},
        {"primitive": "chevron_band", "slot": "footer", "labels": [...]}
     ]}
  ]
}

Every param is optional: omitted params compose the generic placeholder
content, so {"pattern": "spine_cards"} alone yields a compliant example
slide. One host slide per pattern (the template carries one example each);
template slides whose pattern is absent from the spec are dropped.

The "compose" slide kind (compositional primitives, full language in
compose_blocks.py and sota-deck-spec.schema.json): each block places ONE
motif-library primitive with an optional region hint - a named slot
(top/upper/body/lower/lead/footer/full), fractions of the charte grid
content box ("region"), inches ("region_in"), an equal-columns subdivision
("cols"/"col"/"gutter", or a named "grid" registered by an equal_columns
block), or a rows subdivision. A compose slide takes the lowest free
content host (its example slide is wiped first, so any content host
composes identically); named patterns keep their fixed hosts and the
surviving slides are reordered to the spec's slide order at the end. The
negative rules stay enforced: absent colors cycle the sequence ladder,
chevron strips refuse same-fill neighbours, explicit text sizes below
9 pt are refused at compose time.
"""
import copy
import os
import sys
import tempfile

try:
    from pptx import Presentation
    from pptx.util import Inches
    from pptx.enum.text import PP_ALIGN
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.oxml.ns import qn
except ImportError:
    sys.exit(
        "build_sota_deck.py: python-pptx unavailable - run under the pinned "
        'venv: PPTX_SKILL_PYTHON="$(scripts/ensure_venv.sh)" '
        '"$PPTX_SKILL_PYTHON" scripts/build_sota_deck.py <spec.json>'
    )

from motifs import (SLIDE_W, MARGIN_L, CONTENT_R, CONTENT_W, GUTTER_COMEX,
                    LADDER, NAVY, BLUE, PALE, RED, PURPLE, INK, PRIMARY,
                    HAIRLINE, BAND, MUTED, SEMIBOLD, BODY, add_text, P, PR,
                    add_shape, equal_columns, spine_card, phase_column,
                    chevron_strip, chevron_band, kpi_card, takeaway_band,
                    takeaway_pill, numbered_badge, badge_row,
                    container_with_inner_cards, stadium_row, icon_chip,
                    lead_in, styled_table)
from compose_blocks import (ComposeError, clear_slide, _place_ph,
                            _zero_insets, place_title as set_title,
                            place_subtitle as subtitle_box, compose_slide)

DEFAULT_TEMPLATE = os.path.expanduser(
    "~/firstmate/data/pptx-templates/sota-v3/sota-template.pptx")
# bundled copy ships with the skill so the default base works in any home;
# regenerate it from the canonical template after re-running the assembly
BUNDLED_TEMPLATE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "template", "sota-template.pptx")

# pattern -> host slide index in the SOTA template (one example each)
PATTERN_HOSTS = {
    "cover": 0, "spine_cards": 1, "phase_columns": 2, "kicker_columns": 3,
    "kpi_cards": 4, "header_cards": 5, "badge_steps": 6, "navy_columns": 7,
    "containers": 8, "summary": 9, "closing": 10, "styled_table": 11,
    "takeaway": 12, "chevron_badges": 13,
}
LADDER4 = [NAVY, BLUE, RED, PURPLE]


# ------------------------------------------------------------- template io
def resolve_template(spec):
    path = spec.get("template") or os.environ.get("PPTX_SOTA_TEMPLATE") \
        or BUNDLED_TEMPLATE
    if not path or not os.path.exists(path):
        path = DEFAULT_TEMPLATE
    if not path or not os.path.exists(path):
        sys.exit(f"build_sota_deck.py: template not found - set spec "
                 f'"template", $PPTX_SOTA_TEMPLATE, or install the SOTA '
                 f"template at {DEFAULT_TEMPLATE} (canonical location; the "
                 f"skill copy lives at {BUNDLED_TEMPLATE})")
    return path


def delete_slide(prs, pos):
    sldIdLst = prs.slides._sldIdLst
    sldId = list(sldIdLst)[pos]
    rId = sldId.get(qn("r:id"))
    prs.part.drop_rel(rId)
    sldIdLst.remove(sldId)


def template_logo(prs):
    """Extract the DARK content logo (top-right picture of a content layout)
    to a temp file; None when the template carries none. Several layouts may
    carry a top-right logo (cover/Light_blue variants are white-on-dark) —
    pick the darkest blob so it reads on white content slides."""
    candidates = []
    for layout in prs.slide_layouts:
        for sh in layout.shapes:
            if sh.shape_type is None or "PICTURE" not in str(sh.shape_type):
                continue
            try:
                if sh.left is None or sh.left <= Inches(11) \
                        or sh.top >= Inches(1.5):
                    continue
                blob = sh.image.blob
            except Exception:
                continue
            candidates.append(blob)
    if not candidates:
        return None

    def luminance(blob):
        try:
            from PIL import Image
            import io
            im = Image.open(io.BytesIO(blob)).convert("L")
            hist = im.histogram()
            total = sum(hist) or 1
            return sum(i * c for i, c in enumerate(hist)) / total
        except Exception:
            return 255.0  # unknown -> deprioritize

    blob = min(candidates, key=luminance)
    fd, path = tempfile.mkstemp(suffix="-sota-logo.png")
    with os.fdopen(fd, "wb") as f:
        f.write(blob)
    return path


def add_logo(slide, logo_path):
    """Top-right content-slide logo; skipped when the layout already carries
    one (SOTA furniture normalization)."""
    if logo_path is None:
        return
    for sh in slide.slide_layout.shapes:
        if sh.shape_type is not None and "PICTURE" in str(sh.shape_type):
            try:
                if sh.left is not None and sh.left > Inches(11):
                    return
            except Exception:
                pass
    slide.shapes.add_picture(logo_path, Inches(11.549), Inches(0.206),
                             Inches(1.531), Inches(0.394))


def bullet_paras(items, size=11.5, color=INK, leading=1.12, gap=5):
    out = []
    for i, it in enumerate(items):
        out.append({"runs": [(it, {"size": size, "color": color,
                                   "font": BODY})],
                    "leading": leading, "spc_bef": None if i == 0 else gap,
                    "bullet": "dot"})
    return out


def _asset(ctx, s, key, default):
    v = s.get(key, default)
    if isinstance(v, str) and v.startswith("template:"):
        v = os.path.join(ctx["template_dir"], v.split(":", 1)[1])
    return v


# ------------------------------------------------------------- composers
def p_cover(slide, s, ctx):
    clear_slide(slide, keep_idxs=())
    visual = _asset(ctx, s, "visual", None)
    if visual:
        slide.shapes.add_picture(visual, Inches(-0.205), Inches(1.05),
                                 Inches(5.4), Inches(5.4))
    tx = 6.184
    lines = s.get("title") or ["Titre de la présentation",
                               "en deux lignes courtes"]
    add_text(slide, tx, 2.30, 6.7, 1.7,
             [{"runs": [(ln, {"size": 40, "bold": True, "color": "FFFFFF",
                              "font": SEMIBOLD})], "leading": 1.04}
              for ln in lines], name="Titre couverture")
    add_text(slide, tx, 4.15, 6.5, 0.6,
             [P(s.get("subtitle", "Sous-titre : une phrase d'accroche"),
                size=18, color=PALE, leading=1.15)],
             name="Sous-titre couverture")
    add_text(slide, tx, 5.75, 5.0, 0.7,
             [P(s.get("meta", "Direction · Métiers · DSI"), size=14,
                color=MUTED, leading=1.1),
              P(s.get("date", "JJ/MM/AAAA"), size=14, color=MUTED,
                leading=1.1, spc_bef=4)], name="Méta couverture")


def p_spine_cards(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "Ce que nous proposons"))
    subtitle_box(slide, s.get("subtitle",
                              "Quatre messages pour un déploiement maîtrisé"))
    cols = equal_columns(2, GUTTER_COMEX)
    w = cols[0][1]
    rows_y = (1.90, 1.90 + 2.13 + GUTTER_COMEX)
    cards = s.get("cards") or [
        {"num": "01", "title": "Titre du message",
         "body": "Corps du message : deux à trois lignes qui développent "
                 "le titre sans le répéter, en phrases courtes."},
        {"num": "02", "title": "Titre du message",
         "body": "Corps du message : deux à trois lignes qui développent "
                 "le titre sans le répéter, en phrases courtes."},
        {"num": "03", "title": "Titre du message",
         "body": "Corps du message : deux à trois lignes qui développent "
                 "le titre sans le répéter, en phrases courtes."},
        {"num": "04", "title": "Titre du message",
         "body": "Corps du message : deux à trois lignes qui développent "
                 "le titre sans le répéter, en phrases courtes."},
    ]
    for i, c in enumerate(cards):
        x, _ = cols[i % 2]
        y = rows_y[i // 2]
        spine_card(slide, x, y, w, 2.13, c.get("num", f"0{i + 1}"),
                   LADDER4[i % 4], c.get("title", "Titre du message"),
                   c.get("body", "Corps du message."))
    lead_in(slide, MARGIN_L, 6.55, CONTENT_W,
            s.get("lead", "Chaque bloc porte un message unique et une preuve."))
    add_logo(slide, ctx["logo"])


def p_phase_columns(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "Une trajectoire en quatre phases"))
    subtitle_box(slide, s.get("subtitle",
                              "Quatre phases menées dans l'ordre, chacune "
                              "validée avant la suivante"))
    cols = equal_columns(4, GUTTER_COMEX)
    columns = s.get("columns") or [
        {"kicker": "PHASE 1", "title": "Titre de la phase",
         "bullets": ["Objectif : ce que la phase apporte",
                     "Activités : ce qui est fait, et comment",
                     "Livrables : ce qui est produit"]},
        {"kicker": "PHASE 2", "title": "Titre de la phase",
         "bullets": ["Objectif : ce que la phase apporte",
                     "Activités : ce qui est fait, et comment",
                     "Livrables : ce qui est produit"]},
        {"kicker": "PHASE 3", "title": "Titre de la phase",
         "bullets": ["Objectif : ce que la phase apporte",
                     "Activités : ce qui est fait, et comment",
                     "Livrables : ce qui est produit"]},
        {"kicker": "PHASE 4", "title": "Titre de la phase",
         "bullets": ["Objectif : ce que la phase apporte",
                     "Activités : ce qui est fait, et comment",
                     "Livrables : ce qui est produit"]},
    ]
    invert_last = s.get("invert_last", True)
    for i, c in enumerate(columns):
        x, w = cols[i]
        phase_column(slide, x, 1.70, w, 3.88, LADDER4[i % 4],
                     c.get("kicker", f"PHASE {i + 1}"), band_h=0.68,
                     title=c.get("title"),
                     items=c.get("bullets") or ["Point clé à couvrir"],
                     invert=(invert_last and i == len(columns) - 1))
    lead_in(slide, MARGIN_L, 5.78, CONTENT_W,
            s.get("lead", "Chaque phase est validée avant la suivante : "
                          "gains mesurés, équipes montées en autonomie."))
    chevron_band(slide, MARGIN_L, 6.18, CONTENT_W,
                 s.get("chevrons") or ["Étape 1", "Étape 2", "Étape 3",
                                       "Étape 4"],
                 [LADDER4[i % 4] for i in range(len(s.get("chevrons")
                                                  or [0, 0, 0, 0]))],
                 h=0.5)
    add_logo(slide, ctx["logo"])


def p_kicker_columns(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "Un déploiement piloté en quatre temps"))
    subtitle_box(slide, s.get("subtitle",
                              "Une intervention initiale, puis l'autonomie "
                              "des équipes"))
    cols = equal_columns(4, GUTTER_COMEX)
    columns = s.get("columns") or [
        {"kicker": "01 · CADRER",
         "bullets": ["État des lieux et cas d'usage prioritaires",
                     "Cadrage sécurité et conformité",
                     "Premiers gains mesurés"]},
        {"kicker": "02 · METTRE À DISPOSITION",
         "bullets": ["Starter kit déployé sur les postes",
                     "Parcours de formation initiale",
                     "Accès aux outils et aux environnements"]},
        {"kicker": "03 · ACCOMPAGNER",
         "bullets": ["Un référent identifié et outillé",
                     "Accompagne les équipes au quotidien",
                     "Diffuse les bonnes pratiques"]},
        {"kicker": "04 · AMÉLIORER",
         "bullets": ["Retours d'usage collectés et analysés",
                     "Nouveaux cas d'usage au fil des phases",
                     "Règles et outils ajustés en continu"]},
    ]
    for i, c in enumerate(columns):
        x, w = cols[i]
        phase_column(slide, x, 1.75, w, 3.90, LADDER4[i % 4],
                     c.get("kicker", f"0{i + 1} · KICKER"), band_h=0.68,
                     items=c.get("bullets") or ["Point clé à couvrir"])
    band = s.get("band") or {}
    takeaway_band(slide, MARGIN_L, 6.00, CONTENT_W,
                  band.get("lead", "Le fil conducteur : "),
                  band.get("body", "mesurer à chaque étape, capitaliser les "
                                   "retours, et faire monter les équipes en "
                                   "autonomie."), h=0.85)
    add_logo(slide, ctx["logo"])


def p_kpi_cards(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "Retour d'expérience"))
    subtitle_box(slide, s.get("subtitle",
                              "Des chiffres qui parlent : la preuve par la "
                              "mesure"))
    kpis = s.get("kpis") or [
        {"value": "−50 %", "caption": "de temps sur le cycle traité — "
                                      "mesure à confirmer à l'échelle"},
        {"value": "96 000", "caption": "lignes de code produites, relues et "
                                       "intégrées — dont 17 000 lignes de "
                                       "tests"},
        {"value": "1 055", "caption": "tests verts exécutés à chaque étape "
                                      "du flux — la qualité est vérifiée "
                                      "par la plateforme"},
        {"value": "112", "caption": "décisions tracées et justifiées — "
                                    "auditabilité native"},
    ]
    cols = equal_columns(4, 0.28)
    for i, k in enumerate(kpis):
        x, w = cols[i]
        kpi_card(slide, x, 1.62, w, 2.05, k.get("value", "KPI"),
                 k.get("caption", "Légende du chiffre clé."))
    lead_in(slide, MARGIN_L, 3.98, CONTENT_W,
            s.get("lead", "Pourquoi ça marche — la méthode compte autant "
                          "que l'outil :"))
    chevron_strip(slide, MARGIN_L, 4.42, CONTENT_W,
                  s.get("chevrons") or [
                      "Contrat d'interface validé avant chaque tranche",
                      "Développement back et front en parallèle",
                      "Build, tests, relecture par un agent indépendant",
                      "Durées, prompts, décisions consignés à chaque étape"],
                  LADDER4, h=0.95, size=12)
    band = s.get("band") or {}
    takeaway_band(slide, MARGIN_L, 5.75, CONTENT_W,
                  band.get("lead", "1 développeur superviseur + 1 agent "
                                   "orchestrateur + 6 agents spécialisés "),
                  band.get("body", "(concepteur, dev-back, dev-front, "
                                   "testeur, vérificateur, relecteur). Chaque "
                                   "panne réelle est convertie en règle ; les "
                                   "mesures consolidées alimentent la phase "
                                   "suivante."), h=1.05)
    add_logo(slide, ctx["logo"])


def p_header_cards(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "La vision cible"))
    subtitle_box(slide, s.get("subtitle",
                              "L'agent exécute ; l'humain décide de ce qui "
                              "part en production"))
    cols = equal_columns(4, GUTTER_COMEX)
    cards = s.get("cards") or [
        {"title": "L'agent, cheville ouvrière",
         "body": "Un agent reçoit un brief, crée une branche, code, teste, "
                 "ouvre une Pull Request et rend compte. La forge devient "
                 "le socle de production et la mémoire de tout ce qui est "
                 "livré."},
        {"title": "L'humain, maître des décisions",
         "body": "Priorisation, approbation des fusions, mises en "
                 "production, arbitrage des incidents : les agents "
                 "exécutent, les humains décident."},
        {"title": "Un flux gouverné par construction",
         "body": "Des seuils de qualité exprimés en code s'appliquent à "
                 "chaque PR ; chaque action d'agent est tracée et "
                 "attribuée dans la forge."},
        {"title": "Un socle zéro confiance",
         "body": "Chaque agent s'exécute en bac à sable, sans accès direct "
                 "au réseau ; l'IA pilotée ne dégrade pas la qualité, elle "
                 "la renforce et la systématise."},
    ]
    for i, c in enumerate(cards):
        x, w = cols[i]
        phase_column(slide, x, 1.65, w, 2.95, LADDER4[i % 4],
                     c.get("title", "Titre du principe"), band_h=0.80,
                     band_size=15, items=[c.get("body", "Corps du principe.")],
                     item_style="plain", body_size=12)
    lead_in(slide, MARGIN_L, 4.85, CONTENT_W,
            s.get("lead", "Le flux de bout en bout, de l'idéation à "
                          "l'exploitation :"))
    labels = s.get("chevrons") or ["Idée", "Spécifs", "Dév", "Tests",
                                   "PR & CI", "Mise en prod", "Run"]
    # crisp step boundaries: cycle the sequence ladder so adjacent chevrons
    # never share a fill (exemplar-faithful; chevron_strip refuses repeats)
    chevron_strip(slide, MARGIN_L, 5.28, CONTENT_W, labels,
                  [LADDER4[i % 4] for i in range(len(labels))], h=0.5,
                  size=12)
    close = s.get("close") or {}
    add_text(slide, MARGIN_L, 6.05, CONTENT_W, 0.8,
             [PR([(close.get("lead", "Décisions humaines aux points clés"),
                   {"size": 13, "bold": True, "color": NAVY,
                    "font": SEMIBOLD}),
                  (close.get("body", " — brief, fusion, mise en production, "
                                     "incidents — exécution par les agents "
                                     "partout ailleurs. La qualité est "
                                     "vérifiée par la plateforme, pas "
                                     "seulement par les personnes."),
                   {"size": 13, "color": INK, "font": BODY})],
                 leading=1.18)], name="Phrase de clôture")
    add_logo(slide, ctx["logo"])


def p_badge_steps(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "L'architecture de déploiement"))
    subtitle_box(slide, s.get("subtitle",
                              "De l'intention jusqu'à l'activation en "
                              "production"))
    lead_in(slide, MARGIN_L, 1.52, CONTENT_W,
            s.get("lead", "Un seul fil, sans rupture : les mêmes principes "
                          "de l'intention à l'activation."))
    cols = equal_columns(4, GUTTER_COMEX)
    steps = s.get("steps") or [
        {"num": "01", "label": "Intention",
         "subs": ["Brief écrit : source unique de vérité",
                  "Contrats d'interface validés avant le code",
                  "Spécifications et tests dérivés du même contrat"]},
        {"num": "02", "label": "Construction",
         "subs": ["PR, CI renforcée, revues systématiques",
                  "Seuils de qualité en code",
                  "Chaque action tracée et attribuée"]},
        {"num": "03", "label": "Déploiement",
         "subs": ["Déployer n'est pas activer",
                  "Le feature switch découple la mise en production de "
                  "l'exposition"]},
        {"num": "04", "label": "Activation",
         "subs": ["Activation progressive, par population",
                  "Rollback instantané, sans redéploiement",
                  "Qualité vérifiée par la plateforme"]},
    ]
    for i, st in enumerate(steps):
        x, w = cols[i]
        cx = x + w / 2
        numbered_badge(slide, cx, 2.42, st.get("num", f"0{i + 1}"))
        add_shape(slide, MSO_SHAPE.RECTANGLE, cx - 0.007, 2.72, 0.014, 0.15,
                  fill=HAIRLINE, name="Invite")
        chevron_strip(slide, x, 2.88, w, [st.get("label", "Étape")],
                      [LADDER4[i % 4]], h=0.5, size=12.5)
        add_text(slide, x, 3.62, w, 2.2,
                 bullet_paras(st.get("subs") or ["Point clé à couvrir"]),
                 name=f"Sous-liste {st.get('num', i)}")
    band = s.get("band") or {}
    takeaway_band(slide, MARGIN_L, 6.00, CONTENT_W,
                  band.get("lead", "Une chaîne gouvernée de bout en bout : "),
                  band.get("body", "les mêmes garde-fous de l'intention à "
                                   "l'activation des fonctionnalités en "
                                   "production."), h=0.85)
    add_logo(slide, ctx["logo"])


def p_navy_columns(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "Un changement accompagné"))
    subtitle_box(slide, s.get("subtitle",
                              "Conduite du changement, organisation et "
                              "conduite des projets évoluent ensemble"))
    cols = equal_columns(3, GUTTER_COMEX)
    columns = s.get("columns") or [
        {"kicker": "CONDUITE DU CHANGEMENT",
         "bullets": ["Communication régulière : vision, étapes, résultats "
                     "mesurés",
                     "Équipes impliquées dès l'état des lieux",
                     "Appropriation progressive : formation, binômage"]},
        {"kicker": "ÉVOLUTION DE L'ORGANISATION",
         "bullets": ["Nouveaux rôles : référent IA, pilote de flotte",
                     "Équipes réduites et agiles",
                     "Montée en compétences continue"]},
        {"kicker": "CONDUITE DES PROJETS",
         "bullets": ["Le brief écrit devient le livrable clé",
                     "File de tâches priorisée : unique source de vérité",
                     "Pilotage par l'intention : objectifs et garde-fous"]},
    ]
    for i, c in enumerate(columns):
        x, w = cols[i]
        phase_column(slide, x, 1.75, w, 3.90, NAVY,
                     c.get("kicker", f"COLONNE {i + 1}"), band_h=0.68,
                     items=c.get("bullets") or ["Point clé à couvrir"])
    band = s.get("band") or {}
    takeaway_band(slide, MARGIN_L, 6.00, CONTENT_W,
                  band.get("lead", "Dans la boucle à haute agilité, "
                                   "l'abandon — décidé, assumé et consigné "
                                   "— vaut autant que le succès : "),
                  band.get("body", "expérimenter devient peu coûteux, et la "
                                   "performance se mesure à la vitesse "
                                   "d'élimination des mauvaises pistes."),
                  h=0.85)
    add_logo(slide, ctx["logo"])


def p_containers(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "Nous vous accompagnons à chaque étape"))
    subtitle_box(slide, s.get("subtitle",
                              "Une équipe dédiée, du cadrage à votre "
                              "autonomie"))
    cols = equal_columns(3, 0.30)
    containers = s.get("containers") or [
        {"heading": "Cadrer & démarrer", "icon": "compass",
         "cards": ["État des lieux et sélection des cas d'usage à fort "
                   "rapport gains/risque",
                   "Starter kit et cadrage sécurité"]},
        {"heading": "Former & faire monter", "icon": "graduation-cap",
         "cards": ["Formation, binômage et référent IA",
                   "Vos équipes s'approprient les outils et les bonnes "
                   "pratiques"]},
        {"heading": "Industrialiser & transmettre", "icon": "rocket",
         "cards": ["Intégration à votre CI/CD, gouvernance",
                   "Mesures, retours d'expérience et transfert complet : "
                   "vous pilotez"]},
    ]
    for i, c in enumerate(containers):
        x, w = cols[i]
        container_with_inner_cards(slide, x, 2.05, w, 3.85,
                                   c.get("heading", "Titre du volet"),
                                   c.get("cards") or ["Contenu du volet."],
                                   chip=True)
        icon = c.get("icon")
        if icon:
            icon_chip(slide, x + w / 2, 2.47,
                      os.path.join(ctx["icons_dir"],
                                   f"lucide-{icon}-navy.svg"),
                      os.path.join(ctx["icons_dir"],
                                   f"lucide-{icon}-navy.png"))
    takeaway_pill(slide, MARGIN_L, 6.25, CONTENT_W,
                  s.get("pill", "Objectif : votre autonomie — des gains "
                                "mesurés à chaque phase, des équipes qui "
                                "avancent seules."))
    add_logo(slide, ctx["logo"])


def p_summary(slide, s, ctx):
    clear_slide(slide)
    backdrop = _asset(ctx, s, "backdrop", "template:assets/backdrop-navy.jpg")
    if backdrop and os.path.exists(backdrop):
        pic = slide.shapes.add_picture(backdrop, 0, 0, Inches(SLIDE_W),
                                       Inches(7.5))
        slide.shapes._spTree.remove(pic._element)
        slide.shapes._spTree.insert(2, pic._element)
    else:
        bg = add_shape(slide, MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, 7.5,
                       fill=NAVY, name="Fond navy")
        slide.shapes._spTree.remove(bg._element)
        slide.shapes._spTree.insert(2, bg._element)
    set_title(slide, s.get("title", "À retenir"), color="FFFFFF")
    add_text(slide, 2.20, 0.78, 9.33, 0.35,
             [P(s.get("intro", "Trois messages et une prochaine étape"),
                size=14, bold=True, color=MUTED, leading=1.0)],
             name="Sous-titre")
    rows = s.get("rows") or [
        {"num": "1", "title": "Premier message",
         "body": "Le message en une ligne : ce qu'il faut retenir, avec sa "
                 "preuve ou sa conséquence."},
        {"num": "2", "title": "Deuxième message",
         "body": "Le message en une ligne : ce qu'il faut retenir, avec sa "
                 "preuve ou sa conséquence."},
        {"num": "3", "title": "Troisième message",
         "body": "Le message en une ligne : ce qu'il faut retenir, avec sa "
                 "preuve ou sa conséquence."},
    ]
    y = 1.85
    for r in rows:
        numbered_badge(slide, MARGIN_L + 0.3, y + 0.3, r.get("num", "0"))
        add_text(slide, MARGIN_L + 0.85, y, CONTENT_W - 0.85, 0.35,
                 [P(r.get("title", "Message"), size=16, bold=True,
                    color="FFFFFF", font=SEMIBOLD, leading=1.0)],
                 name="Message titre")
        add_text(slide, MARGIN_L + 0.85, y + 0.42, CONTENT_W - 0.85, 0.6,
                 [P(r.get("body", "Corps du message."), size=12,
                    color=MUTED, leading=1.15)], name="Message corps")
        y += 1.22
    add_shape(slide, MSO_SHAPE.RECTANGLE, MARGIN_L, 5.85, CONTENT_W, 0.045,
              fill=RED, name="Filet rouge")
    nxt = s.get("next") or {}
    add_text(slide, MARGIN_L, 6.15, CONTENT_W, 0.75,
             [PR([(nxt.get("lead", "Prochaine étape : "),
                   {"size": 14, "bold": True, "color": "FFFFFF",
                    "font": SEMIBOLD}),
                  (nxt.get("body", "lancer l'état des lieux, retenir les "
                                   "premiers cas d'usage à fort rapport "
                                   "gains/risque et identifier le référent "
                                   "IA — un premier pas mesuré suffit pour "
                                   "démarrer."),
                   {"size": 14, "color": "FFFFFF", "font": BODY})],
                 leading=1.2)], name="Prochaine étape")


def p_closing(slide, s, ctx):
    clear_slide(slide, keep_idxs=(), keep_names=("Rectangle 3", "Image 12",
                                                 "Image 13", "Picture 2"))
    add_text(slide, 2.20, 0.22, 5.85, 0.55,
             [P(s.get("heading", "À propos de nous"), size=32, bold=True,
                color=RED, font=SEMIBOLD, leading=1.0)],
             name="Titre fermeture")
    add_text(slide, 2.20, 0.90, 5.85, 0.60,
             [P(s.get("subtitle",
                      "Pour coconstruire le dispositif adapté à votre "
                      "besoin et vos enjeux"), size=14, color=MUTED,
                leading=1.0)], name="Sous-titre fermeture")
    blocks = s.get("blocks") or [
        ["Premier bloc : présentation du groupe, expertises et modèle en "
         "deux paragraphes courts.",
         "Complément : marchés couverts et ce qui distingue l'offre."],
        ["Second bloc : engagements et repères (création, implantations, "
         "labels) en deux paragraphes courts.",
         "Complément : exigence sociétale et reconnaissance du secteur."],
    ]
    heights = (1.85, 1.70)
    y = 1.55
    for i, block in enumerate(blocks):
        paras = []
        for j, txt in enumerate(block):
            paras.append(P(txt, size=12, color="FFFFFF", leading=1.18,
                           align=PP_ALIGN.JUSTIFY, spc_bef=None if j == 0 else 6))
        stadium_row(slide, MARGIN_L, y, CONTENT_W, heights[i], paras)
        y += heights[i] + 0.25
    for sh in slide.shapes:
        if sh.name.replace("\u00a0", " ") == "Picture 2":
            k = Inches(0.95) / sh.height
            new_w = int(sh.width * k)
            sh.left = int((Inches(SLIDE_W) - new_w) // 2)
            sh.top = Inches(5.70)
            sh.width = new_w
            sh.height = Inches(0.95)


def p_styled_table(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "Phases, livrables et preuves"))
    subtitle_box(slide, s.get("subtitle",
                              "Chaque phase livre un résultat vérifiable"))
    headers = s.get("headers") or ["Phase", "Livrable", "Preuve de gain"]
    rows = s.get("rows") or [
        ["État des lieux", "Cartographie et cas d'usage priorisés",
         "Rapport validé par la DSI"],
        ["Mise à disposition", "Plateforme et accès des équipes",
         "Utilisateurs formés, permissions en place"],
        ["Premiers cas d'usage", "Agents spécialisés en production",
         "Mesures de gain par cas d'usage"],
        ["Gouvernance", "Référent IA et règle d'usage",
         "Revues de trajectoire documentées"],
        ["Extension", "Périmètre élargi au fil des preuves",
         "Bilan par phase, arbitrages consignés"],
    ]
    col_w = s.get("col_widths") or [2.9, 4.75, 3.9]
    styled_table(slide, MARGIN_L, 1.95, CONTENT_W, headers, rows, col_w=col_w)
    lead_in(slide, MARGIN_L, 6.55, CONTENT_W,
            s.get("lead", "Un livrable et une preuve par phase : la "
                          "trajectoire se pilote sur des faits."))
    add_logo(slide, ctx["logo"])


def p_takeaway(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "Ce qu'il faut retenir"))
    subtitle_box(slide, s.get("subtitle",
                              "Trois points clés et un message unique"))
    rows = s.get("rows") or [
        {"lead": "Une trajectoire progressive",
         "body": "Chaque phase apporte un gain mesuré avant d'étendre le "
                 "périmètre."},
        {"lead": "La méthode fait le gain",
         "body": "Contrats d'interface, agents spécialisés, revues "
                 "systématiques et mesures continues."},
        {"lead": "L'humain garde la main",
         "body": "L'IA étend l'ingénierie, elle ne la remplace pas."},
    ]
    # white sibling of the summary pattern: numbered-badge rows with the
    # same anatomy (badge + 16 pt navy title + 12 pt body), evenly spaced
    # on the grid - bare floating text lines are not a SOTA composition
    y = 1.85
    for i, r in enumerate(rows):
        lead = (r.get("title") or r.get("lead") or "Point clé").strip()
        lead = lead.rstrip("— ").strip() or lead
        body = (r.get("body") or "Corps du point clé.").strip()
        body = body[:1].upper() + body[1:] if body else body
        numbered_badge(slide, MARGIN_L + 0.3, y + 0.3, str(i + 1))
        add_text(slide, MARGIN_L + 0.85, y, CONTENT_W - 0.85, 0.35,
                 [P(lead, size=16, bold=True, color=NAVY, font=SEMIBOLD,
                    leading=1.0)], name=f"Point clé {i + 1}")
        add_text(slide, MARGIN_L + 0.85, y + 0.42, CONTENT_W - 0.85, 0.6,
                 [P(body, size=12, color=INK, leading=1.15)],
                 name=f"Point clé corps {i + 1}")
        y += 1.22
    band = s.get("band") or {}
    takeaway_band(slide, MARGIN_L, 5.55, CONTENT_W,
                  band.get("lead", "À retenir : "),
                  band.get("body", "le déploiement réussit par la méthode, "
                                   "pas par un grand soir — des étapes "
                                   "courtes, mesurées et accompagnées."),
                  h=1.0)
    add_logo(slide, ctx["logo"])


def p_chevron_badges(slide, s, ctx):
    clear_slide(slide)
    set_title(slide, s.get("title", "Une trajectoire en cinq étapes"))
    subtitle_box(slide, s.get("subtitle",
                              "Chaque étape est numérotée, bornée et "
                              "mesurée"))
    labels = s.get("chevrons") or ["Analyse", "Cadrage", "Déploiement",
                                   "Industrialisation", "Amélioration"]
    n = len(labels)
    colors = [LADDER[i % len(LADDER)] for i in range(n)]
    strip_y, h = 2.85, 0.6
    notch = h * min(0.35, 0.18 / h)
    cw = (CONTENT_W + (n - 1) * notch) / n
    for i in range(n):
        numbered_badge(slide, MARGIN_L + i * (cw - notch) + cw / 2,
                       strip_y - 0.42, str(i + 1), d=0.4, fill=colors[i],
                       size=14)
    chevron_strip(slide, MARGIN_L, strip_y, CONTENT_W, labels, colors, h=h,
                  size=12.5)
    lead_in(slide, MARGIN_L, 3.95, CONTENT_W,
            s.get("lead", "Des étapes courtes, chacune close par un "
                          "livrable et une mesure."))
    close = s.get("close") or {}
    add_text(slide, MARGIN_L, 4.40, CONTENT_W, 0.9,
             [PR([(close.get("lead", "Le rythme compte autant que l'outil :"),
                   {"size": 13, "bold": True, "color": NAVY,
                    "font": SEMIBOLD}),
                  (close.get("body", " chaque étape produit un livrable "
                                     "vérifiable et une mesure de gain ; "
                                     "l'étape suivante ne démarre que sur "
                                     "preuve, ce qui garde la trajectoire "
                                     "maîtrisée et réversible."),
                   {"size": 13, "color": INK, "font": BODY})],
                 leading=1.18)], name="Phrase de clôture")
    add_logo(slide, ctx["logo"])


def p_compose(slide, s, ctx):
    """Free composition: place motif-library primitives block by block.

    Spec slide: {"pattern": "compose", "title": ..., "subtitle": ...,
    "backdrop": "<optional navy backdrop>", "title_color": "<optional>",
    "blocks": [ {primitive, region hint, params}, ... ]} - full block
    language in compose_blocks.py / sota-deck-spec.schema.json. The host
    slide is wiped and the blocks compose over it exactly like a named
    pattern composes over its own host."""
    clear_slide(slide)
    blocks = s.get("blocks")
    if not blocks:
        sys.exit('build_sota_deck.py: compose slide carries no "blocks"')
    backdrop = _asset(ctx, s, "backdrop", None)
    if backdrop:
        if os.path.exists(backdrop):
            pic = slide.shapes.add_picture(backdrop, 0, 0, Inches(SLIDE_W),
                                           Inches(7.5))
            slide.shapes._spTree.remove(pic._element)
            slide.shapes._spTree.insert(2, pic._element)
        else:
            bg = add_shape(slide, MSO_SHAPE.RECTANGLE, 0, 0, SLIDE_W, 7.5,
                           fill=NAVY, name="Fond navy")
            slide.shapes._spTree.remove(bg._element)
            slide.shapes._spTree.insert(2, bg._element)
    try:
        compose_slide(slide, blocks, {"icons_dir": ctx["icons_dir"]},
                      title=s.get("title"), subtitle=s.get("subtitle"),
                      title_color=s.get("title_color"),
                      grid=s.get("grid"))
    except ComposeError as e:
        sys.exit(f"build_sota_deck.py: compose slide: {e}")
    add_logo(slide, ctx["logo"])


COMPOSERS = {
    "cover": p_cover, "spine_cards": p_spine_cards,
    "phase_columns": p_phase_columns, "kicker_columns": p_kicker_columns,
    "kpi_cards": p_kpi_cards, "header_cards": p_header_cards,
    "badge_steps": p_badge_steps, "navy_columns": p_navy_columns,
    "containers": p_containers, "summary": p_summary, "closing": p_closing,
    "styled_table": p_styled_table, "takeaway": p_takeaway,
    "chevron_badges": p_chevron_badges, "compose": p_compose,
}


# ------------------------------------------------------------------- main
def main():
    import json
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    tpl_path = resolve_template(spec)
    prs = Presentation(tpl_path)
    slides = list(prs.slides)
    if len(slides) != len(PATTERN_HOSTS):
        sys.exit(f"build_sota_deck.py: template has {len(slides)} slides, "
                 f"expected exactly {len(PATTERN_HOSTS)} pattern hosts - use "
                 f"the SOTA template (or a v3-lineage base with the raster "
                 f"duplicate already deleted)")
    ctx = {
        "logo": template_logo(prs),
        "template_dir": os.path.dirname(os.path.abspath(tpl_path)),
        "icons_dir": spec.get("icons_dir") or os.path.join(
            os.path.dirname(os.path.abspath(tpl_path)), "assets", "icons"),
    }
    # layout-level alignment rule: the title and subtitle placeholders carry
    # zero glyph insets on every layout, so inherited placeholders align
    # with the builder's zero-inset textboxes (the charte layouts carry
    # lIns=36000 on title phs, which shifts glyphs 0.04 in right of the
    # anchor)
    for lay in prs.slide_masters[0].slide_layouts:
        for ph in lay.placeholders:
            if ph.placeholder_format.idx in (0, 16):
                _zero_insets(ph)
    used = set()
    host_of = []
    for s in spec.get("slides", []):
        pat = s.get("pattern")
        if pat not in COMPOSERS:
            sys.exit(f"build_sota_deck.py: unknown pattern {pat!r} "
                     f"(known: {', '.join(COMPOSERS)})")
        if pat == "compose":
            # compose slides take the lowest free content host (index 0 is
            # the cover layout); the host is wiped, so any content host
            # composes identically
            free = sorted(set(range(1, len(PATTERN_HOSTS))) - used)
            if not free:
                sys.exit(f"build_sota_deck.py: no free host slide left for a "
                         f"compose slide (the template carries "
                         f"{len(PATTERN_HOSTS) - 1} content hosts; named "
                         f"patterns claim their own)")
            host = free[0]
        else:
            host = PATTERN_HOSTS[pat]
            if host in used:
                sys.exit(f"build_sota_deck.py: pattern {pat!r} used twice - one "
                         f"host slide per pattern in this builder")
        used.add(host)
        host_of.append(host)
        COMPOSERS[pat](slides[host], s, ctx)
    if not used:
        sys.exit("build_sota_deck.py: spec carries no slides")
    # capture the sldId elements by template position BEFORE the deletions
    # shift the list - element references stay valid across drop_slide
    template_sld_ids = list(prs.slides._sldIdLst)
    for pos in range(len(slides) - 1, -1, -1):
        if pos not in used:
            delete_slide(prs, pos)
    # named patterns own fixed hosts, so a compose host can sit out of spec
    # order: reorder the surviving sldIds to the spec's slide order (a no-op
    # when the spec lists patterns in host order, as every existing spec does)
    lst = prs.slides._sldIdLst
    for host in host_of:
        el = template_sld_ids[host]
        lst.remove(el)
        lst.append(el)
    out = spec["output"]
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    prs.save(out)
    print(f"saved {out} with {len(used)} slides "
          f"({', '.join(s.get('pattern') for s in spec['slides'])})")


if __name__ == "__main__":
    main()
