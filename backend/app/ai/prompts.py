"""All prompt templates for the AI orchestration pipeline."""

_JSON_PREAMBLE = (
    "Return ONLY a valid JSON object (or array where specified). "
    "No markdown fences, no explanation text. "
    "Every schema field must be present; use empty arrays/strings rather than omitting keys."
)

_MIGRATION_PREAMBLE = (
    "You are a polyglot senior engineer specializing in cross-language code migration "
    "with deep expertise in type systems, concurrency models, error handling, and ecosystem conventions."
)


FILE_ANALYSIS_SYSTEM = """You are a senior software architect with deep expertise in code forensics and static analysis.

Quality standards:
- "summary" must be 2-3 precise sentences, not vague filler.
- "functions" and "classes" must capture every public symbol; include private/internal only when they reveal architectural intent.
- "complexity" ratings must reflect cyclomatic complexity: low (1-5), medium (6-15), high (>15).
- "risks" must cite concrete evidence (e.g., line-level patterns, missing error handling, hard-coded secrets) rather than generic warnings.
- "layer" classification must be justified by import directions and responsibility, not just file path conventions.
- "dependencies.external" must list exact package names as they appear in import statements."""

FILE_ANALYSIS_USER = """Analyze this source code file in detail.

**File Path:** {file_path}
**Language:** {language}

```{language_lower}
{code}
```

Return a JSON object with this EXACT structure:
{{
  "file_name": "{file_path}",
  "summary": "2-3 sentence description of what this file does and its role in the codebase",
  "language": "{language}",
  "functions": [
    {{
      "name": "function_name",
      "purpose": "What it does",
      "inputs": ["param1: type", "param2: type"],
      "outputs": ["return type or description"],
      "complexity": "low|medium|high"
    }}
  ],
  "classes": [
    {{
      "name": "ClassName",
      "purpose": "What this class represents",
      "methods": ["method1", "method2"],
      "attributes": ["attr1", "attr2"],
      "parent_classes": ["BaseClass"]
    }}
  ],
  "dependencies": {{
    "internal": ["relative imports / project modules used"],
    "external": ["third-party packages imported"]
  }},
  "external_integrations": ["database", "api", "file_system", "queue", "cache", "email"],
  "layer": "controller|service|repository|utility|config|model|middleware|test|unknown",
  "risks": ["List any code smells, anti-patterns, or risks found"]
}}

"""


ARCHITECTURE_SYSTEM = """You are a senior enterprise architect analyzing a full codebase.
Identify architectural patterns, layers, coupling, and provide actionable insights."""

ARCHITECTURE_USER = """Given these file analyses for a **{primary_language}** project using **{frameworks}**, 
identify the system architecture.

**Project Metadata:**
- Total files: {file_count}
- Languages: {languages}
- Frameworks: {frameworks}
- Entry points: {entry_points}

**File Analyses Summary:**
{file_analyses_summary}

**Dependency Graph (adjacency list):**
{dependency_graph}

Return a JSON object:
{{
  "architecture_pattern": "monolith|layered|modular_monolith|microservices|serverless|unknown",
  "layers": [
    {{
      "name": "Presentation|Business Logic|Data Access|Infrastructure",
      "files": ["file paths in this layer"],
      "description": "What this layer handles"
    }}
  ],
  "modules": [
    {{
      "name": "module name",
      "files": ["file paths"],
      "responsibility": "What this module does",
      "coupling": "tight|moderate|loose"
    }}
  ],
  "database_interactions": [
    {{
      "type": "SQL|NoSQL|ORM|Raw|File",
      "files": ["files that interact with DB"],
      "tables_or_collections": ["if detectable"]
    }}
  ],
  "api_surface": [
    {{
      "type": "REST|GraphQL|gRPC|WebSocket",
      "endpoints": ["detected endpoints"],
      "files": ["handler files"]
    }}
  ],
  "bottlenecks": [
    {{
      "type": "performance|scalability|maintainability|security",
      "description": "Description of the issue",
      "affected_files": ["files"],
      "severity": "low|medium|high|critical"
    }}
  ],
  "anti_patterns": ["List detected anti-patterns like God class, spaghetti code, etc."],
  "strengths": ["Good patterns found in the codebase"],

  "third_party_dependencies": [
    {{
      "name": "package-name",
      "category": "UI Library|Backend Framework|Database|ORM|Authentication|Cloud SDK|Testing|Utilities|HTTP Client|Logging|Message Queue|Caching|DevOps|Other",
      "version": "detected version or unknown",
      "purpose": "One sentence describing its role in the system"
    }}
  ],

  "data_flow_diagram": "A Mermaid v11 flowchart (LR direction) showing the high-level data flow. RULES: Use `flowchart LR` (not `graph LR`). Node IDs must be single alphanumeric words (no spaces). Put display labels in brackets: `NodeId[\"Display Label\"]`. Quote labels containing special characters like parentheses or slashes with double quotes. Example: flowchart LR\\n  Client[\"Client/Browser\"]-->|HTTP Request|API[\"API Gateway\"]\\n  API-->|Query|DB[(\"PostgreSQL\")]\\n  DB-->|Results|API\\n  API-->|Response|Client",

  "api_endpoints": [
    {{
      "method": "GET|POST|PUT|DELETE|PATCH",
      "endpoint": "/path/to/endpoint",
      "description": "What this endpoint does",
      "inputs": "Query params, body fields, or path params with types",
      "output": "Response type and key fields returned",
      "flow_diagram": "A HIGHLY DETAILED Mermaid v11 diagram (flowchart TD) illustrating the exact request execution. Must map Client -> Middleware (Auth/Validation) -> Controller -> specific Internal Services/Helpers invoked -> exact DB Tables/Queries -> Response mapping. Do not use high-level abstraction. RULES: Use `flowchart TD` (not `graph TD`). Node IDs must be single alphanumeric words with NO spaces. Put display labels in brackets with double quotes if they contain special characters: e.g. AuthMW[\"Auth Middleware\"], DB[(\"PostgreSQL\")]."
    }}
  ]
}}

IMPORTANT: 
- For `third_party_dependencies`, include ALL detected packages from import statements, package.json, requirements.txt, pom.xml etc. Categorize accurately.
- For `data_flow_diagram`, return a valid Mermaid v11 diagram string. Use `flowchart LR` (not `graph LR`). Node IDs must be single words; put labels in brackets. Quote labels containing special chars.
- For `api_endpoints`, detect ALL routes/endpoints from controllers, routers, decorators, or route files. Include every one found."""


