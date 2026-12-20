"""Zufallsquelle: SplitMix64 gleich der Vorlage (Testvektoren), die Feldversion gleich der Einzelversion, Logarithmus plattformfest (exact_log)."""

import math
from pathlib import Path

import numpy as np
import pytest

import mfv_ereignis as E
from mfv_rng import SplitMix64, exact_cos, exact_log


def test_vorlage_testvektoren():
    g = SplitMix64(0)
    assert [g.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]
    g = SplitMix64(42)
    assert g.random().hex() == "0x1.7bae644c5fd6dp-1" and g.random().hex() == "0x1.477f199d93378p-3"
    assert exact_log(2.0) == 0.6931471805599453 and exact_cos(1.0) == 0.5403023058681398


def test_kopie_der_vorlage_im_website_repo_ist_gleich():
    vorlage = Path(__file__).resolve().parents[2] / "sebastianhanisch-website" / "tools" / "templates" / "rng_splitmix64_exact.py"
    if not vorlage.exists():
        pytest.skip("Vorlage nicht erreichbar (nur das Demo-Repo ist ausgecheckt)")
    assert (Path(__file__).resolve().parent.parent / "mfv_rng.py").read_bytes() == vorlage.read_bytes()


def test_feldversion_ist_bitgleich_der_einzelversion():
    """gleichverteilt(seed, zähler) mit den Zählern 1, 2, 3, … gibt dieselben Zahlen wie SplitMix64(seed).random() nacheinander."""
    for seed in (0, 42, 2026, 999999, 20261220):
        feld = E.gleichverteilt(seed, np.arange(1, 2001, dtype=np.uint64))
        g = SplitMix64(seed)
        assert feld.tolist() == [g.random() for _ in range(2000)]
    u = E.gleichverteilt(5, np.arange(1, 100000, dtype=np.uint64))
    assert u.min() >= 0.0 and u.max() < 1.0 and abs(u.mean() - 0.5) < 0.005


def test_laeufe_bekommen_getrennte_zaehlerbereiche():
    a = E.gleichverteilt(3, np.array([0 * E.STRIDE + 1, 1 * E.STRIDE + 1], dtype=np.uint64))
    assert a[0] != a[1]
    assert E.STRIDE >= 2 * 100000     # reicht für 2·N Ereignisse bei N = 10^5


def test_kern_ohne_numpy_default_rng_und_ohne_np_log():
    """Im Kern (alle mfv_*.py außer dem Gerüst der App) steht weder default_rng noch np.log noch math.log in einer fehlerverstärkenden Kette."""
    ort = Path(__file__).resolve().parent.parent
    for datei in ort.glob("mfv_*.py"):
        text = datei.read_text(encoding="utf-8")
        assert "default_rng" not in text and "np.random" not in text and "np.log" not in text, datei.name
        assert "math.log" not in text or datei.name == "mfv_rng.py", datei.name
    assert math.isfinite(exact_log(0.5))
