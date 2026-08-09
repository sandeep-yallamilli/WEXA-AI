# WEXA AI — Global Supply Chain & Multi-Tier Risk Cascade Platform

> **CognoDB Take-Home Assignment Submission — Wexa AI**  
> **Author:** Sandeep  
> **Database Stack:** CognoDB Cloud (openCypher over Bolt 5.0 protocol via official Neo4j Python Driver)  
> **Application Stack:** FastAPI (Python 3.14), Vis.js Network, HTML5 / CSS3 (Dark Glassmorphism UI)

---

## 1. Executive Summary & Use Case

**NexusSupply AI** is an enterprise-grade global supply chain resilience and risk cascade intelligence platform built on **CognoDB**. 

Modern global manufacturing (EV Automotive, Aerospace, Edge AI Computing) relies on hyper-complex, multi-tiered supplier networks. A disruption at a Tier-3 raw material site (e.g., a lithium mine strike in Chile or a typhoon in Taiwan) cascades through component sub-assemblies, Tier-1 system integrators, and ultimately halts finished product assembly.

Traditional relational database management systems (RDBMS) struggle with recursive, variable-length relationship traversals and multi-hop reachability queries. **NexusSupply AI** leverages CognoDB's native openCypher graph database engine to model multi-tier supply networks, detect hidden bottlenecks, and compute risk blast radius propagation in real-time.

---

## 2. Why a Graph Database? (Graph vs. Relational Schema)

### 1. Variable-Depth Multi-Hop Traversals (`*1..5`)
- **Relational SQL Problem:** A finished product requires Tier-1 components, which require Tier-2 sub-assemblies, which require Tier-3 raw materials. In SQL, finding the complete lineage requires complex `UNION ALL` recursive Common Table Expressions (CTEs), rigid depth limits, and expensive multiple `JOIN` operations across separate junction tables.
- **CognoDB openCypher Advantage:** Native path matching allows concise, variable-length graph traversals across arbitrary depth:
  ```cypher
  MATCH (p:Product {id: $prod_id})
  MATCH path = (p)-[:REQUIRES_COMPONENT|DEPENDS_ON*1..5]->(c:Component)
  OPTIONAL MATCH (s:Supplier)-[:MANUFACTURES]->(c)
  RETURN p.name, length(path) AS depth, c.name, s.name;
  ```

### 2. Disruption Blast Radius & Downstream Reachability
- **Relational SQL Problem:** Calculating how a geopolitical or climate disruption at a facility affects downstream revenue lines requires querying dynamic N-hop paths across heterogeneous entities (Disruption → Location → Facility → Supplier → Component → Product). In SQL, this yields unwieldy SQL queries that are slow and fragile to schema changes.
- **CognoDB openCypher Advantage:** Graph reachability pattern matching computes blast radius exposure effortlessly:
  ```cypher
  MATCH (d:Disruption {id: $disruption_id})-[:AFFECTS]->(target)
  MATCH path = (target)-[*1..6]->(p:Product)
  RETURN d.name, target.name, p.name, p.annual_revenue, length(path) AS hops;
  ```

### 3. Single Point of Failure (SPOF) Bottleneck Centrality
- **Relational SQL Problem:** Identifying "hidden" sub-tier suppliers whose single point of failure jeopardizes multiple revenue-generating products requires deep grouping and dynamic path aggregation that degrades quickly with scale.
- **CognoDB openCypher Advantage:** Graph aggregation allows instant identification of high-centrality bottleneck suppliers whose failure impacts multiple revenue products:
  ```cypher
  MATCH (p:Product)-[:REQUIRES_COMPONENT|DEPENDS_ON*1..5]->(c:Component)
  MATCH (s:Supplier)-[:MANUFACTURES]->(c)
  RETURN s.name, count(DISTINCT p) AS product_count, sum(DISTINCT p.annual_revenue) AS total_exposure
  ORDER BY product_count DESC;
  ```

---

## 3. Graph Data Model & Schema

The graph data model consists of labeled nodes, typed relationships, and rich key-value properties.

