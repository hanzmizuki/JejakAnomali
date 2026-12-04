"""'Give X, get back many times X' (my.money_multiplier): flagged; ordinary
loans, refunds, cashback and non-money counts are not."""
import pytest

from tools.evaluate import run_case

SCAMS = [
    "pinjam 100 nanti aku kasi 500",
    "Bank in RM50 sekarang, esok dapat RM300!",
    "Pinjam RM1k, minggu depan aku pulangkan 3k",
    "Bagi aku 200, lusa aku bagi balik 1000. Percayalah",
    "Invest 500 dapat 2,500 dalam seminggu.",
]
SAFE = [
    "pinjam 100, nanti aku bayar balik hujung bulan",
    "Pinjam RM100 nanti aku bayar RM110 ok",
    "Pinjam RM1,000 nanti bayar balik RM1,050.",
    "Top up RM50 dapat RM5 cashback",
    "Transfer RM200, nanti mak bagi RM200 balik",
    "Bayar RM50 dapat 2 tiket",
    "bagi 2 hari nanti aku bayar 500",
    "Bayar RM1,500 deposit, dapat kunci rumah dan RM1,500 balik bila pindah keluar",
    "Hantar 3 gambar dapat 50 markah",
    "bayar 10 dapat 100 point",
]


def _run(text):
    return run_case({"id": "t", "label": "safe", "category": "t", "text": text})


@pytest.mark.parametrize("text", SCAMS)
def test_multiplier_flagged(text):
    r = _run(text)
    assert r.level != "safe" and "my.money_multiplier" in r.rules


@pytest.mark.parametrize("text", SAFE)
def test_normal_money_talk_stays_safe(text):
    assert _run(text).level == "safe"
