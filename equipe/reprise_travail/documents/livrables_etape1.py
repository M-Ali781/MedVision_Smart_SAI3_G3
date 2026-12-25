"""Produit le rapport court (4 pages) et la présentation à partir des résultats archivés."""

import csv
from html import escape
from pathlib import Path

import pdf
from deck import Deck, GRN, MUT, NAVY, ORA, PAL, WHT

RACINE = Path(__file__).resolve().parents[3]
SORTIE = RACINE / 'docs' / '02_livrables'
RESULTATS = RACINE / 'deep-learning' / 'resultats'
FIGURES = RESULTATS / 'figures'
ARTICLE = SORTIE / 'article' / 'figures'
DIAGRAMMES = SORTIE / 'rapport' / 'figures'
TITRE = 'MedVision Smart — Étape 1'


def lire_csv(chemin):
    with chemin.open(encoding='utf-8-sig', newline='') as fichier:
        return list(csv.DictReader(fichier))


def nombre(valeur, decimales=3):
    return f'{float(valeur):.{decimales}f}'.replace('.', ',')


def tableau(lignes):
    def ligne(cellules, balise):
        return '<tr>' + ''.join(f'<{balise}>{escape(str(c))}</{balise}>' for c in cellules) + '</tr>'

    entete, *corps = lignes
    return '<table><thead>' + ligne(entete, 'th') + '</thead><tbody>' + ''.join(ligne(r, 'td') for r in corps) + '</tbody></table>'


def figure(chemin, legende):
    return f'<figure><img src="{chemin.as_uri()}" alt="{escape(legende)}"><figcaption>{escape(legende)}</figcaption></figure>'


def feuillet(numero, titre, contenu):
    return (f'<section class="sheet"><div class="eyebrow">{TITRE} · SAI-3 / G3</div>'
            f'<h1>{titre}</h1>{contenu}<div class="folio">{numero} / 4</div></section>')


