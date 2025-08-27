from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import logging

from .protocol import ProtocolRequest, ProtocolResponse, ProtocolDetail, StimulationType
from .recommendation_engine import ProtocolRecommendationEngine, RecommendationCriteria
from .safety_checker import SafetyChecker

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

# Initialize engines
recommendation_engine = ProtocolRecommendationEngine()
safety_checker = SafetyChecker()

class SafetyCheckRequest(BaseModel):
    """Request model for safety parameter checking."""
    stimulation_type: str = Field(..., description="Type of stimulation (TMS, rTMS, tDCS, etc.)")
    intensity: float = Field(..., description="Stimulation intensity")
    intensity_unit: str = Field(..., description="Unit of intensity (%MST, mA, etc.)")
    frequency: Optional[float] = Field(None, description="Frequency in Hz")
    duration_per_session: float = Field(..., description="Session duration in minutes")
    age: Optional[int] = Field(None, description="Patient age")
    contraindications: List[str] = Field(default_factory=list, description="List of contraindications")

class ProtocolSearchRequest(BaseModel):
    """Request model for protocol search and recommendations."""
    target_region: Optional[str] = Field(None, description="Target brain region")
    clinical_condition: Optional[str] = Field(None, description="Clinical condition or disorder")
    stimulation_type: Optional[StimulationType] = Field(None, description="Preferred stimulation type")
    max_intensity: Optional[float] = Field(None, description="Maximum acceptable intensity")
    age: Optional[int] = Field(None, description="Patient age")
    contraindications: List[str] = Field(default_factory=list, description="Patient contraindications")
    evidence_level: Optional[str] = Field(None, description="Minimum evidence level (A, B, C)")
    efficacy_threshold: float = Field(3.0, description="Minimum efficacy rating (1-5)")
    max_results: int = Field(5, description="Maximum number of recommendations")

@router.get('/health')
async def health():
    """Health check endpoint."""
    return {'status': 'ok', 'service': 'Stimulation Protocol Finder'}

@router.post('/safety-check', response_model=Dict[str, Any])
async def check_safety_parameters(request: SafetyCheckRequest):
    """
    Perform comprehensive safety check on stimulation parameters.
    
    Returns safety warnings, contraindication alerts, and safety margins.
    """
    try:
        logger.info(f"Safety check request: {request.stimulation_type} at {request.intensity}{request.intensity_unit}")
        
        protocol_params = {
            "stimulation_type": request.stimulation_type,
            "intensity": request.intensity,
            "intensity_unit": request.intensity_unit,
            "frequency": request.frequency,
            "duration_per_session": request.duration_per_session,
            "age": request.age,
            "contraindications": request.contraindications
        }
        
        # Perform comprehensive safety check
        warnings = safety_checker.comprehensive_safety_check(protocol_params)
        
        # Calculate safety margin
        safety_margin = safety_checker.calculate_safety_margin(
            request.stimulation_type, 
            request.intensity, 
            request.frequency
        )
        
        # Categorize warnings by severity
        warning_summary = {
            "critical": [w for w in warnings if w.severity == "critical"],
            "warning": [w for w in warnings if w.severity == "warning"],
            "caution": [w for w in warnings if w.severity == "caution"],
            "info": [w for w in warnings if w.severity == "info"]
        }
        
        # Overall safety assessment
        is_safe = len(warning_summary["critical"]) == 0
        safety_level = "safe" if is_safe else "unsafe"
        
        if len(warning_summary["critical"]) > 0:
            safety_level = "unsafe"
        elif len(warning_summary["warning"]) > 0:
            safety_level = "high_risk"
        elif len(warning_summary["caution"]) > 0:
            safety_level = "moderate_risk"
        else:
            safety_level = "safe"
        
        return {
            "safety_assessment": {
                "is_safe": is_safe,
                "safety_level": safety_level,
                "safety_margin": round(safety_margin, 1)
            },
            "warnings": [w.dict() for w in warnings],
            "warning_summary": {
                level: [w.dict() for w in warns] 
                for level, warns in warning_summary.items()
            },
            "recommendations": _generate_safety_recommendations(warnings, safety_margin)
        }
        
    except Exception as e:
        logger.error(f"Error in safety check: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Safety check failed: {str(e)}")

