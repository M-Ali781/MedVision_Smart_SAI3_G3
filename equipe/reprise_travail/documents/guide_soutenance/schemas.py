"""Schémas SVG du guide (couleurs : bleu = entrée, vert = métier, orange = IA et messages, gris = données, violet = identité)."""
C = {'b': ('#e4eefb', '#1f5fa8'), 'v': ('#e1f4ec', '#0b7a5b'), 'o': ('#fdeedd', '#b8540a'), 'g': ('#eef1f4', '#5b6b78'), 'p': ('#efe8fa', '#6a3fb0'), 'r': ('#fde8ec', '#b3264a')}


class S:
    def __init__(s, w, h): s.w, s.h, s.e = w, h, []
    def box(s, x, y, w, h, t, sub='', c='b', fs=14):
        f, k = C[c]; L = sub.split('\n') if sub else []
        s.e.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{f}" stroke="{k}" stroke-width="1.8"/>')
        y0 = y + h / 2 - len(L) * 7.5 + fs * .35
        s.e.append(f'<text x="{x + w / 2}" y="{y0}" text-anchor="middle" font-size="{fs}" font-weight="700" fill="{k}">{t}</text>')
        for i, l in enumerate(L): s.e.append(f'<text x="{x + w / 2}" y="{y0 + 16 + i * 14}" text-anchor="middle" font-size="11.5" fill="#33424f">{l}</text>')
        return s
    def fl(s, pts, t='', c='#44545f', d=False, tx=0, ty=-6, a='middle'):
        P = ' '.join(f'{x},{y}' for x, y in pts)
        dash = 'stroke-dasharray="6 4"' if d else ''
        s.e.append(f'<polyline points="{P}" fill="none" stroke="{c}" stroke-width="1.8" marker-end="url(#m)" {dash}/>')
        if t:
            i = max(range(len(pts) - 1), key=lambda k: abs(pts[k][0] - pts[k + 1][0]) + abs(pts[k][1] - pts[k + 1][1]))
            s.txt((pts[i][0] + pts[i + 1][0]) / 2 + tx, (pts[i][1] + pts[i + 1][1]) / 2 + ty, t, a=a)
        return s
    def txt(s, x, y, t, c='#33424f', fs=11.5, a='middle', w=400):
        s.e.append(f'<text x="{x}" y="{y}" text-anchor="{a}" font-size="{fs}" fill="{c}" font-weight="{w}">{t}</text>'); return s
    def out(s, leg=''):
        return (f'<figure><svg viewBox="0 0 {s.w} {s.h}" font-family="Segoe UI,Arial"><defs><marker id="m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#44545f"/></marker></defs>'
                + ''.join(s.e) + f'</svg><figcaption>{leg}</figcaption></figure>')


