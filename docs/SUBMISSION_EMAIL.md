# Wexa AI Take-Home Submission Email Template

Copy and send the following email to **hr@wexa.ai**:

---

**To:** hr@wexa.ai  
**Subject:** `CognoDB Assignment 2 – Sandeep`

---

**Dear Wexa AI Team,**

I am pleased to submit my completed take-home assignment for **CognoDB Assignment 2 – Application**.

### Application Summary
I have built **NexusSupply AI**, an enterprise global supply chain resilience and risk cascade intelligence platform backed by **CognoDB Cloud** (openCypher over Bolt 5.0+ protocol).

- **GitHub Repository URL:** `https://github.com/your-username/CognoDB-Assignment`
- **Hosted Application Demo:** `http://localhost:8000` (or your deployed Vercel/Render link)

---

### Key Technical Highlights
1. **Thoughtful Graph Data Model:** Labeled nodes (`Product`, `Component`, `Supplier`, `Facility`, `Location`, `Disruption`) with typed relationships (`REQUIRES_COMPONENT`, `DEPENDS_ON`, `MANUFACTURES`, `SUB_CONTRACTS`, `OPERATES`, `LOCATED_IN`, `AFFECTS`).
2. **Multi-Hop Traversal Query (`[*1..5]`):** Traverses product bill of materials 1 to 5 hops deep down to Tier-3 raw materials using official `neo4j` Python driver.
3. **Downstream Risk Blast Radius Simulator:** Computes dynamic downstream reachability graph and financial revenue exposure when natural or geopolitical disruptions hit global facilities.
4. **Single Point of Failure (SPOF) Analysis:** Calculates supplier graph centrality to highlight critical bottlenecks threatening multiple revenue lines.
5. **100% Parameterized Queries & Security:** No string-concatenated Cypher. Connection credentials read from environment variables (`.env`). Includes an intelligent built-in mock graph session provider so reviewers can test the application offline out-of-the-box.

---

### Project Structure Overview
- `seed.py`: Standalone CLI seeder script for CognoDB instance.
- `backend/`: FastAPI backend server (`main.py`), database connection manager (`db.py`), and parameterized Cypher catalog (`queries.py`).
- `frontend/`: Interactive Dark Glassmorphic Web SPA with Vis.js force-directed network visualizer, risk simulator, and Cypher workbench.
- `README.md`: Comprehensive guide featuring use case overview, "Why a Graph Database?", Mermaid schema diagrams, and setup instructions.

I look forward to discussing the architecture, graph data model, and code implementation during the follow-up technical interview!

Best regards,  
**Sandeep**