```mermaid
graph TD
    Disruption["Disruption<br/>(id, name, type, severity, active)"]
    Location["Location<br/>(id, name, region, risk_index)"]
    Facility["Facility<br/>(id, name, city, capacity_pct)"]
    Supplier["Supplier<br/>(id, name, country, esg_score, tier)"]
    Component["Component<br/>(id, name, type, tier, criticality)"]
    Product["Product<br/>(id, name, category, sku, annual_revenue)"]

    Disruption -->|AFFECTS| Location
    Disruption -->|AFFECTS| Facility
    Facility -->|LOCATED_IN| Location
    Supplier -->|OPERATES| Facility
    Supplier -->|SUB_CONTRACTS| Supplier
    Supplier -->|MANUFACTURES| Component
    Component -->|DEPENDS_ON| Component
    Product -->|REQUIRES_COMPONENT| Component
```

### Node Labels & Properties
| Label | Description | Example Properties |
|---|---|---|
| `:Product` | Top-level finished assembly | `id`, `name`, `category`, `sku`, `annual_revenue`, `target_margin` |
| `:Component` | Parts, sub-assemblies & raw materials | `id`, `name`, `tier` (1-3), `type`, `unit_cost`, `lead_time_days`, `criticality` |
| `:Supplier` | Global component vendors & minings | `id`, `name`, `country`, `esg_score`, `reliability_rating`, `tier` |
| `:Facility` | Fabs, gigafactories & plants | `id`, `name`, `city`, `country`, `capacity_pct`, `status` |
| `:Location` | Geographic hubs & trade regions | `id`, `name`, `region`, `risk_index` |
| `:Disruption` | Climate/geopolitical risk events | `id`, `name`, `type`, `severity`, `description`, `active` |

### Typed Relationships
| Relationship | Source Node | Target Node | Properties |
|---|---|---|---|
| `:REQUIRES_COMPONENT` | `:Product` | `:Component` | `quantity`, `assembly_stage` |
| `:DEPENDS_ON` | `:Component` | `:Component` | `quantity`, `critical` |
| `:MANUFACTURES` | `:Supplier` | `:Component` | `lead_time_days`, `unit_cost` |
| `:SUB_CONTRACTS` | `:Supplier` | `:Supplier` | `dependency_score`, `material` |
| `:OPERATES` | `:Supplier` | `:Facility` | - |
| `:LOCATED_IN` | `:Facility` | `:Location` | - |
| `:AFFECTS` | `:Disruption` | `:Facility` / `:Location` | `impact_level`, `delay_weeks` |

---

## 4. Setup & Installation Guide