def rapport(modeles):
    lignes = [['Méthode', 'Dice', 'IC 95 %', 'IoU', 'mAP50', 'Fausses alarmes']]
    temps = [['Méthode', 'Réglage (s)', 'Entraînement (s)', 'Inférence (ms/image)']]
    for modele in modeles:
        ic = '–'.join(nombre(modele[f'Dice IC95 {borne}']) for borne in ('bas', 'haut'))
        lignes.append([modele['Modèle'], nombre(modele['Dice']), ic, nombre(modele['IoU']), nombre(modele['mAP50']),
                       nombre(modele['Fausses alarmes images normales (%)'], 1) + ' %'])
        temps.append([modele['Modèle'], nombre(modele['Réglage (s)'], 1), nombre(modele['Entraînement (s)'], 1),
                      nombre(modele['Inférence (ms/image)'], 1)])

    pages = [feuillet(1, 'Protocole de comparaison', f'''
      <p class="byline">{pdf.TEAM}<br>EMSI · IIR 5ᵉ année · Pr. LACHGAR et Pr. OUDGHIRI</p>
      <h2>Objectif</h2>
      <p>Comparer six méthodes de segmentation de lésions mammaires sur BUSI, puis sélectionner un modèle sur la validation pour la plateforme MedVision Smart.</p>
      <h2>Données et séparation</h2>
      <p>BUSI réunit 780 images (437 bénignes, 210 malignes, 133 normales). Les masques d'une même image sont fusionnés. Dans le découpage initial, 29 des 78 images de test avaient une quasi-copie dans l'entraînement. Le nouveau découpage conserve les 589 groupes de quasi-doublons dans un seul ensemble chacun.</p>
      {tableau([['Entraînement', 'Validation', 'Test'], ['613 images', '86 images', '81 images dont 14 normales']])}
      <h2>Réglage et test</h2>
      <p>Les modèles utilisent des entrées de 128 × 128 pixels. Le réglage s'effectue sur la validation avec le profil standard, sur CPU et à la graine 42. Les poids retenus sont évalués sur le test.</p>
      {figure(FIGURES / '02_exemples.png', 'Exemples annotés de la partition d’entraînement.')}
    '''), feuillet(2, 'Résultats du test', f'''
      <p>Le Dice et l’IoU sont moyennés sur les 67 images avec lésion. Une fausse alarme correspond à au moins un pixel prédit sur l’une des 14 images normales. Le mAP50 est évalué au seuil IoU de 0,5.</p>
      {tableau(lignes)}
      <h2>Choix sur la validation</h2>
      <p>U-Net est retenu avec un Dice de validation de 0,609. Sur le test, son avance sur U-Net++ est de 0,047 (IC apparié à 95 % de 0,008 à 0,087, bootstrap par groupes). Pour U-Net++ et YOLO, l’intervalle apparié inclut zéro.</p>
      {figure(ARTICLE / 'fig_dice_ci.png', 'Dice sur les images avec lésion et intervalles bootstrap à 95 %.')}
    '''), feuillet(3, 'Erreurs et coûts', f'''
      <h2>Images normales et contour</h2>
      <p>U-Net et U-Net++ déclenchent chacun 10 fausses alarmes sur 14 images normales. Avec la règle de surface minimale calibrée, U-Net++ passe à 7 alarmes, et sa sensibilité par image passe de 97,0 % à 91,0 %.</p>
      <p>Le Dice des petites lésions atteint 0,752 pour U-Net et 0,648 pour U-Net++. Le désaccord entre les deux masques aide à repérer les cas à relire. La corrélation de Spearman entre leur accord et leur Dice moyen par rapport au masque de référence est de 0,77 sur les lésions de test.</p>
      <h2>Temps de calcul et apprentissage</h2>
      <p>Les durées proviennent du run standard sur CPU. La colonne d'inférence indique la durée moyenne par image.</p>
      {tableau(temps)}
      {figure(FIGURES / '06_courbes_apprentissage.png', 'Courbes d’apprentissage des réseaux dans le run standard.')}
    '''), feuillet(4, 'Étude complémentaire et intégration', f'''
      <h2>Comparaison à la taille d’origine</h2>
      <p>Avec des proportions conservées et des métriques à la taille d’origine, U-Net et U-Net++ à capacité comparable donnent 0,704 et 0,702 de Dice sur trois graines. L’écart apparié U-Net++ moins U-Net est de −0,002 (IC de −0,023 à +0,024).</p>
      <p>ARA-U-Net++ réduit les fausses alarmes de 54,8 % à 16,7 %. Sa sensibilité passe de 97,5 % à 88,6 % et le Dice des petites lésions de 0,695 à 0,591. YOLO initialisé sur COCO donne 0 alarme sur 14 images normales et une sensibilité de 85,1 % à la graine 42.</p>
      <h2>Intégration dans MedVision Smart</h2>
      <p>U-Net et U-Net++ sont livrés en TorchScript avec leur manifeste. FastAPI produit les deux masques. Le radiologue les relit dans l’interface et valide, corrige ou rejette le résultat. Les décisions sont historisées.</p>
      <h2>Limites</h2>
      <p>Un seul jeu de données, 14 images normales au test et absence d’identifiant fiable par patiente. Les résultats haute résolution, la campagne GPU complète et la validation externe restent ouverts.</p>
      {figure(DIAGRAMMES / 'architecture' / 'architecture_globale.png', 'Architecture de la plateforme MedVision Smart.')}
    ''')]
    css = '''
    @page { size:A4; margin:17mm 18mm } @page:first { margin:17mm 18mm }
    .sheet { position:relative; min-height:262mm; break-after:page; padding-bottom:8mm }
    .sheet:last-child { break-after:auto }
    .eyebrow { color:#2B6C85; border-bottom:1pt solid #2B6C85; padding-bottom:4mm; margin-bottom:7mm; font-size:9pt; font-weight:600 }
    .folio { position:absolute; right:0; bottom:0; font-size:8pt;color:#56707D }
    h1 { font-size:24pt; margin:0 0 10pt } h2 { font-size:13pt; margin:12pt 0 5pt }
    figure img { max-height:82mm } figure { margin:8pt 0 0 } .byline { color:#445A64; margin-bottom:10pt }
    '''
    pdf.build(''.join(pages), SORTIE / 'Rapport_Etape1.pdf', SORTIE, TITRE, css, footer=False)


