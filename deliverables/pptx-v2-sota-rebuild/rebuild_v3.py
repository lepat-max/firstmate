#!/usr/bin/env python3
"""rebuild_v3.py — deck v3 rebuild per the SOTA exemplar study (§5.1 mapping).

Starts from the v2 package (theme, masters, layouts, furniture, notes are
inherited), deletes the raster duplicate slide, fixes the layout layer
(32 pt titles, cover form fields removed), then rebuilds every slide's
content from the parametric motif library (motifs.py).

Output: data/pptx-v2-sota-rebuild/deployment-ia-dsi-neosoft-v3.pptx
"""
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from lxml import etree
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

from motifs import (SLIDE_W, SLIDE_H, MARGIN_L, CONTENT_R, CONTENT_W,
                    GUTTER_COMEX, GUTTER_NEOSOFT, LADDER, NAVY, BLUE, PALE,
                    RED, PURPLE, INK, PRIMARY, HAIRLINE, BAND, MUTED, ZEBRA,
                    SEMIBOLD, BODY, add_text, P, PR, add_shape,
                    equal_columns, spine_card, phase_column, chevron_strip,
                    chevron_band, kpi_card, takeaway_band, takeaway_pill,
                    numbered_badge, badge_row, container_with_inner_cards,
                    stadium_row, icon_chip, lead_in, title_and_subtitle)

SRC = "/Users/p.corteel/firstmate/data/pptx-smartart-pipeline-build/deployment-ia-dsi-neosoft-v2-rerun.pptx"
OUT = "/Users/p.corteel/firstmate/data/pptx-v2-sota-rebuild/deployment-ia-dsi-neosoft-v3.pptx"
ASSETS = "/Users/p.corteel/firstmate/data/pptx-v2-sota-rebuild/assets"

LADDER4 = [NAVY, BLUE, RED, PURPLE]          # 4-step ladder (comex S3)
DOT = "\u00b7"


# --------------------------------------------------------------- helpers
def clear_slide(slide, keep_idxs=(), keep_names=()):
    """Remove every shape except the listed placeholder idxs (title, sldNum…)
    and the named shapes (normalized NBSP)."""
    keep_names = {n.replace("\u00a0", " ") for n in keep_names}
    for sh in list(slide.shapes):
        try:
            if sh.is_placeholder and sh.placeholder_format.idx in keep_idxs:
                continue
        except Exception:
            pass
        if sh.name.replace("\u00a0", " ") in keep_names:
            continue
        sh._element.getparent().remove(sh._element)


def send_to_back(slide, shape):
    spTree = slide.shapes._spTree
    spTree.remove(shape._element)
    spTree.insert(2, shape._element)


def set_title(slide, text, color=None):
    t = title_and_subtitle(slide, text, None)
    t.width = Inches(9.76)          # spec title block width (logo clears top-right)
    if color:
        for r in t.text_frame.paragraphs[0].runs:
            r.font.color.rgb = RGBColor.from_string(color)
    return t


def subtitle_box(slide, text):
    """Subtitle line under the title: use the layout's idx-16 placeholder when
    the slide carries one, else an identically styled textbox (neosoft
    pattern: 14 pt brand blue, one line)."""
    for ph in slide.placeholders:
        if ph.placeholder_format.idx == 16:
            tf = ph.text_frame
            tf.clear()
            r = tf.paragraphs[0].add_run()
            r.text = text
            r.font.size = Pt(14)
            r.font.bold = True
            r.font.color.rgb = RGBColor.from_string(BLUE)
            tf.word_wrap = False
            return ph
    return add_text(slide, 1.77, 0.73, 10.5, 0.35,
                    [P(text, size=14, bold=True, color=BLUE, leading=1.0)],
                    name="Sous-titre")


