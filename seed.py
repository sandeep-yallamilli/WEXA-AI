#!/usr/bin/env python3
"""
NexusSupply AI — CognoDB Supply Chain Seed Script
Populates a multi-tier global supply chain & risk cascade graph into CognoDB (or Neo4j).

Usage:
  python seed.py [--uri URI] [--user USER] [--password PASSWORD] [--reset]
"""

import os
import sys
import argparse
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load environment variables
load_dotenv()

COGNODB_URI = os.getenv("COGNODB_URI") or os.getenv("NEO4J_URI") or "bolt://localhost:7687"
COGNODB_USER = os.getenv("COGNODB_USER") or os.getenv("NEO4J_USER") or "cognodb"
COGNODB_PASSWORD = os.getenv("COGNODB_PASSWORD") or os.getenv("NEO4J_PASSWORD") or "password"


def get_driver(uri, user, password):
    """Initialize Neo4j Bolt driver with optimized settings for CognoDB."""
    if not uri or uri == "bolt://localhost:7687" and not os.getenv("COGNODB_URI"):
        print("\n==========================================================================")
        print(" ℹ️  COGNODB CREDENTIALS NOT YET SET IN .env")
        print("==========================================================================")
        print(" To connect to a live CognoDB Cloud graph database instance:")
        print("  1. Sign up for a free instance at: https://console.cognodb.com")
        print("  2. Copy your connection URI (bolt+s://<instance>.databases.cognodb.cloud)")
        print("  3. Open .env and set your credentials:")
        print("     COGNODB_URI=bolt+s://your-instance.databases.cognodb.cloud")
        print("     COGNODB_USER=cognodb")
        print("     COGNODB_PASSWORD=your-saved-password")
        print("\n 💡 OFFLINE EVALUATION NOTE:")
        print(" You can start the Web Application directly with: python backend/main.py")
        print(" The Web Application includes an intelligent built-in mock graph session")
        print(" provider so you can explore all UI views and Cypher queries immediately!")
        print("==========================================================================\n")
        
    print(f"Connecting to CognoDB instance at: {uri}")
    try:
        driver = GraphDatabase.driver(
            uri,
            auth=(user, password),
            max_connection_lifetime=30 * 60,
            max_connection_pool_size=50,
            connection_acquisition_timeout=15.0
        )
        # Verify connectivity
        driver.verify_connectivity()
        print("Successfully connected to CognoDB instance!")
        return driver
    except Exception as e:
        print(f"\n==========================================================================")
        print(f" ERROR: Could not establish Bolt connection to CognoDB at {uri}")
        print(f" Details: {e}")
        print(" Please verify COGNODB_URI, COGNODB_USER, and COGNODB_PASSWORD in .env")
        print("==========================================================================\n")
        sys.exit(1)


