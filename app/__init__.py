"""
Stimulation Protocol Finder - Brain stimulation protocol database and safety checker.

This module provides comprehensive tools for:
- Brain stimulation protocol recommendations
- Safety parameter validation and contraindication screening
- Evidence-based protocol selection and ranking
- Clinical guideline compliance checking

For clinical use only under appropriate medical supervision.
"""

__version__ = "1.0.0"
__author__ = "brainSTIM Safety Protocol Team"

from .main import app
from .protocol import (
    StimulationType,
    ProtocolRequest,
    ProtocolResponse,
    ProtocolDetail,
    SafetyWarning
)
from .safety_checker import SafetyChecker, SafetyLevel
from .recommendation_engine import ProtocolRecommendationEngine, RecommendationCriteria

__all__ = [
    "app",
    "StimulationType",
    "ProtocolRequest", 
    "ProtocolResponse",
    "ProtocolDetail",
    "SafetyWarning",
    "SafetyChecker",
    "SafetyLevel",
    "ProtocolRecommendationEngine",
    "RecommendationCriteria"
]