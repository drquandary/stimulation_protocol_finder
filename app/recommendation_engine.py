"""
Recommendation engine for stimulation protocol selection.
Uses evidence-based matching and safety-filtered recommendations.
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
import pandas as pd

from .protocol import ProtocolResponse, ProtocolDetail, StimulationType
from .safety_checker import SafetyChecker

class EvidenceLevel(Enum):
    """Evidence quality levels."""
    A = "A"  # High quality evidence
    B = "B"  # Moderate quality evidence
    C = "C"  # Low quality evidence

@dataclass
class RecommendationCriteria:
    """Criteria for protocol recommendations."""
    target_region: Optional[str] = None
    clinical_condition: Optional[str] = None
    stimulation_type: Optional[StimulationType] = None
    max_intensity: Optional[float] = None
    age: Optional[int] = None
    contraindications: List[str] = None
    evidence_level: Optional[str] = None
    efficacy_threshold: float = 3.0  # Minimum efficacy rating (1-5)
    
    def __post_init__(self):
        if self.contraindications is None:
            self.contraindications = []

class ProtocolRecommendationEngine:
    """
    Intelligent protocol recommendation engine that combines:
    - Clinical condition matching
    - Target region similarity
    - Safety parameter filtering
    - Evidence-based ranking
    """
    
    def __init__(self):
        self.safety_checker = SafetyChecker()
        self.protocol_database = self._initialize_protocol_database()
        self.vectorizer = TfidfVectorizer(stop_words='english', max_features=100)
        self._build_similarity_matrices()
    
    def _initialize_protocol_database(self) -> List[Dict]:
        """Initialize comprehensive protocol database with real clinical protocols."""
        return [
            # TMS Protocols
            {
                "id": 1,
                "name": "High-frequency rTMS for Depression - Left DLPFC",
                "stimulation_type": "rTMS",
                "target_region": "Left Dorsolateral Prefrontal Cortex",
                "target_coordinates": {"x": -45, "y": 45, "z": 38},
                "intensity": 110, "intensity_unit": "%MST",
                "frequency": 10, "duration_per_session": 37.5,
                "number_of_sessions": 20, "inter_session_interval": 1,
                "pulses_per_burst": None, "total_pulses": 3000,
                "coil_type": "Figure-8", "clinical_condition": "Major Depressive Disorder",
                "efficacy_rating": 4.2, "evidence_level": "A",
                "indications": "Treatment-resistant depression, first-line depression therapy",
                "contraindications": ["metallic_implants_head", "cardiac_pacemaker", "pregnancy"]
            },
            {
                "id": 2,
                "name": "Low-frequency rTMS for Depression - Right DLPFC",
                "stimulation_type": "rTMS",
                "target_region": "Right Dorsolateral Prefrontal Cortex",
                "target_coordinates": {"x": 45, "y": 45, "z": 38},
                "intensity": 110, "intensity_unit": "%MST",
                "frequency": 1, "duration_per_session": 20,
                "number_of_sessions": 15, "inter_session_interval": 1,
                "total_pulses": 1200, "coil_type": "Figure-8",
                "clinical_condition": "Major Depressive Disorder",
                "efficacy_rating": 3.8, "evidence_level": "A",
                "indications": "Treatment-resistant depression, alternative to left-sided stimulation",
                "contraindications": ["metallic_implants_head", "cardiac_pacemaker", "pregnancy"]
            },
            {
                "id": 3,
                "name": "Theta Burst Stimulation for Depression",
                "stimulation_type": "TBS",
                "target_region": "Left Dorsolateral Prefrontal Cortex",
                "target_coordinates": {"x": -45, "y": 45, "z": 38},
                "intensity": 80, "intensity_unit": "%AMT",
                "frequency": 50, "duration_per_session": 3,
                "number_of_sessions": 20, "inter_session_interval": 1,
                "pulses_per_burst": 3, "inter_burst_interval": 0.2,
                "total_pulses": 600, "coil_type": "Figure-8",
                "clinical_condition": "Major Depressive Disorder",
                "efficacy_rating": 4.0, "evidence_level": "A",
                "indications": "Rapid treatment protocol, treatment-resistant depression",
                "contraindications": ["metallic_implants_head", "cardiac_pacemaker", "pregnancy"]
            },
            {
                "id": 4,
                "name": "rTMS for Auditory Hallucinations - Left TPJ",
                "stimulation_type": "rTMS",
                "target_region": "Left Temporoparietal Junction",
                "target_coordinates": {"x": -43, "y": -58, "z": 18},
                "intensity": 90, "intensity_unit": "%MST",
                "frequency": 1, "duration_per_session": 20,
                "number_of_sessions": 10, "inter_session_interval": 1,
                "total_pulses": 1200, "coil_type": "Figure-8",
                "clinical_condition": "Schizophrenia - Auditory Hallucinations",
                "efficacy_rating": 3.5, "evidence_level": "B",
                "indications": "Refractory auditory hallucinations in schizophrenia",
                "contraindications": ["metallic_implants_head", "cardiac_pacemaker", "pregnancy"]
            },
            # tDCS Protocols
            {
                "id": 5,
                "name": "Anodal tDCS for Depression - Left DLPFC",
                "stimulation_type": "tDCS",
                "target_region": "Left Dorsolateral Prefrontal Cortex",
                "target_coordinates": {"x": -45, "y": 45, "z": 38},
                "intensity": 2.0, "intensity_unit": "mA",
                "frequency": None, "duration_per_session": 20,
                "number_of_sessions": 12, "inter_session_interval": 1,
                "electrode_size": 35, "electrode_placement": "F3-F4",
                "current_density": 0.057, "clinical_condition": "Major Depressive Disorder",
                "efficacy_rating": 3.2, "evidence_level": "B",
                "indications": "Mild to moderate depression, adjunctive treatment",
                "contraindications": ["skin_conditions", "metallic_implants_head"]
            },
            {
                "id": 6,
                "name": "Cathodal tDCS for Chronic Pain - M1",
                "stimulation_type": "tDCS",
                "target_region": "Primary Motor Cortex",
                "target_coordinates": {"x": -37, "y": -21, "z": 58},
                "intensity": 2.0, "intensity_unit": "mA",
                "frequency": None, "duration_per_session": 20,
                "number_of_sessions": 10, "inter_session_interval": 1,
                "electrode_size": 25, "electrode_placement": "C3-C4",
                "current_density": 0.08, "clinical_condition": "Chronic Pain",
                "efficacy_rating": 3.0, "evidence_level": "C",
                "indications": "Neuropathic pain, fibromyalgia",
                "contraindications": ["skin_conditions", "metallic_implants_head"]
            },
            {
                "id": 7,
                "name": "Bilateral tDCS for Working Memory Enhancement",
                "stimulation_type": "tDCS",
                "target_region": "Bilateral Dorsolateral Prefrontal Cortex",
                "target_coordinates": {"x": 0, "y": 45, "z": 38},
                "intensity": 1.5, "intensity_unit": "mA",
                "frequency": None, "duration_per_session": 15,
                "number_of_sessions": 5, "inter_session_interval": 2,
                "electrode_size": 35, "electrode_placement": "F3-F4",
                "current_density": 0.043, "clinical_condition": "Cognitive Enhancement",
                "efficacy_rating": 2.8, "evidence_level": "C",
                "indications": "Working memory deficits, cognitive training",
                "contraindications": ["skin_conditions", "metallic_implants_head"]
            },
            # Specialized TMS Protocols
            {
                "id": 8,
                "name": "Deep TMS for OCD - Anterior Cingulate",
                "stimulation_type": "dTMS",
                "target_region": "Anterior Cingulate Cortex",
                "target_coordinates": {"x": 0, "y": 32, "z": 20},
                "intensity": 100, "intensity_unit": "%MST",
                "frequency": 20, "duration_per_session": 20,
                "number_of_sessions": 20, "inter_session_interval": 1,
                "total_pulses": 2000, "coil_type": "H7-coil",
                "clinical_condition": "Obsessive-Compulsive Disorder",
                "efficacy_rating": 4.1, "evidence_level": "A",
                "indications": "Treatment-resistant OCD",
                "contraindications": ["metallic_implants_head", "cardiac_pacemaker", "pregnancy"]
            },
            {
                "id": 9,
                "name": "rTMS for PTSD - Right DLPFC",
                "stimulation_type": "rTMS",
                "target_region": "Right Dorsolateral Prefrontal Cortex",
                "target_coordinates": {"x": 45, "y": 45, "z": 38},
                "intensity": 110, "intensity_unit": "%MST",
                "frequency": 1, "duration_per_session": 20,
                "number_of_sessions": 15, "inter_session_interval": 1,
                "total_pulses": 1200, "coil_type": "Figure-8",
                "clinical_condition": "Post-Traumatic Stress Disorder",
                "efficacy_rating": 3.6, "evidence_level": "B",
                "indications": "PTSD with predominant hyperarousal symptoms",
                "contraindications": ["metallic_implants_head", "cardiac_pacemaker", "pregnancy"]
            },
            {
                "id": 10,
                "name": "rTMS for Stroke Rehabilitation - M1",
                "stimulation_type": "rTMS",
                "target_region": "Primary Motor Cortex",
                "target_coordinates": {"x": -37, "y": -21, "z": 58},
                "intensity": 90, "intensity_unit": "%MST",
                "frequency": 10, "duration_per_session": 20,
                "number_of_sessions": 10, "inter_session_interval": 1,
                "total_pulses": 2000, "coil_type": "Figure-8",
                "clinical_condition": "Stroke Rehabilitation",
                "efficacy_rating": 3.3, "evidence_level": "B",
                "indications": "Motor recovery after stroke",
                "contraindications": ["metallic_implants_head", "cardiac_pacemaker", "pregnancy"]
            }
        ]
    
    def _build_similarity_matrices(self):
        """Build similarity matrices for recommendation matching."""
        # Extract text features for similarity calculation
        conditions = [p.get("clinical_condition", "") for p in self.protocol_database]
        regions = [p.get("target_region", "") for p in self.protocol_database]
        indications = [p.get("indications", "") for p in self.protocol_database]
        
        # Combine text features
        combined_text = [f"{c} {r} {i}" for c, r, i in zip(conditions, regions, indications)]
        
        # Build TF-IDF matrix
        if combined_text:
            self.text_features = self.vectorizer.fit_transform(combined_text)
    
    def _calculate_protocol_score(self, protocol: Dict, criteria: RecommendationCriteria) -> float:
        """Calculate recommendation score for a protocol based on criteria."""
        score = 0.0
        max_score = 0.0
        
        # Clinical condition match (weight: 30%)
        max_score += 30
        if criteria.clinical_condition and protocol.get("clinical_condition"):
            condition_match = self._text_similarity(
                criteria.clinical_condition, 
                protocol["clinical_condition"]
            )
            score += condition_match * 30
        
        # Target region match (weight: 25%)
        max_score += 25
        if criteria.target_region and protocol.get("target_region"):
            region_match = self._text_similarity(
                criteria.target_region, 
                protocol["target_region"]
            )
            score += region_match * 25
        
        # Stimulation type match (weight: 15%)
        max_score += 15
        if criteria.stimulation_type and protocol.get("stimulation_type"):
            if criteria.stimulation_type.value == protocol["stimulation_type"]:
                score += 15
        
        # Evidence level bonus (weight: 15%)
        max_score += 15
        evidence_scores = {"A": 15, "B": 10, "C": 5}
        score += evidence_scores.get(protocol.get("evidence_level", "C"), 0)
        
        # Efficacy rating (weight: 10%)
        max_score += 10
        efficacy = protocol.get("efficacy_rating", 0)
        if efficacy >= criteria.efficacy_threshold:
            score += (efficacy / 5.0) * 10
        
        # Safety considerations (weight: 5%)
        max_score += 5
        safety_score = self._calculate_safety_score(protocol, criteria)
        score += safety_score * 5
        
        return (score / max_score) * 100 if max_score > 0 else 0
    
    def _text_similarity(self, text1: str, text2: str) -> float:
        """Calculate text similarity using simple token matching."""
        tokens1 = set(text1.lower().split())
        tokens2 = set(text2.lower().split())
        
        if not tokens1 or not tokens2:
            return 0.0
        
        intersection = tokens1.intersection(tokens2)
        union = tokens1.union(tokens2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def _calculate_safety_score(self, protocol: Dict, criteria: RecommendationCriteria) -> float:
        """Calculate safety score for protocol."""
        protocol_params = {
            "stimulation_type": protocol.get("stimulation_type", ""),
            "intensity": protocol.get("intensity", 0),
            "intensity_unit": protocol.get("intensity_unit", ""),
            "frequency": protocol.get("frequency"),
            "duration_per_session": protocol.get("duration_per_session", 0),
            "age": criteria.age,
            "contraindications": criteria.contraindications
        }
        
        warnings = self.safety_checker.comprehensive_safety_check(protocol_params)
        
        # Score based on warning severity
        critical_warnings = len([w for w in warnings if w.severity == "critical"])
        warning_warnings = len([w for w in warnings if w.severity == "warning"])
        caution_warnings = len([w for w in warnings if w.severity == "caution"])
        
        if critical_warnings > 0:
            return 0.0  # Unsafe protocol
        elif warning_warnings > 2:
            return 0.3  # High risk
        elif warning_warnings > 0:
            return 0.6  # Moderate risk
        elif caution_warnings > 2:
            return 0.8  # Low risk
        else:
            return 1.0  # Safe
    
    def recommend_protocols(self, criteria: RecommendationCriteria, 
                          max_recommendations: int = 5) -> List[ProtocolResponse]:
        """Generate protocol recommendations based on criteria."""
        scored_protocols = []
        
        for protocol in self.protocol_database:
            score = self._calculate_protocol_score(protocol, criteria)
            
            # Only include protocols with minimum score and safety
            if score > 20:  # Minimum relevance threshold
                safety_score = self._calculate_safety_score(protocol, criteria)
                if safety_score > 0:  # Must pass basic safety check
                    scored_protocols.append((protocol, score))
        
        # Sort by score descending
        scored_protocols.sort(key=lambda x: x[1], reverse=True)
        
        # Convert to response format
        recommendations = []
        for protocol, score in scored_protocols[:max_recommendations]:
            # Generate safety warnings
            protocol_params = {
                "stimulation_type": protocol.get("stimulation_type", ""),
                "intensity": protocol.get("intensity", 0),
                "intensity_unit": protocol.get("intensity_unit", ""),
                "frequency": protocol.get("frequency"),
                "duration_per_session": protocol.get("duration_per_session", 0),
                "age": criteria.age,
                "contraindications": criteria.contraindications
            }
            
            safety_warnings = self.safety_checker.comprehensive_safety_check(protocol_params)
            contraindication_names = protocol.get("contraindications", [])
            
            recommendation = ProtocolResponse(
                id=protocol["id"],
                name=protocol["name"],
                stimulation_type=protocol["stimulation_type"],
                target_region=protocol["target_region"],
                intensity=protocol["intensity"],
                intensity_unit=protocol["intensity_unit"],
                frequency=protocol.get("frequency"),
                duration_per_session=protocol["duration_per_session"],
                number_of_sessions=protocol["number_of_sessions"],
                clinical_condition=protocol.get("clinical_condition"),
                efficacy_rating=protocol.get("efficacy_rating"),
                evidence_level=protocol.get("evidence_level"),
                safety_warnings=safety_warnings,
                contraindications=contraindication_names
            )
            
            recommendations.append(recommendation)
        
        return recommendations
    
    def get_protocol_details(self, protocol_id: int) -> Optional[ProtocolDetail]:
        """Get detailed information for a specific protocol."""
        protocol = next((p for p in self.protocol_database if p["id"] == protocol_id), None)
        if not protocol:
            return None
        
        # Convert to detailed response
        target_coords = protocol.get("target_coordinates")
        references = []  # Would be populated from database in real implementation
        
        detail = ProtocolDetail(
            id=protocol["id"],
            name=protocol["name"],
            stimulation_type=protocol["stimulation_type"],
            target_region=protocol["target_region"],
            intensity=protocol["intensity"],
            intensity_unit=protocol["intensity_unit"],
            frequency=protocol.get("frequency"),
            duration_per_session=protocol["duration_per_session"],
            number_of_sessions=protocol["number_of_sessions"],
            clinical_condition=protocol.get("clinical_condition"),
            efficacy_rating=protocol.get("efficacy_rating"),
            evidence_level=protocol.get("evidence_level"),
            target_coordinates=target_coords,
            anatomical_description=protocol.get("anatomical_description"),
            inter_session_interval=protocol.get("inter_session_interval"),
            pulses_per_burst=protocol.get("pulses_per_burst"),
            inter_burst_interval=protocol.get("inter_burst_interval"),
            total_pulses=protocol.get("total_pulses"),
            coil_type=protocol.get("coil_type"),
            electrode_size=protocol.get("electrode_size"),
            electrode_placement=protocol.get("electrode_placement"),
            current_density=protocol.get("current_density"),
            indications=protocol.get("indications"),
            contraindications=protocol.get("contraindications", []),
            references=references
        )
        
        return detail
    
    def search_protocols_by_region(self, target_region: str) -> List[str]:
        """Search protocols by target brain region."""
        matching_regions = []
        for protocol in self.protocol_database:
            region = protocol.get("target_region", "")
            if target_region.lower() in region.lower():
                matching_regions.append(region)
        
        return list(set(matching_regions))  # Remove duplicates
    
    def search_protocols_by_condition(self, condition: str) -> List[str]:
        """Search protocols by clinical condition."""
        matching_conditions = []
        for protocol in self.protocol_database:
            clinical_condition = protocol.get("clinical_condition", "")
            if condition.lower() in clinical_condition.lower():
                matching_conditions.append(clinical_condition)
        
        return list(set(matching_conditions))  # Remove duplicates