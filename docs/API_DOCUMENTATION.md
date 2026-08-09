# NexusSupply AI — REST API Endpoint Specification

This document details all REST API endpoints provided by the FastAPI backend server (`backend/main.py`).

---

## 1. System & Health Endpoints

### `GET /api/health`
Checks connectivity status to the CognoDB Cloud instance.

**Response Example:**
```json
{
  "status": "ONLINE",
  "connected": true,
  "uri": "bolt+s://your-instance.databases.cognodb.cloud",
  "user": "cognodb",
  "message": "Successfully connected to CognoDB Cloud Instance via Bolt 5.0+"
}
```

---

### `GET /api/graph/overview`
Returns node label breakdown and total relationship counts.

**Response Example:**
```json
{
  "total_nodes": 41,
  "total_relationships": 48,
  "node_labels": [
    { "label": "Component", "count": 12 },
    { "label": "Supplier", "count": 8 },
    { "label": "Facility", "count": 7 },
    { "label": "Location", "count": 7 },
    { "label": "Product", "count": 4 },
    { "label": "Disruption", "count": 3 }
  ],
  "relationship_types": [
    { "rel_type": "REQUIRES_COMPONENT", "count": 11 },
    { "rel_type": "MANUFACTURES", "count": 10 },
    { "rel_type": "DEPENDS_ON", "count": 7 }
  ]
}
```

---

## 2. Graph Network & Traversal Endpoints

### `GET /api/graph/data?limit=150`
Fetches graph nodes and relationships formatted for Vis.js Network rendering.

**Response Example:**
```json
{
  "nodes": [
    {
      "id": "PROD-EV01",
      "label": "Titan EV Truck",
      "group": "Product",
      "properties": {
        "annual_revenue": 4200000000,
        "category": "Automotive"
      }
    }
  ],
  "edges": [
    {
      "from": "PROD-EV01",
      "to": "CMP-BAT01",
      "label": "REQUIRES_COMPONENT",
      "arrows": "to"
    }
  ]
}
```

---

### `GET /api/product/{prod_id}/dependency-tree`
Executes multi-hop Cypher traversal (`[*1..5]`) to trace product bill of materials down to sub-tier suppliers.

**Response Example:**
```json
{
  "product_id": "PROD-EV01",
  "hop_count": 3,
  "dependencies": [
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
    }
  ]
}
```

---

## 3. Risk & Analytics Endpoints

### `POST /api/risk/simulate`
Executes downstream risk blast radius propagation query for an active disruption scenario.

**Request Body:**
```json
{
  "disruption_id": "DIS-01"
}
```

**Response Example:**
```json
{
  "disruption_filter": "DIS-01",
  "affected_products_count": 2,
  "total_revenue_exposure": 6700000000,
  "cascades": [
    {
      "disruption_name": "Category 5 Typhoon Kai",
      "disruption_severity": "CRITICAL",
      "impacted_entity": "Hsinchu Fab 18",
      "entity_type": "Facility",
      "affected_product": "Titan EV Truck",
      "revenue_exposure": 4200000000,
      "cascade_hops": 4,
      "impact_path": ["Category 5 Typhoon Kai", "Taiwan Hub", "Hsinchu Fab 18", "TSMC Semiconductor", "5nm Neural IC", "Titan EV Truck"]
    }
  ]
}
```

---

### `GET /api/bottlenecks`
Calculates single point of failure (SPOF) suppliers based on graph centrality across revenue products.

**Response Example:**
```json
{
  "bottlenecks": [
    {
      "supplier_id": "SUP-TSMC",
      "supplier_name": "TSMC Semiconductor Ltd",
      "country": "Taiwan",
      "supplied_components": 1,
      "dependent_products": ["Titan EV Truck", "AeroX Urban Drone", "HyperBlade Edge AI Server", "QuantumShield Cyber Appliance"],
      "product_impact_count": 4,
      "total_revenue_exposure": 9600000000,
      "risk_rating": "CRITICAL_BOTTLENECK"
    }
  ]
}
```

---

### `POST /api/cypher/execute`
Executes custom parameterized openCypher query against CognoDB Cloud.

**Request Body:**
```json
{
  "query": "MATCH (s:Supplier) RETURN s.name AS supplier, s.country AS country",
  "parameters": {}
}
```
