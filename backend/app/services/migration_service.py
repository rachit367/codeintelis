"""Migration Service — generates Lift & Shift or Microservices migration plans.

Refactored to use the Agent-based orchestrator (OpenAI Agents SDK).
"""

import json
import logging

from sqlalchemy import select

from app.agents.orchestrator import AgentOrchestrator
from app.db.session import background_session_factory
from app.models.migration_report import (
    MigrationReport,
    MigrationStatus,
    StrategyType,
)
from app.models.project import Project, ProjectStatus

logger = logging.getLogger("codeintelis.services")


class MigrationService:
    """Generates migration plans based on user-selected strategy."""

    @staticmethod
    async def generate_migration_plan(project_id: str, strategy: str) -> None:
        """Run migration plan generation as a background task.

        Args:
            project_id: The project to generate a plan for.
            strategy: Either 'lift_shift' or 'microservices'.
        """
        async with background_session_factory() as db:
            try:
                result = await db.execute(
                    select(Project).where(Project.id == project_id)
                )
                project = result.scalar_one_or_none()
                if not project:
                    logger.error(f"Project {project_id} not found")
                    return

                if not project.architecture_summary:
                    logger.error(f"Project {project_id} has no architecture summary")
                    project.status = ProjectStatus.FAILED
                    await db.commit()
                    return

                logger.info(
                    f"Generating {strategy} migration plan for '{project.name}'"
                )

                strategy_enum = (
                    StrategyType.LIFT_SHIFT
                    if strategy == "lift_shift"
                    else StrategyType.MICROSERVICES
                )
                report = MigrationReport(
                    project_id=project_id,
                    strategy_type=strategy_enum,
                    status=MigrationStatus.GENERATING,
                )
                db.add(report)
                await db.flush()

                project_metadata = {
                    "languages": project.languages or {},
                    "frameworks": project.frameworks or {},
                    "entry_points": project.entry_points or [],
                    "dependency_summary": project.dependency_summary or {},
                    "file_count": project.file_count,
                }

                orchestrator = AgentOrchestrator()

                if strategy == "lift_shift":
                    plan = await orchestrator.generate_lift_shift_plan(
                        architecture_summary=project.architecture_summary,
                        project_metadata=project_metadata,
                        risks=project.risk_assessment or [],
                    )

                    report.report_data = plan
                    report.deployment_plan = plan.get("deployment_steps")
                    report.cost_estimate = plan.get("cost_estimate")
                    report.risks = plan.get("risks")
                    report.timeline = plan.get("timeline")
                    report.ci_cd_plan = plan.get("ci_cd")
                    report.monitoring_plan = plan.get("monitoring")
                    report.security_plan = plan.get("security")

                    report.architecture_diagram = _generate_lift_shift_diagram(plan)

                else:
                    logger.info(f"Classifying architecture for '{project.name}'")
                    classification = await orchestrator.classify_architecture(
                        architecture_summary=project.architecture_summary,
                        project_metadata=project_metadata,
                    )
                    arch_type = classification.get("classification", "backend_only")
                    logger.info(
                        f"Architecture classified as '{arch_type}' "
                        f"(confidence: {classification.get('confidence', 'unknown')}) "
                        f"for project {project_id}"
                    )

                    if arch_type == "frontend_only":
                        plan = await orchestrator.generate_frontend_microfrontend_plan(
                            architecture_summary=project.architecture_summary,
                            project_metadata=project_metadata,
                            classification=classification,
                        )
                    elif arch_type == "mvc":
                        plan = await orchestrator.generate_mvc_split_plan(
                            architecture_summary=project.architecture_summary,
                            project_metadata=project_metadata,
                            classification=classification,
                        )
                    else:
                        plan = await orchestrator.generate_backend_microservices_plan(
                            architecture_summary=project.architecture_summary,
                            project_metadata=project_metadata,
                            classification=classification,
                        )

                    plan["arch_classification"] = classification

                    report.report_data = plan
                    report.service_decomposition = (
                        plan.get("services")
                        or plan.get("modules")
                        or plan.get("backend_plan", {}).get("services")
                    )
                    report.migration_phases = plan.get("migration_phases")
                    report.risks = plan.get("risks", [])
                    report.timeline = plan.get("timeline")

                    if arch_type == "mvc":
                        backend_services = plan.get("backend_plan", {}).get("services", [])
                        report.architecture_diagram = _generate_microservices_diagram(
                            {"services": backend_services}
                        )
                    elif arch_type == "frontend_only":
                        report.architecture_diagram = _generate_frontend_diagram(plan)
                    else:
                        report.architecture_diagram = _generate_microservices_diagram(plan)

                try:
                    from app.services.report_service import ReportGenerationService
                    pdf_markdown = await ReportGenerationService.generate_migration_report(project_id)
                    report.pdf_report_markdown = pdf_markdown
                    logger.info(f"Migration PDF report auto-generated for project {project_id}")
                except Exception as pdf_err:
                    logger.warning(f"Migration PDF auto-generation failed (non-critical): {pdf_err}")

                report.status = MigrationStatus.COMPLETED
                project.status = ProjectStatus.COMPLETED
                await db.commit()
                logger.info(
                    f"Migration plan ({strategy}) complete for project {project_id}"
                )

            except Exception as e:
                logger.exception(
                    f"Migration plan generation failed for {project_id}: {e}"
                )
                try:
                    if "report" in locals() and report is not None:
                        report.status = MigrationStatus.FAILED
                    if "project" in locals() and project is not None:
                        project.status = ProjectStatus.FAILED
                    await db.commit()
                except Exception:
                    pass


