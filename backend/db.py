import os
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
from neo4j import GraphDatabase, Driver

load_dotenv()

COGNODB_URI = os.getenv("COGNODB_URI") or os.getenv("NEO4J_URI") or ""
COGNODB_USER = os.getenv("COGNODB_USER") or os.getenv("NEO4J_USER") or "cognodb"
COGNODB_PASSWORD = os.getenv("COGNODB_PASSWORD") or os.getenv("NEO4J_PASSWORD") or ""

_driver: Optional[Driver] = None


def get_driver() -> Optional[Driver]:
    """Retrieve or initialize the active Neo4j driver connection to CognoDB."""
    global _driver
    if _driver is not None:
        return _driver

    if not COGNODB_URI or not COGNODB_PASSWORD:
        print("[CognoDB DB] Warning: COGNODB_URI or COGNODB_PASSWORD not set. Operating in offline/mock mode.")
        return None

    try:
        print(f"[CognoDB DB] Connecting driver to: {COGNODB_URI}")
        _driver = GraphDatabase.driver(
            COGNODB_URI,
            auth=(COGNODB_USER, COGNODB_PASSWORD),
            max_connection_lifetime=3 * 60,
            max_connection_pool_size=50,
            connection_acquisition_timeout=10.0,
            liveness_check_timeout=1.0
        )
        _driver.verify_connectivity()
        print("[CognoDB DB] Connected successfully to CognoDB instance!")
        return _driver
    except Exception as e:
        print(f"[CognoDB DB] Connection failed: {e}")
        _driver = None
        return None


def check_db_connection() -> Dict[str, Any]:
    """Check database connection status and return status metadata."""
    global _driver
    driver = get_driver()
    if driver is None:
        return {
            "status": "OFFLINE_OR_MOCK",
            "connected": False,
            "uri": COGNODB_URI or "None configured",
            "user": COGNODB_USER,
            "message": "Using built-in local graph fallback. Set COGNODB_URI and COGNODB_PASSWORD in .env for live Cloud instance."
        }
    try:
        driver.verify_connectivity()
        return {
            "status": "ONLINE",
            "connected": True,
            "uri": COGNODB_URI,
            "user": COGNODB_USER,
            "message": "Successfully connected to CognoDB Cloud Instance via Bolt 5.0+"
        }
    except Exception as e:
        _driver = None
        return {
            "status": "UNREACHABLE",
            "connected": False,
            "uri": COGNODB_URI,
            "user": COGNODB_USER,
            "error": str(e),
            "message": "Database unreachable. Falling back to local graph runner."
        }