def seed_database(driver, reset=True):
    """Seeds the CognoDB graph database with global supply chain nodes & relationships."""
    with driver.session() as session:
        if reset:
            print("\nClearing existing database nodes and relationships...")
            session.run("MATCH (n) DETACH DELETE n")

        print("\nCreating schema constraints & indexes...")
        constraints = [
            "CREATE CONSTRAINT product_id IF NOT EXISTS FOR (p:Product) REQUIRE p.id IS UNIQUE",
            "CREATE CONSTRAINT component_id IF NOT EXISTS FOR (c:Component) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT supplier_id IF NOT EXISTS FOR (s:Supplier) REQUIRE s.id IS UNIQUE",
            "CREATE CONSTRAINT facility_id IF NOT EXISTS FOR (f:Facility) REQUIRE f.id IS UNIQUE",
            "CREATE CONSTRAINT location_id IF NOT EXISTS FOR (l:Location) REQUIRE l.id IS UNIQUE",
            "CREATE CONSTRAINT disruption_id IF NOT EXISTS FOR (d:Disruption) REQUIRE d.id IS UNIQUE",
        ]
        for c in constraints:
            try:
                session.run(c)
            except Exception as e:
                # Some Neo4j/CognoDB instances might handle constraint syntax slightly differently
                print(f"Constraint notice: {e}")

        print("\nInserting Products...")
        products = [
            {"id": "PROD-EV01", "name": "Titan EV Truck", "category": "Automotive", "sku": "AUTO-EV-800", "annual_revenue": 4200000000, "target_margin": 0.24},
            {"id": "PROD-EV02", "name": "AeroX Urban Drone", "category": "Aerospace", "sku": "AERO-DRONE-50", "annual_revenue": 1800000000, "target_margin": 0.32},
            {"id": "PROD-S01", "name": "HyperBlade Edge AI Server", "category": "Enterprise Tech", "sku": "TECH-AI-9000", "annual_revenue": 2500000000, "target_margin": 0.45},
            {"id": "PROD-S02", "name": "QuantumShield Cyber Appliance", "category": "Security", "sku": "SEC-QNT-400", "annual_revenue": 1100000000, "target_margin": 0.52},
        ]
        for p in products:
            session.run("""
                MERGE (p:Product {id: $id})
                SET p.name = $name,
                    p.category = $category,
                    p.sku = $sku,
                    p.annual_revenue = $annual_revenue,
                    p.target_margin = $target_margin
            """, p)

        print("\nInserting Components (Multi-Tier Hierarchy)...")
        components = [
            # Tier 1 Components
            {"id": "CMP-BAT01", "name": "Solid-State Battery Pack 100kWh", "tier": 1, "type": "Energy Storage", "unit_cost": 7500.0, "lead_time_days": 21, "criticality": "HIGH"},
            {"id": "CMP-CHIP01", "name": "5nm Neural Accelerator IC", "tier": 1, "type": "Semiconductor", "unit_cost": 450.0, "lead_time_days": 60, "criticality": "CRITICAL"},
            {"id": "CMP-DISP01", "name": "8K OLED Avionics Panel", "tier": 1, "type": "Display", "unit_cost": 1200.0, "lead_time_days": 14, "criticality": "MEDIUM"},
            {"id": "CMP-RAD01", "name": "Solid-State LiDAR Array", "tier": 1, "type": "Sensors", "unit_cost": 850.0, "lead_time_days": 30, "criticality": "HIGH"},

            # Tier 2 Sub-Assemblies
            {"id": "CMP-CELL01", "name": "High-Density Nickel Lithium Cell", "tier": 2, "type": "Battery Cell", "unit_cost": 45.0, "lead_time_days": 14, "criticality": "HIGH"},
            {"id": "CMP-WAFER01", "name": "300mm Silicon Epitaxial Wafer", "tier": 2, "type": "Substrate", "unit_cost": 120.0, "lead_time_days": 45, "criticality": "CRITICAL"},
            {"id": "CMP-LENS01", "name": "Optical Glass Prism & Lens Assembly", "tier": 2, "type": "Optics", "unit_cost": 65.0, "lead_time_days": 10, "criticality": "MEDIUM"},
            {"id": "CMP-MICRO01", "name": "RISC-V Power Microcontroller", "tier": 2, "type": "Microcontroller", "unit_cost": 12.50, "lead_time_days": 25, "criticality": "HIGH"},

            # Tier 3 Raw Materials & Elements
            {"id": "CMP-LITH01", "name": "Refined Battery-Grade Lithium Carbonate", "tier": 3, "type": "Raw Material", "unit_cost": 18.0, "lead_time_days": 90, "criticality": "CRITICAL"},
            {"id": "CMP-RARE01", "name": "Neodymium-Iron-Boron Permanent Magnets", "tier": 3, "type": "Rare Earth", "unit_cost": 95.0, "lead_time_days": 75, "criticality": "CRITICAL"},
            {"id": "CMP-SIL01", "name": "Ultra-High Purity Polysilicon (99.9999999%)", "tier": 3, "type": "Chemical", "unit_cost": 32.0, "lead_time_days": 40, "criticality": "HIGH"},
            {"id": "CMP-POLY01", "name": "High-Thermal Specialty Polymer Resin", "tier": 3, "type": "Polymer", "unit_cost": 8.50, "lead_time_days": 15, "criticality": "LOW"},
        ]
        for c in components:
            session.run("""
                MERGE (comp:Component {id: $id})
                SET comp.name = $name,
                    comp.tier = $tier,
                    comp.type = $type,
                    comp.unit_cost = $unit_cost,
                    comp.lead_time_days = $lead_time_days,
                    comp.criticality = $criticality
            """, c)

        print("\nInserting Suppliers...")
        suppliers = [
            {"id": "SUP-TSMC", "name": "TSMC Semiconductor Ltd", "tier": 1, "country": "Taiwan", "esg_score": 92, "reliability_rating": 0.98},
            {"id": "SUP-LG", "name": "LG Energy Solution", "tier": 1, "country": "South Korea", "esg_score": 88, "reliability_rating": 0.95},
            {"id": "SUP-FOX", "name": "Foxconn Electronics Corp", "tier": 1, "country": "China", "esg_score": 79, "reliability_rating": 0.91},
            {"id": "SUP-SUM", "name": "Sumco Corp Wafer Tech", "tier": 2, "country": "Japan", "esg_score": 95, "reliability_rating": 0.99},
            {"id": "SUP-ALB", "name": "Albemarle Lithium Co", "tier": 3, "country": "Chile", "esg_score": 84, "reliability_rating": 0.89},
            {"id": "SUP-LYN", "name": "Lynas Rare Earths", "tier": 3, "country": "Australia", "esg_score": 90, "reliability_rating": 0.93},
            {"id": "SUP-VALE", "name": "Vale Minerals & Mining", "tier": 3, "country": "Brazil", "esg_score": 76, "reliability_rating": 0.86},
            {"id": "SUP-ZEISS", "name": "Carl Zeiss Optics Precision", "tier": 2, "country": "Germany", "esg_score": 96, "reliability_rating": 0.97},
        ]
        for s in suppliers:
            session.run("""
                MERGE (sup:Supplier {id: $id})
                SET sup.name = $name,
                    sup.tier = $tier,
                    sup.country = $country,
                    sup.esg_score = $esg_score,
                    sup.reliability_rating = $reliability_rating
            """, s)

        print("\nInserting Facilities...")
        facilities = [
            {"id": "FAC-TW01", "name": "Hsinchu Fab 18", "city": "Hsinchu", "country": "Taiwan", "capacity_pct": 98, "status": "OPERATIONAL"},
            {"id": "FAC-KR01", "name": "Ochang Giga-Plant 2", "city": "Ochang", "country": "South Korea", "capacity_pct": 92, "status": "OPERATIONAL"},
            {"id": "FAC-JP01", "name": "Kyushu Wafer Works", "city": "Fukuoka", "country": "Japan", "capacity_pct": 89, "status": "OPERATIONAL"},
            {"id": "FAC-CN01", "name": "Shenzhen Longhua Assembly", "city": "Shenzhen", "country": "China", "capacity_pct": 94, "status": "OPERATIONAL"},
            {"id": "FAC-US01", "name": "Austin Assembly Giga-Factory", "city": "Austin", "country": "United States", "capacity_pct": 85, "status": "OPERATIONAL"},
            {"id": "FAC-CL01", "name": "Atacama Extraction Field 4", "city": "Salar de Atacama", "country": "Chile", "capacity_pct": 78, "status": "OPERATIONAL"},
            {"id": "FAC-AU01", "name": "Mt Weld Processing Plant", "city": "Laverton", "country": "Australia", "capacity_pct": 91, "status": "OPERATIONAL"},
        ]
        for f in facilities:
            session.run("""
                MERGE (fac:Facility {id: $id})
                SET fac.name = $name,
                    fac.city = $city,
                    fac.country = $country,
                    fac.capacity_pct = $capacity_pct,
                    fac.status = $status
            """, f)

        print("\nInserting Locations...")
        locations = [
            {"id": "LOC-TW", "name": "Taiwan (Hsinchu East Asia Hub)", "region": "Asia-Pacific", "risk_index": 0.45},
            {"id": "LOC-KR", "name": "South Korea", "region": "Asia-Pacific", "risk_index": 0.25},
            {"id": "LOC-JP", "name": "Japan (Kyushu Region)", "region": "Asia-Pacific", "risk_index": 0.30},
            {"id": "LOC-CN", "name": "China (Guangdong Coastal Zone)", "region": "Asia-Pacific", "risk_index": 0.40},
            {"id": "LOC-US", "name": "United States (Texas)", "region": "North America", "risk_index": 0.15},
            {"id": "LOC-CL", "name": "Chile (Atacama Desert)", "region": "South America", "risk_index": 0.35},
            {"id": "LOC-AU", "name": "Australia (Western)", "region": "Oceania", "risk_index": 0.10},
        ]
        for l in locations:
            session.run("""
                MERGE (loc:Location {id: $id})
                SET loc.name = $name,
                    loc.region = $region,
                    loc.risk_index = $risk_index
            """, l)

        print("\nInserting Disruptions...")
        disruptions = [
            {"id": "DIS-01", "name": "Category 5 Typhoon Kai", "type": "Natural Disaster", "severity": "CRITICAL", "description": "Severe storm halting sea shipments and fab power in Taiwan", "active": True},
            {"id": "DIS-02", "name": "Strait Port Logistics Embargo", "type": "Geopolitical", "severity": "HIGH", "description": "Customs clearance delay and naval shipping bottleneck", "active": True},
            {"id": "DIS-03", "name": "Atacama Lithium Miner Strike", "type": "Labor Strike", "severity": "MEDIUM", "description": "Labor union wage dispute reducing raw lithium export by 60%", "active": False},
        ]
        for d in disruptions:
            session.run("""
                MERGE (dis:Disruption {id: $id})
                SET dis.name = $name,
                    dis.type = $type,
                    dis.severity = $severity,
                    dis.description = $description,
                    dis.active = $active
            """, d)

        print("\nCreating Relationships (Product -> Component BOM)...")
        boms = [
            # Titan EV Truck requires Battery, Chip, Display, Sensors
            ("PROD-EV01", "CMP-BAT01", {"quantity": 1, "assembly_stage": "Final Assembly"}),
            ("PROD-EV01", "CMP-CHIP01", {"quantity": 4, "assembly_stage": "ECU Board"}),
            ("PROD-EV01", "CMP-DISP01", {"quantity": 2, "assembly_stage": "Dashboard"}),
            ("PROD-EV01", "CMP-RAD01", {"quantity": 6, "assembly_stage": "Chassis Sensor Rig"}),

            # AeroX Drone requires Battery, Chip, Sensors
            ("PROD-EV02", "CMP-BAT01", {"quantity": 1, "assembly_stage": "Power Unit"}),
            ("PROD-EV02", "CMP-CHIP01", {"quantity": 2, "assembly_stage": "Flight Controller"}),
            ("PROD-EV02", "CMP-RAD01", {"quantity": 2, "assembly_stage": "Collision Avoidance"}),

            # HyperBlade Edge Server requires Neural Chip, Microcontroller
            ("PROD-S01", "CMP-CHIP01", {"quantity": 16, "assembly_stage": "Blade Socket"}),
            ("PROD-S01", "CMP-MICRO01", {"quantity": 4, "assembly_stage": "BMC Board"}),

            # QuantumShield Cyber Appliance requires Neural Chip, Microcontroller
            ("PROD-S02", "CMP-CHIP01", {"quantity": 8, "assembly_stage": "Crypto Engine"}),
            ("PROD-S02", "CMP-MICRO01", {"quantity": 2, "assembly_stage": "System Controller"}),
        ]
        for p_id, c_id, props in boms:
            session.run("""
                MATCH (p:Product {id: $p_id})
                MATCH (c:Component {id: $c_id})
                MERGE (p)-[r:REQUIRES_COMPONENT]->(c)
                SET r.quantity = $quantity, r.assembly_stage = $assembly_stage
            """, p_id=p_id, c_id=c_id, quantity=props["quantity"], assembly_stage=props["assembly_stage"])

        print("\nCreating Multi-Tier Sub-Component Dependencies (Tier 1 -> Tier 2 -> Tier 3)...")
        sub_dependencies = [
            # Tier 1 Battery Pack depends on Tier 2 Lithium Cell & Tier 3 Rare Magnets
            ("CMP-BAT01", "CMP-CELL01", {"quantity": 200, "critical": True}),
            ("CMP-BAT01", "CMP-RARE01", {"quantity": 12, "critical": True}),

            # Tier 1 Neural Chip depends on Tier 2 Silicon Wafer & Tier 2 Microcontroller
            ("CMP-CHIP01", "CMP-WAFER01", {"quantity": 1, "critical": True}),
            ("CMP-CHIP01", "CMP-MICRO01", {"quantity": 1, "critical": False}),

            # Tier 1 Display depends on Tier 2 Optical Lens
            ("CMP-DISP01", "CMP-LENS01", {"quantity": 4, "critical": True}),

            # Tier 1 LiDAR Array depends on Tier 2 Optical Lens & Tier 2 Microcontroller
            ("CMP-RAD01", "CMP-LENS01", {"quantity": 8, "critical": True}),
            ("CMP-RAD01", "CMP-MICRO01", {"quantity": 2, "critical": True}),

            # Tier 2 Cell depends on Tier 3 Lithium Carbonate & Tier 3 Specialty Polymer
            ("CMP-CELL01", "CMP-LITH01", {"quantity": 5, "critical": True}),
            ("CMP-CELL01", "CMP-POLY01", {"quantity": 1, "critical": False}),

            # Tier 2 Wafer depends on Tier 3 High Purity Silicon
            ("CMP-WAFER01", "CMP-SIL01", {"quantity": 2, "critical": True}),
        ]
        for parent_id, child_id, props in sub_dependencies:
            session.run("""
                MATCH (parent:Component {id: $parent_id})
                MATCH (child:Component {id: $child_id})
                MERGE (parent)-[r:DEPENDS_ON]->(child)
                SET r.quantity = $quantity, r.critical = $critical
            """, parent_id=parent_id, child_id=child_id, quantity=props["quantity"], critical=props["critical"])

        print("\nCreating Supplier Manufacturing Relationships...")
        manufacturing = [
            ("SUP-TSMC", "CMP-CHIP01", {"lead_time_days": 60, "unit_cost": 450.0}),
            ("SUP-LG", "CMP-BAT01", {"lead_time_days": 21, "unit_cost": 7500.0}),
            ("SUP-LG", "CMP-CELL01", {"lead_time_days": 14, "unit_cost": 45.0}),
            ("SUP-FOX", "CMP-DISP01", {"lead_time_days": 14, "unit_cost": 1200.0}),
            ("SUP-FOX", "CMP-RAD01", {"lead_time_days": 30, "unit_cost": 850.0}),
            ("SUP-SUM", "CMP-WAFER01", {"lead_time_days": 45, "unit_cost": 120.0}),
            ("SUP-ZEISS", "CMP-LENS01", {"lead_time_days": 10, "unit_cost": 65.0}),
            ("SUP-ALB", "CMP-LITH01", {"lead_time_days": 90, "unit_cost": 18.0}),
            ("SUP-LYN", "CMP-RARE01", {"lead_time_days": 75, "unit_cost": 95.0}),
            ("SUP-VALE", "CMP-SIL01", {"lead_time_days": 40, "unit_cost": 32.0}),
        ]
        for s_id, c_id, props in manufacturing:
            session.run("""
                MATCH (s:Supplier {id: $s_id})
                MATCH (c:Component {id: $c_id})
                MERGE (s)-[r:MANUFACTURES]->(c)
                SET r.lead_time_days = $lead_time_days, r.unit_cost = $unit_cost
            """, s_id=s_id, c_id=c_id, lead_time_days=props["lead_time_days"], unit_cost=props["unit_cost"])

        print("\nCreating Sub-Contracting Relationships (Sub-tier Supplier Dependencies)...")
        subcontracts = [
            # TSMC relies on Sumco (Japan) for Silicon Wafers
            ("SUP-TSMC", "SUP-SUM", {"dependency_score": 0.95, "material": "Silicon Wafers"}),
            # LG Energy relies on Albemarle (Chile) for Raw Lithium
            ("SUP-LG", "SUP-ALB", {"dependency_score": 0.88, "material": "Lithium Carbonate"}),
            # Foxconn relies on Zeiss (Germany) for Precision Lenses
            ("SUP-FOX", "SUP-ZEISS", {"dependency_score": 0.75, "material": "Optical Lenses"}),
            # LG Energy relies on Lynas (Australia) for Rare Magnets
            ("SUP-LG", "SUP-LYN", {"dependency_score": 0.80, "material": "Rare Magnets"}),
        ]
        for s1_id, s2_id, props in subcontracts:
            session.run("""
                MATCH (s1:Supplier {id: $s1_id})
                MATCH (s2:Supplier {id: $s2_id})
                MERGE (s1)-[r:SUB_CONTRACTS]->(s2)
                SET r.dependency_score = $dependency_score, r.material = $material
            """, s1_id=s1_id, s2_id=s2_id, dependency_score=props["dependency_score"], material=props["material"])

        print("\nLinking Suppliers to Facilities & Locations...")
        facility_links = [
            ("SUP-TSMC", "FAC-TW01"),
            ("SUP-LG", "FAC-KR01"),
            ("SUP-SUM", "FAC-JP01"),
            ("SUP-FOX", "FAC-CN01"),
            ("SUP-ALB", "FAC-CL01"),
            ("SUP-LYN", "FAC-AU01"),
        ]
        for s_id, f_id in facility_links:
            session.run("""
                MATCH (s:Supplier {id: $s_id})
                MATCH (f:Facility {id: $f_id})
                MERGE (s)-[:OPERATES]->(f)
            """, s_id=s_id, f_id=f_id)

        location_links = [
            ("FAC-TW01", "LOC-TW"),
            ("FAC-KR01", "LOC-KR"),
            ("FAC-JP01", "LOC-JP"),
            ("FAC-CN01", "LOC-CN"),
            ("FAC-US01", "LOC-US"),
            ("FAC-CL01", "LOC-CL"),
            ("FAC-AU01", "LOC-AU"),
        ]
        for f_id, l_id in location_links:
            session.run("""
                MATCH (f:Facility {id: $f_id})
                MATCH (l:Location {id: $l_id})
                MERGE (f)-[:LOCATED_IN]->(l)
            """, f_id=f_id, l_id=l_id)

        print("\nCreating Disruption Impacts...")
        disruption_impacts = [
            ("DIS-01", "LOC-TW", {"impact_level": "TOTAL_SHUTDOWN", "delay_weeks": 4}),
            ("DIS-02", "FAC-CN01", {"impact_level": "PORT_CONTAINMENT", "delay_weeks": 2}),
            ("DIS-03", "FAC-CL01", {"impact_level": "OUTPUT_REDUCTION_60PCT", "delay_weeks": 6}),
        ]
        for d_id, target_id, props in disruption_impacts:
            session.run("""
                MATCH (d:Disruption {id: $d_id})
                OPTIONAL MATCH (l:Location {id: $target_id})
                OPTIONAL MATCH (f:Facility {id: $target_id})
                WITH d, COALESCE(l, f) AS target
                WHERE target IS NOT NULL
                MERGE (d)-[r:AFFECTS]->(target)
                SET r.impact_level = $impact_level, r.delay_weeks = $delay_weeks
            """, d_id=d_id, target_id=target_id, impact_level=props["impact_level"], delay_weeks=props["delay_weeks"])

        print("\nGetting seeded dataset summary...")
        res = session.run("""
            MATCH (n)
            RETURN labels(n)[0] AS label, count(n) AS node_count
            ORDER BY node_count DESC
        """)
        counts = {rec["label"]: rec["node_count"] for rec in res}
        
        rel_res = session.run("""
            MATCH ()-[r]->()
            RETURN type(r) AS rel_type, count(r) AS rel_count
            ORDER BY rel_count DESC
        """)
        rel_counts = {rec["rel_type"]: rec["rel_count"] for rec in rel_res}

        print("\n=======================================================")
        print(" SUCCESS: CognoDB Graph Database Seeded Successfully!")
        print("=======================================================")
        print(" Node Breakdown:")
        for label, cnt in counts.items():
            print(f"   - {label}: {cnt}")
        print("\n Relationship Breakdown:")
        for rtype, cnt in rel_counts.items():
            print(f"   - {rtype}: {cnt}")
        print("=======================================================\n")


def main():
    parser = argparse.ArgumentParser(description="Seed CognoDB Cloud instance with supply chain dataset.")
    parser.add_argument("--uri", default=COGNODB_URI, help="CognoDB Bolt URI (bolt+s://...)")
    parser.add_argument("--user", default=COGNODB_USER, help="CognoDB Username (default: cognodb)")
    parser.add_argument("--password", default=COGNODB_PASSWORD, help="CognoDB Password")
    parser.add_argument("--no-reset", action="store_true", help="Do not clear database before seeding")
    args = parser.parse_args()

    driver = get_driver(args.uri, args.user, args.password)
    try:
        seed_database(driver, reset=not args.no_reset)
    finally:
        driver.close()


if __name__ == "__main__":
    main()