def _generate_lift_shift_diagram(plan: dict) -> str:
    """Generate a Mermaid.js architecture diagram for Lift & Shift."""
    compute: dict = plan.get("compute_recommendation", {})
    db_mig: dict = plan.get("database_migration", {})
    networking: dict = plan.get("networking", {})

    comp_name = str(compute.get("primary", "Azure App Service"))
    sku = str(compute.get("sku", "P1v3"))

    scaling: dict = compute.get("scaling", {}) if isinstance(compute.get("scaling", {}), dict) else {}
    min_inst = str(scaling.get("min_instances", 1))
    max_inst = str(scaling.get("max_instances", 5))

    lb_name = str(networking.get("load_balancer", "Azure App Gateway"))
    db_target = str(db_mig.get("target", "Azure SQL Database"))

    return f"""graph TD
    classDef azure fill:#0078D4,stroke:#005BA1,stroke-width:2px,color:#fff,rx:5px,ry:5px;
    classDef client fill:#1E1E1E,stroke:#333,stroke-width:2px,color:#fff,rx:5px,ry:5px;
    classDef db fill:#00B294,stroke:#008A72,stroke-width:2px,color:#fff,rx:5px,ry:5px;
    classDef storage fill:#D13438,stroke:#A80000,stroke-width:2px,color:#fff,rx:5px,ry:5px;

    A[Clients/Users]:::client -->|HTTPS| B({lb_name}<br/>SSL Termination):::azure
    B -->|Traffic Routing| C[{comp_name}<br/>SKU: {sku}<br/>Scale: {min_inst}-{max_inst}]:::azure
    C -->|Read/Write| D[({db_target})]:::db
    C -.->|Static Assets| E[Azure Blob Storage]:::storage
    C -.->|Secrets| F{{{{Azure Key Vault}}}}:::azure
    C -.->|Metrics/Logs| G([Azure Monitor<br/>App Insights]):::azure
"""