def fix_layouts(prs):
    """Layout-layer fixes: 32 pt titles (G15) + strip cover form fields (G14)."""
    for slide in prs.slides:
        lay = slide.slide_layout
        # title placeholder: bump 2800 -> 3200 like the comex layout chain
        for ph in lay.placeholders:
            if ph.placeholder_format.idx == 0:
                txBody = ph._element.txBody
                lst = txBody.find(qn("a:lstStyle"))
                if lst is not None:
                    for defRPr in lst.iter(qn("a:defRPr")):
                        if defRPr.get("sz") == "2800":
                            defRPr.set("sz", "3200")
    # cover layout: remove the "Document rédigé par / validé par" textbox
    cover_layout = list(prs.slides)[0].slide_layout
    for sh in list(cover_layout.shapes):
        if sh.has_text_frame and "Document rédigé par" in sh.text_frame.text:
            sh._element.getparent().remove(sh._element)
    # confidentiality footer: the master's black-50% copy is dark-on-navy on
    # the cover and doubles the cover layout's own white copy there — move it
    # onto the content layouts instead (layout shapes always render, so the
    # result is renderer-independent)
    master_footer = None
    for master in prs.slide_masters:
        for sh in list(master.shapes):
            if sh.has_text_frame and "Restreint" in sh.text_frame.text:
                right = sh.left + sh.width
                sh.width = Inches(3.4)      # one line even with wide fallback fonts
                sh.left = right - sh.width
                master_footer = copy.deepcopy(sh._element)
                sh._element.getparent().remove(sh._element)
    # cover layout's own white footer copy: same treatment (keeps right edge)
    for sh in cover_layout.shapes:
        if sh.has_text_frame and "Restreint" in sh.text_frame.text:
            right = sh.left + sh.width
            sh.width = Inches(1.6)
            sh.left = right - sh.width
    if master_footer is not None:
        cover_key = str(cover_layout.part.partname)
        seen = set()
        for slide in prs.slides:
            lay = slide.slide_layout
            key = str(lay.part.partname)
            if key in seen or key == cover_key:
                continue
            seen.add(key)
            el = copy.deepcopy(master_footer)
            el.find(qn("p:nvSpPr")).find(qn("p:cNvPr")).set("id", "900")
            lay.shapes._spTree.append(el)


def delete_slide(prs, pos):
    sldIdLst = prs.slides._sldIdLst
    sldId = list(sldIdLst)[pos]
    rId = sldId.get(qn("r:id"))
    prs.part.drop_rel(rId)
    sldIdLst.remove(sldId)


def add_logo(slide, logo_path):
    """Top-right content-slide logo (normalizes furniture across layouts);
    skipped when the slide's layout already carries one."""
    for sh in slide.slide_layout.shapes:
        if sh.shape_type is not None and "PICTURE" in str(sh.shape_type):
            try:
                if sh.left > Inches(11):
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


# ---------------------------------------------------------------- slides
def s1_cover(slide):
    clear_slide(slide)
    # circular visual inside the layout's blue/red arc ring
    slide.shapes.add_picture(f"{ASSETS}/cover-visual.png", Inches(-0.205),
                             Inches(1.05), Inches(5.4), Inches(5.4))
    tx = 6.184
    add_text(slide, tx, 2.30, 6.7, 1.7,
             [{"runs": [("Déployer l'IA", {"size": 40, "bold": True,
                                           "color": "FFFFFF",
                                           "font": SEMIBOLD})],
               "leading": 1.04},
              {"runs": [("dans la DSI", {"size": 40, "bold": True,
                                         "color": "FFFFFF",
                                         "font": SEMIBOLD})],
               "leading": 1.04}],
             name="Titre couverture")
    add_text(slide, tx, 4.15, 6.5, 0.6,
             [P("Une trajectoire progressive vers l'usine agentique",
                size=18, color=PALE, leading=1.15)], name="Sous-titre couverture")
    add_text(slide, tx, 5.75, 5.0, 0.7,
             [P("DSI · Métiers · Direction", size=14, color=MUTED,
                leading=1.1),
              P("01/12/2026", size=14, color=MUTED, leading=1.1,
                spc_bef=4)], name="Méta couverture")


