/**
 * NexusSupply AI — Frontend JavaScript Controller
 * Interacts with CognoDB FastAPI backend and manages interactive Vis.js graph visualizer.
 */

const API_BASE = ""; // Relative path to current server

let networkInstance = null;
let graphDataNodes = null;
let graphDataEdges = null;

document.addEventListener("DOMContentLoaded", () => {
    checkHealth();
    loadOverview();
    initGraphExplorer();
    loadBottlenecks();
    loadBenchmark();
    loadSampleCypherQuery();
});

// Tab Switching Navigation
function switchTab(tabId) {
    document.querySelectorAll(".tab-content").forEach(el => el.classList.remove("active"));
    document.querySelectorAll(".nav-btn").forEach(btn => btn.classList.remove("active"));

    const selectedTab = document.getElementById(`tab-${tabId}`);
    if (selectedTab) selectedTab.classList.add("active");

    const activeNav = Array.from(document.querySelectorAll(".nav-btn")).find(btn => btn.getAttribute("onclick").includes(tabId));
    if (activeNav) activeNav.classList.add("active");

    if (tabId === "explorer" && networkInstance) {
        setTimeout(() => networkInstance.fit(), 200);
    }
}

// 1. Connection Health Check
async function checkHealth() {
    const badge = document.getElementById("db-status-badge");
    const statusText = document.getElementById("db-status-text");
    const detailsBox = document.getElementById("connection-details-box");

    try {
        const res = await fetch(`${API_BASE}/api/health`);
        const data = await res.json();

        badge.className = "status-badge";
        if (data.connected && data.status === "ONLINE") {
            badge.classList.add("online");
            statusText.innerText = "Connected to CognoDB Cloud";
        } else if (data.status === "OFFLINE_OR_MOCK") {
            badge.classList.add("mock");
            statusText.innerText = "Local Mock Mode (Offline)";
        } else {
            badge.classList.add("offline");
            statusText.innerText = "CognoDB Unreachable";
        }

        if (detailsBox) {
            detailsBox.innerHTML = `
                <div class="inspect-prop-row"><span>Status:</span> <strong>${data.status}</strong></div>
                <div class="inspect-prop-row"><span>Connected:</span> <strong>${data.connected ? 'YES' : 'NO (Mock Session)'}</strong></div>
                <div class="inspect-prop-row"><span>Bolt Connection URI:</span> <code>${data.uri}</code></div>
                <div class="inspect-prop-row"><span>Database User:</span> <code>${data.user}</code></div>
                <div class="inspect-prop-row"><span>Message:</span> <span>${data.message}</span></div>
            `;
        }
    } catch (err) {
        badge.className = "status-badge offline";
        statusText.innerText = "Server Error";
        console.error("Health check error:", err);
    }
}

// 2. Metrics & Overview Summary
async function loadOverview() {
    try {
        const res = await fetch(`${API_BASE}/api/graph/overview`);
        const data = await res.json();

        document.getElementById("metric-nodes").innerText = data.total_nodes || "--";
        document.getElementById("metric-rels").innerText = data.total_relationships || "--";
    } catch (err) {
        console.error("Overview error:", err);
    }
}

