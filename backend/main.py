import os
import sys

# Ensure root directory is on python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from typing import Dict, Any, Optional, List
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel

# Internal modules
from backend.db import check_db_connection, run_cypher_query, get_driver
from backend.queries import (
    MULTI_HOP_DEPENDENCY_QUERY,
    RISK_CASCADE_BLAST_RADIUS_QUERY,
    SINGLE_POINT_OF_FAILURE_QUERY,
    FULL_GRAPH_NETWORK_QUERY,
    CYPHER_VS_SQL_COMPARISON
)

app = FastAPI(
    title="NexusSupply AI API — CognoDB Graph Engine",
    description="REST API backend for Enterprise Global Supply Chain & Risk Cascade Graph Platform using CognoDB openCypher.",
    version="1.0.0"
)

# Enable CORS for local development & hosted demo access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CypherRequest(BaseModel):
    query: str
    parameters: Optional[Dict[str, Any]] = {}


class RiskSimulateRequest(BaseModel):
    disruption_id: Optional[str] = None


@app.get("/api/health")
def api_health():
    """Check connection status to CognoDB Cloud instance."""
    return check_db_connection()


@app.get("/api/graph/overview")
def api_graph_overview():
    """Retrieve node label counts and relationship metrics from CognoDB."""
    try:
        nodes = run_cypher_query("""
            MATCH (n)
            RETURN labels(n)[0] AS label, count(n) AS count
            ORDER BY count DESC
        """)
        rels = run_cypher_query("""
            MATCH ()-[r]->()
            RETURN type(r) AS rel_type, count(r) AS count
            ORDER BY count DESC
        """)
        total_nodes = sum(rec.get("count", 0) for rec in nodes)
        total_rels = sum(rec.get("count", 0) for rec in rels)

        return {
            "total_nodes": total_nodes,
            "total_relationships": total_rels,
            "node_labels": nodes,
            "relationship_types": rels
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/graph/data")
def api_graph_data(limit: int = 150):
    """Fetch nodes and edges formatted for 2D Force-Directed Graph Visualizer."""
    try:
        cypher = """
            MATCH (n)
            OPTIONAL MATCH (n)-[r]->(m)
            RETURN n, r, m
            LIMIT $limit
        """
        records = run_cypher_query(cypher, {"limit": limit})

        nodes_dict = {}
        edges_list = []

        for rec in records:
            # Process source node n
            n = rec.get("n")
            if n and isinstance(n, dict):
                n_id = n.get("properties", {}).get("id") or n.get("id")
                if n_id and n_id not in nodes_dict:
                    labels = n.get("labels", ["Entity"])
                    primary_label = labels[0] if labels else "Entity"
                    props = n.get("properties", {})
                    nodes_dict[n_id] = {
                        "id": n_id,
                        "label": props.get("name") or n_id,
                        "group": primary_label,
                        "title": f"<b>{props.get('name', n_id)}</b><br/>Type: {primary_label}",
                        "properties": props
                    }

            # Process target node m
            m = rec.get("m")
            if m and isinstance(m, dict):
                m_id = m.get("properties", {}).get("id") or m.get("id")
                if m_id and m_id not in nodes_dict:
                    labels = m.get("labels", ["Entity"])
                    primary_label = labels[0] if labels else "Entity"
                    props = m.get("properties", {})
                    nodes_dict[m_id] = {
                        "id": m_id,
                        "label": props.get("name") or m_id,
                        "group": primary_label,
                        "title": f"<b>{props.get('name', m_id)}</b><br/>Type: {primary_label}",
                        "properties": props
                    }

            # Process relationship r
            r = rec.get("r")
            if r and isinstance(r, dict) and n and m:
                source_id = n.get("properties", {}).get("id") or n.get("id")
                target_id = m.get("properties", {}).get("id") or m.get("id")
                if source_id and target_id:
                    edges_list.append({
                        "from": source_id,
                        "to": target_id,
                        "label": r.get("type", "RELATED_TO"),
                        "arrows": "to",
                        "properties": r.get("properties", {})
                    })

        return {
            "nodes": list(nodes_dict.values()),
            "edges": edges_list
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/product/{prod_id}/dependency-tree")
def api_product_dependency_tree(prod_id: str):
    """Execute Multi-Hop Cypher Traversal Query for product BOM breakdown."""
    try:
        records = run_cypher_query(MULTI_HOP_DEPENDENCY_QUERY, {"prod_id": prod_id})
        return {
            "product_id": prod_id,
            "hop_count": max([r.get("hop_level", 1) for r in records], default=0),
            "dependencies": records
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/risk/simulate")
def api_risk_simulate(req: RiskSimulateRequest):
    """Execute Risk Cascade Blast Radius simulation query across CognoDB graph."""
    try:
        records = run_cypher_query(RISK_CASCADE_BLAST_RADIUS_QUERY, {"disruption_id": req.disruption_id})
        total_revenue = sum(set(r.get("revenue_exposure", 0) for r in records))
        return {
            "disruption_filter": req.disruption_id,
            "affected_products_count": len(set(r.get("product_id") for r in records if r.get("product_id"))),
            "total_revenue_exposure": total_revenue,
            "cascades": records
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/bottlenecks")
def api_bottlenecks():
    """Retrieve Single Point of Failure (SPOF) high-centrality suppliers."""
    try:
        records = run_cypher_query(SINGLE_POINT_OF_FAILURE_QUERY)
        return {
            "bottlenecks": records
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/cypher/execute")
def api_cypher_execute(req: CypherRequest):
    """Safely execute custom Cypher query with parameterization."""
    # Basic safety check to prevent malicious database drop in demo
    query_upper = req.query.upper()
    if "DELETE" in query_upper and "DETACH" in query_upper and "MATCH (N)" in query_upper:
        raise HTTPException(status_code=400, detail="Database reset query is disabled in Cypher workbench. Use /api/admin/seed endpoint instead.")

    try:
        records = run_cypher_query(req.query, req.parameters or {})
        return {
            "query": req.query,
            "parameters": req.parameters,
            "record_count": len(records),
            "records": records
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Cypher Error: {str(e)}")


@app.get("/api/benchmark/sql-vs-cypher")
def api_benchmark():
    """Return SQL vs Cypher comparative benchmarks and code snippets."""
    return CYPHER_VS_SQL_COMPARISON


@app.post("/api/admin/seed")
def api_admin_seed():
    """Trigger seed database loading script directly from UI."""
    try:
        from seed import get_driver as seed_get_driver, seed_database
        driver = get_driver()
        if driver is None:
            # Fallback for mock mode
            return {"status": "MOCK_SEEDED", "message": "Loaded in-memory mock dataset."}
        
        seed_database(driver, reset=True)
        return {"status": "SUCCESS", "message": "CognoDB database re-seeded successfully with 150+ nodes and relationships."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Seeding failed: {str(e)}")


# Serve static frontend application
frontend_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_path):
    app.mount("/static", StaticFiles(directory=frontend_path), name="static")

    @app.get("/")
    def serve_frontend_index():
        index_file = os.path.join(frontend_path, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file)
        return JSONResponse({"message": "NexusSupply AI API is running. Frontend static file index.html not found."})

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon():
        favicon_path = os.path.join(frontend_path, "favicon.ico")
        if os.path.exists(favicon_path):
            return FileResponse(favicon_path)
        return Response(status_code=204)


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    host = os.getenv("HOST", "0.0.0.0")
    print(f"Starting NexusSupply AI CognoDB Server at http://{host}:{port}")
    uvicorn.run("backend.main:app", host=host, port=port, reload=True)
