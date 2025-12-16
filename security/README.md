# 🔒 Security Toolkit

This folder contains security tools to analyze and test the project.

## 📋 Overview

| Script | Purpose | Output |
|--------|---------|--------|
| `dependency_check.py` | Analysis of Python dependency vulnerabilities | `dependency_report.json` |
| `run_bandit.py` | Static security analysis of Python code | `bandit_report.json` |
| `endpoint_smoketests.py` | Basic API endpoint tests | Console output |

---

## 🔍 Detailed Scripts

### 1. dependency_check.py

**Purpose:** Analysis of installed Python dependency vulnerabilities

**How it works:**
1. Checks if `pip-audit` is installed
2. Scans all Python dependencies
3. Generates a JSON report of vulnerabilities
4. Displays a summary in the terminal

**Usage:**
```bash
python dependency_check.py
```

**Prerequisites:**
```bash
pip install pip-audit
```

---

### 2. run_bandit.py

**Purpose:** Static security analysis of Python code

**Detects:**
- Dangerous functions (`eval`, `pickle`, etc.)
- Hard-coded secrets
- Unprotected user inputs
- Risky system operations
- Problematic imports

**Usage:**
```bash
python run_bandit.py
```

**Command executed:**
```bash
bandit -r . -f json -o bandit_report.json
```

---

### 3. endpoint_smoketests.py

**Purpose:** Basic tests to verify API functionality

**Tests performed:**
- **GET /ping** : Verify that the server responds
- **POST /message** : Test with invalid data

**Usage:**
```bash
python endpoint_smoketests.py
```

**Configuration:**
Modify `BASE_URL` according to your environment (default: `http://localhost:3000`)

---

## 🚀 Complete Execution

To run all security tests:

```bash
# 1. Dependency analysis
python dependency_check.py

# 2. Code analysis
python run_bandit.py

# 3. Endpoint tests
python endpoint_smoketests.py
```

## 📊 Generated Reports

| File | Content |
|------|---------|
| `dependency_report.json` | Python dependency vulnerabilities |
| `bandit_report.json` | Security issues in code |

## 🔧 CI/CD Integration

These scripts can be integrated into GitLab CI/CD for automatic checks:

```yaml
security_check:
  script:
    - cd security
    - python dependency_check.py
    - python run_bandit.py
    - python endpoint_smoketests.py
  artifacts:
    reports:
      - security/*.json
```

## ⚠️ Important Notes

- Scripts are designed to be simple and easily extensible
- Make sure the backend is started before running smoke tests
- JSON reports can be integrated into security monitoring tools