@router.post('/recommend-protocols', response_model=List[ProtocolResponse])
async def recommend_protocols(request: ProtocolSearchRequest):
    """
    Get protocol recommendations based on clinical criteria.
    
    Returns ranked list of suitable protocols with safety assessments.
    """
    try:
        logger.info(f"Protocol recommendation request: {request.clinical_condition} -> {request.target_region}")
        
        # Create recommendation criteria
        criteria = RecommendationCriteria(
            target_region=request.target_region,
            clinical_condition=request.clinical_condition,
            stimulation_type=request.stimulation_type,
            max_intensity=request.max_intensity,
            age=request.age,
            contraindications=request.contraindications,
            evidence_level=request.evidence_level,
            efficacy_threshold=request.efficacy_threshold
        )
        
        # Get recommendations
        recommendations = recommendation_engine.recommend_protocols(
            criteria, 
            max_recommendations=request.max_results
        )
        
        if not recommendations:
            logger.warning("No protocols found matching criteria")
            return []
        
        logger.info(f"Found {len(recommendations)} protocol recommendations")
        return recommendations
        
    except Exception as e:
        logger.error(f"Error in protocol recommendation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Protocol recommendation failed: {str(e)}")

@router.get('/protocol/{protocol_id}', response_model=ProtocolDetail)
async def get_protocol_details(protocol_id: int):
    """
    Get detailed information for a specific protocol.
    
    Includes full parameters, safety considerations, and literature references.
    """
    try:
        logger.info(f"Protocol details request for ID: {protocol_id}")
        
        protocol_detail = recommendation_engine.get_protocol_details(protocol_id)
        
        if not protocol_detail:
            raise HTTPException(status_code=404, detail=f"Protocol {protocol_id} not found")
        
        return protocol_detail
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting protocol details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get protocol details: {str(e)}")

@router.get('/search-regions', response_model=List[str])
async def search_target_regions(query: str = Query(..., min_length=2, description="Region search query")):
    """
    Search available target brain regions.
    
    Returns list of matching brain regions from the protocol database.
    """
    try:
        regions = recommendation_engine.search_protocols_by_region(query)
        return regions
        
    except Exception as e:
        logger.error(f"Error searching regions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Region search failed: {str(e)}")

@router.get('/search-conditions', response_model=List[str])
async def search_clinical_conditions(query: str = Query(..., min_length=2, description="Condition search query")):
    """
    Search available clinical conditions.
    
    Returns list of matching clinical conditions from the protocol database.
    """
    try:
        conditions = recommendation_engine.search_protocols_by_condition(query)
        return conditions
        
    except Exception as e:
        logger.error(f"Error searching conditions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Condition search failed: {str(e)}")

@router.get('/stimulation-types', response_model=List[str])
async def get_stimulation_types():
    """
    Get available stimulation types.
    
    Returns list of supported stimulation modalities.
    """
    return [stype.value for stype in StimulationType]

@router.get('/safety-guidelines', response_model=Dict[str, Any])
async def get_safety_guidelines(stimulation_type: str = Query(..., description="Stimulation type")):
    """
    Get safety guidelines for a specific stimulation type.
    
    Returns parameter limits, contraindications, and safety recommendations.
    """
    try:
        if stimulation_type not in safety_checker.safety_limits:
            raise HTTPException(status_code=404, detail=f"Unknown stimulation type: {stimulation_type}")
        
        limits = safety_checker.safety_limits[stimulation_type]
        contraindications = safety_checker.contraindications
        
        guidelines = {
            "stimulation_type": stimulation_type,
            "parameter_limits": {
                param: {
                    "min_value": limit.min_value,
                    "max_value": limit.max_value,
                    "unit": limit.unit,
                    "population": limit.population
                }
                for param, limit in limits.items()
            },
            "contraindications": contraindications,
            "general_recommendations": _get_general_safety_recommendations(stimulation_type)
        }
        
        return guidelines
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting safety guidelines: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get safety guidelines: {str(e)}")

