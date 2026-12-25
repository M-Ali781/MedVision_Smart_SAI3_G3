"""La reprise CPU doit reproduire l'entraînement et les meilleures pondérations."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mvr import train as T  # noqa: E402


def test_resumed_training_matches_uninterrupted_run():
    size = 16
    images = np.random.default_rng(12).integers(0, 256, (8, size, size), dtype=np.uint8)
    masks = np.zeros_like(images, dtype=bool)
    masks[:, 3:10, 4:11] = True
    regions = np.ones_like(masks)
    splits = {'train': np.arange(4), 'val': np.arange(4, 6), 'test': np.arange(6, 8)}
    busi = SimpleNamespace(idx=splits.__getitem__, has_lesion=np.ones(8, dtype=bool))
    config = dict(arch='unet', base=2, depth=3, size=size, batch=2, epochs=3, patience=10, loss='bce_dice')

    stop_after_epoch = False

    def report(line):
        nonlocal stop_after_epoch
        stop_after_epoch = line.lstrip().startswith('ep')

    def limited(_deadline):
        if stop_after_epoch:
            raise T.TrainingPaused

    threads = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        with TemporaryDirectory() as root, patch.object(T.D, 'load_busi', return_value=busi), \
                patch.object(T.D, 'prepare', return_value=(images, masks, regions, None)), \
                patch.object(T, 'measure_latency', return_value={}), patch.object(T, 'evaluate_run'):
            root = Path(root)
            reference = root / 'uninterrupted'
            resumed = root / 'resumed'
            T.train_one(config, 42, reference, 'cpu', log=lambda _: None)
            with patch.object(T, '_check_deadline', side_effect=limited):
                try:
                    T.train_one(config, 42, resumed, 'cpu', log=report, resume=True)
                except T.TrainingPaused:
                    pass
                else:
                    raise AssertionError('La pause de la séance aurait dû interrompre le deuxième début d’époque')

            checkpoint = resumed / T.CHECKPOINT_NAME
            assert checkpoint.is_file()
            assert not (resumed / 'meta.json').exists()
            try:
                T.train_one(config, 43, resumed, 'cpu', log=lambda _: None, resume=True)
            except ValueError as exc:
                assert 'graine' in str(exc)
            else:
                raise AssertionError('Une autre graine ne doit pas pouvoir lire le checkpoint')

            T.train_one(config, 42, resumed, 'cpu', log=lambda _: None, resume=True)
            pd.testing.assert_frame_equal(pd.read_csv(reference / 'history.csv'), pd.read_csv(resumed / 'history.csv'))
            actual = torch.load(resumed / 'best_weights.pt', weights_only=True)
            expected = torch.load(reference / 'best_weights.pt', weights_only=True)
            assert actual.keys() == expected.keys()
            assert all(torch.equal(actual[k], expected[k]) for k in expected)
            assert not checkpoint.exists()
    finally:
        torch.set_num_threads(threads)


if __name__ == '__main__':
    test_resumed_training_matches_uninterrupted_run()
    print('OK test_resumed_training_matches_uninterrupted_run')
