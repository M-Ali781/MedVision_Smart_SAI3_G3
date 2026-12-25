"""Textes du notebook final. REMPLACE[0] (titre et résumé) et INTERP sont dans textes_p2.py, écrits après lecture des résultats."""
from textes_fixes import REFERENCES, REMPLACE
from textes_p1 import APRES
AVANT = {}
try:
    from textes_p2 import INTERP, TITRE
    REMPLACE[0] = TITRE
except ImportError:
    INTERP = {}
from textes_p2_fixe import FIXE
INTERP = {**FIXE, **INTERP, 'references': REFERENCES}