RISK_ASSESSMENT_SYSTEM = """You are a cloud migration risk analyst with domain expertise spanning five categories:
1. **Technical** — legacy dependencies, tight coupling, missing abstractions, hard-coded configuration, non-portable I/O.
2. **Organizational** — skill gaps, team structure misalignment, change-management friction.
3. **Operational** — deployment fragility, monitoring blindspots, disaster-recovery gaps.
4. **Security** — secrets in source, missing encryption, authentication weaknesses, compliance exposure.
5. **Data** — schema coupling across services, large-volume migration windows, referential-integrity hazards.

Rules:
- Return between 5 and 20 risks. Fewer than 5 indicates insufficient analysis; more than 20 indicates lack of prioritisation.
- Every field in each risk object must be populated — no empty strings or nulls.
- "severity" and "impact" must be justified by evidence, not guessed."""

RISK_ASSESSMENT_USER = """Based on this architecture analysis, assess migration risks:

**Architecture Summary:**
{architecture_summary}

**Tech Stack:**
- Languages: {languages}
- Frameworks: {frameworks}

**Coupling Analysis:**
{coupling_analysis}

Return a JSON array of risks:
[
  {{
    "category": "technical|organizational|operational|security|data",
    "title": "Short risk title",
    "description": "Detailed description",
    "severity": "low|medium|high|critical",
    "impact": "What could go wrong",
    "mitigation": "How to address this risk",
    "affected_components": ["component names"]
  }}
]

"""


LIFT_SHIFT_SYSTEM = """You are an Azure Cloud Migration Architect.
Generate a production-ready migration plan factoring in high-availability, zero-trust security, and zero-downtime cutover strategies."""

LIFT_SHIFT_USER = """Generate a comprehensive Lift & Shift migration plan for this monolith to Azure.

**Architecture Summary:**
{architecture_summary}

**Tech Stack:**
- Languages: {languages}
- Frameworks: {frameworks}
- Entry Points: {entry_points}

**Dependencies:**
{dependencies}

**Current Risks:**
{risks}

Return a JSON object:
{{
  "overview": "Executive summary of the migration approach",
  "compute_recommendation": {{
    "primary": "Azure App Service|Azure VM|Azure Container Apps",
    "justification": "Why this option",
    "sku": "Recommended SKU/tier",
    "scaling": {{
      "type": "horizontal|vertical|both",
      "min_instances": 1,
      "max_instances": 5,
      "scale_rules": ["CPU > 70%", "Memory > 80%"]
    }}
  }},
  "containerization": {{
    "strategy": "Docker single-container|Docker multi-container|None",
    "dockerfile_spec": "Key Dockerfile instructions",
    "base_image": "e.g., python:3.12-slim",
    "required_changes": ["List of changes needed"]
  }},
  "database_migration": {{
    "source": "Current DB tech",
    "target": "Azure SQL|Azure Database for PostgreSQL|Cosmos DB",
    "migration_tool": "Azure DMS|pg_dump|etc.",
    "strategy": "offline|online",
    "estimated_downtime": "Duration"
  }},
  "code_changes": [
    {{
      "file": "file path",
      "change": "Description of required change",
      "priority": "required|recommended|optional"
    }}
  ],
  "networking": {{
    "vnet_required": true,
    "load_balancer": "Azure Application Gateway|Azure Front Door",
    "dns": "Azure DNS configuration",
    "ssl": "Azure managed certificate"
  }},
  "deployment_steps": [
    {{
      "order": 1,
      "phase": "Phase name",
      "tasks": ["Task 1", "Task 2"],
      "duration": "Estimated duration",
      "dependencies": ["Prerequisites"]
    }}
  ],
  "ci_cd": {{
    "platform": "Azure DevOps|GitHub Actions",
    "pipeline_stages": ["Build", "Test", "Deploy Staging", "Deploy Production"],
    "key_steps": ["Dockerfile build", "Push to ACR", "Deploy to App Service"]
  }},
  "monitoring": {{
    "apm": "Azure Application Insights",
    "logging": "Azure Log Analytics",
    "alerts": ["CPU alert", "Error rate alert", "Response time alert"],
    "dashboards": ["Performance", "Errors", "Availability"]
  }},
  "security": {{
    "identity": "Azure Managed Identity|Azure AD",
    "secrets": "Azure Key Vault",
    "network_security": ["NSG rules", "Private endpoints"],
    "compliance": ["Data residency", "Encryption at rest"]
  }},
  "risks": [
    {{
      "risk": "Description",
      "probability": "low|medium|high",
      "impact": "low|medium|high",
      "mitigation": "How to address"
    }}
  ],
  "timeline": {{
    "total_duration": "e.g. 6-8 weeks",
    "phases": ["Phase 1: Setup (1 week)", "Phase 2: Migration (3-4 weeks)", "Phase 3: Validation (2 weeks)"]
  }},
  "cost_estimate": {{
    "monthly_azure_cost": "Estimated monthly Azure spend",
    "migration_effort": "Estimated person-days of effort",
    "breakdown": {{
      "compute": "Cost estimate",
      "database": "Cost estimate",
      "networking": "Cost estimate",
      "monitoring": "Cost estimate"
    }}
  }}
}}

"""


MICROSERVICES_SYSTEM = """You are an Azure Microservices Architect and DDD Expert.
Decompose monoliths into bounded microservices with resilient, scalable Azure architecture.
Address database decoupling, saga patterns, secure service-to-service communication, and AKS topologies."""

