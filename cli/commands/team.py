"""
Team management and onboarding automation.
"""
import json
import subprocess
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.tree import Tree
from jinja2 import Template

console = Console()
team_app = typer.Typer(help="Team collaboration and onboarding tools")


@dataclass
class TeamMember:
    """Team member information."""
    name: str
    email: str
    role: str
    github_username: str
    skills: List[str]
    experience_level: str  # junior, mid, senior, lead
    start_date: str
    projects: List[str]


@dataclass
class OnboardingTask:
    """Onboarding task definition."""
    id: str
    title: str
    description: str
    category: str  # setup, documentation, code-review, project
    estimated_hours: int
    prerequisites: List[str]
    resources: List[str]
    verification: str  # How to verify completion


@dataclass
class ProjectTemplate:
    """Project template configuration."""
    name: str
    description: str
    tech_stack: List[str]
    required_tools: List[str]
    setup_commands: List[str]
    documentation_links: List[str]


class TeamOnboardingManager:
    """Manages team onboarding processes and documentation."""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.team_config_dir = project_root / ".dx-tools" / "team"
        self.team_config_dir.mkdir(parents=True, exist_ok=True)

    def initialize_team_config(self) -> None:
        """Initialize team configuration files."""
        console.print("[blue]Initializing team configuration...[/blue]")

        # Create team configuration file
        team_config = {
            "team": {
                "name": Prompt.ask("Team name"),
                "description": Prompt.ask("Team description"),
                "slack_channel": Prompt.ask("Slack channel (optional)", default=""),
                "github_org": Prompt.ask("GitHub organization"),
                "wiki_url": Prompt.ask("Team wiki URL (optional)", default="")
            },
            "onboarding": {
                "duration_days": int(Prompt.ask("Onboarding duration (days)", default="14")),
                "buddy_system": Confirm.ask("Use buddy system for new hires?", default=True),
                "required_reviews": int(Prompt.ask("Required code reviews for junior devs", default="2"))
            },
            "development": {
                "branching_strategy": Prompt.ask("Branching strategy", default="gitflow"),
                "code_review_required": True,
                "ci_cd_pipeline": Prompt.ask("CI/CD pipeline tool", default="github-actions"),
                "testing_requirements": ["unit", "integration"]
            }
        }

        config_file = self.team_config_dir / "team-config.yaml"
        with open(config_file, 'w') as f:
            yaml.dump(team_config, f, default_flow_style=False)

        console.print(f"[green]Team configuration saved to: {config_file}[/green]")

        # Create default onboarding tasks
        self._create_default_onboarding_tasks()

        # Create team member templates
        self._create_team_member_template()

        console.print("[green]✅ Team configuration initialized![/green]")

    def _create_default_onboarding_tasks(self) -> None:
        """Create default onboarding task templates."""
        default_tasks = [
            OnboardingTask(
                id="setup-dev-env",
                title="Setup Development Environment",
                description="Install and configure all required development tools",
                category="setup",
                estimated_hours=4,
                prerequisites=[],
                resources=[
                    "Development setup guide",
                    "Required tools list",
                    "Docker installation guide"
                ],
                verification="Successfully run `dx-tools status` and see green checkmarks for all tools"
            ),
            OnboardingTask(
                id="code-style-setup",
                title="Configure Code Style Tools",
                description="Setup linting, formatting, and pre-commit hooks",
                category="setup",
                estimated_hours=1,
                prerequisites=["setup-dev-env"],
                resources=[
                    "Code style guide",
                    "Pre-commit hooks documentation"
                ],
                verification="Successfully run `dx-tools check --fix` without errors"
            ),
            OnboardingTask(
                id="first-code-review",
                title="Submit First Code Review",
                description="Make a small change and go through the code review process",
                category="code-review",
                estimated_hours=3,
                prerequisites=["code-style-setup"],
                resources=[
                    "Code review guidelines",
                    "Git workflow documentation"
                ],
                verification="Successfully merge first PR with at least 2 approvals"
            ),
            OnboardingTask(
                id="architecture-overview",
                title="Learn System Architecture",
                description="Understand the overall system architecture and key components",
                category="documentation",
                estimated_hours=4,
                prerequisites=[],
                resources=[
                    "Architecture diagrams",
                    "API documentation",
                    "Database schema"
                ],
                verification="Complete architecture quiz with 80% score"
            ),
            OnboardingTask(
                id="payment-system-deep-dive",
                title="Payment System Deep Dive",
                description="Learn payment processing, security, and compliance requirements",
                category="project",
                estimated_hours=8,
                prerequisites=["architecture-overview"],
                resources=[
                    "Payment security guidelines",
                    "PCI compliance documentation",
                    "API integration examples"
                ],
                verification="Successfully implement a test payment flow"
            ),
            OnboardingTask(
                id="monitoring-setup",
                title="Setup Monitoring and Alerting",
                description="Configure monitoring tools and understand alerting systems",
                category="setup",
                estimated_hours=2,
                prerequisites=["setup-dev-env"],
                resources=[
                    "Monitoring dashboard access",
                    "Alert configuration guide"
                ],
                verification="Receive and respond to a test alert"
            )
        ]

        tasks_file = self.team_config_dir / "onboarding-tasks.json"
        with open(tasks_file, 'w') as f:
            json.dump([asdict(task) for task in default_tasks], f, indent=2)

        console.print(f"[green]Default onboarding tasks created: {tasks_file}[/green]")

    def _create_team_member_template(self) -> None:
        """Create team member template file."""
        template_member = TeamMember(
            name="Example Developer",
            email="developer@company.com",
            role="Software Engineer",
            github_username="dev-username",
            skills=["Python", "JavaScript", "React", "FastAPI", "PostgreSQL"],
            experience_level="mid",
            start_date=datetime.now().isoformat()[:10],
            projects=["payment-api", "user-dashboard"]
        )

        members_file = self.team_config_dir / "team-members.json"
        with open(members_file, 'w') as f:
            json.dump([asdict(template_member)], f, indent=2)

        console.print(f"[green]Team member template created: {members_file}[/green]")

    def generate_onboarding_plan(self, member_name: str, role: str, experience_level: str) -> str:
        """Generate personalized onboarding plan."""
        tasks_file = self.team_config_dir / "onboarding-tasks.json"
        if not tasks_file.exists():
            console.print("[red]Onboarding tasks not found. Run 'dx-tools team init' first.[/red]")
            return ""

        with open(tasks_file, 'r') as f:
            all_tasks = json.load(f)

        # Filter tasks based on experience level
        filtered_tasks = []
        for task_data in all_tasks:
            task = OnboardingTask(**task_data)

            # Adjust tasks based on experience level
            if experience_level == "senior" and task.category == "setup":
                task.estimated_hours = max(1, task.estimated_hours // 2)  # Senior devs need less time
            elif experience_level == "junior":
                task.estimated_hours = int(task.estimated_hours * 1.5)  # Junior devs need more time

            filtered_tasks.append(task)

        # Generate personalized plan
        plan_template = Template('''# Onboarding Plan for {{ member_name }}

**Role:** {{ role }}
**Experience Level:** {{ experience_level }}
**Generated:** {{ generated_date }}

## Overview

Welcome to the team! This personalized onboarding plan will help you get up to speed with our development processes, tools, and systems. The plan is organized into categories and estimated to take **{{ total_hours }} hours** over **{{ duration_days }} days**.

## Onboarding Timeline

{% for task in tasks %}
### {{ loop.index }}. {{ task.title }}

**Category:** {{ task.category | title }}
**Estimated Time:** {{ task.estimated_hours }} hours
{% if task.prerequisites %}**Prerequisites:** {{ task.prerequisites | join(", ") }}{% endif %}

{{ task.description }}

**Resources:**
{% for resource in task.resources %}
- {{ resource }}
{% endfor %}

**Verification:** {{ task.verification }}

---
{% endfor %}

## Quick Reference

### Development Tools Checklist
- [ ] Python {{ python_version }} or later
- [ ] Git configured with your email
- [ ] IDE/Editor with our recommended extensions
- [ ] Docker for local development
- [ ] Access to team repositories
- [ ] VPN configured (if required)

### Important Links
- Team Wiki: [Add team wiki URL]
- Code Style Guide: [Add style guide URL]
- API Documentation: [Add API docs URL]
- Slack Channels: #general, #development, #{{ role.lower().replace(' ', '-') }}

### First Week Goals
1. Complete development environment setup
2. Understand team workflow and processes
3. Review codebase and architecture documentation
4. Submit your first code review
5. Meet with team members and your buddy (if assigned)

### Getting Help
- **Technical Questions:** Ask in #development Slack channel
- **Process Questions:** Ask your buddy or team lead
- **Access Issues:** Contact IT support
- **Emergency:** Use team escalation process

## Tips for Success
- Don't hesitate to ask questions - we're here to help!
- Take notes during meetings and code reviews
- Set up your development environment completely before diving into code
- Focus on understanding our domain (payments/billing) thoroughly
- Participate in team meetings and discussions

---

*This plan was generated automatically by dx-tools. If you need adjustments or have questions, please reach out to your team lead.*
''')

        total_hours = sum(task.estimated_hours for task in filtered_tasks)
        duration_days = max(14, total_hours // 6)  # Assuming 6 hours of onboarding per day

        plan_content = plan_template.render(
            member_name=member_name,
            role=role,
            experience_level=experience_level,
            generated_date=datetime.now().strftime('%Y-%m-%d'),
            tasks=filtered_tasks,
            total_hours=total_hours,
            duration_days=duration_days,
            python_version="3.9"
        )

        # Save personalized plan
        plan_file = self.team_config_dir / f"onboarding-plan-{member_name.lower().replace(' ', '-')}.md"
        with open(plan_file, 'w') as f:
            f.write(plan_content)

        return str(plan_file)

    def generate_team_dashboard(self) -> str:
        """Generate team dashboard with member info and project status."""
        members_file = self.team_config_dir / "team-members.json"
        if not members_file.exists():
            console.print("[red]Team members file not found. Add team members first.[/red]")
            return ""

        with open(members_file, 'r') as f:
            members_data = json.load(f)

        members = [TeamMember(**member) for member in members_data]

        dashboard_template = Template('''# Team Dashboard

**Last Updated:** {{ updated_date }}
**Team Size:** {{ team_size }} members

## Team Overview

{% for member in members %}
### {{ member.name }} ({{ member.role }})
- **Experience:** {{ member.experience_level | title }}
- **GitHub:** [@{{ member.github_username }}](https://github.com/{{ member.github_username }})
- **Skills:** {{ member.skills | join(", ") }}
- **Projects:** {{ member.projects | join(", ") }}
- **Tenure:** {{ member.tenure_days }} days

{% endfor %}

## Skills Matrix

| Member | Python | JavaScript | React | FastAPI | PostgreSQL | AWS | Docker |
|--------|--------|------------|-------|---------|------------|-----|--------|
{% for member in members %}
| {{ member.name }} | {{ '✅' if 'Python' in member.skills else '❌' }} | {{ '✅' if 'JavaScript' in member.skills else '❌' }} | {{ '✅' if 'React' in member.skills else '❌' }} | {{ '✅' if 'FastAPI' in member.skills else '❌' }} | {{ '✅' if 'PostgreSQL' in member.skills else '❌' }} | {{ '✅' if 'AWS' in member.skills else '❌' }} | {{ '✅' if 'Docker' in member.skills else '❌' }} |
{% endfor %}

## Experience Distribution

- **Senior:** {{ experience_counts.senior }} members
- **Mid-level:** {{ experience_counts.mid }} members
- **Junior:** {{ experience_counts.junior }} members

## Recent Onboarding

{% for member in recent_members %}
- **{{ member.name }}** - Started {{ member.start_date }} ({{ member.tenure_days }} days ago)
{% endfor %}

## Team Capacity by Project

{% for project, project_members in projects.items() %}
### {{ project | title }}
{% for member in project_members %}
- {{ member.name }} ({{ member.role }}, {{ member.experience_level }})
{% endfor %}
{% endfor %}

---

*Dashboard generated automatically by dx-tools. Update team-members.json to reflect changes.*
''')

        # Calculate member tenure
        for member in members:
            start_date = datetime.fromisoformat(member.start_date)
            member.tenure_days = (datetime.now() - start_date).days

        # Calculate experience distribution
        experience_counts = {
            'senior': len([m for m in members if m.experience_level == 'senior']),
            'mid': len([m for m in members if m.experience_level == 'mid']),
            'junior': len([m for m in members if m.experience_level == 'junior']),
            'lead': len([m for m in members if m.experience_level == 'lead'])
        }

        # Recent members (joined in last 90 days)
        recent_members = [
            m for m in members
            if (datetime.now() - datetime.fromisoformat(m.start_date)).days <= 90
        ]

        # Group by projects
        projects = {}
        for member in members:
            for project in member.projects:
                if project not in projects:
                    projects[project] = []
                projects[project].append(member)

        dashboard_content = dashboard_template.render(
            updated_date=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            team_size=len(members),
            members=members,
            experience_counts=experience_counts,
            recent_members=recent_members,
            projects=projects
        )

        dashboard_file = self.team_config_dir / "team-dashboard.md"
        with open(dashboard_file, 'w') as f:
            f.write(dashboard_content)

        return str(dashboard_file)

    def create_project_template(self, template_name: str, tech_stack: List[str]) -> str:
        """Create reusable project template for team consistency."""

        setup_commands = []
        required_tools = ["git", "python3", "pip"]

        # Add stack-specific setup
        if "fastapi" in [t.lower() for t in tech_stack]:
            setup_commands.extend([
                "pip install fastapi uvicorn[standard]",
                "pip install python-multipart",  # For form data
                "pip install python-jose[cryptography]"  # For JWT
            ])

        if "react" in [t.lower() for t in tech_stack]:
            required_tools.extend(["node", "npm"])
            setup_commands.extend([
                "npm install react react-dom",
                "npm install @types/react @types/react-dom"  # TypeScript support
            ])

        if "docker" in [t.lower() for t in tech_stack]:
            required_tools.append("docker")
            setup_commands.extend([
                "docker-compose build",
                "docker-compose up -d"
            ])

        template = ProjectTemplate(
            name=template_name,
            description=f"Project template with {', '.join(tech_stack)}",
            tech_stack=tech_stack,
            required_tools=required_tools,
            setup_commands=setup_commands,
            documentation_links=[
                "README.md",
                "docs/setup.md",
                "docs/development.md",
                "docs/deployment.md"
            ]
        )

        template_file = self.team_config_dir / f"project-template-{template_name.lower()}.json"
        with open(template_file, 'w') as f:
            json.dump(asdict(template), f, indent=2)

        return str(template_file)


# CLI Commands

@team_app.command()
def init() -> None:
    """Initialize team configuration and onboarding templates."""
    project_root = Path.cwd()
    manager = TeamOnboardingManager(project_root)
    manager.initialize_team_config()


@team_app.command()
def add_member(
    name: str = typer.Option(..., "--name", help="Team member name"),
    email: str = typer.Option(..., "--email", help="Team member email"),
    role: str = typer.Option(..., "--role", help="Role (e.g., Software Engineer, Senior Developer)"),
    github: str = typer.Option(..., "--github", help="GitHub username"),
    experience: str = typer.Option(..., "--experience", help="Experience level (junior, mid, senior, lead)"),
    skills: str = typer.Option("", "--skills", help="Comma-separated skills"),
    projects: str = typer.Option("", "--projects", help="Comma-separated projects")
) -> None:
    """Add a new team member."""
    project_root = Path.cwd()
    team_config_dir = project_root / ".dx-tools" / "team"
    members_file = team_config_dir / "team-members.json"

    if not members_file.exists():
        console.print("[red]Team configuration not found. Run 'dx-tools team init' first.[/red]")
        return

    # Load existing members
    with open(members_file, 'r') as f:
        members_data = json.load(f)

    # Create new member
    new_member = TeamMember(
        name=name,
        email=email,
        role=role,
        github_username=github,
        skills=skills.split(",") if skills else [],
        experience_level=experience,
        start_date=datetime.now().isoformat()[:10],
        projects=projects.split(",") if projects else []
    )

    # Add to list
    members_data.append(asdict(new_member))

    # Save updated list
    with open(members_file, 'w') as f:
        json.dump(members_data, f, indent=2)

    console.print(f"[green]✅ Added team member: {name}[/green]")


@team_app.command()
def onboard(
    member: str = typer.Argument(..., help="Team member name"),
    role: str = typer.Option("Software Engineer", "--role", help="Role"),
    experience: str = typer.Option("mid", "--experience", help="Experience level")
) -> None:
    """Generate personalized onboarding plan for team member."""
    project_root = Path.cwd()
    manager = TeamOnboardingManager(project_root)

    plan_file = manager.generate_onboarding_plan(member, role, experience)
    if plan_file:
        console.print(f"[green]✅ Onboarding plan created: {plan_file}[/green]")


@team_app.command()
def dashboard() -> None:
    """Generate team dashboard with member info and project status."""
    project_root = Path.cwd()
    manager = TeamOnboardingManager(project_root)

    dashboard_file = manager.generate_team_dashboard()
    if dashboard_file:
        console.print(f"[green]✅ Team dashboard created: {dashboard_file}[/green]")


@team_app.command()
def template(
    name: str = typer.Argument(..., help="Template name"),
    stack: str = typer.Option(..., "--stack", help="Comma-separated tech stack")
) -> None:
    """Create project template for team consistency."""
    project_root = Path.cwd()
    manager = TeamOnboardingManager(project_root)

    tech_stack = stack.split(",")
    template_file = manager.create_project_template(name, tech_stack)
    console.print(f"[green]✅ Project template created: {template_file}[/green]")


@team_app.command()
def status() -> None:
    """Show team configuration status."""
    project_root = Path.cwd()
    team_config_dir = project_root / ".dx-tools" / "team"

    if not team_config_dir.exists():
        console.print("[red]Team configuration not found. Run 'dx-tools team init' first.[/red]")
        return

    # Check configuration files
    files_status = []
    config_files = {
        "team-config.yaml": "Team configuration",
        "team-members.json": "Team members",
        "onboarding-tasks.json": "Onboarding tasks"
    }

    for file_name, description in config_files.items():
        file_path = team_config_dir / file_name
        status = "✅" if file_path.exists() else "❌"
        files_status.append((description, status))

    # Display status table
    status_table = Table(title="Team Configuration Status")
    status_table.add_column("Component", style="cyan")
    status_table.add_column("Status", justify="center")

    for component, status in files_status:
        status_table.add_row(component, status)

    console.print(status_table)

    # Show team member count
    members_file = team_config_dir / "team-members.json"
    if members_file.exists():
        with open(members_file, 'r') as f:
            members_data = json.load(f)
        console.print(f"\n[blue]Team has {len(members_data)} members[/blue]")


@team_app.command()
def standup() -> None:
    """Generate daily standup template and reminders."""
    project_root = Path.cwd()
    team_config_dir = project_root / ".dx-tools" / "team"

    standup_template = """# Daily Standup - {{ date }}

## Agenda
1. **Yesterday's Achievements**
2. **Today's Goals**
3. **Blockers & Help Needed**
4. **Announcements**

## Team Updates

{% for member in members %}
### {{ member.name }}
- **Yesterday:**
- **Today:**
- **Blockers:**

{% endfor %}

## Action Items
- [ ] Follow up on blocked items
- [ ] Update project status
- [ ] Schedule code reviews

---
*Generated by dx-tools team standup*
"""

    members_file = team_config_dir / "team-members.json"
    members_data = []

    if members_file.exists():
        with open(members_file, 'r') as f:
            members_data = json.load(f)

    template_obj = Template(standup_template)
    standup_content = template_obj.render(
        date=datetime.now().strftime('%Y-%m-%d'),
        members=[TeamMember(**m) for m in members_data]
    )

    # Save standup template
    standup_file = project_root / f"standup-{datetime.now().strftime('%Y-%m-%d')}.md"
    with open(standup_file, 'w') as f:
        f.write(standup_content)

    console.print(f"[green]✅ Daily standup template created: {standup_file}[/green]")


@team_app.command()
def knowledge_base() -> None:
    """Initialize team knowledge base structure."""
    project_root = Path.cwd()
    kb_dir = project_root / "docs" / "knowledge-base"
    kb_dir.mkdir(parents=True, exist_ok=True)

    knowledge_areas = {
        "architecture": "System Architecture and Design Patterns",
        "apis": "API Documentation and Examples",
        "deployment": "Deployment Processes and Environments",
        "troubleshooting": "Common Issues and Solutions",
        "onboarding": "Onboarding Resources and Checklists",
        "security": "Security Guidelines and Best Practices",
        "testing": "Testing Strategies and Guidelines"
    }

    tree = Tree("📚 Knowledge Base Structure")

    for area, description in knowledge_areas.items():
        area_dir = kb_dir / area
        area_dir.mkdir(exist_ok=True)

        # Create README for each area
        readme_content = f"""# {description}

## Overview

This section contains documentation and resources related to {description.lower()}.

## Contents

- `README.md` - This overview document
- `guidelines.md` - Best practices and guidelines
- `examples/` - Code examples and templates
- `troubleshooting.md` - Common issues and solutions

## Contributing

When adding new documentation:

1. Follow the established structure
2. Include practical examples
3. Keep documentation up to date
4. Use clear, concise language
5. Add relevant links and resources

## Quick Links

- [Team Wiki](../team-wiki.md)
- [Development Setup](../setup/development.md)
- [Code Style Guide](../development/style-guide.md)

---
*Part of the team knowledge base - keep it current!*
"""

        readme_file = area_dir / "README.md"
        with open(readme_file, 'w') as f:
            f.write(readme_content)

        # Create examples directory
        examples_dir = area_dir / "examples"
        examples_dir.mkdir(exist_ok=True)

        tree.add(f"📁 {area}/ - {description}")

    console.print(tree)
    console.print(f"\n[green]✅ Knowledge base structure created in: {kb_dir}[/green]")
    console.print("\n[blue]Next steps:[/blue]")
    console.print("1. Populate each section with relevant documentation")
    console.print("2. Add team-specific guidelines and examples")
    console.print("3. Set up regular documentation review process")
    console.print("4. Include knowledge base in new team member onboarding")