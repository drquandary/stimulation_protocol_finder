"""
Safety checker module for stimulation protocol validation.
Implements comprehensive safety parameter checking and contraindication screening.
"""

from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import numpy as np
from .protocol import SafetyWarning, StimulationType

class SafetyLevel(Enum):
    """Safety warning levels."""
    CRITICAL = "critical"
    WARNING = "warning"
    CAUTION = "caution"
    INFO = "info"

@dataclass
class SafetyLimit:
    """Safety limit definition."""
    parameter: str
    min_value: Optional[float]
    max_value: Optional[float]
    unit: str
    population: str = "adult"

class SafetyChecker:
    """
    Comprehensive safety checker for brain stimulation protocols.
    Validates parameters against established safety guidelines.
    """
    
    def __init__(self):
        self.safety_limits = self._initialize_safety_limits()
        self.contraindications = self._initialize_contraindications()
        
    def _initialize_safety_limits(self) -> Dict[str, Dict[str, SafetyLimit]]:
        """Initialize safety limits for different stimulation types."""
        return {
            "TMS": {
                "intensity": SafetyLimit("intensity", 0, 100, "%MST"),
                "frequency": SafetyLimit("frequency", 0.1, 50, "Hz"),
                "duration": SafetyLimit("duration", 1, 60, "min"),
                "sessions": SafetyLimit("sessions", 1, 20, "count"),
                "pulses_per_session": SafetyLimit("pulses_per_session", 10, 3000, "count"),
                "inter_train_interval": SafetyLimit("inter_train_interval", 2, 60, "s"),
            },
            "rTMS": {
                "intensity": SafetyLimit("intensity", 80, 120, "%MST"),
                "frequency": SafetyLimit("frequency", 0.1, 20, "Hz"),
                "duration": SafetyLimit("duration", 5, 40, "min"),
                "sessions": SafetyLimit("sessions", 1, 30, "count"),
                "pulses_per_session": SafetyLimit("pulses_per_session", 600, 3000, "count"),
            },
            "tDCS": {
                "intensity": SafetyLimit("intensity", 0.5, 2.0, "mA"),
                "duration": SafetyLimit("duration", 10, 30, "min"),
                "current_density": SafetyLimit("current_density", 0.028, 0.08, "mA/cm²"),
                "electrode_size": SafetyLimit("electrode_size", 25, 50, "cm²"),
                "sessions": SafetyLimit("sessions", 1, 20, "count"),
            },
            "tACS": {
                "intensity": SafetyLimit("intensity", 0.5, 2.0, "mA"),
                "frequency": SafetyLimit("frequency", 0.1, 100, "Hz"),
                "duration": SafetyLimit("duration", 10, 30, "min"),
                "sessions": SafetyLimit("sessions", 1, 15, "count"),
            }
        }
    
    def _initialize_contraindications(self) -> Dict[str, List[Dict[str, str]]]:
        """Initialize contraindications database."""
        return {
            "absolute": [
                {"name": "metallic_implants_head", "description": "Metallic implants in head/neck"},
                {"name": "cardiac_pacemaker", "description": "Cardiac pacemaker"},
                {"name": "cochlear_implant", "description": "Cochlear implant"},
                {"name": "deep_brain_stimulator", "description": "Deep brain stimulator"},
                {"name": "pregnancy", "description": "Pregnancy"},
                {"name": "skull_defect", "description": "Skull defect or craniotomy"},
            ],
            "relative": [
                {"name": "epilepsy", "description": "History of epilepsy or seizures"},
                {"name": "medications_seizure_threshold", "description": "Medications lowering seizure threshold"},
                {"name": "substance_abuse", "description": "Recent substance abuse"},
                {"name": "severe_heart_disease", "description": "Severe cardiovascular disease"},
                {"name": "recent_head_injury", "description": "Recent head injury"},
                {"name": "sleep_deprivation", "description": "Severe sleep deprivation"},
            ],
            "caution": [
                {"name": "medication_changes", "description": "Recent medication changes"},
                {"name": "headache_disorders", "description": "Migraine or headache disorders"},
                {"name": "skin_conditions", "description": "Skin conditions at electrode sites"},
                {"name": "elderly", "description": "Age > 65 years"},
                {"name": "pediatric", "description": "Age < 18 years"},
            ]
        }
    
    def check_intensity_safety(self, stimulation_type: str, intensity: float, 
                             intensity_unit: str) -> List[SafetyWarning]:
        """Check intensity parameters for safety violations."""
        warnings = []
        
        if stimulation_type not in self.safety_limits:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.WARNING.value,
                message=f"Unknown stimulation type: {stimulation_type}",
                parameter="stimulation_type"
            ))
            return warnings
        
        limits = self.safety_limits[stimulation_type].get("intensity")
        if not limits:
            return warnings
        
        # Check unit compatibility
        if intensity_unit != limits.unit:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.CAUTION.value,
                message=f"Unit mismatch: expected {limits.unit}, got {intensity_unit}",
                parameter="intensity_unit"
            ))
        
        # Check intensity limits
        if limits.min_value and intensity < limits.min_value:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.WARNING.value,
                message=f"Intensity {intensity} {intensity_unit} below minimum safe value {limits.min_value} {limits.unit}",
                parameter="intensity"
            ))
        
        if limits.max_value and intensity > limits.max_value:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.CRITICAL.value,
                message=f"Intensity {intensity} {intensity_unit} exceeds maximum safe value {limits.max_value} {limits.unit}",
                parameter="intensity"
            ))
        
        return warnings
    
    def check_frequency_safety(self, stimulation_type: str, frequency: float) -> List[SafetyWarning]:
        """Check frequency parameters for safety violations."""
        warnings = []
        
        if stimulation_type not in self.safety_limits:
            return warnings
        
        limits = self.safety_limits[stimulation_type].get("frequency")
        if not limits:
            return warnings
        
        if limits.min_value and frequency < limits.min_value:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.WARNING.value,
                message=f"Frequency {frequency} Hz below minimum safe value {limits.min_value} Hz",
                parameter="frequency"
            ))
        
        if limits.max_value and frequency > limits.max_value:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.CRITICAL.value,
                message=f"Frequency {frequency} Hz exceeds maximum safe value {limits.max_value} Hz",
                parameter="frequency"
            ))
        
        # Special frequency-specific warnings
        if stimulation_type == "rTMS" and frequency > 10:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.CAUTION.value,
                message="High-frequency rTMS (>10 Hz) requires careful monitoring",
                parameter="frequency"
            ))
        
        return warnings
    
    def check_duration_safety(self, stimulation_type: str, duration: float) -> List[SafetyWarning]:
        """Check duration parameters for safety violations."""
        warnings = []
        
        if stimulation_type not in self.safety_limits:
            return warnings
        
        limits = self.safety_limits[stimulation_type].get("duration")
        if not limits:
            return warnings
        
        if limits.min_value and duration < limits.min_value:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.INFO.value,
                message=f"Duration {duration} min below typical minimum {limits.min_value} min",
                parameter="duration"
            ))
        
        if limits.max_value and duration > limits.max_value:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.CRITICAL.value,
                message=f"Duration {duration} min exceeds maximum safe value {limits.max_value} min",
                parameter="duration"
            ))
        
        return warnings
    
    def check_age_safety(self, age: int, stimulation_type: str) -> List[SafetyWarning]:
        """Check age-related safety considerations."""
        warnings = []
        
        if age < 18:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.CAUTION.value,
                message="Pediatric population requires special considerations and reduced parameters",
                parameter="age"
            ))
        
        if age > 65:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.CAUTION.value,
                message="Elderly population may require reduced intensity and careful monitoring",
                parameter="age"
            ))
        
        if age > 80:
            warnings.append(SafetyWarning(
                severity=SafetyLevel.WARNING.value,
                message="Very elderly population requires careful risk-benefit assessment",
                parameter="age"
            ))
        
        return warnings
    
    def check_contraindications(self, contraindications: List[str]) -> List[SafetyWarning]:
        """Check for contraindications."""
        warnings = []
        
        for contraindication in contraindications:
            # Check absolute contraindications
            for abs_contra in self.contraindications["absolute"]:
                if contraindication.lower() in abs_contra["name"].lower():
                    warnings.append(SafetyWarning(
                        severity=SafetyLevel.CRITICAL.value,
                        message=f"Absolute contraindication: {abs_contra['description']}",
                        parameter="contraindications"
                    ))
            
            # Check relative contraindications
            for rel_contra in self.contraindications["relative"]:
                if contraindication.lower() in rel_contra["name"].lower():
                    warnings.append(SafetyWarning(
                        severity=SafetyLevel.WARNING.value,
                        message=f"Relative contraindication: {rel_contra['description']} - requires careful evaluation",
                        parameter="contraindications"
                    ))
            
            # Check caution items
            for caution in self.contraindications["caution"]:
                if contraindication.lower() in caution["name"].lower():
                    warnings.append(SafetyWarning(
                        severity=SafetyLevel.CAUTION.value,
                        message=f"Caution: {caution['description']} - monitor closely",
                        parameter="contraindications"
                    ))
        
        return warnings
    
    def calculate_safety_margin(self, stimulation_type: str, intensity: float, 
                              frequency: Optional[float] = None) -> float:
        """Calculate safety margin as percentage of maximum safe parameters."""
        if stimulation_type not in self.safety_limits:
            return 0.0
        
        intensity_limits = self.safety_limits[stimulation_type].get("intensity")
        if not intensity_limits or not intensity_limits.max_value:
            return 0.0
        
        intensity_margin = (intensity_limits.max_value - intensity) / intensity_limits.max_value
        
        if frequency and self.safety_limits[stimulation_type].get("frequency"):
            freq_limits = self.safety_limits[stimulation_type]["frequency"]
            if freq_limits.max_value:
                freq_margin = (freq_limits.max_value - frequency) / freq_limits.max_value
                return min(intensity_margin, freq_margin) * 100
        
        return intensity_margin * 100
    
    def comprehensive_safety_check(self, protocol_params: Dict) -> List[SafetyWarning]:
        """Perform comprehensive safety check on protocol parameters."""
        all_warnings = []
        
        stimulation_type = protocol_params.get("stimulation_type", "")
        intensity = protocol_params.get("intensity", 0)
        intensity_unit = protocol_params.get("intensity_unit", "")
        frequency = protocol_params.get("frequency")
        duration = protocol_params.get("duration_per_session", 0)
        age = protocol_params.get("age")
        contraindications = protocol_params.get("contraindications", [])
        
        # Check all parameters
        all_warnings.extend(self.check_intensity_safety(stimulation_type, intensity, intensity_unit))
        
        if frequency:
            all_warnings.extend(self.check_frequency_safety(stimulation_type, frequency))
        
        all_warnings.extend(self.check_duration_safety(stimulation_type, duration))
        
        if age:
            all_warnings.extend(self.check_age_safety(age, stimulation_type))
        
        if contraindications:
            all_warnings.extend(self.check_contraindications(contraindications))
        
        # Calculate overall safety margin
        safety_margin = self.calculate_safety_margin(stimulation_type, intensity, frequency)
        if safety_margin < 20:
            all_warnings.append(SafetyWarning(
                severity=SafetyLevel.WARNING.value,
                message=f"Low safety margin: {safety_margin:.1f}% - consider parameter reduction",
                parameter="safety_margin"
            ))
        
        return all_warnings