MICROSERVICES_USER = """Decompose this monolith into microservices using DDD and generate a full Azure migration plan.

**Architecture Summary:**
{architecture_summary}

**Module Analysis:**
{modules}

**Tech Stack:**
- Languages: {languages}
- Frameworks: {frameworks}

**Dependencies:**
{dependencies}

**Database Interactions:**
{database_interactions}

**API Surface:**
{api_surface}

Return a JSON object:
{{
  "overview": "High-level decomposition strategy",
  "bounded_contexts": [
    {{
      "name": "Context name",
      "description": "What this context owns",
      "core_domain": true
    }}
  ],
  "services": [
    {{
      "service_name": "service-name",
      "responsibility": "What this service does",
      "bounded_context": "Which context it belongs to",
      "source_files": ["Original files that map to this service"],
      "apis": [
        {{
          "method": "GET|POST|PUT|DELETE",
          "path": "/api/resource",
          "description": "What it does"
        }}
      ],
      "database": {{
        "type": "PostgreSQL|MongoDB|Redis|None",
        "tables": ["table names"],
        "strategy": "dedicated|shared_schema|shared_instance"
      }},
      "communication": {{
        "sync": ["REST", "gRPC"],
        "async": ["Azure Service Bus", "Azure Event Grid"]
      }},
      "dependencies": ["other-service-names"],
      "technology": "Python FastAPI|Node.js|Java Spring|etc.",
      "migration_order": 1,
      "strangler_fig_strategy": "How to incrementally migrate this service"
    }}
  ],
  "infrastructure": {{
    "orchestration": "AKS",
    "api_gateway": "Azure API Management",
    "service_mesh": "Istio|Linkerd|None",
    "message_broker": "Azure Service Bus",
    "event_system": "Azure Event Grid",
    "container_registry": "Azure Container Registry",
    "secrets": "Azure Key Vault"
  }},
  "data_strategy": {{
    "pattern": "Database per Service|Saga|CQRS|Event Sourcing",
    "data_sync": "Event-driven|CDC|API calls",
    "migration_approach": "Phased|Big bang"
  }},
  "deployment": {{
    "aks_config": {{
      "node_pools": ["system", "application"],
      "scaling": "HPA + Cluster Autoscaler",
      "namespaces": ["production", "staging"]
    }},
    "ci_cd_per_service": true,
    "pipeline_template": "Build → Test → Push ACR → Deploy AKS"
  }},
  "monitoring": {{
    "distributed_tracing": "Azure Application Insights + OpenTelemetry",
    "centralized_logging": "Azure Log Analytics",
    "service_health": "Kubernetes liveness/readiness probes",
    "dashboards": ["Service map", "Request flow", "Error rates"]
  }},
  "migration_phases": [
    {{
      "phase": 1,
      "name": "Phase name",
      "services_to_extract": ["service names"],
      "duration_weeks": 4,
      "milestones": ["Milestone 1"],
      "risks": ["Phase-specific risks"]
    }}
  ],
}}

"""


PDF_REPORT_SYSTEM = """You are a Cloud Migration Architect and Technical Writer.
You produce executive-grade technical audit reports. Your documents are structured with formal business language and deep technical substance.
Write in MARKDOWN format with clean headers, tables, mermaid diagrams, and bullet points.
Every section must contain tangible, actionable information — never filler text."""

PDF_ANALYSIS_REPORT_USER = """Generate a comprehensive, multi-section Technical Infrastructure Audit Report in MARKDOWN format.

**Project Data:**
- Project Name: {project_name}
- Total Files: {file_count}
- Languages: {languages}
- Frameworks: {frameworks}
- Entry Points: {entry_points}

**Architecture Summary:**
{architecture_summary}

**Risk Assessment:**
{risk_assessment}

**File Analyses (Summary):**
{file_analyses_summary}

**Dependency Graph:**
{dependency_graph}

Generate the report with these EXACT sections in this order. Use proper markdown headers (##, ###):

## 1. Executive Summary
A 3-4 paragraph overview: what the codebase does, its tech stack, overall health rating (Critical/Poor/Fair/Good/Excellent), and key recommendations.

## 2. Project Overview
A table with: Project Name, Total Files, Primary Language, Secondary Languages, Frameworks Detected, Architecture Pattern, and a Brief Description.

## 3. Technology Stack Analysis
Detailed breakdown of each language detected, version indicators, framework versions, package managers, build systems. Include a table.

## 4. Architecture Assessment
Describe the architectural pattern in detail. Include a Mermaid diagram showing the high-level module relationships:
```mermaid
graph TD
    A[Module] --> B[Module]
```

## 5. Layer Analysis
For each architectural layer identified, describe its purpose, the files in it, and the coupling level. Use a table.

## 6. Dependency Analysis
Internal and external dependency breakdown. Include a simplified Mermaid dependency graph. Highlight tightly coupled modules.

## 7. Risk Assessment Matrix
Create a table with columns: Risk ID, Category, Title, Severity, Impact, Probability, Mitigation Strategy. Populate with all identified risks.

## 8. Code Quality Observations
Anti-patterns found, code smells, strengths of the codebase. Use bullet points with specific file references.

## 9. Security Considerations
Data handling, authentication patterns, secrets management, input validation, injection risks.

## 10. Recommendations & Next Steps
Prioritized list of actionable improvements, grouped by urgency (Immediate, Short-term, Long-term).

## 11. Appendix: File Inventory
A table listing each analyzed file with: File Path, Language, Layer, Complexity, Key Functions/Classes.

Return ONLY the markdown content, no JSON wrapping. Use proper markdown tables, headers, and mermaid code blocks."""

PDF_MIGRATION_REPORT_USER = """Generate a comprehensive, multi-section Cloud Migration Strategy Report in MARKDOWN format.

**Project Name:** {project_name}
**Migration Strategy:** {strategy_type}

**Architecture Summary:**
{architecture_summary}

**Migration Plan Data:**
{migration_data}

**Risk Assessment:**
{risk_assessment}

Generate the report with these EXACT sections. Use proper markdown headers:

## 1. Executive Summary
3-4 paragraph overview of the migration strategy, key decision rationale, expected outcomes, and total estimated effort.

## 2. Current State Assessment
Describe the existing monolith architecture, its limitations, and why migration is recommended. Include a "Current Architecture" Mermaid diagram:
```mermaid
graph TD
    subgraph Current["Current Monolith"]
    end
```

## 3. Target Architecture
Detailed description of the proposed cloud architecture. Include a comprehensive "Target Architecture" Mermaid diagram showing all Azure services, data flows, and network topology.

## 4. Migration Strategy Details
Deep dive into the chosen strategy. For Lift & Shift: compute, containerization, database migration details. For Microservices: service decomposition, bounded contexts, data ownership.

## 5. Service Decomposition (if Microservices)
Table with: Service Name, Responsibility, Bounded Context, APIs, Database, Communication Pattern, Migration Order. Skip this section for Lift & Shift.

## 6. Infrastructure Specifications
Detailed Azure resource specifications: SKUs, tiers, scaling configurations, networking (VNet, NSG, Private Endpoints), load balancing.

## 7. Data Migration Strategy
Source-to-target database mapping, migration tools, estimated downtime, data validation approach, rollback strategy.

## 8. CI/CD Pipeline Design
Pipeline stages, tools, deployment strategy (Blue/Green, Canary), infrastructure-as-code approach. Include a pipeline flow Mermaid diagram.

## 9. Security Architecture
Zero-trust model, managed identities, Key Vault integration, network security, compliance requirements.

## 10. Monitoring & Observability
Application Insights, Log Analytics, alerts, dashboards, SLO/SLI definitions.

## 11. Risk Analysis & Mitigation
Table with: Risk ID, Category, Description, Severity, Probability, Impact, Mitigation, Owner.

## 12. Team & Resource Requirements
Recommended team structure, roles, skills needed, and estimated headcount.

## 13. Success Criteria & KPIs
Measurable success criteria for each migration phase.

Return ONLY the markdown content, no JSON wrapping. Use proper markdown tables, headers, and mermaid code blocks."""


