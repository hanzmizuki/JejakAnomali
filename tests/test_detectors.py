"""Detector unit tests — one behaviour per test."""
from __future__ import annotations

from backend.detectors.lure import LURE_DETECTORS
from backend.detectors.lure.links import LinkDetector
from backend.detectors.lure.spoofing import SpoofingDetector
from backend.detectors.lure.malaysia_pack import MalaysiaPackDetector


def run_all(text, urls=None):
    findings = []
    for d in LURE_DETECTORS:
        findings.extend(d().run(text, urls=urls))
    return findings


def rules(text, urls=None):
    return {f.rule for f in run_all(text, urls)}


# ---- spoofing ----
def test_typosquat_detected():
    r = rules("Login at http://paypa1-secure.tk/verify now")
    assert "spoofing.typosquat" in r or "spoofing.brand_embedded" in r


def test_brand_embedded_detected():
    r = rules("Sahkan di http://maybank2u-secure.top/verify")
    assert "spoofing.brand_embedded" in r


def test_exact_brand_not_flagged():
    r = rules("Visit https://www.maybank2u.com.my for balance")
    assert "spoofing.typosquat" not in r
    assert "spoofing.brand_embedded" not in r


def test_punycode_detected():
    r = rules("From: service@xn--pypal-4ve.com — click to confirm")
    assert "spoofing.punycode" in r


def test_freemail_impersonation():
    r = rules("Maybank Support <maybank.support@gmail.com> sent this")
    assert "spoofing.freemail_impersonation" in r


# ---- links ----
def test_ip_literal():
    r = rules("Click http://185.23.41.99/login to fix it")
    assert "links.ip_literal" in r


def test_shortener():
    r = rules("See http://bit.ly/3xYz12 for details")
    assert "links.shortener" in r


def test_bad_tld():
    r = rules("Verify at https://secure-login.top now")
    assert "links.tld_suspicious" in r


def test_link_text_mismatch():
    text = "Click [paypal.com login](http://evil.example.net/x) to continue"
    r = rules(text)
    assert "links.text_mismatch" in r


def test_clean_link_not_flagged():
    r = rules("Read the docs at https://docs.python.org/3/library/csv.html")
    assert "links.ip_literal" not in r
    assert "links.shortener" not in r
    assert "links.tld_suspicious" not in r


# ---- malaysia pack ----
def test_apk_over_chat():
    r = rules("WhatsApp update: install http://cdn.example.top/wa.apk now")
    assert "my.apk_file" in r


def test_parcel_payment():
    r = rules("PosLaju: pakej tertahan, bayar cukai import RM3.50 di link")
    assert "my.parcel_payment" in r


# ---- manipulation ----
def test_ms_keyword():
    r = rules("Akaun anda akan disekat dalam 24 jam")
    assert "manipulation.urgency" in r


def test_en_keyword():
    r = rules("You have won a prize! Confirm your password to claim it.")
    assert "manipulation.reward" in r
    assert "manipulation.credential" in r


def test_case_insensitive_and_offsets():
    f = [x for x in run_all("SEGERA SEGERA hubungi kami") if x.rule == "manipulation.urgency"]
    assert len(f) == 2
    assert f[0].offset != f[1].offset
    assert f[0].snippet.lower() == "segera"


def test_no_findings_on_benign():
    assert rules("Jom makan tengah hari esok di tempat biasa?") == set()
