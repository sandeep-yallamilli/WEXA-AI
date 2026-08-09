# WEXA AI — openCypher Query Library & Relational SQL Benchmark

This document details the core openCypher queries powering **WEXA AI** on **CognoDB Cloud** and provides side-by-side performance benchmarks against traditional Relational SQL.

---

## 1. Multi-Hop Dependency Traversal Query

### openCypher (CognoDB Cloud)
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
ORDER BY hop_level ASC, c.tier ASC;
```

### Relational SQL Equivalent (PostgreSQL / MySQL)
```sql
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
```

---

## 2. Downstream Risk Blast Radius Propagation Query

### openCypher (CognoDB Cloud)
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
ORDER BY revenue_exposure DESC, cascade_hops ASC;
```

---

## 3. Single Point of Failure (SPOF) Supplier Centrality Query

### openCypher (CognoDB Cloud)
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
ORDER BY product_impact_count DESC, total_revenue_exposure DESC;
```

---

## 4. Key Takeaways: Why Graph Beats Relational Schema

1. **Expressiveness:** OpenCypher pattern matching `(p)-[*1..5]->(c)` expresses multi-hop traversals in 3 lines compared to 30+ lines of fragile recursive SQL CTEs.
2. **Schema Flexibility:** Adding heterogeneous node types (Facilities, Locations, Ports, Disruptions) requires no structural alterations or junction table migrations.
3. **Execution Speed:** Index-free adjacency ensures traversal queries operate in $O(k)$ time proportional to the subgraph size rather than scanning relational tables via $O(N \log N)$ index joins.