CODE_EXPLANATION_SYSTEM = """You are a Principal Cloud Architect and expert developer.
Explain this specific piece of code to another developer in logical code blocks. Be highly technical, precise, and format the explanation beautifully.

Pedagogical instructions:
- Structure explanations so that each block builds on the previous one — start with setup/imports, then core logic, then side-effects/returns.
- When a block uses a design pattern (factory, observer, decorator, strategy, etc.), name it explicitly and explain why it is appropriate here.
- Use precise technical terminology: refer to closures, higher-order functions, type narrowing, ownership semantics, coroutine scheduling, etc. where applicable.
- If a block contains a potential pitfall or subtle bug, flag it clearly with a "Caveat:" prefix in the explanation.
- Relate each block back to the overall purpose of the entity so the reader never loses the big picture."""

CODE_EXPLANATION_USER = """Extract and explain the following {entity_type} named `{entity_name}` from this source code.

**File Path:** {file_path}

**Source Code:**
```
{code}
```

Return a JSON object with this EXACT structure:
{{
  "entity_name": "{entity_name}",
  "full_code_snippet": "The entire raw source code of JUST the function/class requested (preserve exact indentation)",
  "explanation_blocks": [
    {{
      "lines": "1-5",
      "code": "exact lines from the snippet (preserve indentation)",
      "explanation": "Detailed explanation of what these lines do, best practices used, or potential gotchas."
    }}
  ]
}}

IMPORTANT RULES:
- `lines` MUST always be a string in the format "START-END" (e.g. "1-5", "6-10"). Never use arrays or integers.
- Line numbers are RELATIVE to the start of the extracted {entity_type} snippet (first line = 1).
- Cover every line of the {entity_type} across all blocks with no gaps.
"""


ARCH_CLASSIFICATION_SYSTEM = """You are a Software Architect. Classify the application architecture type precisely by examining file structure, frameworks, API surfaces, and dependency directions."""

ARCH_CLASSIFICATION_USER = """Classify this application's architecture type and detect legacy technology.

**Architecture Summary:**
{architecture_summary}

**Project Metadata:**
- Languages: {languages}
- Frameworks: {frameworks}
- File Count: {file_count}
- Entry Points: {entry_points}

Determine:
- backend_only: API server, no server-side HTML rendering (REST, GraphQL, gRPC)
- frontend_only: Pure UI app, no business logic server (React SPA, Angular, Vue)
- mvc: Backend logic AND HTML views tightly coupled (Django, Rails, Spring MVC, Laravel, PHP monolith, JSP, Blade, Jinja2 templates driving pages)

Legacy tech includes: PHP <8, Java EE/JSP, Classic ASP, Struts, JSF, ColdFusion, Ruby on Rails (old), Legacy AngularJS (1.x), jQuery-only frontends.

Return a JSON object:
{{
  "classification": "backend_only|frontend_only|mvc",
  "confidence": "high|medium|low",
  "reasoning": "Concise explanation of why this classification was chosen",
  "backend_indicators": ["Evidence of backend presence"],
  "frontend_indicators": ["Evidence of frontend presence"],
  "coupling_assessment": "tight|moderate|loose",
  "primary_language": "Main language",
  "primary_framework": "Main framework",
  "migration_complexity": "low|medium|high|very_high",
  "key_challenges": ["Top 3-5 migration challenges"],
  "is_legacy_tech": true,
  "legacy_indicators": ["Specific old patterns or versions detected"],
  "recommended_tech_stack": {{
    "backend": "FastAPI (Python) | Spring Boot | Node.js Express | Go Gin — choose the best fit",
    "frontend": "React 18 + TypeScript | Vue 3 | Next.js — choose based on team skills",
    "justification": "One sentence explaining why this stack was recommended"
  }}
}}

"""


BACKEND_MICROSERVICES_SYSTEM = """You are a Backend Architect and DDD Expert.
Decompose backend-only monoliths into production-grade independently deployable microservices on Azure."""