def architecture():
    s = S(900, 590)
    s.box(20, 20, 170, 58, 'Navigateur', 'opérateur, radiologue…', 'g').box(290, 20, 220, 58, 'medvision-web :5173', 'React, servi par nginx').box(660, 20, 220, 58, 'Keycloak :8180', 'comptes, rôles, jetons', 'p')
    s.box(290, 125, 220, 58, 'api-gateway :8080', 'vérifie le jeton, route')
    s.box(20, 245, 215, 70, 'exam-image-service', 'port 8081\nexamens et images', 'v').box(292, 245, 215, 70, 'segmentation-service', 'port 8082\nappels à l’IA, scores', 'v').box(565, 245, 215, 70, 'mask-review-service', 'port 8083\nrevue du radiologue', 'v')
    s.box(20, 375, 100, 50, 'exam_db', 'PostgreSQL', 'g', 12).box(292, 375, 118, 50, 'segmentation_db', 'PostgreSQL', 'g', 12).box(680, 375, 100, 50, 'review_db', 'PostgreSQL', 'g', 12)
    s.box(425, 375, 175, 50, 'ai-inference :8000', 'FastAPI, PyTorch', 'o', 13)
    s.box(20, 470, 760, 44, 'RabbitMQ : exchange « medvision.events », file morte pour chaque file', '', 'o')
    s.box(20, 535, 375, 42, 'MinIO : images et masques (4 buckets)', '', 'g', 13).box(405, 535, 375, 42, 'Config Server :8888 · Eureka :8761', '', 'b', 13)
    s.box(800, 245, 85, 332, 'Suivi', 'Prometheus\nGrafana\nZipkin', 'r')
    s.fl([(190, 49), (288, 49)]).fl([(512, 49), (658, 49)], 'connexion').fl([(400, 78), (400, 123)], 'REST + JWT', tx=42, ty=4).fl([(660, 68), (585, 68), (585, 154), (512, 154)], 'clés publiques', tx=42, ty=6)
    s.fl([(340, 183), (127, 243)]).fl([(400, 183), (400, 243)]).fl([(460, 183), (672, 243)])
    s.fl([(292, 272), (237, 272)], 'Feign', ty=-5).fl([(565, 272), (509, 272)], 'Feign', ty=-5)
    s.fl([(70, 315), (70, 373)]).fl([(350, 315), (350, 373)]).fl([(730, 315), (730, 373)]).fl([(470, 315), (470, 373)], 'HTTP', tx=20, ty=4)
    for x in (180, 415, 640): s.fl([(x, 468), (x, 317)] , d=True, c='#b8540a')
    return s.out('Vue complète. Trait plein : appel direct, on attend la réponse. Tirets : événement, on n’attend pas. Les ports sont ceux du réseau Docker, sauf 5173, 8180 et 8761, ouverts sur le PC.')


def evenements():
    s = S(900, 300)
    s.box(15, 30, 180, 60, 'exam-image', 'produit exam.imported', 'v').box(15, 120, 180, 60, 'segmentation', 'requested · completed\nfailed', 'v').box(15, 210, 180, 60, 'mask-review', 'produit review.completed', 'v')
    s.box(300, 30, 150, 240, 'Exchange', 'medvision.events\n(type topic)\ntrie selon la\nclé de routage', 'o')
    q = [('segmentation.exam-imported.q', 'lance la segmentation automatique'), ('exam.status.q', 'change le statut de l’examen (4 clés)'), ('review.segmentation-completed.q', 'crée la tâche de revue'), ('segmentation.review-completed.q', 'compte l’accord humain / modèle')]
    for i, (a, b) in enumerate(q):
        y = 22 + i * 66; s.box(560, y, 325, 52, a, b, 'b', 13).fl([(450, y + 26), (558, y + 26)])
    for y in (60, 150, 240): s.fl([(195, y), (298, y)])
    return s.out('Qui publie, qui écoute. Chaque file a aussi une file morte (même nom suivi de « .dlq »).')


def etats():
    s = S(900, 235)
    for x, t, c in ((15, 'IMPORTED', 'g'), (205, 'SEGMENTING', 'o'), (405, 'SEGMENTED', 'b'), (585, 'IN_REVIEW', 'p')): s.box(x, 85, 130, 48, t, '', c, 13)
    s.box(760, 35, 125, 48, 'VALIDATED', '', 'v', 13).box(760, 140, 125, 48, 'REJECTED', '', 'r', 13)
    s.fl([(145, 109), (203, 109)]).fl([(335, 109), (403, 109)]).fl([(535, 109), (583, 109)]).fl([(715, 100), (758, 62)]).fl([(715, 118), (758, 160)])
    s.txt(174, 78, 'requested').txt(369, 78, 'completed').txt(700, 40, 'validé ou corrigé').txt(706, 185, 'rejeté')
    s.fl([(250, 85), (250, 50), (80, 50), (80, 83)], 'failed : retour au statut précédent', d=True)
    s.fl([(650, 133), (650, 208), (270, 208), (270, 135)], 'nouvelle segmentation, possible aussi après VALIDATED ou REJECTED', d=True, ty=-6)
    return s.out('Statuts d’un examen et événement qui provoque chaque passage.')


