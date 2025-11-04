# Documentation Index

Complete guide to all documentation in this repository.

---

## 🚀 Getting Started

Start here if you're new to the project:

1. **[README.md](README.md)** - Project overview and quick start
2. **[QUICKSTART_GRANITE.md](QUICKSTART_GRANITE.md)** - Step-by-step setup guide
3. **[CHEATSHEET.md](CHEATSHEET.md)** - Quick reference for commands

---

## 📋 Configuration

### Setup & Configuration
- **[env.template](env.template)** - Environment variables template
- **[podman-compose.yml](podman-compose.yml)** - Container orchestration
- **[Dockerfile](Dockerfile)** - Container image definition
- **[Makefile](Makefile)** - Task automation commands

### API Reference
- **[docs/litemaas_reference.md](docs/litemaas_reference.md)** - Granite MaaS API guide

---

## 🏗️ Architecture & Technical

### System Design
- **[GRANITE_MAAS_INTEGRATION.md](GRANITE_MAAS_INTEGRATION.md)** - Technical architecture deep dive
- **[docs/architecture_overview.md](docs/architecture_overview.md)** - System architecture
- **[docs/brief.md](docs/brief.md)** - Project brief

### Code Review
- **[docs/review.md](docs/review.md)** - ⭐ Complete code review (70+ pages)
- **[docs/review_summary.md](docs/review_summary.md)** - Executive summary
- **[REVIEW_FIXES.md](REVIEW_FIXES.md)** - Fixes applied after review

### Change History
- **[CHANGES_SUMMARY.md](CHANGES_SUMMARY.md)** - Summary of Granite integration changes

---

## 🛠️ Tools & Scripts

### Helper Scripts
- **[test_maas_connection.py](test_maas_connection.py)** - Test MaaS connectivity
- **[granite_cli.py](granite_cli.py)** - Command-line query tool
- **[app/ingest_cli.py](app/ingest_cli.py)** - Manual document ingestion

### Usage
```bash
# Test connection
make test-maas

# Query from CLI
python3 granite_cli.py "Your question"

# Manual ingestion
python3 -m app.ingest_cli
```

---

## 📚 Knowledge Base

### Red Hat & Open Source
- **[docs/redhat_values.md](docs/redhat_values.md)** - Red Hat values and culture
- **[docs/knwoledge_guide.md](docs/knwoledge_guide.md)** - Knowledge guide

