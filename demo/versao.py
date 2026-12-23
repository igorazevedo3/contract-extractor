"""Diz se o código na memória ainda é o que está no disco."""

from pathlib import Path

DEMO = Path(__file__).resolve().parent


def _carimbo():
    return {str(a): a.stat().st_mtime_ns for pasta in (DEMO, DEMO.parent / 'extrator') for a in pasta.glob('*.py')}


_AO_CARREGAR = _carimbo()


def em_dia():
    return _carimbo() == _AO_CARREGAR