def presentation(modeles):
    deck = Deck()

    def points(lignes, y=1.55, h=4.8, size=22):
        deck.text(.72, y, 11.9, h, '\n'.join(lignes), size=size, bullets=True, gap=14)

    def note(texte):
        deck.text(.75, 6.5, 11.6, .42, texte, size=12, color=MUT)

    def image(chemin, legende, x=.7, y=1.45, largeur=11.95, hauteur=4.8):
        deck.img(x, y, largeur, hauteur, chemin, legende)

    deck.slide('MedVision Smart', dark=True, kind='title', notes='Présenter le sujet SAI-3 et les deux modules évalués.')
    deck.text(.91, 3.37, 11.3, .67, 'Segmentation de lésions mammaires et revue experte', size=26, color=WHT)
    deck.text(.95, 5.22, 11.4, 1.02, f'{pdf.TEAM}\nEMSI · 5ᵉ année IIR · Groupe G3\nPr. LACHGAR et Pr. OUDGHIRI', size=16, color=WHT)

    deck.slide('Deux erreurs à mesurer', notes='Le Dice sur les lésions ne décrit pas les images normales.')
    points(['Sur une image avec lésion, une prédiction vide fait manquer la lésion.',
            'Sur une image normale, un masque non vide déclenche une fausse alarme.',
            'Le radiologue dispose du masque, de l’image d’origine et du résultat du second modèle.'])

    deck.slide('BUSI et contrôle des quasi-doublons')
    image(FIGURES / '02_exemples.png', 'Échographies et annotations BUSI', .65, 1.53, 8.1, 4.82)
    deck.text(9.08, 1.85, 3.3, 4.0, '**780 images**\n589 groupes\n\n**29 / 78**\nQuasi-doublon en entraînement dans le premier découpage', size=22, color=NAVY)
    note('Partition figée : 613 entraînement · 86 validation · 81 test')

    deck.slide('Deux protocoles sur la même partition')
    deck.table(.7, 1.65, 11.9, [['', 'Étape 1', 'Étude complémentaire'], ['Entrée', '128 × 128, redimensionnement direct', 'Proportions conservées et padding'], ['Métriques', 'Taille de l’entrée', 'Taille de l’image d’origine'], ['Répétitions', 'Graine 42', 'Trois graines pour les modèles principaux'], ['Réglages', 'Validation', 'Validation, seuil et surface minimale']], [2.2, 4.85, 4.85], size=16, rh=.75)
    note('Le test comprend 67 images avec lésion et 14 images normales.')

    deck.slide('Étape 1 · Dice de test des six méthodes', notes='U-Net est sélectionné avec un Dice de validation de 0,609.')
    deck.bars(.8, 1.65, 10.65, 4.53, [r['Modèle'] for r in modeles], [float(r['Dice']) for r in modeles], [GRN, NAVY, ORA, MUT, MUT, MUT], title='Dice')
    note('U-Net est choisi sur la validation · Dice test 0,695 · IC 95 % [0,598 ; 0,785]')

    deck.slide('U-Net et U-Net++ à capacité comparable')
    deck.table(.9, 1.6, 11.55, [['Réseau', 'Paramètres', 'Graines', 'Dice moyen'], ['U-Net', '0,62 M', '3', '0,704'], ['U-Net++', '0,57 M', '3', '0,702']], [4, 2.6, 2, 2.95], size=19, rh=.8)
    deck.text(1.05, 4.43, 11.2, 1.35, 'Écart apparié U-Net++ moins U-Net\n**−0,002** · IC 95 % [−0,023 ; +0,024]', size=23, color=NAVY, align='c', fill=PAL, va='m', pad=.16)

    deck.slide('Résolution, fonctions de perte et pré-entraînement')
    points(['96 et 128 pixels : Dice 0,694 et 0,682 à la graine 42.',
            'Tversky calibrée : Dice 0,736. La variante focal réduit les alarmes et le rappel.',
            'YOLO initialisé sur COCO : Dice 0,700, 0 alarme sur 14, sensibilité 85,1 %.'], size=21)
    note('Essais à une graine. Les entraînements à 256 et 512 pixels restent ouverts.')

    deck.slide('ARA-U-Net++ · Trois composantes')
    deck.table(.7, 1.58, 11.9, [['Composante', 'Effet recherché'], ['A · Tversky adaptative', 'Pondérer davantage les lésions de petite surface.'], ['B · Négatifs difficiles', 'Pénaliser les pixels les plus suspects sur les images normales.'], ['C · Classification', 'Prédire la présence d’une lésion avec une branche auxiliaire.']], [4.2, 7.7], size=17, rh=.98)
    note('Paramètres fixés : τ = 0,05 · K = 5 % · λ = 1 · μ = 0,5')

    deck.slide('Ablation · B réduit les alarmes et le Dice')
    deck.table(.7, 1.45, 11.9, [['Configuration', 'Graines', 'Dice', 'Fausses alarmes'], ['U-Net++ BCE + Dice', '3', '0,702', '54,8 %'], ['BCE + Tversky fixe', '1', '0,679', '57,1 %'], ['A · Perte adaptative', '1', '0,693', '100,0 %'], ['B · Négatifs difficiles', '1', '0,485', '28,6 %'], ['C · Classification', '1', '0,687', '42,9 %'], ['A + B', '1', '0,514', '0,0 %'], ['A + B + C', '3', '0,585', '16,7 %']], [5, 1.5, 2, 3.4], size=15, rh=.52, hl=(4, 7))
    note('ARA complet moins U-Net++ : Δ Dice −0,118 · IC 95 % [−0,178 ; −0,065]')

    deck.slide('Sensibilité, fausses alarmes et petites lésions')
    image(ARTICLE / 'fig_controlled.png', 'Balayage et points calibrés, graphique de l’article', y=1.42)
    note('ARA complet : sensibilité 88,6 % contre 97,5 % · Dice petites lésions 0,591 contre 0,695')

    deck.slide('Les désaccords signalent des cas à relire')
    image(FIGURES / '10_divergence.png', 'Exemples de divergences U-Net et U-Net++', y=1.4, hauteur=5.05)
    note('Étape 1 : corrélation de Spearman de 0,77 entre l’accord des masques et leur Dice moyen.')

    deck.slide('Architecture de MedVision Smart')
    image(DIAGRAMMES / 'architecture' / 'architecture_globale.png', 'Schéma des services métier, de l’inférence et de l’infrastructure', y=1.36, hauteur=5.38)

    deck.slide('De la segmentation à la revue experte')
    image(DIAGRAMMES / 'bpmn' / 'P2_segmentation_comparative.png', 'BPMN de la segmentation comparative', y=1.32, hauteur=4.73)
    note('L’événement de segmentation terminée crée une tâche de revue priorisée selon l’accord.')

    deck.slide('Vérification technique de la plateforme')
    points(['24 tests Java pour les droits, les transitions d’état et la revue.',
            '41 contrôles de bout en bout réussis le 24 décembre sur une instance Docker isolée.',
            'Segmentation comparative : p95 REST de 4,607 s sur cette exécution, avec 20 requêtes mesurées.'])
    note('Source : rapport E2E du 24 décembre 2026.')

    deck.slide('Parcours de démonstration')
    capture = DIAGRAMMES / 'interface' / '02_segmentation_comparative.png'
    if capture.is_file():
        image(capture, 'Capture de l’examen et de la segmentation comparative', .63, 1.4, 8.55, 5.25)
        deck.text(9.4, 1.8, 3.3, 4.55, 'Importer un examen.\nComparer les deux masques.\nPrendre en charge la revue.\nOuvrir l’historique.', size=18, bullets=True, gap=14)
    else:
        deck.table(.9, 1.62, 11.55, [['Action', 'Ce que l’équipe montre'], ['Importer un examen', 'Image et masque de référence.'], ['Lancer la segmentation', 'Masques U-Net / U-Net++ et Dice entre les deux.'], ['Prendre en charge la revue', 'Correction au pinceau, puis validation ou rejet.'], ['Ouvrir l’historique', 'Décision, statut final et trace d’audit.']], [4, 7.55], size=18, rh=.77)

    deck.slide('Résultats retenus et validation à poursuivre')
    points(['U-Net est retenu sur la validation de l’étape 1. U-Net++ sert de second masque.',
            'La baisse des alarmes d’ARA s’accompagne d’une baisse de sensibilité.',
            'Les limites principales sont le test de 81 images, les 14 normales et la séparation par patiente inconnue.',
            'Les essais haute résolution, la campagne GPU et une évaluation externe restent ouverts.'], size=20)

    deck.pptx(SORTIE / 'Presentation_MedVision_Smart.pptx', TITRE)
    deck.pdf(SORTIE / 'Presentation_MedVision_Smart.pdf', TITRE)


if __name__ == '__main__':
    resultats = lire_csv(RESULTATS / 'comparaison_modeles.csv')
    rapport(resultats)
    presentation(resultats)