### Security & Best Practices
- **[docs/security_bestpractice.md](docs/security_bestpractice.md)** - Security guidelines
- **[docs/review.md#security-review](docs/review.md#2-security-review)** - Security review section

### Container Management
- **[docs/cheatsheet_podman.md](docs/cheatsheet_podman.md)** - Podman commands
- **[CHEATSHEET.md#container-management](CHEATSHEET.md#container-management)** - Container tips

---

## 📖 Documentation by Role

### For Developers

**Getting Started:**
1. [README.md](README.md)
2. [QUICKSTART_GRANITE.md](QUICKSTART_GRANITE.md)
3. [CHEATSHEET.md](CHEATSHEET.md)

**Development:**
- [Makefile](Makefile) - Available commands
- [env.template](env.template) - Configuration
- [test_maas_connection.py](test_maas_connection.py) - Testing
- [granite_cli.py](granite_cli.py) - CLI tool

**API Documentation:**
- [docs/litemaas_reference.md](docs/litemaas_reference.md)

---

### For Architects

**Architecture:**
1. [GRANITE_MAAS_INTEGRATION.md](GRANITE_MAAS_INTEGRATION.md) - Full technical overview
2. [docs/architecture_overview.md](docs/architecture_overview.md)
3. [docs/review.md](docs/review.md) - Code review

**Key Sections:**
- [Architecture Review](docs/review.md#1-architecture-review)
- [Security Review](docs/review.md#2-security-review)
- [Performance Review](docs/review.md#3-performance-review)

**Design Decisions:**
- [Configuration Management](GRANITE_MAAS_INTEGRATION.md#configuration-management)
- [Container Architecture](GRANITE_MAAS_INTEGRATION.md#container-architecture)
- [Deployment Patterns](GRANITE_MAAS_INTEGRATION.md#deployment-patterns)

---

### For DevOps/SRE

**Deployment:**
1. [QUICKSTART_GRANITE.md](QUICKSTART_GRANITE.md) - Setup guide
2. [podman-compose.yml](podman-compose.yml) - Orchestration
3. [Dockerfile](Dockerfile) - Image build

**Operations:**
- [CHEATSHEET.md](CHEATSHEET.md) - Commands
- [Makefile](Makefile) - Automation
- [docs/cheatsheet_podman.md](docs/cheatsheet_podman.md) - Podman reference

**Monitoring:**
- [Health endpoint](docs/litemaas_reference.md#troubleshooting)
- [Logging](CHEATSHEET.md#useful-logs-to-check)
- [Troubleshooting](QUICKSTART_GRANITE.md#troubleshooting)

**Production:**
- [Security Checklist](docs/review.md#security-checklist-for-production)
- [Production Checklist](GRANITE_MAAS_INTEGRATION.md#production-checklist)
- [Resource Limits](docs/review.md#81-container-orchestration--good)

---

### For Security Team

**Security Documentation:**
1. [docs/review.md#2-security-review](docs/review.md#2-security-review) - Full security review
2. [docs/security_bestpractice.md](docs/security_bestpractice.md) - Security guidelines
3. [GRANITE_MAAS_INTEGRATION.md#security-considerations](GRANITE_MAAS_INTEGRATION.md#security-considerations)

**Key Topics:**
- [Authentication & Authorization](docs/review.md#21-authentication--authorization--good)
- [Input Validation](docs/review.md#22-input-validation--good)
- [Dependency Security](docs/review.md#23-dependency-security--good)
- [Container Security](docs/review.md#24-container-security--good)

**Production Security:**
- [Security Checklist](docs/review.md#security-checklist-for-production)
- [Security Best Practices](docs/litemaas_reference.md#security-best-practices)

---

### For Product/Project Managers

**Overview:**
1. [README.md](README.md) - Project overview
2. [docs/brief.md](docs/brief.md) - Project brief
3. [docs/review_summary.md](docs/review_summary.md) - Code review summary

**Status & Progress:**
- [CHANGES_SUMMARY.md](CHANGES_SUMMARY.md) - Recent changes
- [REVIEW_FIXES.md](REVIEW_FIXES.md) - Fixes applied
- [docs/review_summary.md#application-status](docs/review_summary.md#application-status)

**Roadmap:**
- [Recommendations Priority Matrix](docs/review.md#10-recommendations-priority-matrix)

---

## 📊 Document Map by Topic

### Configuration
```
env.template
├── Application settings
├── MaaS configuration
├── Qdrant settings
└── Deployment settings

docs/litemaas_reference.md
└── API configuration examples
```

### Architecture
```
GRANITE_MAAS_INTEGRATION.md
├── Architecture overview
├── Component details
├── Performance characteristics
└── Deployment patterns

docs/review.md
├── Code quality analysis
├── Security review
├── Performance review
└── Recommendations
```

### Getting Started
```
README.md
└── Quick overview

QUICKSTART_GRANITE.md
├── Step-by-step setup
├── Testing
├── Troubleshooting
└── Helper tools

CHEATSHEET.md
└── Quick reference
```

### Development
```
test_maas_connection.py
└── Test MaaS connectivity

granite_cli.py
└── CLI query tool

Makefile
└── Task automation

tests/test_smoke.py
└── Smoke tests
```

---

## 🔍 Finding What You Need

### "How do I..."

#### ...get started?
→ [QUICKSTART_GRANITE.md](QUICKSTART_GRANITE.md)

#### ...configure the application?
→ [env.template](env.template)

#### ...test if MaaS is working?
→ [test_maas_connection.py](test_maas_connection.py) or `make test-maas`

#### ...deploy to production?
→ [GRANITE_MAAS_INTEGRATION.md#deployment-patterns](GRANITE_MAAS_INTEGRATION.md#deployment-patterns)

#### ...troubleshoot issues?
→ [QUICKSTART_GRANITE.md#troubleshooting](QUICKSTART_GRANITE.md#troubleshooting)

#### ...understand the architecture?
→ [GRANITE_MAAS_INTEGRATION.md](GRANITE_MAAS_INTEGRATION.md)

#### ...review security?
→ [docs/review.md#2-security-review](docs/review.md#2-security-review)

#### ...see what changed?
→ [CHANGES_SUMMARY.md](CHANGES_SUMMARY.md)

---

## 📝 Quick Links

### Most Important Documents

1. **[QUICKSTART_GRANITE.md](QUICKSTART_GRANITE.md)** - Start here!
2. **[CHEATSHEET.md](CHEATSHEET.md)** - Quick reference
3. **[docs/review.md](docs/review.md)** - Complete code review
4. **[GRANITE_MAAS_INTEGRATION.md](GRANITE_MAAS_INTEGRATION.md)** - Architecture

### Most Used Commands

```bash
make help           # Show all commands
make setup-env      # Create .env file
make test-maas      # Test MaaS connection
make run            # Start application
make logs           # View logs
make stop           # Stop application
```

### Most Accessed URLs

```
http://localhost:18089         # Web UI
http://localhost:18089/health  # Health check
http://localhost:18089/docs    # API docs (FastAPI)
http://localhost:6333          # Qdrant dashboard
```

---

## 📚 Document Statistics

| Category | Count | Total Pages (est.) |
|----------|-------|-------------------|
| Setup & Getting Started | 3 | 15 |
| Architecture & Technical | 5 | 85 |
| Code Review | 3 | 75 |
| Configuration | 4 | 10 |
| Helper Scripts | 3 | - |
| Knowledge Base | 5 | 20 |
| **Total** | **23** | **~205** |

---

## 🎯 Recommended Reading Order

### First Time Users
1. README.md
2. QUICKSTART_GRANITE.md
3. CHEATSHEET.md

### Developers
1. QUICKSTART_GRANITE.md
2. docs/litemaas_reference.md
3. granite_cli.py usage
4. docs/review.md (code quality sections)

### Architects
1. GRANITE_MAAS_INTEGRATION.md
2. docs/review.md
3. docs/architecture_overview.md

### Operations
1. QUICKSTART_GRANITE.md
2. CHEATSHEET.md
3. docs/cheatsheet_podman.md
4. Deployment sections in GRANITE_MAAS_INTEGRATION.md

---

## 🔄 Document Maintenance

### Last Updated
- **Code Review:** November 3, 2025
- **Architecture Docs:** November 3, 2025
- **Quick Start:** November 3, 2025
- **Configuration:** November 3, 2025

### Review Schedule
- Code: After major changes
- Architecture: Quarterly
- Configuration: As needed
- Scripts: As features added

---

## 💡 Tips

- **New to the project?** Start with [QUICKSTART_GRANITE.md](QUICKSTART_GRANITE.md)
- **Need quick help?** Check [CHEATSHEET.md](CHEATSHEET.md)
- **Troubleshooting?** See troubleshooting sections in:
  - [QUICKSTART_GRANITE.md#troubleshooting](QUICKSTART_GRANITE.md#troubleshooting)
  - [docs/litemaas_reference.md#troubleshooting](docs/litemaas_reference.md#troubleshooting)
  - [CHEATSHEET.md#troubleshooting](CHEATSHEET.md#troubleshooting)
- **Architecture questions?** Read [GRANITE_MAAS_INTEGRATION.md](GRANITE_MAAS_INTEGRATION.md)
- **Code quality?** Review [docs/review.md](docs/review.md)

---

**This index was generated on November 3, 2025**  
**For the latest documentation, check the repository**

