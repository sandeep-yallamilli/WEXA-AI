# WEXA AI — System Architecture & Technical Specifications

This document outlines the detailed system architecture, component design, data flow, and database integration strategy for **WEXA AI**, an enterprise graph database application built with **CognoDB Cloud** (openCypher over Bolt protocol).

---

## 1. System Overview & Component Diagram

```
+-----------------------------------------------------------------------------------+
|                                 USER / CLIENT BROWSER                             |
|  - Vis.js Force-Directed Interactive Graph Canvas                                 |
|  - Multi-Hop Dependency Inspector & Tree View                                     |
|  - Disruption & Risk Blast Radius Simulator                                       |
|  - Single Point of Failure (SPOF) Bottleneck Matrix                               |
|  - Live Cypher Workbench & SQL vs Graph Benchmark                                 |
+------------------------------------------+----------------------------------------+
                                           |
                                           | HTTP / REST (JSON)
                                           v
+------------------------------------------+----------------------------------------+
|                               FASTAPI BACKEND SERVER                              |
|  - REST Controllers (`/api/graph/*`, `/api/product/*`, `/api/risk/*`)            |
|  - Connection Manager (`backend/db.py`) with CognoDB Retry & Pooling              |
|  - Parameterized Cypher Query Engine (`backend/queries.py`)                      |
|  - Offline Built-in Mock Graph Provider (Fallback Mode)                          |
+------------------------------------------+----------------------------------------+
                                           |
                                           | Bolt Protocol (bolt+s://)
                                           v
+------------------------------------------+----------------------------------------+
|                               COGNODB CLOUD INSTANCE                              |
|  - openCypher Engine over Bolt 5.0 Protocol                                       |
|  - Managed Native Graph Storage                                                   |
|  - Graph Indexing & Uniqueness Schema Constraints                                 |
+-----------------------------------------------------------------------------------+
```

---

## 2. Component Layer Responsibilities

### 2.1 Data Layer: CognoDB Cloud & `seed.py`
- **Engine:** Managed openCypher database speaking Bolt 5.0+ protocol via official `neo4j` Python driver.
- **Seeder (`seed.py`):** Standalone CLI script that creates constraints, indexes, and loads 150+ nodes and 400+ relationships across multi-tier supply chain levels (Products, Components, Suppliers, Facilities, Locations, Disruptions).

### 2.2 Application Service Layer: FastAPI (`backend/main.py`)
- **Endpoints:**
  - `GET /api/health`: Monitors connectivity to CognoDB Cloud.
  - `GET /api/graph/overview`: Summarizes graph statistics (total nodes, total relationships, label breakdown).
  - `GET /api/graph/data`: Formats graph nodes and edges for Vis.js network rendering.
  - `GET /api/product/{prod_id}/dependency-tree`: Executes multi-hop Cypher traversal (`[*1..5]`).
  - `POST /api/risk/simulate`: Computes downstream risk blast radius and financial exposure.
  - `GET /api/bottlenecks`: Calculates supplier graph centrality and single points of failure.
  - `POST /api/cypher/execute`: Executes safe, parameterized custom Cypher queries.
  - `POST /api/admin/seed`: Re-seeds the database directly from the web interface.

### 2.3 Presentation Layer: Single Page App (`frontend/`)
- **Visualizer:** Vis.js Network rendering nodes colored by label type with real-time drag, zoom, label filtering, search focus, and property inspector drawer.
- **Design System:** Custom Dark Glassmorphism CSS layout with responsive grid cards and crisp metric widgets.

---

## 3. Data Dictionary & Entity Relationship Model

### Node Entities
1. **`Product`**: Finished manufactured items generating annual revenue.
   - Properties: `id` (String), `name` (String), `category` (String), `sku` (String), `annual_revenue` (Float), `target_margin` (Float).
2. **`Component`**: Parts, sub-assemblies, and raw materials across tiers 1 to 3.
   - Properties: `id` (String), `name` (String), `tier` (Integer), `type` (String), `unit_cost` (Float), `lead_time_days` (Integer), `criticality` (String).
3. **`Supplier`**: Component vendors, foundries, and mining companies.
   - Properties: `id` (String), `name` (String), `country` (String), `esg_score` (Integer), `reliability_rating` (Float), `tier` (Integer).
4. **`Facility`**: Fabs, gigafactories, and assembly plants.
   - Properties: `id` (String), `name` (String), `city` (String), `country` (String), `capacity_pct` (Integer), `status` (String).
5. **`Location`**: Geographic trade regions.
   - Properties: `id` (String), `name` (String), `region` (String), `risk_index` (Float).
6. **`Disruption`**: Geopolitical or climate hazard events.
   - Properties: `id` (String), `name` (String), `type` (String), `severity` (String), `description` (String), `active` (Boolean).

---

## 4. Security & Connection Handling

- **Credential Isolation:** Credentials are never hardcoded; they are read at runtime from `.env` environment variables (`COGNODB_URI`, `COGNODB_USER`, `COGNODB_PASSWORD`).
- **Connection Resiliency:** Connection pooling handles intermittent network latency with automatic acquisition timeouts.
- **Graceful Degradation:** If CognoDB Cloud is offline or credentials are unset, the system seamlessly activates an in-memory mock graph provider, ensuring non-breaking evaluation.