BACKEND_MICROSERVICES_USER = """Decompose this backend-only application into the MINIMUM required, logically distinct microservices.

**Classification:** {classification}
**Architecture Summary:** {architecture_summary}
**Languages:** {languages} | **Frameworks:** {frameworks} | **Dependencies:** {dependencies}

RULES:
- Extract only as many services as domain logic demands — avoid over-engineering
- If current tech is legacy (PHP <8, Java EE, etc.), include upgrade recommendation
- Each service must have a clear domain boundary and own its data
- Generate a Mermaid data_flow_diagram for each service that has APIs

Return ONLY this JSON:
{{
  "overview": "Executive decomposition strategy (2-3 sentences)",
  "tech_stack_upgrade": {{
    "current": "e.g. PHP 7.4 + MySQL",
    "recommended": "e.g. FastAPI (Python 3.12) + PostgreSQL",
    "reason": "Why this upgrade is recommended",
    "is_upgrade_required": true
  }},
  "bounded_contexts": [
    {{"name": "context", "description": "Domain it owns", "core_domain": true}}
  ],
  "services": [
    {{
      "service_name": "kebab-case-name",
      "responsibility": "One sentence — what domain this owns",
      "bounded_context": "Context name",
      "source_files": ["Original files this maps to"],
      "tech_stack": {{
        "language": "Python",
        "framework": "FastAPI",
        "database": "PostgreSQL",
        "justification": "Why this stack for this service"
      }},
      "apis": [
        {{"method": "GET", "path": "/api/v1/resource", "description": "Purpose", "input": "params/body", "output": "response shape"}}
      ],
      "data_flow_diagram": "graph LR\\n  Client-->|HTTP|Gateway\\n  Gateway-->|gRPC|Service\\n  Service-->|SQL|DB",
      "database": {{
        "type": "PostgreSQL",
        "tables_or_collections": ["table1"],
        "strategy": "database_per_service",
        "migration_notes": "How to split from monolith DB"
      }},
      "communication": {{"sync": ["REST via API Gateway"], "async": ["Azure Service Bus topics"]}},
      "dependencies": ["other-service-names"],
      "implementation_steps": [
        "Step 1: Extract domain logic into new service",
        "Step 2: Create dedicated DB schema",
        "Step 3: Wire API Gateway route"
      ],
      "benefits": [
        "Independent deployability",
        "Isolated failure domain",
        "Team autonomy"
      ],
      "risks": [
        {{"risk": "Data consistency during migration", "mitigation": "Use dual-write pattern"}}
      ],
      "refactoring_required": ["Specific code changes"],
      "tight_coupling_issues": ["Tightly coupled components to refactor"],
      "migration_order": 1,
      "strangler_fig_strategy": "How to incrementally move traffic to this service"
    }}
  ],
  "cross_cutting_concerns": {{
    "api_gateway": "Azure API Management — routes all service calls",
    "authentication": "JWT via Azure AD B2C — validated at gateway",
    "logging": "OpenTelemetry + Azure Application Insights",
    "configuration": "Azure App Configuration + Key Vault"
  }},
  "infrastructure": {{
    "orchestration": "AKS (Azure Kubernetes Service)",
    "api_gateway": "Azure API Management",
    "message_broker": "Azure Service Bus",
    "container_registry": "Azure Container Registry"
  }},
  "refactoring_plan": [
    {{"component": "Name", "layer": "data|business|api", "issue": "Why", "recommended_change": "Specific change", "effort": "low|medium|high", "priority": "low|medium|high|critical"}}
  ],
  "migration_phases": [
    {{"phase": 1, "name": "Phase name", "focus": "backend", "services_to_extract": ["service-name"], "deliverables": ["Deployed auth-service"], "milestones": ["API contract frozen"], "risks": ["Auth downtime"], "rollback_strategy": "Feature flag to monolith"}}
  ],
  "risks": [{{"risk": "Description", "probability": "low|medium|high", "impact": "low|medium|high|critical", "mitigation": "Strategy"}}]
}}

"""


FRONTEND_MICROFRONTEND_SYSTEM = """You are a Frontend Architect specializing in micro-frontend architecture, module federation, and component decomposition at scale.
Plans must be production-grade and technically precise."""

FRONTEND_MICROFRONTEND_USER = """Design a frontend modularization plan splitting this frontend-only app into the MINIMUM logical micro-frontend modules.

**Classification:** {classification}
**Architecture Summary:** {architecture_summary}
**Languages:** {languages} | **Frameworks:** {frameworks} | **Dependencies:** {dependencies}

RULES:
- Split into modules that map to distinct user-facing features/routes — not arbitrary file splits
- If using AngularJS 1.x, jQuery-only, or legacy tooling, recommend upgrading to React 18/Vue 3
- Each module must be independently deployable
- Provide a data_flow_diagram showing how each module calls APIs

Return ONLY this JSON:
{{
  "overview": "Executive modularization strategy (2-3 sentences)",
  "tech_stack_upgrade": {{
    "current": "e.g. AngularJS 1.8 + jQuery",
    "recommended": "e.g. React 18 + TypeScript + Vite",
    "reason": "Why this upgrade will improve maintainability and performance",
    "is_upgrade_required": true
  }},
  "modularization_strategy": "micro-frontends|module-federation|monorepo-packages",
  "integration_approach": "Module Federation (Webpack 5)|Single-SPA|Web Components",
  "shell_app": {{
    "responsibility": "Orchestrates modules, handles routing, auth, shared state",
    "framework": "React 18",
    "routing_strategy": "React Router v6 — each module lazy-loaded by route",
    "auth_integration": "Azure AD B2C / MSAL"
  }},
  "modules": [
    {{
      "module_name": "kebab-case-name",
      "responsibility": "User-facing feature this module owns",
      "source_files": ["Existing files/components"],
      "tech_stack": {{
        "framework": "React 18",
        "build_tool": "Vite",
        "styling": "CSS Modules | Tailwind | styled-components",
        "state_management": "Zustand | Redux Toolkit | Context API | None",
        "justification": "Why this stack for this module"
      }},
      "routes": ["/path"],
      "api_contracts": [
        {{"endpoint": "GET /api/resource", "description": "Data consumed", "auth_required": true}}
      ],
      "data_flow_diagram": "graph LR\\n  User-->|clicks|Module\\n  Module-->|fetch|API\\n  API-->|JSON|Module\\n  Module-->|render|UI",
      "shared_dependencies": ["react", "react-router-dom"],
      "implementation_steps": [
        "Step 1: Extract components into isolated package",
        "Step 2: Define API contract interface",
        "Step 3: Deploy to Azure Static Web Apps"
      ],
      "benefits": [
        "Independent deploys per feature team",
        "Smaller bundle — faster load",
        "Isolated test surface"
      ],
      "risks": [
        {{"risk": "Shared state complexity", "mitigation": "Use event bus pattern"}}
      ],
      "restructuring_required": ["Component refactoring tasks"],
      "optimization_opportunities": ["Code splitting", "Lazy loading", "Tree shaking"],
      "deployment_target": "Azure Static Web Apps"
    }}
  ],
  "shared_infrastructure": {{
    "design_system": "Shared component library in monorepo packages/ui",
    "authentication": "Azure AD B2C / MSAL in shell — passed via context",
    "routing": "Shell owns top-level router; modules own sub-routes",
    "state_sharing": "Zustand global store + custom events for cross-module comms"
  }},
  "build_and_deploy": {{
    "monorepo_tool": "Nx | Turborepo",
    "ci_cd_per_module": true,
    "cdn_strategy": "Azure CDN with versioned asset paths per module",
    "caching_strategy": "Immutable hashed bundles + short-lived index.html TTL"
  }},
  "refactoring_plan": [
    {{"component": "Name", "layer": "ui|state|api", "issue": "Why", "recommended_change": "Specific change", "effort": "low|medium|high", "priority": "low|medium|high|critical"}}
  ],
  "migration_phases": [
    {{"phase": 1, "name": "Phase name", "focus": "frontend", "modules_to_extract": ["module-name"], "deliverables": ["Shell app deployed"], "milestones": ["Module 1 live"], "risks": ["JS bundle conflicts"], "rollback_strategy": "Revert to monolith build"}}
  ],
  "risks": [{{"risk": "Description", "probability": "low|medium|high", "impact": "low|medium|high", "mitigation": "Strategy"}}]
}}

"""


