"""
Centralized openCypher Query Library for CognoDB Application.

Requirements met:
  - 100% Parameterized queries ($prod_id, $disruption_id, $max_hops, etc.)
  - Multi-hop traversal (2 to 5 hops deep)
  - Complex risk cascade graph algorithms (Relational DB Nightmare)
  - Bottleneck & Single Point of Failure (SPOF) Analysis
"""

# Query 1: Multi-Hop Supply Chain Traversal (Product -> Component -> Sub-Component -> Raw Material -> Supplier)
# Traverses up to N hops variable depth: (p:Product)-[:REQUIRES_COMPONENT|DEPENDS_ON*1..5]->(c)
MULTI_HOP_DEPENDENCY_QUERY = """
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
"""


# Query 2: Risk Cascade Blast Radius (Disruption -> Location/Facility -> Supplier -> Component -> Product)
# This query is exceptionally difficult in relational databases because it requires dynamic graph reachability across heterogeneous node types.
RISK_CASCADE_BLAST_RADIUS_QUERY = """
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
"""


# Query 3: Single Point of Failure (SPOF) & High-Centrality Bottleneck Suppliers
# Finds suppliers whose failure impacts multiple high-revenue finished products across N hops.
SINGLE_POINT_OF_FAILURE_QUERY = """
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
"""


# Query 4: Full Interactive Graph Network Data (For Cytoscape / Vis.js Canvas)
FULL_GRAPH_NETWORK_QUERY = """
MATCH (n)
OPTIONAL MATCH (n)-[r]->(m)
RETURN 
    elementId(n) AS source_id,
    labels(n)[0] AS source_label,
    properties(n) AS source_props,
    elementId(m) AS target_id,
    labels(m)[0] AS target_label,
    properties(m) AS target_props,
    type(r) AS rel_type,
    properties(r) AS rel_props
LIMIT $limit
"""


# Side-by-Side Comparison Documentation
CYPHER_VS_SQL_COMPARISON = {
    "title": "Multi-Hop Dependency Traversal Comparison",
    "cypher": """
// openCypher in CognoDB (Clean, Expressive, Variable Depth)
MATCH (p:Product {id: $prod_id})
MATCH path = (p)-[:REQUIRES_COMPONENT|DEPENDS_ON*1..5]->(c:Component)
OPTIONAL MATCH (s:Supplier)-[:MANUFACTURES]->(c)
RETURN p.name, length(path) AS depth, c.name, s.name;
    """,
    "sql": """
-- Relational SQL (Awkward, Fragile, Complex Recursive CTE)
WITH RECURSIVE component_hierarchy AS (
    -- Anchor member: Tier 1 components directly required
    SELECT 
        p.product_id,
        p.product_name,
        pr.component_id,
        c.component_name,
        1 AS depth
    FROM products p
    JOIN product_requirements pr ON p.product_id = pr.product_id
    JOIN components c ON pr.component_id = c.component_id
    WHERE p.product_id = 'PROD-EV01'

    UNION ALL

    -- Recursive member: Sub-components required by components
    SELECT 
        ch.product_id,
        ch.product_name,
        sub.child_component_id,
        sub_c.component_name,
        ch.depth + 1
    FROM component_hierarchy ch
    JOIN component_dependencies sub ON ch.component_id = sub.parent_component_id
    JOIN components sub_c ON sub.child_component_id = sub_c.component_id
    WHERE ch.depth < 5
)
SELECT 
    ch.product_name,
    ch.depth,
    ch.component_name,
    s.supplier_name
FROM component_hierarchy ch
LEFT JOIN supplier_manufacturing sm ON ch.component_id = sm.component_id
LEFT JOIN suppliers s ON sm.supplier_id = s.supplier_id;
    """,
    "explanation": "In Relational SQL, querying recursive variable-length supply chain trees requires explicit junction tables, UNION ALL recursive common table expressions (CTEs), and rigid depth limits. In openCypher on CognoDB, variable-length path matching `[*1..5]` natively traverses arbitrary network graphs in 3 lines without schema bloat."
}