def _generate_microservices_diagram(plan: dict) -> str:
    """Generate a Mermaid.js architecture diagram for Microservices."""
    raw_services = plan.get("services", [])
    services: list[dict] = raw_services if isinstance(raw_services, list) else []

    infra: dict = plan.get("infrastructure", {}) if isinstance(plan.get("infrastructure", {}), dict) else {}

    api_gateway = str(infra.get("api_gateway", "Azure API Management"))
    broker = str(infra.get("message_broker", "Azure Service Bus"))

    service_nodes = ""
    gateway_links = ""
    broker_links = ""
    db_nodes = ""

    for i, svc in enumerate(services[:8]):
        sv_dict: dict = svc if isinstance(svc, dict) else {}
        name = str(sv_dict.get("service_name", f"Service_{i}"))
        safe_id = f"svc_{i}"
        db_id = f"db_{i}"

        service_nodes += f"        {safe_id}({name}):::internal\n"
        gateway_links += f"    API --> {safe_id}\n"
        broker_links += f"    {safe_id} <--> EventBus\n"
        db_nodes += f"    {safe_id} --> {db_id}[({name} DB)]:::db\n"

    return f"""graph TD
    classDef client fill:#1E1E1E,stroke:#333,color:#fff,rx:5px,ry:5px;
    classDef gateway fill:#0078D4,stroke:#005BA1,color:#fff,rx:5px,ry:5px;
    classDef compute fill:#004578,stroke:#002E50,color:#fff,rx:5px,ry:5px;
    classDef internal fill:#2899F5,stroke:#1A6BDE,color:#fff,rx:5px,ry:5px;
    classDef db fill:#00B294,stroke:#008A72,color:#fff,rx:5px,ry:5px;
    classDef broker fill:#881798,stroke:#5C005C,color:#fff,rx:5px,ry:5px;
    classDef monitor fill:#D13438,stroke:#A80000,color:#fff,rx:20px,ry:20px;

    Clients:::client -->|HTTPS / REST| API[{api_gateway}]:::gateway

    subgraph AKS [Azure Kubernetes Service Cluster]
{service_nodes}
    end

{gateway_links}

    EventBus{{{broker}}}:::broker
{broker_links}

{db_nodes}

    AKS -.->|Logs & Metrics| Monitor([Azure Monitor / App Insights]):::monitor
"""


def _generate_frontend_diagram(plan: dict) -> str:
    """Generate a Mermaid.js architecture diagram for Frontend-Only micro-frontend plans."""
    raw_modules = plan.get("modules", [])
    modules: list[dict] = raw_modules if isinstance(raw_modules, list) else []
    shell_fw = ""
    if isinstance(plan.get("shell_app"), dict):
        shell_fw = str(plan["shell_app"].get("framework", "React"))

    module_nodes = ""
    cdn_links = ""
    for i, mod in enumerate(modules[:6]):
        mod_dict: dict = mod if isinstance(mod, dict) else {}
        name = str(mod_dict.get("module_name", f"Module_{i}"))
        safe_id = f"mfe_{i}"
        module_nodes += f"        {safe_id}[{name}]:::mfe\n"
        cdn_links += f"    Shell --> {safe_id}\n"

    return f"""graph TD
    classDef client fill:#1E1E1E,stroke:#333,color:#fff;
    classDef cdn fill:#0078D4,stroke:#005BA1,color:#fff;
    classDef shell fill:#004578,stroke:#002E50,color:#fff;
    classDef mfe fill:#2899F5,stroke:#1A6BDE,color:#fff;
    classDef monitor fill:#D13438,stroke:#A80000,color:#fff;

    Browser[Browser / Users]:::client -->|HTTPS| CDN[Azure CDN<br/>Azure Front Door]:::cdn
    CDN --> Shell[Shell App<br/>{shell_fw}]:::shell

    subgraph MFEs [Micro-Frontend Modules]
{module_nodes}    end

{cdn_links}
    Shell -..-> Auth[Azure AD B2C<br/>MSAL Auth]:::cdn
    MFEs -..-> Monitor([Azure Static Web Apps<br/>+ App Insights]):::monitor
"""
