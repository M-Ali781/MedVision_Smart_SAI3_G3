"""Interprétations de la partie II qui ne dépendent pas de la campagne (audit des fuites, redimensionnement)."""
FIXE = {
'fuite': r'''
**Lecture.** Dans la première version du projet, **29 des 78 images de test (37 %) avaient une quasi-copie dans l'entraînement**. Ce n'est pas mieux qu'un tirage aléatoire (28 sur 78). L'empreinte 16 × 16 ne reconnaît que les copies exactes, ou presque. Avec les groupes stricts, il n'en reste aucune selon le critère utilisé.

Les trois paires affichées montrent la même lésion, à peine recadrée. Un modèle peut alors réussir le test en reconnaissant une image déjà vue. **Les scores de la première version ne sont donc pas comparables à ceux de ce notebook.**

Deux réserves restent nécessaires :
- BUSI ne fournit pas d'identifiant de patiente. Deux images différentes d'une même patiente peuvent encore être séparées.
- Certaines images portent des marques de mesure ou du texte incrustés par l'échographe. Ces marques entourent souvent la lésion, et un réseau peut s'en servir comme indice. Leur effet n'est pas mesuré ici.
''',
'resize': r'''
**Lecture.**
- Le redimensionnement direct change la forme de la lésion. Avec des proportions conservées, elle garde sa forme, au prix de bandes noires qui ne portent aucune information.
- **Aucune image ne perd toute sa lésion**, même à 96 × 96. La règle de la première version, qui conservait de force un pixel, n'est donc plus utile et a été supprimée.
- De petites composantes secondaires disparaissent : 25 sur 687 à 96 pixels, 24 à 128, 21 à 256 et 7 à 512.
- L'erreur de surface est faible : 0,39 % en médiane à 128 pixels, et 2,70 % au 95ᵉ centile.

Le redimensionnement ne supprime donc presque pas de lésions dans les **masques**. Cela ne dit pas si l'**image** réduite garde assez de détails pour les retrouver : c'est l'objet de la section 16.
''',
}