def outbox():
    s = S(900, 200)
    s.box(10, 30, 330, 140, '', '', 'v'); s.txt(175, 54, 'Une seule transaction PostgreSQL', '#0b7a5b', 13, w=700)
    s.box(30, 75, 135, 72, 'Table métier', 'ex. exam', 'g', 13).box(185, 75, 135, 72, 'outbox_event', 'published_at vide', 'g', 13)
    s.box(420, 75, 130, 72, 'OutboxRelay', 'toutes les 500 ms', 'b', 13).box(615, 75, 100, 72, 'RabbitMQ', '', 'o', 13).box(775, 75, 115, 72, 'Consommateur', 'déjà traité ?\nprocessed_event', 'v', 12)
    s.fl([(320, 111), (418, 111)], 'lit').fl([(550, 111), (613, 111)], 'envoie').fl([(715, 111), (773, 111)], 'reçoit')
    s.fl([(485, 147), (485, 186), (252, 186), (252, 149)], 'marque « publié »', d=True, ty=-5)
    return s.out('Outbox à gauche, idempotence à droite : aucun événement perdu, aucun événement traité deux fois.')


def disjoncteur():
    s = S(900, 170)
    s.box(40, 55, 190, 70, 'FERMÉ', 'les appels passent', 'v').box(355, 55, 190, 70, 'OUVERT', 'refus immédiat, 503', 'r').box(670, 55, 190, 70, 'SEMI-OUVERT', '2 appels d’essai', 'o')
    s.fl([(230, 80), (353, 80)], '≥ 50 % d’échecs').fl([(545, 80), (668, 80)], 'après 30 s').fl([(668, 106), (547, 106)], 'échec', ty=16).fl([(765, 55), (765, 22), (135, 22), (135, 53)], 'les essais réussissent')
    return s.out('Disjoncteur « aiInference ». Le calcul se fait sur les 20 derniers appels, à partir de 5 appels.')


def connexion():
    s = S(900, 330); X = [(95, 'Navigateur', 'g'), (320, 'Interface React', 'b'), (560, 'Keycloak', 'p'), (800, 'Passerelle, services', 'v')]
    for x, t, c in X:
        s.box(x - 90, 8, 180, 34, t, '', c, 13); s.e.append(f'<line x1="{x}" y1="42" x2="{x}" y2="322" stroke="#b6c2cb" stroke-dasharray="3 4"/>')
    def m(y, a, b, t): s.fl([(X[a][0], y), (X[b][0], y)], t)
    m(72, 0, 1, '1. « Se connecter »'); m(108, 1, 2, '2. redirection + empreinte PKCE'); m(144, 0, 2, '3. identifiant et mot de passe, saisis chez Keycloak'); m(180, 2, 1, '4. code à usage unique'); m(216, 1, 2, '5. code + secret PKCE'); m(252, 2, 1, '6. jeton JWT (5 min)'); m(288, 1, 3, '7. appel REST avec « Authorization: Bearer … »')
    s.txt(800, 312, 'signature, émetteur, rôle')
    return s.out('Connexion OpenID Connect, flux Authorization Code + PKCE. L’application ne voit jamais le mot de passe.')