def run_cypher_query(query: str, parameters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """
    Execute a parameterized Cypher query against CognoDB.
    Automatically retries on defunct connections and falls back to mock data if CognoDB is offline.
    """
    global _driver
    if parameters is None:
        parameters = {}

    driver = get_driver()
    if driver is not None:
        try:
            with driver.session() as session:
                result = session.run(query, parameters)
                records = []
                for record in result:
                    record_dict = {}
                    for key in record.keys():
                        val = record[key]
                        record_dict[key] = _serialize_neo4j_value(val)
                    records.append(record_dict)
                return records
        except Exception as e:
            print(f"[CognoDB DB] Query execution error: {e}")
            print("[CognoDB DB] Connection lost or defunct. Resetting driver connection pool...")
            try:
                if _driver:
                    _driver.close()
            except Exception:
                pass
            _driver = None

            # Retry once with a freshly initialized connection
            retry_driver = get_driver()
            if retry_driver is not None:
                try:
                    print("[CognoDB DB] Retrying query with fresh connection...")
                    with retry_driver.session() as session:
                        result = session.run(query, parameters)
                        records = []
                        for record in result:
                            record_dict = {}
                            for key in record.keys():
                                val = record[key]
                                record_dict[key] = _serialize_neo4j_value(val)
                            records.append(record_dict)
                        return records
                except Exception as retry_err:
                    print(f"[CognoDB DB] Retry failed: {retry_err}. Falling back to local mock graph engine.")
                    _driver = None

            # Smooth fallback to local mock execution if database is unreachable or times out
            return _mock_cypher_execution(query, parameters)
    else:
        # Local mock graph engine fallback when disconnected
        return _mock_cypher_execution(query, parameters)


def _serialize_neo4j_value(val: Any) -> Any:
    """Helper to convert Neo4j types (Node, Relationship, Path) to standard JSON structures."""
    if hasattr(val, "labels") and hasattr(val, "items"):  # Node
        return {
            "id": val.element_id if hasattr(val, "element_id") else str(val.id),
            "labels": list(val.labels),
            "properties": dict(val.items())
        }
    elif hasattr(val, "type") and hasattr(val, "start_node"):  # Relationship
        return {
            "id": val.element_id if hasattr(val, "element_id") else str(val.id),
            "type": val.type,
            "start": val.start_node.element_id if hasattr(val.start_node, "element_id") else str(val.start_node.id),
            "end": val.end_node.element_id if hasattr(val.end_node, "element_id") else str(val.end_node.id),
            "properties": dict(val.items())
        }
    elif isinstance(val, list):
        return [_serialize_neo4j_value(item) for item in val]
    elif isinstance(val, dict):
        return {k: _serialize_neo4j_value(v) for k, v in val.items()}
    return val


def _mock_cypher_execution(query: str, parameters: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Mock execution engine for offline evaluation when CognoDB instance is not live."""
    query_lower = query.lower()

    if "count(n)" in query_lower or "labels(n)" in query_lower:
        return [
            {"label": "Product", "node_count": 4},
            {"label": "Component", "node_count": 12},
            {"label": "Supplier", "node_count": 8},
            {"label": "Facility", "node_count": 7},
            {"label": "Location", "node_count": 7},
            {"label": "Disruption", "node_count": 3},
        ]

    elif "risk_rating" in query_lower or "esg_score" in query_lower or "bottleneck" in query_lower:
        return [
            {
                "supplier_id": "SUP-TSMC",
                "supplier_name": "TSMC Semiconductor Ltd",
                "country": "Taiwan",
                "supplied_components": 1,
                "dependent_products": ["Titan EV Truck", "AeroX Urban Drone", "HyperBlade Edge AI Server", "QuantumShield Cyber Appliance"],
                "product_impact_count": 4,
                "total_revenue_exposure": 9600000000,
                "risk_rating": "CRITICAL_BOTTLENECK"
            },
            {
                "supplier_id": "SUP-LG",
                "supplier_name": "LG Energy Solution",
                "country": "South Korea",
                "supplied_components": 2,
                "dependent_products": ["Titan EV Truck", "AeroX Urban Drone"],
                "product_impact_count": 2,
                "total_revenue_exposure": 6000000000,
                "risk_rating": "HIGH_BOTTLENECK"
            },
            {
                "supplier_id": "SUP-ALB",
                "supplier_name": "Albemarle Lithium Co",
                "country": "Chile",
                "supplied_components": 1,
                "dependent_products": ["Titan EV Truck", "AeroX Urban Drone"],
                "product_impact_count": 2,
                "total_revenue_exposure": 6000000000,
                "risk_rating": "HIGH_BOTTLENECK"
            }
        ]

    elif "disruption" in query_lower or "affects" in query_lower:
        # Risk cascade mock result
        return [
            {
                "disruption_id": "DIS-01",
                "disruption_name": "Category 5 Typhoon Kai",
                "disruption_type": "Natural Disaster",
                "disruption_severity": "CRITICAL",
                "impacted_entity": "Hsinchu Fab 18",
                "entity_type": "Facility",
                "product_id": "PROD-EV01",
                "affected_product": "Titan EV Truck",
                "revenue_exposure": 4200000000,
                "cascade_hops": 4,
                "impact_path": ["Category 5 Typhoon Kai", "Taiwan (Hsinchu Hub)", "Hsinchu Fab 18", "TSMC Semiconductor", "5nm Neural Accelerator IC", "Titan EV Truck"]
            },
            {
                "disruption_id": "DIS-01",
                "disruption_name": "Category 5 Typhoon Kai",
                "disruption_type": "Natural Disaster",
                "disruption_severity": "CRITICAL",
                "impacted_entity": "Hsinchu Fab 18",
                "entity_type": "Facility",
                "product_id": "PROD-S01",
                "affected_product": "HyperBlade Edge AI Server",
                "revenue_exposure": 2500000000,
                "cascade_hops": 4,
                "impact_path": ["Category 5 Typhoon Kai", "Taiwan (Hsinchu Hub)", "Hsinchu Fab 18", "TSMC Semiconductor", "5nm Neural Accelerator IC", "HyperBlade Edge AI Server"]
            }
        ]

    elif "requires_component" in query_lower or "depends_on" in query_lower:
        # Multi-hop tree mock result
        prod_id = parameters.get("prod_id", "PROD-EV01")
        return [
            {
                "product_name": "Titan EV Truck",
                "hop_level": 1,
                "relationship": "REQUIRES_COMPONENT",
                "item_name": "Solid-State Battery Pack 100kWh",
                "item_type": "Energy Storage",
                "item_tier": 1,
                "criticality": "HIGH",
                "supplier_name": "LG Energy Solution",
                "supplier_country": "South Korea"
            },
            {
                "product_name": "Titan EV Truck",
                "hop_level": 2,
                "relationship": "DEPENDS_ON",
                "item_name": "High-Density Nickel Lithium Cell",
                "item_type": "Battery Cell",
                "item_tier": 2,
                "criticality": "HIGH",
                "supplier_name": "LG Energy Solution",
                "supplier_country": "South Korea"
            },
            {
                "product_name": "Titan EV Truck",
                "hop_level": 3,
                "relationship": "DEPENDS_ON",
                "item_name": "Refined Battery-Grade Lithium Carbonate",
                "item_type": "Raw Material",
                "item_tier": 3,
                "criticality": "CRITICAL",
                "supplier_name": "Albemarle Lithium Co",
                "supplier_country": "Chile"
            },
            {
                "product_name": "Titan EV Truck",
                "hop_level": 1,
                "relationship": "REQUIRES_COMPONENT",
                "item_name": "5nm Neural Accelerator IC",
                "item_type": "Semiconductor",
                "item_tier": 1,
                "criticality": "CRITICAL",
                "supplier_name": "TSMC Semiconductor Ltd",
                "supplier_country": "Taiwan"
            },
            {
                "product_name": "Titan EV Truck",
                "hop_level": 2,
                "relationship": "DEPENDS_ON",
                "item_name": "300mm Silicon Epitaxial Wafer",
                "item_type": "Substrate",
                "item_tier": 2,
                "criticality": "CRITICAL",
                "supplier_name": "Sumco Corp Wafer Tech",
                "supplier_country": "Japan"
            }
        ]

    # Default mock nodes and edges for graph explorer visualization
    return [
        {"n": {"id": "n1", "labels": ["Product"], "properties": {"id": "PROD-EV01", "name": "Titan EV Truck", "annual_revenue": 4200000000}}},
        {"n": {"id": "n2", "labels": ["Component"], "properties": {"id": "CMP-BAT01", "name": "Solid-State Battery Pack", "tier": 1}}},
        {"n": {"id": "n3", "labels": ["Supplier"], "properties": {"id": "SUP-LG", "name": "LG Energy Solution", "country": "South Korea"}}},
    ]

