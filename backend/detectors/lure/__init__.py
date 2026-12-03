"""Lure detectors registry — add a class here to activate it."""
from backend.detectors.lure.links import LinkDetector
from backend.detectors.lure.malaysia_pack import MalaysiaPackDetector
from backend.detectors.lure.manipulation import ManipulationDetector
from backend.detectors.lure.spoofing import SpoofingDetector

LURE_DETECTORS = [
    SpoofingDetector,
    ManipulationDetector,
    LinkDetector,
    MalaysiaPackDetector,
]