// 3. Interactive Force-Directed Graph Explorer (Vis.js)
async function initGraphExplorer() {
    const container = document.getElementById("vis-graph-canvas");
    if (!container) return;

    try {
        const res = await fetch(`${API_BASE}/api/graph/data?limit=150`);
        const data = await res.json();

        const colorMap = {
            "Product": { background: "#3b82f6", border: "#1d4ed8" },
            "Component": { background: "#10b981", border: "#047857" },
            "Supplier": { background: "#8b5cf6", border: "#6d28d9" },
            "Facility": { background: "#f59e0b", border: "#b45309" },
            "Location": { background: "#06b6d4", border: "#0e7490" },
            "Disruption": { background: "#ef4444", border: "#b91c1c" }
        };

        const formattedNodes = data.nodes.map(n => {
            const colors = colorMap[n.group] || { background: "#6b7280", border: "#374151" };
            return {
                id: n.id,
                label: n.label,
                group: n.group,
                color: {
                    background: colors.background,
                    border: colors.border,
                    highlight: { background: "#ffffff", border: colors.background }
                },
                font: { color: "#ffffff", face: "Inter", size: 12 },
                shape: n.group === "Disruption" ? "triangle" : n.group === "Product" ? "diamond" : "dot",
                size: n.group === "Product" ? 22 : n.group === "Disruption" ? 24 : 16,
                rawProps: n.properties
            };
        });

        graphDataNodes = new vis.DataSet(formattedNodes);
        graphDataEdges = new vis.DataSet(data.edges);

        const options = {
            nodes: {
                borderWidth: 2,
                shadow: true
            },
            edges: {
                color: { color: "#374151", highlight: "#3b82f6" },
                width: 1.5,
                smooth: { type: "continuous" },
                font: { color: "#9ca3af", size: 9, face: "JetBrains Mono" }
            },
            physics: {
                barnesHut: {
                    gravitationalConstant: -3000,
                    centralGravity: 0.3,
                    springLength: 95
                }
            },
            interaction: {
                hover: true,
                tooltipDelay: 200
            }
        };

        networkInstance = new vis.Network(container, { nodes: graphDataNodes, edges: graphDataEdges }, options);

        // Click event on graph node
        networkInstance.on("selectNode", params => {
            if (params.nodes.length > 0) {
                const nodeId = params.nodes[0];
                const selectedNode = graphDataNodes.get(nodeId);
                showNodeInspector(selectedNode);
            }
        });

    } catch (err) {
        console.error("Graph initialization error:", err);
    }
}

function showNodeInspector(node) {
    const inspector = document.getElementById("node-inspector");
    const title = document.getElementById("inspect-title");
    const body = document.getElementById("inspect-body");

    title.innerText = `${node.group}: ${node.label}`;
    let html = `<div class="inspect-prop-row"><span>ID:</span> <strong>${node.id}</strong></div>`;

    if (node.rawProps) {
        for (const [k, v] of Object.entries(node.rawProps)) {
            html += `<div class="inspect-prop-row"><span>${k}:</span> <strong>${v}</strong></div>`;
        }
    }

    body.innerHTML = html;
    inspector.classList.remove("hidden");
}

function closeInspector() {
    document.getElementById("node-inspector").classList.add("hidden");
}

function filterGraphNodes() {
    const selectedGroup = document.getElementById("filter-node-group").value;
    if (!graphDataNodes) return;

    if (selectedGroup === "ALL") {
        graphDataNodes.forEach(node => graphDataNodes.update({ id: node.id, hidden: false }));
    } else {
        graphDataNodes.forEach(node => {
            graphDataNodes.update({ id: node.id, hidden: node.group !== selectedGroup });
        });
    }
}

function searchGraphNodes() {
    const query = document.getElementById("search-node-input").value.toLowerCase();
    if (!graphDataNodes || !query) return;

    const matchedNode = graphDataNodes.get().find(n => n.label.toLowerCase().includes(query));
    if (matchedNode && networkInstance) {
        networkInstance.focus(matchedNode.id, { scale: 1.5, animation: true });
        networkInstance.selectNodes([matchedNode.id]);
        showNodeInspector(matchedNode);
    }
}

function resetGraphView() {
    if (networkInstance) networkInstance.fit();
}