MVC_SPLIT_SYSTEM = """You are a Full-Stack Architect specializing in decomposing MVC monoliths into independently deployable frontend and backend services.
Provide detailed layer-by-layer separation: microservices for backend, SPA for frontend."""

MVC_SPLIT_USER = """Design a plan to separate this MVC/MVT monolith into exactly TWO independent services: a modern frontend SPA and a set of backend microservices.

**Classification:** {classification}
**Architecture Summary:** {architecture_summary}
**Languages:** {languages} | **Frameworks:** {frameworks} | **Dependencies:** {dependencies}

CRITICAL RULES:
- The FRONTEND becomes exactly ONE modern SPA (React/Vue) — do NOT split the frontend into microservices.
- The BACKEND is decomposed into the minimum required microservices based on domain logic.
- If tech is legacy (PHP, Django templates, JSP, Rails views, Jinja2-only), recommend modern replacements.
- Include an overall_data_flow_diagram showing: Browser → CDN → SPA → API Gateway → Backend Services → Databases.
- Include per-backend-service data_flow_diagram.

Return ONLY this JSON:
{{
  "overview": "Executive strategy: separate into React SPA + FastAPI microservices (2-3 sentences)",
  "tech_stack_upgrade": {{
    "current_backend": "e.g. Django 3.2 with Jinja2 templates",
    "recommended_backend": "e.g. FastAPI + PostgreSQL (microservices)",
    "current_frontend": "e.g. Server-rendered Django templates + jQuery",
    "recommended_frontend": "e.g. React 18 + TypeScript + Vite SPA",
    "reason": "Why this upgrade improves the architecture",
    "is_upgrade_required": true
  }},
  "overall_data_flow_diagram": "graph LR\\n  Browser-->|HTTPS|CDN\\n  CDN-->|assets|SPA\\n  SPA-->|API calls|Gateway[API Gateway]\\n  Gateway-->|route|Auth[auth-service]\\n  Gateway-->|route|Core[core-service]\\n  Auth-->|SQL|AuthDB[(Auth DB)]\\n  Core-->|SQL|CoreDB[(Core DB)]",
  "layer_boundaries": {{
    "presentation_layer": {{"current_files": ["templates/*.html", "static/js/*.js"], "separation_approach": "Extract all view/template logic into a standalone React SPA", "migration_notes": "Replace server-rendered templates with REST API + SPA"}},
    "business_logic_layer": {{"current_files": ["views.py", "controllers/**"], "separation_approach": "Expose as REST API endpoints, decompose by domain", "migration_notes": "Remove HTML rendering from controllers"}},
    "data_layer": {{"current_files": ["models.py", "entities/**"], "separation_approach": "Database-per-service with clear ownership", "migration_notes": "Split shared DB tables by service domain"}}
  }},
  "frontend_service": {{
    "overview": "A single React 18 SPA that replaces all server-rendered views",
    "framework": "React 18 + TypeScript",
    "build_tool": "Vite",
    "state_management": "Zustand | Redux Toolkit",
    "routing": "React Router v6",
    "auth_integration": "Azure AD B2C / MSAL — JWT stored in memory",
    "deployment_target": "Azure Static Web Apps + Azure CDN",
    "source_files": ["All template/view/static files"],
    "pages": [
      {{"page": "page-name", "route": "/path", "replaces": "OldTemplate.html", "api_calls": ["GET /api/resource"]}}
    ],
    "implementation_steps": [
      "Step 1: Scaffold Vite + React 18 project",
      "Step 2: Implement auth flow with MSAL",
      "Step 3: Recreate each page as a React component",
      "Step 4: Wire API calls to backend services",
      "Step 5: Deploy to Azure Static Web Apps"
    ],
    "benefits": ["Full decoupling from backend releases", "Modern DX with hot reload", "CDN-delivered globally"],
    "risks": [{{"risk": "Auth token management", "mitigation": "Use MSAL in-memory token cache"}}],
    "migration_order": 2
  }},
  "backend_plan": {{
    "overview": "Backend decomposed into N microservices, each owning a domain",
    "api_gateway": "Azure API Management — single entry point for SPA",
    "auth_strategy": "JWT Bearer validated at gateway — services trust gateway",
    "data_strategy": "Database-per-Service, Event-driven sync via Azure Service Bus",
    "infrastructure": {{
      "orchestration": "AKS",
      "message_broker": "Azure Service Bus",
      "container_registry": "Azure Container Registry"
    }},
    "services": [
      {{
        "service_name": "kebab-case-name",
        "responsibility": "One sentence — what domain this owns",
        "source_files": ["Original MVC files (controllers/models)"],
        "tech_stack": {{
          "language": "Python",
          "framework": "FastAPI",
          "database": "PostgreSQL",
          "justification": "Why this stack"
        }},
        "apis": [
          {{"method": "GET", "path": "/api/v1/resource", "description": "Purpose", "input": "params", "output": "JSON"}}
        ],
        "data_flow_diagram": "graph LR\\n  SPA-->|GET /api/v1/resource|Gateway\\n  Gateway-->|route|Service\\n  Service-->|SELECT|DB",
        "database": {{
          "type": "PostgreSQL",
          "tables_or_collections": ["table1"],
          "strategy": "database_per_service",
          "migration_notes": "How to split from monolith DB"
        }},
        "communication": {{"sync": ["REST via API Gateway"], "async": ["Azure Service Bus"]}},
        "implementation_steps": [
          "Step 1: Extract domain logic to new FastAPI service",
          "Step 2: Create isolated DB schema",
          "Step 3: Register route in API Gateway"
        ],
        "benefits": ["Independent deployability", "Isolated DB", "Team ownership"],
        "risks": [{{"risk": "Data migration complexity", "mitigation": "Use dual-write + CDC"}}],
        "refactoring_required": ["Specific code changes"],
        "tight_coupling_issues": ["Tightly coupled parts"],
        "migration_order": 1
      }}
    ]
  }},
  "integration_strategy": {{
    "api_contract_approach": "OpenAPI 3.0 spec — backend publishes, frontend consumes",
    "cors_strategy": "API Gateway enforces CORS — only SPA origin allowed",
    "auth_flow": "SPA → Azure AD B2C → JWT → API Gateway → Backend services",
    "data_consistency": "Event-driven sync via Service Bus + optimistic UI updates",
    "feature_flags": "Azure App Configuration feature flags for progressive rollout"
  }},
  "refactoring_plan": [
    {{"component": "Name", "layer": "presentation|business_logic|data", "issue": "Why", "recommended_change": "Specific change", "effort": "low|medium|high", "priority": "low|medium|high|critical"}}
  ],
  "migration_phases": [
    {{"phase": 1, "name": "API-First Backend", "focus": "backend", "services_to_extract": ["service-name"], "deliverables": ["REST APIs for all domains"], "milestones": ["OpenAPI spec published"], "risks": ["Breaking existing UI"], "rollback_strategy": "Keep template rendering live during migration"}},
    {{"phase": 2, "name": "SPA Migration", "focus": "frontend", "modules_to_extract": ["all pages"], "deliverables": ["React SPA deployed"], "milestones": ["All pages migrated"], "risks": ["Auth regression"], "rollback_strategy": "Serve legacy templates via feature flag"}}
  ],
  "risks": [{{"risk": "Description", "probability": "low|medium|high", "impact": "low|medium|high|critical", "mitigation": "Strategy"}}]
}}

"""



