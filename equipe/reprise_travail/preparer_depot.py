"""Assemble et vérifie l'archive locale de remise du projet MedVision Smart."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / 'MedVision_Smart_SAI3_G3.zip'
DEEP = Path('deep-learning')
RESEARCH = DEEP / 'medvision_research'
REQUIRED = (
    'README.md',
    'SUIVI_AVANCEMENT.md',
    'deep-learning/MedVision_Etape1_SAI3_Complet.ipynb',
    'deep-learning/medvision_research/splits/partition_strict_v1.csv',
    'deep-learning/resultats/comparaison_modeles.csv',
    'deep-learning/resultats/export_ai_inference/preprocessing.json',
    'docs/02_livrables/Rapport_Etape1.pdf',
    'docs/02_livrables/rapport/Rapport_MedVision_Smart.pdf',
    'docs/02_livrables/article/MedVision_Article_IEEE.pdf',
    'docs/02_livrables/Presentation_MedVision_Smart.pdf',
    'docs/02_livrables/Presentation_MedVision_Smart.pptx',
    'jee/medvision-platform/docker-compose.yml',
    'jee/tests-rest/MedVision.postman_collection.json',
)
EXCLUDE = {
    '.git', '.ipynb_checkpoints', '.pytest_cache', '__pycache__', 'cache', 'dist',
    'node_modules', 'target', 'ultralytics_config', 'wheels', 'yolo_data',
}


def admissible(path):
    return (path.is_file() and not path.is_symlink() and not EXCLUDE.intersection(path.relative_to(ROOT).parts)
            and not path.name.startswith('.env') and path.suffix not in {'.err', '.lock', '.log', '.pyc', '.tsbuildinfo'})


def selection():
    for nom in ('README.md', 'SUIVI_AVANCEMENT.md', '.gitignore'):
        yield ROOT / nom
    for dossier in ('.github', 'docs', 'jee', 'equipe', DEEP / 'resultats'):
        yield from (f for f in (ROOT / dossier).rglob('*') if admissible(f))
    for f in (ROOT / DEEP).iterdir():
        if admissible(f) and (f.suffix in {'.py', '.txt', '.zip'} or f.name in {
            'MedVision_Etape1_SAI3.ipynb', 'MedVision_Etape1_SAI3_source.ipynb',
            'MedVision_Etape1_SAI3_Complet.ipynb', 'MedVision_Etape1_SAI3_version_depot.ipynb',
        }):
            yield f
    for f in (ROOT / RESEARCH).rglob('*'):
        rel = f.relative_to(ROOT / RESEARCH)
        donnees_audit = rel.parts[:2] == ('results', 'E0_data')
        if admissible(f) and (donnees_audit or not rel.parts[0].startswith('results')) and f.suffix != '.pt':
            yield f
    mesures = ROOT / RESEARCH / 'results_cpu'
    if (mesures / 'synthese.csv').is_file():
        yield mesures / 'synthese.csv'
    for meta in mesures.glob('*/seed*/meta.json'):
        if 'summary' not in json.loads(meta.read_text(encoding='utf-8')):
            continue
        yield from (f for f in meta.parent.iterdir() if admissible(f))
        poids_yolo = meta.parent / 'train' / 'weights' / 'best.pt'
        if poids_yolo.is_file():
            yield poids_yolo


def main():
    fichiers = sorted(set(selection()))
    noms = {f.relative_to(ROOT).as_posix() for f in fichiers}
    absents = set(REQUIRED) - noms
    if absents:
        raise SystemExit(f'Livrables manquants : {", ".join(sorted(absents))}')
    with TemporaryDirectory(dir=ROOT) as temporaire:
        candidat = Path(temporaire) / ARCHIVE.name
        with ZipFile(candidat, 'w', ZIP_DEFLATED, compresslevel=4) as zippe:
            for f in fichiers:
                zippe.write(f, f.relative_to(ROOT).as_posix())
            # Le Dockerfile accepte un dossier vide et télécharge alors les dépendances.
            zippe.writestr('jee/ai-inference/wheels/', '')
        with ZipFile(candidat) as zippe:
            invalide = zippe.testzip()
            if invalide is not None:
                raise SystemExit(f'Membre corrompu : {invalide}')
        candidat.replace(ARCHIVE)
    print(f'{ARCHIVE.name} : {len(fichiers)} fichiers, {ARCHIVE.stat().st_size / 1e6:.1f} Mo')


if __name__ == '__main__':
    main()
