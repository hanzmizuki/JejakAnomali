"""Log detectors: brute_force, privilege, travel, rare."""
from backend.detectors.logs.brute_force import BruteForceDetector
from backend.detectors.logs.privilege import PrivilegeDetector
from backend.detectors.logs.rare import RareEventDetector
from backend.detectors.logs.travel import TravelDetector

LOG_DETECTORS = [BruteForceDetector, PrivilegeDetector, TravelDetector, RareEventDetector]