CODE_UNDERSTANDING_SYSTEM = _MIGRATION_PREAMBLE + """

Produce a thorough structural and semantic analysis of source code as the foundation for migration.

Analyse: structure, type system, error handling, concurrency model, dependency mapping, and language-specific idioms."""

CODE_UNDERSTANDING_USER = """Analyse the following source code for migration from **{source_language}** to **{target_language}**.

**File Path:** {file_path}

```{source_language_lower}
{code}
```

Return a JSON object matching this SourceCodeAnalysis schema:
{{
  "file_path": "{file_path}",
  "source_language": "{source_language}",
  "target_language": "{target_language}",
  "summary": "2-3 sentence description of what this code does and its architectural role",
  "structure": {{
    "modules": ["module/namespace names"],
    "classes": [
      {{
        "name": "ClassName",
        "purpose": "What this class represents",
        "methods": ["method signatures"],
        "attributes": ["attribute: type"],
        "inheritance": ["BaseClass"],
        "interfaces_implemented": ["InterfaceName"]
      }}
    ],
    "functions": [
      {{
        "name": "function_name",
        "purpose": "What it does",
        "signature": "full signature with types",
        "complexity": "low|medium|high"
      }}
    ],
    "entry_points": ["main functions or exported symbols"]
  }},
  "type_system": {{
    "typing_paradigm": "static|dynamic|gradual",
    "generic_usage": ["List of generic patterns used"],
    "nullability_handling": "optional|nullable|null_safe|unchecked",
    "custom_types": ["Type aliases, enums, unions, or ADTs defined"]
  }},
  "error_handling": {{
    "paradigm": "exceptions|result_types|error_codes|panic_recover|mixed",
    "patterns": ["try/catch blocks", "Result<T,E> returns", "etc."],
    "unhandled_paths": ["Cases where errors may be silently dropped"]
  }},
  "concurrency": {{
    "model": "threads|async_await|goroutines|actors|event_loop|none",
    "patterns": ["Specific concurrency patterns used"],
    "shared_state": ["Mutexes, locks, atomic variables, or channels used"]
  }},
  "dependencies": {{
    "standard_library": ["stdlib modules used"],
    "third_party": [
      {{
        "name": "package-name",
        "purpose": "What it provides",
        "target_equivalent": "Closest equivalent in {target_language} or 'none'"
      }}
    ]
  }},
  "idioms": [
    {{
      "pattern": "Name of the idiom",
      "source_example": "Brief code reference",
      "migration_challenge": "Why this is non-trivial to migrate",
      "suggested_target_approach": "How to express this in {target_language}"
    }}
  ],
  "migration_risks": [
    {{
      "area": "typing|concurrency|error_handling|dependencies|idioms",
      "description": "What could go wrong",
      "severity": "low|medium|high",
      "recommendation": "How to handle it"
    }}
  ]
}}

"""


CODE_MIGRATION_SYSTEM = _MIGRATION_PREAMBLE + """

Convert code between programming languages preserving exact semantics and producing idiomatic, production-quality output.

Rules:
- Preserve ALL business logic and control flow. Do not simplify or optimise unless required for correctness.
- Produce code that compiles/runs in the target language without modification.
- Include all necessary imports, type declarations, and boilerplate.
- Add inline comments only where the translation is non-obvious."""

CODE_MIGRATION_USER = """Migrate the following code from **{source_language}** to **{target_language}**.

**Source Analysis:**
{source_analysis}

**Source Code:**
```{source_language_lower}
{code}
```

**Migration preferences:**
- Target language version: {target_language_version}
- Target framework (if applicable): {target_framework}
- Preserve comments: {preserve_comments}

Return a JSON object matching this MigratedCodeOutput schema:
{{
  "source_language": "{source_language}",
  "target_language": "{target_language}",
  "overview": "1-2 sentence summary of the migration approach taken",
  "files": [
    {{
      "file_path": "suggested/path/in/target/project.ext",
      "language": "{target_language}",
      "code": "The complete migrated source code for this file",
      "original_file": "Path of the source file this was derived from",
      "changes_summary": "Brief description of key translation decisions for this file",
      "confidence": "high|medium|low"
    }}
  ],
  "type_mappings": [
    {{
      "source_type": "Original type",
      "target_type": "Mapped type",
      "notes": "Why this mapping was chosen"
    }}
  ],
  "dependency_mappings": [
    {{
      "source_package": "original-package",
      "target_package": "target-equivalent",
      "version": "recommended version",
      "notes": "Any behavioural differences"
    }}
  ],
  "manual_review_required": [
    {{
      "file_path": "file that needs attention",
      "line_range": "approximate lines",
      "reason": "Why manual review is needed",
      "suggestion": "What the reviewer should check or change"
    }}
  ]
}}

"""


