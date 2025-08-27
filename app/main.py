from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import logging
import os
from contextlib import asynccontextmanager

from .routes import router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup/shutdown events."""
    # Startup
    logger.info("Starting Stimulation Protocol Finder API")
    logger.info("Initializing safety checker and recommendation engine")
    
    try:
        # Verify that core modules are properly initialized
        from .safety_checker import SafetyChecker
        from .recommendation_engine import ProtocolRecommendationEngine
        
        safety_checker = SafetyChecker()
        recommendation_engine = ProtocolRecommendationEngine()
        
        logger.info(f"Safety limits loaded for: {list(safety_checker.safety_limits.keys())}")
        logger.info(f"Protocol database contains {len(recommendation_engine.protocol_database)} protocols")
        
    except Exception as e:
        logger.error(f"Failed to initialize application components: {e}")
        raise e
    
    yield
    
    # Shutdown
    logger.info("Shutting down Stimulation Protocol Finder API")

app = FastAPI(
    title="Stimulation Protocol Finder",
    description="""
    Comprehensive brain stimulation protocol database and safety checker for clinical applications.
    
    ## Features
    
    * **Protocol Recommendations**: Evidence-based protocol suggestions based on clinical criteria
    * **Safety Validation**: Comprehensive parameter checking and contraindication screening  
    * **Database Search**: Search protocols by brain region, condition, or stimulation type
    * **Safety Guidelines**: Access to parameter limits and safety recommendations
    * **Export Capabilities**: Generate protocol sheets for clinical use
    
    ## Supported Stimulation Types
    
    * **TMS**: Transcranial Magnetic Stimulation
    * **rTMS**: Repetitive TMS
    * **tDCS**: Transcranial Direct Current Stimulation
    * **tACS**: Transcranial Alternating Current Stimulation
    * **dTMS**: Deep TMS
    
    ## Safety Features
    
    * Parameter limit validation
    * Contraindication screening
    * Age-specific recommendations
    * Safety margin calculations
    * Evidence-based protocol ranking
    
    For clinical use only under appropriate medical supervision.
    """,
    version="1.0.0",
    contact={
        "name": "brainSTIM Safety Protocol Team",
        "email": "safety@brainstim.org",
    },
    license_info={
        "name": "Clinical Use License",
        "url": "https://www.brainstim.org/license",
    },
    lifespan=lifespan
)

# Configure CORS for web interface access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes under /api
app.include_router(router, prefix='/api', tags=["Stimulation Protocols"])

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler with structured error responses."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "type": "http_error",
                "status_code": exc.status_code,
                "message": exc.detail,
                "timestamp": "2024-01-01T00:00:00Z"  # Would use actual timestamp
            }
        }
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler for unexpected errors."""
    logger.error(f"Unexpected error: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "type": "internal_error", 
                "status_code": 500,
                "message": "Internal server error occurred",
                "timestamp": "2024-01-01T00:00:00Z"  # Would use actual timestamp
            }
        }
    )

@app.get('/', tags=["General"])
async def root():
    """
    Root endpoint providing API information and status.
    
    Returns basic information about the Stimulation Protocol Finder API,
    including available endpoints and system status.
    """
    return {
        'service': 'Stimulation Protocol Finder API',
        'version': '1.0.0',
        'description': 'Brain stimulation protocol database with comprehensive safety checking',
        'status': 'operational',
        'features': [
            'Protocol recommendations based on clinical criteria',
            'Comprehensive safety parameter validation',
            'Contraindication screening and warnings',
            'Evidence-based protocol ranking',
            'Target region and condition search',
            'Export capabilities for clinical use'
        ],
        'endpoints': {
            'health': '/api/health',
            'safety_check': '/api/safety-check',
            'recommendations': '/api/recommend-protocols', 
            'protocol_details': '/api/protocol/{id}',
            'search_regions': '/api/search-regions',
            'search_conditions': '/api/search-conditions',
            'safety_guidelines': '/api/safety-guidelines',
            'export_protocol': '/api/export-protocol/{id}'
        },
        'supported_stimulation_types': ['TMS', 'rTMS', 'tDCS', 'tACS', 'tRNS', 'dTMS'],
        'safety_notice': 'For clinical use only under appropriate medical supervision'
    }

@app.get('/api-info', tags=["General"])
async def api_info():
    """
    Extended API information including usage examples.
    
    Provides detailed information about API usage, parameter requirements,
    and example requests for developers and clinical users.
    """
    return {
        'api_name': 'Stimulation Protocol Finder',
        'version': '1.0.0',
        'usage_examples': {
            'safety_check': {
                'endpoint': 'POST /api/safety-check',
                'example_request': {
                    'stimulation_type': 'rTMS',
                    'intensity': 110,
                    'intensity_unit': '%MST',
                    'frequency': 10,
                    'duration_per_session': 37.5,
                    'age': 45,
                    'contraindications': ['migraine']
                }
            },
            'protocol_recommendation': {
                'endpoint': 'POST /api/recommend-protocols',
                'example_request': {
                    'clinical_condition': 'Major Depressive Disorder',
                    'target_region': 'Left Dorsolateral Prefrontal Cortex',
                    'stimulation_type': 'rTMS',
                    'age': 35,
                    'max_results': 3
                }
            },
            'protocol_details': {
                'endpoint': 'GET /api/protocol/1',
                'description': 'Get detailed information for protocol ID 1'
            }
        },
        'parameter_guidelines': {
            'TMS_intensity': 'Typically 80-120% of Motor Threshold (%MST)',
            'tDCS_intensity': 'Typically 1-2 mA',
            'rTMS_frequency': '1 Hz (low-freq) or 10-20 Hz (high-freq)',
            'session_duration': '10-40 minutes depending on protocol'
        },
        'safety_levels': {
            'safe': 'Parameters within established limits',
            'moderate_risk': 'Caution recommended, additional monitoring',
            'high_risk': 'Warning issued, parameter adjustment suggested',
            'unsafe': 'Critical safety concern, modification required'
        }
    }
