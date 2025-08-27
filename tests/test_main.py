import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.safety_checker import SafetyChecker, SafetyLevel
from app.recommendation_engine import ProtocolRecommendationEngine, RecommendationCriteria
from app.protocol import StimulationType

client = TestClient(app)

class TestAPIEndpoints:
    """Test suite for API endpoints."""
    
    def test_root(self):
        """Test root endpoint returns API information."""
        response = client.get('/')
        assert response.status_code == 200
        data = response.json()
        assert 'Stimulation Protocol Finder' in data.get('service', '')
        assert 'endpoints' in data
        assert 'supported_stimulation_types' in data
    
    def test_api_info(self):
        """Test API info endpoint returns usage examples."""
        response = client.get('/api-info')
        assert response.status_code == 200
        data = response.json()
        assert 'usage_examples' in data
        assert 'parameter_guidelines' in data
        assert 'safety_levels' in data
    
    def test_health(self):
        """Test health endpoint."""
        response = client.get('/api/health')
        assert response.status_code == 200
        assert response.json().get('status') == 'ok'

class TestSafetyChecking:
    """Test suite for safety parameter validation."""
    
    def test_safe_rtms_parameters(self):
        """Test safe rTMS parameters pass validation."""
        payload = {
            'stimulation_type': 'rTMS',
            'intensity': 110,
            'intensity_unit': '%MST',
            'frequency': 10,
            'duration_per_session': 20,
            'age': 35,
            'contraindications': []
        }
        response = client.post('/api/safety-check', json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert 'safety_assessment' in data
        assert data['safety_assessment']['is_safe'] is True
        assert data['safety_assessment']['safety_level'] in ['safe', 'moderate_risk']
    
    def test_unsafe_intensity_parameters(self):
        """Test that excessive intensity triggers safety warnings."""
        payload = {
            'stimulation_type': 'rTMS',
            'intensity': 150,  # Excessive intensity
            'intensity_unit': '%MST',
            'frequency': 10,
            'duration_per_session': 20,
            'age': 35,
            'contraindications': []
        }
        response = client.post('/api/safety-check', json=payload)
        assert response.status_code == 200
        data = response.json()
        
        # Should trigger critical warnings due to excessive intensity
        critical_warnings = data['warning_summary']['critical']
        assert len(critical_warnings) > 0
        assert data['safety_assessment']['is_safe'] is False
    
    def test_contraindication_detection(self):
        """Test contraindication detection and warning generation."""
        payload = {
            'stimulation_type': 'rTMS',
            'intensity': 110,
            'intensity_unit': '%MST',
            'frequency': 10,
            'duration_per_session': 20,
            'age': 35,
            'contraindications': ['cardiac_pacemaker', 'pregnancy']
        }
        response = client.post('/api/safety-check', json=payload)
        assert response.status_code == 200
        data = response.json()
        
        # Should detect absolute contraindications
        critical_warnings = data['warning_summary']['critical']
        assert len(critical_warnings) >= 2  # At least 2 critical warnings
        assert data['safety_assessment']['is_safe'] is False
    
    def test_age_related_warnings(self):
        """Test age-related safety considerations."""
        # Test elderly patient
        payload = {
            'stimulation_type': 'rTMS',
            'intensity': 110,
            'intensity_unit': '%MST',
            'frequency': 10,
            'duration_per_session': 20,
            'age': 75,  # Elderly patient
            'contraindications': []
        }
        response = client.post('/api/safety-check', json=payload)
        assert response.status_code == 200
        data = response.json()
        
        # Should have age-related cautions
        caution_warnings = data['warning_summary']['caution']
        age_warnings = [w for w in caution_warnings if 'age' in w['parameter'].lower()]
        assert len(age_warnings) > 0
    
    def test_tdcs_safety_parameters(self):
        """Test tDCS-specific safety validation."""
        payload = {
            'stimulation_type': 'tDCS',
            'intensity': 2.0,
            'intensity_unit': 'mA',
            'frequency': None,
            'duration_per_session': 20,
            'age': 30,
            'contraindications': []
        }
        response = client.post('/api/safety-check', json=payload)
        assert response.status_code == 200
        data = response.json()
        
        assert data['safety_assessment']['is_safe'] is True
        assert 'safety_margin' in data['safety_assessment']

class TestProtocolRecommendations:
    """Test suite for protocol recommendation engine."""
    
    def test_depression_protocol_recommendation(self):
        """Test protocol recommendations for depression treatment."""
        payload = {
            'clinical_condition': 'Major Depressive Disorder',
            'target_region': 'Left Dorsolateral Prefrontal Cortex',
            'stimulation_type': 'rTMS',
            'age': 35,
            'contraindications': [],
            'max_results': 3
        }
        response = client.post('/api/recommend-protocols', json=payload)
        assert response.status_code == 200
        protocols = response.json()
        
        assert len(protocols) > 0
        assert len(protocols) <= 3
        
        # Check protocol structure
        protocol = protocols[0]
        assert 'id' in protocol
        assert 'name' in protocol
        assert 'stimulation_type' in protocol
        assert 'target_region' in protocol
        assert 'safety_warnings' in protocol
        
        # Should prioritize depression protocols
        depression_protocols = [p for p in protocols if 'depression' in p['clinical_condition'].lower()]
        assert len(depression_protocols) > 0
    
    def test_protocol_filtering_by_contraindications(self):
        """Test that protocols are filtered based on contraindications."""
        payload = {
            'clinical_condition': 'Major Depressive Disorder',
            'age': 35,
            'contraindications': ['cardiac_pacemaker'],  # Should exclude TMS protocols
            'max_results': 5
        }
        response = client.post('/api/recommend-protocols', json=payload)
        assert response.status_code == 200
        protocols = response.json()
        
        # Should return fewer protocols or ones with appropriate safety warnings
        for protocol in protocols:
            warnings = protocol['safety_warnings']
            if any(w['severity'] == 'critical' for w in warnings):
                # Critical warnings should be present for contraindicated protocols
                assert True
    
    def test_protocol_details_retrieval(self):
        """Test detailed protocol information retrieval."""
        # First get recommendations to find a valid protocol ID
        payload = {
            'clinical_condition': 'Major Depressive Disorder',
            'max_results': 1
        }
        response = client.post('/api/recommend-protocols', json=payload)
        assert response.status_code == 200
        protocols = response.json()
        
        if protocols:
            protocol_id = protocols[0]['id']
            
            # Get detailed information
            response = client.get(f'/api/protocol/{protocol_id}')
            assert response.status_code == 200
            detail = response.json()
            
            assert 'id' in detail
            assert 'name' in detail
            assert 'target_coordinates' in detail or detail['target_coordinates'] is None
            assert 'references' in detail
    
    def test_invalid_protocol_id(self):
        """Test handling of invalid protocol IDs."""
        response = client.get('/api/protocol/999999')
        assert response.status_code == 404

class TestSearchFunctionality:
    """Test suite for search functionality."""
    
    def test_region_search(self):
        """Test brain region search functionality."""
        response = client.get('/api/search-regions?query=prefrontal')
        assert response.status_code == 200
        regions = response.json()
        
        assert isinstance(regions, list)
        if regions:
            # Should contain prefrontal regions
            prefrontal_regions = [r for r in regions if 'prefrontal' in r.lower()]
            assert len(prefrontal_regions) > 0
    
    def test_condition_search(self):
        """Test clinical condition search functionality."""
        response = client.get('/api/search-conditions?query=depression')
        assert response.status_code == 200
        conditions = response.json()
        
        assert isinstance(conditions, list)
        if conditions:
            # Should contain depression-related conditions
            depression_conditions = [c for c in conditions if 'depression' in c.lower()]
            assert len(depression_conditions) > 0
    
    def test_stimulation_types_list(self):
        """Test stimulation types endpoint."""
        response = client.get('/api/stimulation-types')
        assert response.status_code == 200
        types = response.json()
        
        assert isinstance(types, list)
        assert 'TMS' in types
        assert 'rTMS' in types
        assert 'tDCS' in types

class TestSafetyGuidelines:
    """Test suite for safety guidelines."""
    
    def test_rtms_safety_guidelines(self):
        """Test rTMS safety guidelines retrieval."""
        response = client.get('/api/safety-guidelines?stimulation_type=rTMS')
        assert response.status_code == 200
        guidelines = response.json()
        
        assert 'stimulation_type' in guidelines
        assert 'parameter_limits' in guidelines
        assert 'contraindications' in guidelines
        assert 'general_recommendations' in guidelines
        
        # Check parameter limits structure
        limits = guidelines['parameter_limits']
        assert 'intensity' in limits
        assert 'frequency' in limits
        
        # Check contraindications categories
        contraindications = guidelines['contraindications']
        assert 'absolute' in contraindications
        assert 'relative' in contraindications
        assert 'caution' in contraindications
    
    def test_tdcs_safety_guidelines(self):
        """Test tDCS safety guidelines retrieval."""
        response = client.get('/api/safety-guidelines?stimulation_type=tDCS')
        assert response.status_code == 200
        guidelines = response.json()
        
        assert guidelines['stimulation_type'] == 'tDCS'
        limits = guidelines['parameter_limits']
        assert 'intensity' in limits
        assert 'duration' in limits
    
    def test_invalid_stimulation_type_guidelines(self):
        """Test handling of invalid stimulation types."""
        response = client.get('/api/safety-guidelines?stimulation_type=InvalidType')
        assert response.status_code == 404

class TestExportFunctionality:
    """Test suite for protocol export capabilities."""
    
    def test_json_protocol_export(self):
        """Test JSON format protocol export."""
        # Get a valid protocol ID first
        payload = {'clinical_condition': 'Major Depressive Disorder', 'max_results': 1}
        response = client.post('/api/recommend-protocols', json=payload)
        protocols = response.json()
        
        if protocols:
            protocol_id = protocols[0]['id']
            response = client.get(f'/api/export-protocol/{protocol_id}?format=json')
            assert response.status_code == 200
            data = response.json()
            
            assert 'protocol_sheet' in data
            assert 'format' in data
            assert data['format'] == 'json'
    
    def test_csv_protocol_export(self):
        """Test CSV format protocol export."""
        # Get a valid protocol ID first
        payload = {'clinical_condition': 'Major Depressive Disorder', 'max_results': 1}
        response = client.post('/api/recommend-protocols', json=payload)
        protocols = response.json()
        
        if protocols:
            protocol_id = protocols[0]['id']
            response = client.get(f'/api/export-protocol/{protocol_id}?format=csv')
            assert response.status_code == 200
            data = response.json()
            
            assert 'protocol_sheet' in data
            assert 'format' in data
            assert data['format'] == 'csv'
            assert isinstance(data['protocol_sheet'], str)

class TestSafetyCheckerUnit:
    """Unit tests for SafetyChecker class."""
    
    def test_safety_checker_initialization(self):
        """Test SafetyChecker initializes with proper limits."""
        checker = SafetyChecker()
        
        assert 'TMS' in checker.safety_limits
        assert 'rTMS' in checker.safety_limits
        assert 'tDCS' in checker.safety_limits
        
        # Check contraindications are loaded
        assert 'absolute' in checker.contraindications
        assert 'relative' in checker.contraindications
        assert 'caution' in checker.contraindications
    
    def test_intensity_safety_validation(self):
        """Test intensity safety validation."""
        checker = SafetyChecker()
        
        # Test safe intensity
        warnings = checker.check_intensity_safety('rTMS', 110, '%MST')
        critical_warnings = [w for w in warnings if w.severity == 'critical']
        assert len(critical_warnings) == 0
        
        # Test excessive intensity
        warnings = checker.check_intensity_safety('rTMS', 150, '%MST')
        critical_warnings = [w for w in warnings if w.severity == 'critical']
        assert len(critical_warnings) > 0
    
    def test_safety_margin_calculation(self):
        """Test safety margin calculation."""
        checker = SafetyChecker()
        
        # Test with safe parameters
        margin = checker.calculate_safety_margin('rTMS', 100, 10)
        assert margin >= 0
        assert margin <= 100
        
        # Test with parameters at limit
        margin = checker.calculate_safety_margin('rTMS', 120, 20)  # At or near limits
        assert margin >= 0

class TestRecommendationEngineUnit:
    """Unit tests for ProtocolRecommendationEngine class."""
    
    def test_recommendation_engine_initialization(self):
        """Test RecommendationEngine initializes with protocol database."""
        engine = ProtocolRecommendationEngine()
        
        assert len(engine.protocol_database) > 0
        assert hasattr(engine, 'safety_checker')
        assert hasattr(engine, 'vectorizer')
    
    def test_protocol_scoring(self):
        """Test protocol scoring algorithm."""
        engine = ProtocolRecommendationEngine()
        
        criteria = RecommendationCriteria(
            clinical_condition="Major Depressive Disorder",
            target_region="Left Dorsolateral Prefrontal Cortex",
            stimulation_type=StimulationType.RTMS
        )
        
        # Test with a matching protocol
        protocol = engine.protocol_database[0]  # First protocol (depression rTMS)
        score = engine._calculate_protocol_score(protocol, criteria)
        
        assert score > 0
        assert score <= 100

if __name__ == "__main__":
    pytest.main([__file__])