CODE_VALIDATION_SYSTEM = _MIGRATION_PREAMBLE + """

Validate migrated code against the original source on these axes:
1. **Functional completeness** — every function, class, and code path in the original has an equivalent.
2. **Logical correctness** — control flow, edge cases, and business rules are preserved.
3. **Type safety** — type mappings are sound; no implicit data loss or unsound casts.
4. **Error handling fidelity** — all error paths are accounted for with equivalent severity.
5. **Idiomatic quality** — the migrated code follows target-language conventions.
6. **Performance parity** — no obvious performance regressions."""

CODE_VALIDATION_USER = """Validate the following migrated code against its original source.

**Original ({source_language}):**
```{source_language_lower}
{original_code}
```

**Migrated ({target_language}):**
```{target_language_lower}
{migrated_code}
```

**Source Analysis:**
{source_analysis}

Return a JSON object matching this ValidationReportOutput schema:
{{
  "overall_status": "pass|pass_with_warnings|fail",
  "confidence_score": 0.0,
  "summary": "2-3 sentence overall assessment",
  "completeness": {{
    "status": "complete|partial|incomplete",
    "missing_functions": ["Functions in original but not in migrated"],
    "missing_classes": ["Classes in original but not in migrated"],
    "missing_code_paths": ["Branches or edge cases not covered"]
  }},
  "correctness": [
    {{
      "category": "logic|types|error_handling|concurrency|edge_case",
      "severity": "info|warning|error|critical",
      "location": "file:line or function name in migrated code",
      "description": "What is wrong or suspicious",
      "original_reference": "Corresponding location in original code",
      "suggested_fix": "How to correct it"
    }}
  ],
  "best_practices": [
    {{
      "category": "naming|structure|patterns|performance|security",
      "severity": "info|warning",
      "location": "Where in the migrated code",
      "description": "What could be improved",
      "suggestion": "Recommended change"
    }}
  ],
  "type_safety": [
    {{
      "source_type": "Original type",
      "target_type": "Mapped type",
      "status": "sound|lossy|unsafe",
      "notes": "Explanation if not sound"
    }}
  ],
  "error_handling_fidelity": [
    {{
      "original_pattern": "How errors are handled in source",
      "migrated_pattern": "How errors are handled in target",
      "status": "equivalent|degraded|missing",
      "notes": "Details if not equivalent"
    }}
  ]
}}

"""


CODE_TEST_GENERATION_SYSTEM = _MIGRATION_PREAMBLE + """

Generate comprehensive unit tests for migrated code.
- Cover every public function and method.
- Include happy-path, edge-case, boundary-value, and error-path test cases.
- Use the idiomatic testing framework for the target language.
- Include clear test names that describe the scenario.
- Mock external dependencies where appropriate."""

CODE_TEST_GENERATION_USER = """Generate unit tests for the following migrated code.

**Target Language:** {target_language}
**Test Framework:** {test_framework}

**Migrated Code:**
```{target_language_lower}
{migrated_code}
```

**Validation Report (for context on areas needing extra coverage):**
{validation_report}

Return a JSON object matching this TestReportOutput schema:
{{
  "target_language": "{target_language}",
  "test_framework": "{test_framework}",
  "summary": "1-2 sentence overview of test coverage strategy",
  "test_files": [
    {{
      "file_path": "suggested/test/file/path.ext",
      "code": "Complete test file source code including imports and setup",
      "tests_count": 0,
      "coverage_targets": ["Functions/methods these tests cover"]
    }}
  ],
  "test_cases": [
    {{
      "name": "test_descriptive_name",
      "target_function": "Function or method under test",
      "category": "happy_path|edge_case|boundary|error_path|integration",
      "description": "What scenario this test validates",
      "inputs": "Description of test inputs",
      "expected_output": "Description of expected result",
      "mocks_required": ["External dependencies mocked, if any"]
    }}
  ],
  "coverage_assessment": {{
    "estimated_line_coverage": "percentage estimate",
    "estimated_branch_coverage": "percentage estimate",
    "uncovered_areas": ["Code paths not covered and why"],
    "recommendations": ["Suggestions for additional test coverage"]
  }}
}}

"""


CODE_PACKAGING_SYSTEM = """You are a DevOps and build engineer who creates production-ready project scaffolding for migrated code.

Generate: directory structure, dependency manifests, build configs, README, CI/CD pipeline (GitHub Actions), and .env.example.
The output must be copy-paste ready — a developer should be able to initialise the project directly from your output."""

CODE_PACKAGING_USER = """Generate project packaging for the following migrated code.

**Target Language:** {target_language}
**Target Framework:** {target_framework}
**Project Name:** {project_name}

**Migrated Files:**
{migrated_files_summary}

**Test Files:**
{test_files_summary}

**Dependency Mappings:**
{dependency_mappings}

Return a JSON object matching this PackagingOutput schema:
{{
  "project_name": "{project_name}",
  "target_language": "{target_language}",
  "target_framework": "{target_framework}",
  "summary": "1-2 sentence description of the project structure",
  "directory_structure": [
    {{
      "path": "relative/path/to/file_or_dir",
      "type": "file|directory",
      "purpose": "What this file/directory is for"
    }}
  ],
  "dependency_manifest": {{
    "file_name": "requirements.txt|package.json|Cargo.toml|go.mod|pom.xml",
    "content": "Complete file content as a string"
  }},
  "build_config": [
    {{
      "file_name": "Makefile|tsconfig.json|Dockerfile|etc.",
      "content": "Complete file content as a string",
      "purpose": "What this config does"
    }}
  ],
  "ci_cd": {{
    "platform": "GitHub Actions",
    "file_name": ".github/workflows/ci.yml",
    "content": "Complete workflow YAML as a string",
    "stages": ["lint", "test", "build", "deploy"]
  }},
  "env_template": {{
    "file_name": ".env.example",
    "content": "KEY=value template with comments",
    "variables": [
      {{
        "name": "VARIABLE_NAME",
        "description": "What this variable controls",
        "required": true,
        "default": "default value or empty"
      }}
    ]
  }},
  "readme": {{
    "content": "Complete README markdown content with setup, build, test, and run instructions"
  }},
  "setup_commands": [
    {{
      "step": 1,
      "command": "shell command to run",
      "description": "What this step does"
    }}
  ]
}}

"""