// 4. Multi-Hop Dependency Traversal
async function loadProductDependencyTree() {
    const prodId = document.getElementById("select-product").value;
    const tbody = document.getElementById("traversal-table-body");
    tbody.innerHTML = `<tr><td colspan="7" class="text-center">Traversing CognoDB multi-hop graph...</td></tr>`;

    try {
        const res = await fetch(`${API_BASE}/api/product/${prodId}/dependency-tree`);
        const data = await res.json();

        if (!data.dependencies || data.dependencies.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted">No multi-hop dependencies found for this product.</td></tr>`;
            return;
        }

        let html = "";
        data.dependencies.forEach(row => {
            const badgeClass = row.criticality === "CRITICAL" ? "badge-critical" : row.criticality === "HIGH" ? "badge-high" : "badge-medium";
            html += `
                <tr>
                    <td><strong>Hop ${row.hop_level}</strong></td>
                    <td><code>${row.relationship}</code></td>
                    <td><strong>${row.item_name}</strong></td>
                    <td>${row.item_type} (Tier ${row.item_tier})</td>
                    <td><span class="${badgeClass}">${row.criticality}</span></td>
                    <td>${row.supplier_name}</td>
                    <td>${row.supplier_country}</td>
                </tr>
            `;
        });
        tbody.innerHTML = html;

    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-danger">Error executing Cypher multi-hop traversal.</td></tr>`;
        console.error("Multi-hop error:", err);
    }
}

// 5. Risk Blast Radius Simulator
async function runRiskSimulation() {
    const disruptionId = document.getElementById("select-disruption").value;
    const tbody = document.getElementById("risk-table-body");
    tbody.innerHTML = `<tr><td colspan="7" class="text-center">Calculating graph blast radius...</td></tr>`;

    try {
        const res = await fetch(`${API_BASE}/api/risk/simulate`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ disruption_id: disruptionId })
        });
        const data = await res.json();

        // Update banner
        document.getElementById("risk-summary-banner").classList.remove("hidden");
        document.getElementById("risk-banner-name").innerText = disruptionId;
        document.getElementById("risk-banner-count").innerText = data.affected_products_count;
        document.getElementById("risk-banner-exposure").innerText = `$${(data.total_revenue_exposure / 1e9).toFixed(2)} Billion`;

        if (!data.cascades || data.cascades.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted">No downstream product impacts detected for this disruption.</td></tr>`;
            return;
        }

        let html = "";
        data.cascades.forEach(row => {
            const pathStr = Array.isArray(row.impact_path) ? row.impact_path.join(" → ") : row.impact_path;
            const revExposure = (row.revenue_exposure / 1e9).toFixed(2);
            html += `
                <tr>
                    <td><strong>${row.disruption_name}</strong></td>
                    <td><span class="badge-critical">${row.disruption_severity}</span></td>
                    <td>${row.impacted_entity} (${row.entity_type})</td>
                    <td><strong>${row.affected_product}</strong></td>
                    <td class="text-danger font-semibold">$${revExposure} B</td>
                    <td>${row.cascade_hops} hops</td>
                    <td><small class="text-muted">${pathStr}</small></td>
                </tr>
            `;
        });
        tbody.innerHTML = html;

    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-danger">Error running risk simulation.</td></tr>`;
        console.error("Risk simulation error:", err);
    }
}

// 6. SPOF Bottleneck Analysis
async function loadBottlenecks() {
    const tbody = document.getElementById("bottlenecks-table-body");

    try {
        const res = await fetch(`${API_BASE}/api/bottlenecks`);
        const data = await res.json();

        if (!data.bottlenecks || data.bottlenecks.length === 0) {
            tbody.innerHTML = `<tr><td colspan="7" class="text-center text-muted">No bottleneck suppliers found.</td></tr>`;
            return;
        }

        let html = "";
        data.bottlenecks.forEach(row => {
            const prods = Array.isArray(row.dependent_products) ? row.dependent_products.join(", ") : row.dependent_products;
            const revExposure = (row.total_revenue_exposure / 1e9).toFixed(2);
            const badge = row.risk_rating === "CRITICAL_BOTTLENECK" ? "badge-critical" : "badge-high";
            html += `
                <tr>
                    <td><strong>${row.supplier_name}</strong></td>
                    <td>${row.country}</td>
                    <td>${row.supplied_components} component(s)</td>
                    <td>${prods}</td>
                    <td><strong>${row.product_impact_count} products</strong></td>
                    <td class="text-danger">$${revExposure} B</td>
                    <td><span class="${badge}">${row.risk_rating}</span></td>
                </tr>
            `;
        });
        tbody.innerHTML = html;

    } catch (err) {
        tbody.innerHTML = `<tr><td colspan="7" class="text-center text-danger">Error fetching bottleneck metrics.</td></tr>`;
    }
}