@router.get('/export-protocol/{protocol_id}')
async def export_protocol_sheet(protocol_id: int, format: str = Query("json", regex="^(json|csv)$")):
    """
    Export protocol as formatted sheet for clinical use.
    
    Supports JSON and CSV formats for integration with clinical systems.
    """
    try:
        protocol_detail = recommendation_engine.get_protocol_details(protocol_id)
        
        if not protocol_detail:
            raise HTTPException(status_code=404, detail=f"Protocol {protocol_id} not found")
        
        if format == "csv":
            # Convert to CSV format
            import io
            import csv
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write protocol information
            writer.writerow(["Parameter", "Value", "Unit"])
            writer.writerow(["Protocol Name", protocol_detail.name, ""])
            writer.writerow(["Stimulation Type", protocol_detail.stimulation_type, ""])
            writer.writerow(["Target Region", protocol_detail.target_region, ""])
            writer.writerow(["Intensity", protocol_detail.intensity, protocol_detail.intensity_unit])
            
            if protocol_detail.frequency:
                writer.writerow(["Frequency", protocol_detail.frequency, "Hz"])
            
            writer.writerow(["Duration per Session", protocol_detail.duration_per_session, "min"])
            writer.writerow(["Number of Sessions", protocol_detail.number_of_sessions, ""])
            writer.writerow(["Clinical Condition", protocol_detail.clinical_condition or "", ""])
            writer.writerow(["Evidence Level", protocol_detail.evidence_level or "", ""])
            writer.writerow(["Efficacy Rating", protocol_detail.efficacy_rating or "", "/5"])
            
            content = output.getvalue()
            
            return JSONResponse(
                content={"protocol_sheet": content, "format": "csv"},
                headers={"Content-Disposition": f"attachment; filename=protocol_{protocol_id}.csv"}
            )
        
        else:  # JSON format
            return {
                "protocol_sheet": protocol_detail.dict(),
                "format": "json",
                "exported_at": "2024-01-01T00:00:00Z"  # Would use actual timestamp
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting protocol: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Protocol export failed: {str(e)}")

def _generate_safety_recommendations(warnings: List, safety_margin: float) -> List[str]:
    """Generate safety recommendations based on warnings."""
    recommendations = []
    
    critical_warnings = [w for w in warnings if w.severity == "critical"]
    if critical_warnings:
        recommendations.append("CRITICAL: This protocol contains unsafe parameters. Do not proceed without parameter modification.")
        return recommendations
    
    warning_warnings = [w for w in warnings if w.severity == "warning"]
    if warning_warnings:
        recommendations.append("Consider reducing stimulation parameters to improve safety profile.")
    
    if safety_margin < 20:
        recommendations.append("Low safety margin detected. Consider reducing intensity or frequency.")
    
    caution_warnings = [w for w in warnings if w.severity == "caution"]
    if caution_warnings:
        recommendations.append("Additional monitoring recommended due to patient-specific factors.")
    
    if not recommendations:
        recommendations.append("Protocol parameters appear within safe limits. Proceed with standard monitoring.")
    
    return recommendations

def _get_general_safety_recommendations(stimulation_type: str) -> List[str]:
    """Get general safety recommendations for stimulation type."""
    base_recommendations = [
        "Always obtain informed consent before treatment",
        "Screen for contraindications before each session",
        "Monitor patient throughout treatment session",
        "Have emergency protocols readily available"
    ]
    
    if stimulation_type in ["TMS", "rTMS", "dTMS"]:
        base_recommendations.extend([
            "Determine motor threshold before treatment",
            "Use appropriate hearing protection",
            "Monitor for seizure activity",
            "Ensure proper coil positioning and contact"
        ])
    
    elif stimulation_type in ["tDCS", "tACS", "tRNS"]:
        base_recommendations.extend([
            "Check electrode impedance before treatment",
            "Inspect electrode sites for skin irritation",
            "Use appropriate conductive medium",
            "Monitor current delivery throughout session"
        ])
    
    return base_recommendations