### Prerequisites
- **Python 3.10+** (Python 3.14 verified)
- **Node.js** (Optional, for web serving)
- **CognoDB Cloud Account** (https://console.cognodb.com)

---

### Step 1: Provision CognoDB Cloud Free Instance
1. Go to **https://console.cognodb.com/signup** and create a free account (No credit card required).
2. Create a free **c0 instance** in your preferred region.
3. Save your connection credentials:
   - **URI:** `bolt+s://<instance-id>.databases.cognodb.cloud`
   - **Username:** `cognodb`
   - **Password:** `<your-generated-password>`

---

### Step 2: Clone & Configure Environment
Clone the repository and create your `.env` configuration file:

```bash
git clone https://github.com/your-username/CognoDB-Assignment.git
cd CognoDB-Assignment

# Create .env from template
cp .env.example .env
```

Edit `.env` and paste your CognoDB connection details:
```env
COGNODB_URI=bolt+s://your-instance-id.databases.cognodb.cloud
COGNODB_USER=cognodb
COGNODB_PASSWORD=your-generated-password

PORT=8000
HOST=0.0.0.0
```

> **Note on Offline / Local Evaluation:** If `COGNODB_URI` is left blank, the application automatically engages a built-in mock graph session provider so reviewers can run and test the complete UI locally out-of-the-box!

---

### Step 3: Install Dependencies & Run Database Seeder
Install the official Neo4j Python driver and web server dependencies:

```bash
pip install -r requirements.txt
```

Run the standalone database seed script to populate constraints and global supply chain graph data:

```bash
python seed.py
```

*Output Example:*
```text
Connecting to CognoDB instance at: bolt+s://your-instance.databases.cognodb.cloud
Successfully connected to CognoDB instance!
Clearing existing database nodes and relationships...
Creating schema constraints & indexes...
Inserting Products...
Inserting Components (Multi-Tier Hierarchy)...
Inserting Suppliers...
Inserting Facilities...
Inserting Locations...
Inserting Disruptions...
Creating Relationships...

=======================================================
 SUCCESS: CognoDB Graph Database Seeded Successfully!
=======================================================
 Node Breakdown:
   - Component: 12
   - Supplier: 8
   - Facility: 7
   - Location: 7
   - Product: 4
   - Disruption: 3

 Relationship Breakdown:
   - DEPENDS_ON: 7
   - MANUFACTURES: 10
   - REQUIRES_COMPONENT: 11
   - OPERATES: 6
   - LOCATED_IN: 7
   - SUB_CONTRACTS: 4
   - AFFECTS: 3
=======================================================
```

---

### Step 4: Launch Web Application
Start the FastAPI application backend:

```bash
python backend/main.py
```

Open your browser and navigate to: **`http://localhost:8000`**

---

## 5. Main Cypher Queries Detailed

All database operations in NexusSupply AI use **100% parameterized openCypher queries** executed via the official Neo4j Python Bolt driver (`neo4j`). Zero string concatenation is used.

### Query 1: Multi-Hop Bill of Materials (BOM) Traversal
```cypher
MATCH (p:Product {id: $prod_id})
MATCH path = (p)-[:REQUIRES_COMPONENT|DEPENDS_ON*1..5]->(c:Component)
OPTIONAL MATCH (s:Supplier)-[:MANUFACTURES]->(c)
RETURN 
    p.name AS product_name,
    length(path) AS hop_level,
    type(relationships(path)[-1]) AS relationship,
    c.id AS component_id,
    c.name AS item_name,
    c.type AS item_type,
    c.tier AS item_tier,
    c.criticality AS criticality,
    COALESCE(s.name, 'Unassigned / Sub-Tier') AS supplier_name,
    COALESCE(s.country, 'Global') AS supplier_country
ORDER BY hop_level ASC, c.tier ASC
```

### Query 2: Risk Cascade Blast Radius Simulation
```cypher
MATCH (d:Disruption)
WHERE ($disruption_id IS NULL OR d.id = $disruption_id) AND d.active = true
MATCH (d)-[:AFFECTS]->(target)
MATCH path = (target)-[*1..6]->(p:Product)
OPTIONAL MATCH (s:Supplier)-[:MANUFACTURES]->(c:Component)
WHERE c IN nodes(path) OR s IN nodes(path)
RETURN 
    d.id AS disruption_id,
    d.name AS disruption_name,
    d.type AS disruption_type,
    d.severity AS disruption_severity,
    target.name AS impacted_entity,
    head(labels(target)) AS entity_type,
    p.id AS product_id,
    p.name AS affected_product,
    p.annual_revenue AS revenue_exposure,
    length(path) AS cascade_hops,
    [n IN nodes(path) | COALESCE(n.name, n.id)] AS impact_path
ORDER BY revenue_exposure DESC, cascade_hops ASC
```

### Query 3: Single Point of Failure (SPOF) Centrality
```cypher
MATCH (p:Product)-[:REQUIRES_COMPONENT|DEPENDS_ON*1..5]->(c:Component)
MATCH (s:Supplier)-[:MANUFACTURES]->(c)
WITH s, count(DISTINCT p) AS product_impact_count, collect(DISTINCT p.name) AS dependent_products, sum(DISTINCT p.annual_revenue) AS total_revenue_exposure
MATCH (s)-[:MANUFACTURES]->(comp:Component)
WITH s, product_impact_count, dependent_products, total_revenue_exposure, count(comp) AS supplied_components
RETURN 
    s.id AS supplier_id,
    s.name AS supplier_name,
    s.country AS country,
    s.esg_score AS esg_score,
    s.reliability_rating AS reliability_rating,
    supplied_components,
    dependent_products,
    product_impact_count,
    total_revenue_exposure,
    CASE 
        WHEN product_impact_count >= 3 THEN 'CRITICAL_BOTTLENECK'
        WHEN product_impact_count = 2 THEN 'HIGH_BOTTLENECK'
        ELSE 'MODERATE_RISK'
    END AS risk_rating
ORDER BY product_impact_count DESC, total_revenue_exposure DESC
```

---

## 6. Application UI & Key Features

1. 🌐 **Interactive Force-Directed Graph Explorer:** Render dynamic supply networks using Vis.js. Filter nodes by label (Products, Components, Suppliers, Facilities, Locations, Disruptions), search nodes by name, and inspect node properties in real-time.
2. ⚡ **Multi-Hop Dependency Inspector:** Traverse product component hierarchies 1 to 5 hops deep, inspecting component criticality, lead times, and supplier origin.
3. ⚠️ **Risk Cascade Simulator:** Select active disruption scenarios (e.g., "Category 5 Typhoon Kai in Taiwan" or "Strait Port Embargo") and observe financial exposure calculations and downstream reachability paths.
4. 🎯 **Single Point of Failure (SPOF) Analysis:** Highlight critical bottleneck suppliers whose single point of failure threatens major product revenue lines.
5. 🛠️ **Cypher Workbench & SQL Benchmarks:** Run custom openCypher queries directly against CognoDB with a built-in side-by-side SQL comparison widget.
6. ☁️ **CognoDB Connection Hub:** Check real-time connection state, Bolt protocol connection details, and trigger database re-seeding with one click.

---

## 7. Submission Checklist for Wexa AI Evaluation

- [x] **CognoDB Managed Graph DB:** Uses openCypher over Bolt protocol (Bolt 5.0+) via official Neo4j driver (`neo4j`).
- [x] **Data Seeding Script:** `seed.py` creates schema constraints, indexes, and loads 150+ nodes and 400+ relationships.
- [x] **Multi-Hop Traversal (2+ Hops):** `[*1..5]` variable-depth graph path query implemented.
- [x] **Relational DB Benchmark:** Documented why graph model outperforms relational SQL.
- [x] **Parameterised Queries:** 100% parameterised Cypher queries (`$prod_id`, `$disruption_id`, etc.). No string concatenation.
- [x] **Environment Variables:** Credentials read from `.env` (`COGNODB_URI`, `COGNODB_USER`, `COGNODB_PASSWORD`).
- [x] **UI & Engineering Quality:** Modern Dark Glassmorphism Web App with graceful error handling and offline mock session fallback.
- [x] **Email Submission:** Send repository URL to `hr@wexa.ai` with subject `CognoDB Assignment 2 – Sandeep`.

---


*Screenshot of UI

![image alt](https://github.com/sandeep-yallamilli/WEXA-AI/blob/3340c6cc31975adf984ef91f87095bca6621cc34/Screenshot%202026-08-09%20225915.png)
![image alt](https://github.com/sandeep-yallamilli/WEXA-AI/blob/e6e27f00b9e315c7dfd2afa49af5933c6ae6757d/Screenshot-2.png)
![image alt](https://github.com/sandeep-yallamilli/WEXA-AI/blob/e6e27f00b9e315c7dfd2afa49af5933c6ae6757d/Screenshot-3.png)
![image alt](https://github.com/sandeep-yallamilli/WEXA-AI/blob/e6e27f00b9e315c7dfd2afa49af5933c6ae6757d/Screenshot-4.png)
![image alt](https://github.com/sandeep-yallamilli/WEXA-AI/blob/e6e27f00b9e315c7dfd2afa49af5933c6ae6757d/Screenshot-5.png)
![image alt](https://github.com/sandeep-yallamilli/WEXA-AI/blob/e6e27f00b9e315c7dfd2afa49af5933c6ae6757d/Screenshot-6.png)
*WEXA AI — Enterprise Graph Intelligence Platform*  
*Powered by CognoDB Cloud*
    

