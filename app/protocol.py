"""
Protocol database models for TMS/tDCS stimulation protocols.
Contains comprehensive safety parameters and protocol specifications.
"""

from sqlalchemy import Column, Integer, String, Float, Boolean, Text, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from enum import Enum

Base = declarative_base()

# Association table for protocol-contraindication many-to-many relationship
protocol_contraindications = Table('protocol_contraindications',
    Base.metadata,
    Column('protocol_id', Integer, ForeignKey('protocols.id')),
    Column('contraindication_id', Integer, ForeignKey('contraindications.id'))
)

# Association table for protocol-reference many-to-many relationship
protocol_references = Table('protocol_references',
    Base.metadata,
    Column('protocol_id', Integer, ForeignKey('protocols.id')),
    Column('reference_id', Integer, ForeignKey('references.id'))
)

class StimulationType(str, Enum):
    """Types of brain stimulation."""
    TMS = "TMS"
    RTMS = "rTMS"
    TDCS = "tDCS"
    TACS = "tACS"
    TRNS = "tRNS"

class Protocol(Base):
    """Main protocol table containing stimulation parameters."""
    __tablename__ = "protocols"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    stimulation_type = Column(String(50), nullable=False)
    
    # Target information
    target_region = Column(String(100), nullable=False)
    target_coordinates_x = Column(Float, nullable=True)  # MNI coordinates
    target_coordinates_y = Column(Float, nullable=True)
    target_coordinates_z = Column(Float, nullable=True)
    anatomical_description = Column(Text, nullable=True)
    
    # Stimulation parameters
    intensity = Column(Float, nullable=False)  # mA for tDCS, %MST for TMS
    intensity_unit = Column(String(10), nullable=False)  # "mA", "%MST", "T"
    frequency = Column(Float, nullable=True)  # Hz (for rTMS, tACS)
    duration_per_session = Column(Float, nullable=False)  # minutes
    number_of_sessions = Column(Integer, nullable=False)
    inter_session_interval = Column(Float, nullable=True)  # days
    
    # TMS-specific parameters
    pulses_per_burst = Column(Integer, nullable=True)
    inter_burst_interval = Column(Float, nullable=True)  # seconds
    total_pulses = Column(Integer, nullable=True)
    coil_type = Column(String(50), nullable=True)
    
    # tDCS-specific parameters
    electrode_size = Column(Float, nullable=True)  # cm²
    electrode_placement = Column(String(200), nullable=True)
    current_density = Column(Float, nullable=True)  # mA/cm²
    
    # Safety parameters
    max_intensity = Column(Float, nullable=False)
    min_age = Column(Integer, nullable=False, default=18)
    max_age = Column(Integer, nullable=False, default=80)
    
    # Clinical information
    indications = Column(Text, nullable=True)
    clinical_condition = Column(String(200), nullable=True)
    efficacy_rating = Column(Float, nullable=True)  # 1-5 scale
    evidence_level = Column(String(20), nullable=True)  # "A", "B", "C"
    
    # Relationships
    contraindications = relationship("Contraindication", 
                                   secondary=protocol_contraindications, 
                                   back_populates="protocols")
    references = relationship("Reference", 
                            secondary=protocol_references, 
                            back_populates="protocols")

class Contraindication(Base):
    """Contraindications for stimulation protocols."""
    __tablename__ = "contraindications"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    severity = Column(String(20), nullable=False)  # "absolute", "relative", "caution"
    category = Column(String(50), nullable=False)  # "medical", "device", "medication"
    
    protocols = relationship("Protocol", 
                           secondary=protocol_contraindications, 
                           back_populates="contraindications")

class Reference(Base):
    """Literature references for protocols."""
    __tablename__ = "references"
    
    id = Column(Integer, primary_key=True)
    title = Column(String(500), nullable=False)
    authors = Column(String(500), nullable=False)
    journal = Column(String(200), nullable=False)
    year = Column(Integer, nullable=False)
    doi = Column(String(100), nullable=True)
    pubmed_id = Column(String(20), nullable=True)
    
    protocols = relationship("Protocol", 
                           secondary=protocol_references, 
                           back_populates="references")

class SafetyParameter(Base):
    """Safety parameters and limits for different populations."""
    __tablename__ = "safety_parameters"
    
    id = Column(Integer, primary_key=True)
    stimulation_type = Column(String(50), nullable=False)
    parameter_name = Column(String(100), nullable=False)
    min_value = Column(Float, nullable=True)
    max_value = Column(Float, nullable=True)
    recommended_value = Column(Float, nullable=True)
    unit = Column(String(20), nullable=False)
    population = Column(String(50), nullable=False, default="adult")  # "adult", "elderly", "pediatric"
    notes = Column(Text, nullable=True)

# Pydantic models for API

class ProtocolRequest(BaseModel):
    """Request model for protocol search."""
    target_region: Optional[str] = None
    clinical_condition: Optional[str] = None
    stimulation_type: Optional[StimulationType] = None
    max_intensity: Optional[float] = None
    age: Optional[int] = None
    contraindications: Optional[List[str]] = []
    
class SafetyWarning(BaseModel):
    """Safety warning model."""
    severity: str = Field(..., description="Severity level: critical, warning, caution")
    message: str = Field(..., description="Warning message")
    parameter: Optional[str] = Field(None, description="Related parameter")
    
class ProtocolResponse(BaseModel):
    """Response model for protocol recommendations."""
    id: int
    name: str
    stimulation_type: str
    target_region: str
    intensity: float
    intensity_unit: str
    frequency: Optional[float] = None
    duration_per_session: float
    number_of_sessions: int
    clinical_condition: Optional[str] = None
    efficacy_rating: Optional[float] = None
    evidence_level: Optional[str] = None
    safety_warnings: List[SafetyWarning] = []
    contraindications: List[str] = []
    
class ProtocolDetail(ProtocolResponse):
    """Detailed protocol information."""
    target_coordinates: Optional[Dict[str, float]] = None
    anatomical_description: Optional[str] = None
    inter_session_interval: Optional[float] = None
    pulses_per_burst: Optional[int] = None
    inter_burst_interval: Optional[float] = None
    total_pulses: Optional[int] = None
    coil_type: Optional[str] = None
    electrode_size: Optional[float] = None
    electrode_placement: Optional[str] = None
    current_density: Optional[float] = None
    indications: Optional[str] = None
    references: List[Dict[str, Any]] = []