// 7. Cypher Workbench & SQL Comparison
const sampleQueries = {
    "q1": `MATCH (p:Product {id: "PROD-EV01"})
MATCH path = (p)-[:REQUIRES_COMPONENT|DEPENDS_ON*1..5]->(c:Component)
OPTIONAL MATCH (s:Supplier)-[:MANUFACTURES]->(c)
RETURN p.name AS product, length(path) AS depth, c.name AS component, s.name AS supplier
ORDER BY depth ASC;`,

    "q2": `MATCH (d:Disruption {id: "DIS-01"})-[:AFFECTS]->(target)
MATCH path = (target)-[*1..6]->(p:Product)
RETURN d.name AS disruption, target.name AS target, p.name AS product, p.annual_revenue AS revenue, length(path) AS hops;`,

    "q3": `MATCH (p:Product)-[:REQUIRES_COMPONENT|DEPENDS_ON*1..5]->(c:Component)
MATCH (s:Supplier)-[:MANUFACTURES]->(c)
RETURN s.name AS supplier, count(DISTINCT p) AS product_count, sum(DISTINCT p.annual_revenue) AS revenue_exposure
ORDER BY product_count DESC;`,

    "q4": `MATCH (n)
RETURN labels(n)[0] AS label, count(n) AS count
ORDER BY count DESC;`
};

function loadSampleCypherQuery() {
    const selectedKey = document.getElementById("sample-queries").value;
    document.getElementById("cypher-input").value = sampleQueries[selectedKey] || "";
}

async function executeCustomCypher() {
    const query = document.getElementById("cypher-input").value;
    const outputBox = document.getElementById("cypher-json-output");
    const countSpan = document.getElementById("cypher-record-count");

    outputBox.innerText = "Executing Cypher query against CognoDB...";

    try {
        const res = await fetch(`${API_BASE}/api/cypher/execute`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query: query })
        });
        const data = await res.json();

        countSpan.innerText = data.record_count || 0;
        outputBox.innerText = JSON.stringify(data.records || data, null, 2);

    } catch (err) {
        outputBox.innerText = `Error: ${err.message}`;
    }
}

async function loadBenchmark() {
    try {
        const res = await fetch(`${API_BASE}/api/benchmark/sql-vs-cypher`);
        const data = await res.json();

        document.getElementById("sql-comp-explanation").innerText = data.explanation;
        document.getElementById("code-cypher-box").innerText = data.cypher.trim();
        document.getElementById("code-sql-box").innerText = data.sql.trim();
    } catch (err) {
        console.error("Benchmark error:", err);
    }
}

// 8. Trigger Database Seeder
async function triggerSeedDatabase() {
    const btn = document.getElementById("btn-reseed");
    if (btn) btn.innerHTML = `<i class="animate-spin">⌛</i> Seeding...`;

    try {
        const res = await fetch(`${API_BASE}/api/admin/seed`, { method: "POST" });
        const data = await res.json();

        alert(`Seeder status: ${data.message}`);
        checkHealth();
        loadOverview();
        initGraphExplorer();

    } catch (err) {
        alert(`Seeder error: ${err.message}`);
    } finally {
        if (btn) btn.innerHTML = `<i data-lucide="database"></i> Seed Graph`;
        if (window.lucide) lucide.createIcons();
    }
}
