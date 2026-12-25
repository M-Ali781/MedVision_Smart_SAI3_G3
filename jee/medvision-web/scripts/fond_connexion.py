"""Fabrique le fond des pages de connexion : image de test BUSI, contour de référence et contour prédit par U-Net++ (96 px).

    python scripts/fond_connexion.py C:/chemin/DL_Projet
"""
import json
import re
import sys
from pathlib import Path

import cv2
import numpy as np

NAME, RUN = 'benign/benign (28)', 'unetpp_c16_bcedice_res96_s42'
W, H = 1920, 1200
web = Path(__file__).resolve().parents[1]
index = json.loads((web / 'public/experiences/index.json').read_text(encoding='utf-8'))
path, dice = json.loads((web / 'public/experiences/contours_principale.json').read_text(encoding='utf-8'))[RUN][NAME]
info = index['images'][NAME]
gray = cv2.imdecode(np.fromfile(str(Path(sys.argv[1]) / 'data/BUSI' / f'{NAME}.png'), np.uint8), cv2.IMREAD_GRAYSCALE)
scale = max(W / gray.shape[1], H / gray.shape[0])
big = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
x0, y0 = (big.shape[1] - W) // 2, (big.shape[0] - H) // 2
img = cv2.cvtColor(big[y0:y0 + H, x0:x0 + W], cv2.COLOR_GRAY2BGR).astype(np.float32)
# Assombrir et bleuter, davantage à gauche, sous la carte de connexion
shade = np.linspace(0.38, 0.9, W, dtype=np.float32)[None, :, None]
img = (img * shade * np.array([1, .9, .8], np.float32)).clip(0, 255).astype(np.uint8)
k = big.shape[1] / info['w']
for d, color in ((info['ref'], (255, 159, 77)), (path, (48, 114, 244))):     # BVR : bleu = référence, orange = U-Net++
    for sub in re.findall(r'M([^z]+)z', d):
        pts = np.array([p.split() for p in sub.split('L')], float) * k - (x0, y0)
        # Lissage léger : le contour provient d'une image de 360 px de large
        n = 240
        t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[pts, pts[:1]], axis=0), axis=1))]
        ring = np.stack([np.interp(np.linspace(0, t[-1], n, endpoint=False), t, np.r_[pts[:, i], pts[0, i]]) for i in (0, 1)], 1)
        ring = np.stack([np.convolve(np.r_[ring[-6:, i], ring[:, i], ring[:6, i]], np.ones(13) / 13, 'valid') for i in (0, 1)], 1)
        cv2.polylines(img, [np.round(ring * 16).astype(np.int32)], True, color, 4, cv2.LINE_AA, 4)
data = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 80])[1]
for out in (web / 'src/assets/fond.jpg', web.parent / 'medvision-platform/deploy/keycloak/themes/medvision/login/resources/img/fond.jpg'):
    data.tofile(str(out))
print(f'{NAME} : Dice {dice}, {len(data) // 1024} Ko')
