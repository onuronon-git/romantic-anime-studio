"""1919: LIGHT BENDS — ~21-second archival documentary built with /cinematic-film (Skia Python).

One continuous camera gliding across one cork evidence wall:
  Cluster 1 (x=0):     Date banner MAY 29, 1919 + Albert Einstein portrait (P01)
  Cluster 2 (x=4200):  Red string + Sir Arthur Eddington glass negative (P02)
  Cluster 3 (x=8600):  Red string + May 29, 1919 Solar Eclipse negative (P03) + Pen circle + 1.75" readout
  Cluster 4 (x=13000): Nov 10, 1919 NYT archival report (PaperDoc) + Yellow highlighter + PROVED stamp
  Finale:              Wide pull-back revealing the entire linked evidence wall
"""
from engine import (HILITE, BigText, Film, PaperDoc, PenMark, Print, Stamp, StringLine)


def build_film(doc):
    L, E, W = doc.L, doc.E, doc.W
    res = doc.res()
    film = Film(doc.duration, fps=30, look="wall")
    cam, foc, cue = film.cam, film.focus, film.cue

    # === LINE 1: Date banner + Einstein portrait (P01) ===
    film.add(BigText(
        "MAY 29, 1919", 0, -1620, 440, max(0.0, L(1) - 0.1),
        type_on=0.50, bar=HILITE, bar_h=0.92, rgb=(28, 24, 20), shadow=False,
    ))
    film.add(Print(
        "P01", 0, 260, 2000, rot=-1.4, t_in=L(1) + 0.55,
        label="ALBERT EINSTEIN", label_t=L(1) + 1.40,
    ))

    # === LINE 2: String -> Arthur Eddington portrait (P02) ===
    film.add(StringLine((880, -320), (3320, -560), t_in=L(2) - 0.1, dur=0.50, sag=0.05, width=18, persist=True))
    film.add(Print(
        "P02", 4200, 140, 1950, rot=1.6, t_in=L(2) + 0.15,
        label="SIR ARTHUR EDDINGTON", label_t=W(2, "Eddington") + 0.10,
    ))

    # === LINE 3: String -> May 29, 1919 Solar Eclipse negative (P03) + Pen circle + 1.75" ===
    film.add(StringLine((5080, -480), (7660, -640), t_in=L(3) - 0.1, dur=0.50, sag=0.04, width=18, persist=True))
    film.add(Print(
        "P03", 8600, -120, 2050, rot=-1.2, t_in=L(3) + 0.10,
        label="ECLIPSE PLATE · MAY 29, 1919", label_t=W(3, "starlight") - 0.15,
    ))
    film.add(PenMark(
        "ellipse", 8440, -140, 1280, 1280, t_in=W(3, "starlight") - 0.10,
        dur=0.55, width=26, seed=7, rot=-4, rgb=(244, 198, 72),
    ))
    film.add(BigText(
        '1.75" DEFLECTION', 8600, 2060, 390, W(3, "one") - 0.10,
        type_on=0.45, bar=HILITE, bar_h=0.92, rgb=(28, 24, 20), shadow=False,
    ))

    # === LINE 4: String -> 1919 NYT Report (PaperDoc) + Highlighter + PROVED Stamp ===
    cue("riser", L(4) - 0.85, 0.45, dur=0.8)
    film.add(StringLine((9560, -560), (11920, -820), t_in=L(4) - 0.1, dur=0.48, sag=0.05, width=18, persist=True))
    nyt = film.add(PaperDoc(
        13050, 60, 2350, 2950, rot=1.4, t_in=L(4),
        rows=14, sentence_row=5, sentence_size=88,
        header=(
            ("THE NEW YORK TIMES", 140, "serif"),
            ("MONDAY, NOVEMBER 10, 1919", 70, "mono"),
            ("LIGHTS ALL ASKEW IN THE HEAVENS", 92, "cond"),
        ),
        sentence="Men of science more or less agog over results of eclipse observations — Einstein theory triumphs.",
    ))
    spans = nyt.phrase_spans(res, "Einstein theory triumphs.")
    for k, ((hx, hy), hw) in enumerate(spans):
        film.add(PenMark(
            "highlight", hx, hy - 22, hw + 60, 0,
            t_in=W(4, "proved") - 0.30 + 0.18 * k, dur=0.35, width=106, rot=1.4, seed=11 + k,
        ))
    film.add(Stamp("PROVED", 13120, 660, size=340, rot=-8, t_in=W(4, "right") - 0.25))
    cue("boom", W(4, "right") - 0.22, 0.55)

    # === CONTINUOUS CAMERA & SPOTLIGHT GLIDE (Balanced 0.56-0.66 framing so nothing crops!) ===
    cam(0.0, 0, -520, 0.52, -0.5)
    cam(L(1) + 1.8, 0, -180, 0.52, -0.3)
    cam(E(1) - 0.1, 140, -140, 0.52, -0.2)

    cam(L(2) + 0.55, 4200, 140, 0.62, 0.4)
    cam(E(2) - 0.05, 4260, 180, 0.64, 0.5)

    cam(L(3) + 0.55, 8600, 320, 0.56, -0.3)
    cam(E(3) - 0.05, 8640, 420, 0.55, -0.2)

    cam(L(4) + 0.55, 13050, 120, 0.62, 0.4)
    cam(E(4) - 0.10, 13080, 220, 0.64, 0.5)

    # Wide pull-back completed 0.6s before end so the entire lit evidence wall holds cleanly!
    cam(doc.duration - 0.65, 6525, 120, 0.235, 0.0)
    cam(doc.duration, 6525, 120, 0.230, 0.0)

    foc(0.0, 0, -250, 3200, 0.42)
    foc(L(2) + 0.45, 4200, 140, 3000, 0.46)
    foc(L(3) + 0.45, 8600, 380, 3400, 0.46)
    foc(L(4) + 0.45, 13050, 160, 3200, 0.48)
    foc(doc.duration - 0.85, 6525, 120, 22000, 0.0)

    return film
