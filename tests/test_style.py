"""Tests for dropout.style."""

import matplotlib.pyplot as plt

from dropout import style


def test_apply_sets_pdf_and_ps_fonttype_to_42():
    style.apply()

    assert plt.rcParams["pdf.fonttype"] == 42
    assert plt.rcParams["ps.fonttype"] == 42