def s2_proposition(slide):
    clear_slide(slide, keep_idxs=(0, 15))
    set_title(slide, "Ce que nous proposons")
    subtitle_box(slide, "Quatre messages pour un déploiement maîtrisé")
    cols = equal_columns(2, GUTTER_COMEX)
    w = cols[0][1]
    rows_y = (1.90, 1.90 + 2.13 + GUTTER_COMEX)
    cards = [
        ("01", NAVY, "Une trajectoire progressive",
         "De l'analyse de l'existant à l'usine agentique complète, "
         "intégrée à la plateforme CI/CD — en quatre phases mesurées."),
        ("02", BLUE, "Un déploiement piloté",
         "État des lieux initial, mise à disposition et formation des "
         "équipes, IA Champion, amélioration continue."),
        ("03", RED, "Des preuves, pas des promesses",
         "Un POC mené en 2 jours le démontre : le gain vient de la "
         "méthode — contrats, agents spécialisés, revues, mesures."),
        ("04", PURPLE, "Un changement accompagné",
         "Conduite du changement, évolution de l'organisation et de la "
         "conduite des projets soutiennent l'ensemble."),
    ]
    for i, (num, col, title, body) in enumerate(cards):
        x, _ = cols[i % 2]
        y = rows_y[i // 2]
        spine_card(slide, x, y, w, 2.13, num, col, title, body)
    lead_in(slide, MARGIN_L, 6.55, CONTENT_W,
            "Chaque phase apporte des gains mesurés avant d'étendre le "
            "périmètre.")
    add_logo(slide, LOGO_CONTENT)


def s3_trajectoire(slide):
    clear_slide(slide, keep_idxs=(0, 15))
    set_title(slide, "La trajectoire en quatre phases")
    subtitle_box(slide,
                 "Quatre phases menées dans l'ordre, chacune validée avant "
                 "la suivante")
    cols = equal_columns(4, GUTTER_COMEX)
    phases = [
        (NAVY, "PHASE 1", "Analyse & outillage du poste",
         ["Objectif : assister le développeur au quotidien",
          "État des lieux, complétion de code, génération de tests",
          "Premiers gains mesurés"]),
        (BLUE, "PHASE 2", "Agents spécialisés en local",
         ["Objectif : orchestrer des agents supervisés par l'équipe",
          "Dev, tests, documentation ; règles du client en instructions",
          "Orchestration locale opérationnelle"]),
        (PALE, "PHASE 3", "Chaîne produit intégrée",
         ["Objectif : assister toute la chaîne, du besoin aux opérations",
          "Contrats d'interface, revues systématiques, CI renforcée",
          "Chaîne produit assistée de bout en bout"]),
        (RED, "PHASE 4", "Usine agentique",
         ["Objectif : industrialiser sur la plateforme CI/CD",
          "Flotte d'agents gouvernée, policy-as-code, traçabilité",
          "Pilotage par l'intention, supervision humaine"]),
    ]
    for i, (col, kicker, title, bullets) in enumerate(phases):
        x, w = cols[i]
        phase_column(slide, x, 1.70, w, 3.88, col, kicker, band_h=0.68,
                     title=title, items=bullets, invert=(i == 3))
    lead_in(slide, MARGIN_L, 5.78, CONTENT_W,
            "Chaque phase est validée avant la suivante : gains mesurés, "
            "équipes montées en autonomie, qualité tenue.")
    chevron_band(slide, MARGIN_L, 6.18, CONTENT_W,
                 ["Analyser", "Outiler", "Orchestrer", "Industrialiser"],
                 LADDER4, h=0.5)
    add_logo(slide, LOGO_CONTENT)


def s4_deploiement(slide):
    clear_slide(slide, keep_idxs=(0, 15))
    set_title(slide, "Un déploiement piloté en quatre temps")
    subtitle_box(slide, "Une intervention initiale, puis l'autonomie des "
                        "équipes")
    cols = equal_columns(4, GUTTER_COMEX)
    temps = [
        (NAVY, "01 · ÉTAT DES LIEUX",
         ["Cartographie des pratiques, usages et données",
          "Identification des premiers cas d'usage à fort rapport "
          "gains/risque",
          "Cadrage sécurité et conformité"]),
        (BLUE, "02 · MISE À DISPOSITION & FORMATION",
         ["Starter kit déployé sur les postes",
          "Parcours de formation initiale pour toutes les équipes",
          "Accès aux outils et aux environnements"]),
        (PALE, "03 · IA CHAMPION",
         ["Un référent identifié et outillé",
          "Accompagne les équipes au quotidien",
          "Diffuse les bonnes pratiques et mesure les gains"]),
        (RED, "04 · AMÉLIORATION CONTINUE",
         ["Retours d'usage collectés et analysés",
          "Nouveaux cas d'usage au fil des phases",
          "Règles et outils ajustés en continu"]),
    ]
    for i, (col, kicker, bullets) in enumerate(temps):
        x, w = cols[i]
        phase_column(slide, x, 1.75, w, 3.90, col, kicker, band_h=0.68,
                     items=bullets)
    takeaway_band(slide, MARGIN_L, 6.00, CONTENT_W, "Le fil conducteur : ",
                  "mesurer à chaque étape, capitaliser les retours, et faire "
                  "monter les équipes en autonomie — l'IA Champion relie la "
                  "direction, les équipes et les outils.", h=0.85)
    add_logo(slide, LOGO_CONTENT)


def s5_retex(slide):
    clear_slide(slide, keep_idxs=(0, 15, 16))
    set_title(slide, "Retour d'expérience : 2 jours")
    subtitle_box(slide, "Un POC mené en 2 jours : le gain vient de la "
                        "méthode")
    kpis = [
        ("135 JH → 2 j", "Cahier des charges couvert — facteur ≈ 50 sur le "
                         "périmètre de la démo"),
        ("96 000", "lignes de code produites (C#, Angular, Blazor) — dont "
                   "17 000 lignes de tests, relues et intégrées"),
        ("1 055", "tests unitaires et d'intégration verts, exécutés à "
                  "chaque étape — la qualité est vérifiée par la plateforme"),
        ("112", "décisions d'architecture tracées et justifiées — "
                "auditabilité native"),
    ]
    cols = equal_columns(4, 0.28)
    for i, (num, cap) in enumerate(kpis):
        x, w = cols[i]
        kpi_card(slide, x, 1.62, w, 2.05, num, cap)
    lead_in(slide, MARGIN_L, 3.98, CONTENT_W,
            "Pourquoi ça marche — la méthode compte autant que l'outil :")
    chevron_strip(slide, MARGIN_L, 4.42, CONTENT_W,
                  ["Contrat d'interface validé avant chaque tranche",
                   "Développement back et front en parallèle",
                   "Build, tests, relecture par un agent indépendant",
                   "Durées, prompts, décisions consignés à chaque étape"],
                  LADDER4, h=0.95, size=12)
    takeaway_band(slide, MARGIN_L, 5.75, CONTENT_W,
                  "1 développeur superviseur + 1 agent orchestrateur + "
                  "6 agents spécialisés ",
                  "(concepteur, dev-back, dev-front, testeur, vérificateur, "
                  "relecteur). Chaque panne réelle est convertie en règle : "
                  "15 ajustements de méthode en 2 jours. Le facteur 50 est à "
                  "confirmer sur un périmètre réel — c'est l'objet des phases "
                  "de la trajectoire.", h=1.05)
    add_logo(slide, LOGO_CONTENT)


def s6_vision(slide):
    clear_slide(slide, keep_idxs=(0, 15))
    set_title(slide, "La vision cible : l'usine agentique")
    subtitle_box(slide, "L'agent exécute ; l'humain décide de ce qui part "
                        "en production")
    cols = equal_columns(4, GUTTER_COMEX)
    cards = [
        (NAVY, "L'agent, cheville ouvrière",
         "Un agent reçoit un brief, crée une branche, code, teste, ouvre "
         "une Pull Request et rend compte. Git et la forge deviennent le "
         "socle de production et la mémoire de tout ce qui est livré."),
        (BLUE, "L'humain, maître des décisions",
         "Priorisation, approbation des fusions, mises en production, "
         "arbitrage des incidents : les agents exécutent, les humains "
         "décident de ce qui part en production."),
        (PURPLE, "Un flux gouverné par construction",
         "Des seuils de qualité exprimés en code (policy-as-code) "
         "s'appliquent à chaque PR ; chaque action d'agent est tracée et "
         "attribuée dans la forge."),
        (RED, "Un socle zéro confiance",
         "Chaque agent s'exécute en bac à sable, sans accès direct au "
         "réseau ; l'IA pilotée ne dégrade pas la qualité, elle la "
         "renforce et la systématise."),
    ]
    for i, (col, title, body) in enumerate(cards):
        x, w = cols[i]
        phase_column(slide, x, 1.65, w, 2.95, col, title, band_h=0.80,
                     band_size=15, items=[body], item_style="plain",
                     body_size=12)
    lead_in(slide, MARGIN_L, 4.85, CONTENT_W,
            "Le flux de bout en bout, de l'idéation à l'exploitation :")
    chevron_strip(slide, MARGIN_L, 5.28, CONTENT_W,
                  ["Idée", "Spécifs", "Dév", "Tests", "PR & CI",
                   "Mise en prod", "Run"],
                  [NAVY, NAVY, BLUE, BLUE, BLUE, RED, PURPLE], h=0.5,
                  size=12)
    add_text(slide, MARGIN_L, 6.05, CONTENT_W, 0.8,
             [PR([("Décisions humaines aux points clés",
                   {"size": 13, "bold": True, "color": NAVY,
                    "font": SEMIBOLD}),
                  (" — brief, fusion, mise en production, incidents — "
                   "exécution par les agents partout ailleurs. La qualité "
                   "est vérifiée par la plateforme, pas seulement par les "
                   "personnes.",
                   {"size": 13, "color": INK, "font": BODY})],
                 leading=1.18)], name="Phrase de clôture")
    add_logo(slide, LOGO_CONTENT)


def s7_architecture(slide):
    clear_slide(slide, keep_idxs=(0, 15))
    set_title(slide, "L'architecture de déploiement")
    subtitle_box(slide, "De l'intention jusqu'à l'activation en production")
    lead_in(slide, MARGIN_L, 1.52, CONTENT_W,
            "Un seul fil, sans rupture : les mêmes principes de l'intention "
            "à l'activation — contrats, traçabilité, policy-as-code.")
    cols = equal_columns(4, GUTTER_COMEX)
    steps = [
        ("01", NAVY, "Intention",
         ["Brief écrit : source unique de vérité",
          "Contrats d'interface validés avant le code",
          "Spécifications et tests dérivés du même contrat"]),
        ("02", BLUE, "Construction",
         ["PR, CI renforcée, revues systématiques",
          "Seuils de qualité en code (policy-as-code)",
          "Chaque action tracée et attribuée"]),
        ("03", RED, "Déploiement",
         ["Déployer n'est pas activer",
          "Le feature switch découple la mise en production de "
          "l'exposition aux utilisateurs"]),
        ("04", PURPLE, "Activation",
         ["Activation progressive, par population",
          "Rollback instantané, sans redéploiement",
          "Expérimentation mesurée auprès des clients"]),
    ]
    for i, (num, col, label, subs) in enumerate(steps):
        x, w = cols[i]
        cx = x + w / 2
        numbered_badge(slide, cx, 2.42, num)
        # thin leader line badge -> chevron
        add_shape(slide, MSO_SHAPE.RECTANGLE, cx - 0.007, 2.72, 0.014, 0.15,
                  fill=HAIRLINE, name="Invite")
        chevron_strip(slide, x, 2.88, w, [label], [col], h=0.5, size=12.5)
        add_text(slide, x, 3.62, w, 2.2, bullet_paras(subs),
                 name=f"Sous-liste {num}")
    takeaway_band(slide, MARGIN_L, 6.00, CONTENT_W,
                  "Une chaîne gouvernée de bout en bout : ",
                  "les mêmes garde-fous de l'intention à l'activation des "
                  "fonctionnalités en production.", h=0.85)
    add_logo(slide, LOGO_CONTENT)


def s8_changement(slide):
    clear_slide(slide, keep_idxs=(0, 15))
    set_title(slide, "Un changement accompagné")
    subtitle_box(slide, "Conduite du changement, organisation et conduite "
                        "des projets évoluent ensemble")
    cols = equal_columns(3, GUTTER_NEOSOFT)
    leviers = [
        ("CONDUITE DU CHANGEMENT",
         ["Communication régulière : vision, étapes, résultats mesurés",
          "Équipes impliquées dès l'état des lieux, pas spectatrices",
          "Appropriation progressive : formation, binômage, communautés "
          "de pratique"]),
        ("ÉVOLUTION DE L'ORGANISATION",
         ["Nouveaux rôles : IA Champion, pilote de flotte d'agents",
          "Équipes réduites et agiles, à l'image du POC "
          "(1 superviseur + agents)",
          "Montée en compétences continue : revues, règles, retours "
          "d'expérience"]),
        ("CONDUITE DES PROJETS",
         ["Le brief écrit devient le livrable clé — sa qualité détermine "
          "celle du livrable",
          "File de tâches priorisée : unique source de vérité",
          "Pilotage par l'intention : objectifs et garde-fous côté "
          "direction"]),
    ]
    for i, (kicker, bullets) in enumerate(leviers):
        x, w = cols[i]
        phase_column(slide, x, 1.75, w, 3.90, NAVY, kicker, band_h=0.68,
                     items=bullets, band_size=13)
    takeaway_band(slide, MARGIN_L, 6.00, CONTENT_W,
                  "Dans la boucle à haute agilité, l'abandon — décidé, "
                  "assumé et consigné — vaut autant que le succès : ",
                  "expérimenter devient peu coûteux, et la performance se "
                  "mesure à la vitesse d'élimination des mauvaises pistes.",
                  h=0.85)
    add_logo(slide, LOGO_CONTENT)


def s9_accompagnement(slide):
    clear_slide(slide, keep_idxs=(0, 15))
    set_title(slide, "Nous vous accompagnons à chaque étape")
    subtitle_box(slide, "Une équipe dédiée, du cadrage à votre autonomie")
    cols = equal_columns(3, GUTTER_NEOSOFT)
    containers = [
        ("Cadrer & démarrer", "compass",
         ["État des lieux et sélection des cas d'usage à fort rapport "
          "gains/risque",
          "Starter kit et cadrage sécurité"]),
        ("Former & faire monter", "graduation-cap",
         ["Formation, binômage et IA Champion",
          "Vos équipes s'approprient les outils et les bonnes pratiques"]),
        ("Industrialiser & transmettre", "rocket",
         ["Intégration à votre CI/CD, gouvernance et policy-as-code",
          "Mesures, retours d'expérience et transfert complet : vous "
          "pilotez, nous restons à vos côtés"]),
    ]
    for i, (heading, icon, cards) in enumerate(containers):
        x, w = cols[i]
        container_with_inner_cards(slide, x, 2.05, w, 3.85, heading, cards,
                                   chip=True)
        icon_chip(slide, x + w / 2, 2.47,
                  f"{ASSETS}/lucide-{icon}-navy.svg",
                  f"{ASSETS}/lucide-{icon}-navy.png")
    takeaway_pill(slide, MARGIN_L, 6.25, CONTENT_W,
                  "Objectif : votre autonomie — des gains mesurés à chaque "
                  "phase, des équipes qui avancent seules.")
    add_logo(slide, LOGO_CONTENT)


def s10_a_retenir(slide):
    clear_slide(slide, keep_idxs=(0, 15))
    # full-bleed navy gradient backdrop (raster backdrop per spec §2.2)
    backdrop = slide.shapes.add_picture(f"{ASSETS}/backdrop-navy.jpg", 0, 0,
                                        Inches(SLIDE_W), Inches(SLIDE_H))
    send_to_back(slide, backdrop)
    set_title(slide, "À retenir", color="FFFFFF")
    add_text(slide, 1.77, 0.78, 10.0, 0.35,
             [P("Trois messages et une prochaine étape", size=14, bold=True,
                color=MUTED, leading=1.0)], name="Sous-titre")
    rows = [
        ("1", "Une trajectoire progressive",
         "Chaque phase apporte des gains mesurés avant d'étendre le "
         "périmètre, jusqu'à l'usine agentique intégrée au CI/CD."),
        ("2", "La méthode fait le gain",
         "Contrats d'interface, agents spécialisés, revues systématiques, "
         "mesures continues — démontré par le POC en 2 jours."),
        ("3", "L'humain garde la main",
         "Décisions structurantes, IA Champion, conduite du changement : "
         "l'IA étend l'ingénierie, elle ne la remplace pas."),
    ]
    y = 1.85
    for num, title, body in rows:
        numbered_badge(slide, MARGIN_L + 0.3, y + 0.3, num)
        add_text(slide, MARGIN_L + 0.85, y, CONTENT_W - 0.85, 0.35,
                 [P(title, size=16, bold=True, color="FFFFFF", font=SEMIBOLD,
                    leading=1.0)], name="Message titre")
        add_text(slide, MARGIN_L + 0.85, y + 0.42, CONTENT_W - 0.85, 0.6,
                 [P(body, size=12, color=MUTED, leading=1.15)],
                 name="Message corps")
        y += 1.22
    # red rule + next step
    add_shape(slide, MSO_SHAPE.RECTANGLE, MARGIN_L, 5.85, CONTENT_W, 0.045,
              fill=RED, name="Filet rouge")
    add_text(slide, MARGIN_L, 6.15, CONTENT_W, 0.75,
             [PR([("Prochaine étape : ", {"size": 14, "bold": True,
                                          "color": "FFFFFF",
                                          "font": SEMIBOLD}),
                  ("lancer l'état des lieux, retenir les premiers cas "
                   "d'usage à fort rapport gains/risque et identifier "
                   "l'IA Champion — un premier pas mesuré suffit pour "
                   "démarrer.",
                   {"size": 14, "color": "FFFFFF", "font": BODY})],
                 leading=1.2)], name="Prochaine étape")


def s11_a_propos(slide):
    # keep the original navy full-bleed rect and the brand lockup images
    clear_slide(slide, keep_names=("Rectangle 3", "Image 12", "Image 13",
                                   "Picture 2"))
    add_text(slide, 1.77, 0.22, 6.2, 0.55,
             [P("À propos de nous", size=32, bold=True, color=RED,
                font=SEMIBOLD, leading=1.0)], name="Titre fermeture")
    add_text(slide, 1.77, 0.90, 6.2, 0.60,
             [P("Pour coconstruire le dispositif adapté à votre besoin et "
                "vos enjeux", size=14, color=MUTED, leading=1.0)],
             name="Sous-titre fermeture")
    bloc1 = [
        P("Néosoft est un groupe indépendant de conseil en transformation "
          "digitale de 1700 collaborateurs réunis en communautés "
          "d'experts : Conseil & Agilité, Cybersécurité, Data & IA, "
          "DevOps, Infrastructures & Cloud et Software Engineering.",
          size=12, color="FFFFFF", leading=1.18, align=PP_ALIGN.JUSTIFY),
        P("La combinaison de ces expertises complémentaires nous permet "
          "d'accompagner nos clients à 360° sur nos 6 marchés cibles : "
          "Assurance & Protection sociale, Banque & Finance, Energie & "
          "Industrie, Retail et e-commerce, Secteur Public, Télécom et "
          "Médias. Nous plaçons l'excellence et le dépassement de soi au "
          "cœur de notre modèle.",
          size=12, color="FFFFFF", leading=1.18, align=PP_ALIGN.JUSTIFY,
          spc_bef=6),
    ]
    stadium_row(slide, MARGIN_L, 1.55, CONTENT_W, 1.85, bloc1)
    bloc2 = [
        P("Depuis sa création à Rennes en 2005, Néosoft conseille et "
          "accompagne ses clients dans leurs projets d'innovation. En "
          "créant un environnement de travail plus respectueux de la "
          "planète, le groupe s'engage à réduire son impact carbone et à "
          "favoriser l'inclusion par le numérique.",
          size=12, color="FFFFFF", leading=1.18, align=PP_ALIGN.JUSTIFY),
        P("Animés par une forte exigence sociétale et engagés sur les "
          "enjeux environnementaux, nous nous mobilisons au quotidien pour "
          "le bien-être de nos consultants, une démarche récompensée par "
          "le label ECOVADIS et l'obtention du label Happy At Work depuis "
          "6 ans.", size=12, color="FFFFFF", leading=1.18,
          align=PP_ALIGN.JUSTIFY, spc_bef=6),
    ]
    stadium_row(slide, MARGIN_L, 3.65, CONTENT_W, 1.70, bloc2)
    # PACTE logo: reposition below the rows (kept at v2 position it overlaps
    # row 2's text); keep aspect, center horizontally
    for sh in slide.shapes:
        if sh.name.replace("\u00a0", " ") == "Picture 2":
            k = Inches(0.95) / sh.height
            new_w = int(sh.width * k)
            sh.left = int((Inches(SLIDE_W) - new_w) // 2)
            sh.top = Inches(5.70)
            sh.width = new_w
            sh.height = Inches(0.95)


# ------------------------------------------------------------------ main
LOGO_CONTENT = "/Users/p.corteel/firstmate/data/pptx-v2-sota-rebuild/assets/content-logo.png"


def extract_content_logo(prs):
    """Pull the color logo used by layout 8 (white-background slides)."""
    if os.path.exists(LOGO_CONTENT):
        return
    for slide in prs.slides:
        lay = slide.slide_layout
        if lay.name == "8_Disposition personnalisée":
            for sh in lay.shapes:
                if sh.shape_type is not None and "PICTURE" in str(sh.shape_type):
                    try:
                        img = sh.image
                    except Exception:
                        continue
                    with open(LOGO_CONTENT, "wb") as f:
                        f.write(img.blob)
                    return


def main():
    prs = Presentation(SRC)
    extract_content_logo(prs)
    fix_layouts(prs)
    delete_slide(prs, 6)          # v2 slide 7: raster duplicate (C2)

    builders = [s1_cover, s2_proposition, s3_trajectoire, s4_deploiement,
                s5_retex, s6_vision, s7_architecture, s8_changement,
                s9_accompagnement, s10_a_retenir, s11_a_propos]
    slides = list(prs.slides)
    assert len(slides) == len(builders), \
        f"{len(slides)} slides vs {len(builders)} builders"
    for slide, build in zip(slides, builders):
        build(slide)
    prs.save(OUT)
    print(f"saved {OUT} with {len(builders)} slides")


if __name__ == "__main__":
    main()