def unet():
    s = S(900, 330)
    E = [(40, 30, '128 × 128', '16 filtres'), (120, 100, '64 × 64', '32 filtres'), (200, 170, '32 × 32', '64 filtres')]
    for x, y, a, b in E:
        s.box(x, y, 130, 48, a, b, 'b', 13).box(770 - x, y, 130, 48, a, b, 'v', 13).fl([(x + 130, y + 24), (768 - x, y + 24)], 'connexion de saut' if y == 30 else '', '#b8540a', True)
    s.box(385, 250, 130, 52, '16 × 16', '128 filtres', 'o', 13)
    for x, y in ((105, 78), (185, 148)): s.fl([(x, y), (x + 40, y + 21)]).fl([(860 - x, y + 22), (900 - x, y + 1)])
    s.fl([(290, 218), (383, 268)]).fl([(515, 268), (608, 219)])
    s.txt(105, 250, 'Encodeur : comprendre', '#1f5fa8', 13, w=700).txt(790, 250, 'Décodeur : dessiner', '#0b7a5b', 13, w=700).txt(450, 320, 'Goulot : le contexte global', '#b8540a', 13, w=700)
    return s.out('U-Net du projet : 4 niveaux, 16 filtres au départ, entrée de 128 × 128 pixels, 0,48 million de paramètres.')


def unetpp():
    s = S(900, 300); P = {}
    for j in range(4):
        for i in range(4 - j):
            x, y = 130 + 190 * j + 0 * i, 15 + 70 * i; P[i, j] = (x, y)
    for (i, j), (x, y) in P.items():
        if j: a = P[i + 1, j - 1]; s.fl([(a[0] + 100, a[1] + 8), (x + 10, y + 46)])
        if j: s.fl([(P[i, j - 1][0] + 110, y + 22), (x - 2, y + 22)], c='#b8540a', d=True)
        if (i + 1, 0) in P and j == 0: s.fl([(x + 40, y + 44), (x + 40, y + 68)])
    for (i, j), (x, y) in P.items(): s.box(x, y, 110, 44, f'X {i},{j}', '', 'b' if j == 0 else ('o' if (i, j) == (0, 3) else 'v'), 13)
    s.txt(62, 42, 'Niveau 0').txt(62, 112, 'Niveau 1').txt(62, 182, 'Niveau 2').txt(62, 252, 'Niveau 3').txt(818, 80, 'X 0,3 = sortie', '#b8540a', 13, w=700)
    return s.out('U-Net++ : les blocs verts, absents de U-Net, préparent les cartes avant de les donner au décodeur. Les connexions denses partent de tous les blocs du même niveau ; seules les voisines sont dessinées.')


def barres():
    D = [('U-Net', .695, '0,695', '[0,598 ; 0,785]'), ('U-Net++', .647, '0,647', '[0,547 ; 0,738]'), ('YOLO11n-seg', .617, '0,617', '[0,522 ; 0,708]'), ('CNN simple', .527, '0,527', '[0,461 ; 0,594]'), ('Random Forest', .473, '0,473', '[0,390 ; 0,554]'), ('Otsu', .168, '0,168', '[0,126 ; 0,214]')]
    s = S(900, 215)
    for i, (n, v, t, ic) in enumerate(D):
        y = 12 + i * 32; w = v * 560
        s.txt(140, y + 15, n, '#1c2733', 13, 'end').e.append(f'<path d="M150 {y}h{w - 4}a4 4 0 0 1 4 4v12a4 4 0 0 1 -4 4h-{w - 4}z" fill="#2a78d6"/>')
        s.txt(158 + w, y + 15, f'<tspan font-weight="700">{t}</tspan>  IC 95 % {ic}', '#1c2733', 12.5, 'start')
    s.e.append('<line x1="150" y1="4" x2="150" y2="202" stroke="#8a98a5"/>')
    return s.out('Dice moyen sur les 67 images de test avec lésion (partie I, une graine). Barre partant de 0.')


def parcours():
    s = S(900, 120)
    for i, (t, u, c) in enumerate((('1. Importer', 'opérateur', 'b'), ('2. Segmenter', 'U-Net et U-Net++', 'o'), ('3. Comparer', 'Dice entre modèles', 'v'), ('4. Relire', 'radiologue', 'p'), ('5. Tracer', 'audit, statistiques', 'g'))):
        s.box(10 + i * 178, 25, 150, 70, t, u, c)
        if i: s.fl([(i * 178 - 18, 60), (8 + i * 178, 60)])
    return s.out('Le parcours d’un examen, du début à la fin.')
