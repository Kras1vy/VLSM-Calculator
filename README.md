# 🌐 VLSM Subnet Calculator

A professional **Variable Length Subnet Masking (VLSM) Calculator** built with FastAPI. This tool demonstrates advanced IPv4 subnetting by optimally allocating subnet blocks within a parent network based on host requirements.

![VLSM Calculator](https://img.shields.io/badge/VLSM-Calculator-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.115.0-green) ![Python](https://img.shields.io/badge/Python-3.8+-brightgreen)

## 📋 Table of Contents

- [What is VLSM?](#what-is-vlsm)
- [Features](#features)
- [Requirements](#requirements)
- [Installation Guide](#installation-guide)
- [Running the Application](#running-the-application)
- [Testing Guide](#testing-guide)
- [Usage Examples](#usage-examples)
- [API Documentation](#api-documentation)
- [Troubleshooting](#troubleshooting)
- [Project Structure](#project-structure)
- [Algorithm Details](#algorithm-details)
- [Educational Use Cases](#educational-use-cases)

## 🎯 What is VLSM?

**Variable Length Subnet Masking (VLSM)** is an advanced IP subnetting technique that allows you to use different subnet mask lengths within the same network. Unlike traditional fixed-length subnetting where all subnets have the same size, VLSM allocates exactly the amount of IP addresses needed for each subnet, maximizing address space efficiency.

### Key Benefits:
- 📊 **Efficient Address Usage**: No wasted IP addresses
- 🎯 **Optimal Allocation**: Each subnet gets exactly what it needs
- 🔧 **Scalable Design**: Easy to add new subnets
- 💰 **Cost Effective**: Better utilization of assigned IP blocks

### VLSM vs Traditional Subnetting:
| Traditional Subnetting | VLSM |
|----------------------|------|
| All subnets same size | Variable subnet sizes |
| Wastes IP addresses | Optimal IP usage |
| Fixed /24, /25, etc. | Dynamic /23, /25, /27, etc. |

## ✨ Features

- 🧮 **Complete VLSM Algorithm**: Implements industry-standard VLSM allocation
- 🌐 **Modern Web Interface**: Clean, responsive design for easy subnet planning
- 🔌 **RESTful JSON API**: Programmatic access for automation and integration
- ⚡ **Proper Block Alignment**: Subnets aligned to optimal boundaries
- ❌ **Comprehensive Error Handling**: Clear validation and error reporting
- 📊 **Free Block Tracking**: Shows remaining unallocated address space
- 📱 **Mobile Responsive**: Works on desktop, tablet, and mobile devices
- 🎨 **Professional UI/UX**: Modern interface with clear visual feedback

## 💻 Requirements

### System Requirements:
- **Operating System**: Windows 10+, macOS 10.14+, or Linux
- **Python**: Version 3.8 or higher
- **Memory**: 512MB RAM minimum
- **Disk Space**: 100MB free space
- **Internet**: Required for initial setup only

### Software Requirements:
- **uv package manager** (recommended) or **pip**
- **Web Browser**: Chrome, Firefox, Safari, or Edge

## 🚀 Installation Guide

### Step 1: Check Python Installation

First, verify that Python 3.8+ is installed:

```bash
python3 --version
# Should show: Python 3.8.x or higher
```

If Python is not installed:
- **Windows**: Download from [python.org](https://python.org/downloads/)
- **macOS**: Install via Homebrew: `brew install python3`
- **Linux**: Use your package manager: `sudo apt install python3`

### Step 2: Install uv Package Manager

**uv** is a fast Python package installer. Install it with one command:

#### On macOS/Linux:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

#### On Windows (PowerShell):
```powershell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

#### Alternative (using pip):
```bash
pip install uv
```

### Step 3: Get the Project Files

Clone the project to your computer:

```bash
git clone https://github.com/Kras1vy/VLSM-Calculator.git
cd VLSM-Calculator
```

### Step 4: Install Dependencies

Install all required Python packages:

```bash
uv sync
```

This command will:
- Create a virtual environment
- Install FastAPI, Uvicorn, Jinja2, and other dependencies
- Set up the project for development

## 🏃‍♂️ Running the Application

### Method 1: Using uv (Recommended)

```bash
uv run uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### Method 2: Direct Python execution

```bash
uv run main.py
```

### Method 3: Using the development script

```bash
uv run python run_dev.py
```

### Expected Output:
```
INFO:     Will watch for changes in these directories: ['/path/to/network-group']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [12345] using statreload
INFO:     Started server process [12346]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### Accessing the Application:

1. **Web Interface**: Open your browser and go to `http://127.0.0.1:8000`
2. **API Documentation**: Visit `http://127.0.0.1:8000/docs` for interactive API docs
3. **Alternative API Docs**: Visit `http://127.0.0.1:8000/redoc` for ReDoc documentation

## 🧪 Testing Guide

### Quick Health Check

First, verify the application is running:

```bash
curl http://127.0.0.1:8000/health
```

**Expected Response:**
```json
{"status":"ok"}
```

### Basic Web Interface Test

1. Open `http://127.0.0.1:8000` in your browser
2. You should see a form with:
   - Parent Network field (pre-filled with `10.10.0.0/16`)
   - 5 subnet requirement rows
   - A blue "Calculate VLSM" button

### Test with Example Data

The form comes pre-loaded with example data. Click **"Calculate VLSM"** to test.

**Expected Result:**
- HQ: 10.10.0.0/23 (510 host capacity)
- Branch A: 10.10.2.0/25 (126 host capacity)
- CCTV: 10.10.4.0/26 (62 host capacity)
- Printers: 10.10.8.0/27 (30 host capacity)
- Mgmt: 10.10.16.0/28 (14 host capacity)

### API Testing with curl

#### Test 1: Basic VLSM Calculation
```bash
curl -X POST "http://127.0.0.1:8000/calc.json" \
-H "Content-Type: application/json" \
-d '{
  "parent": "10.10.0.0/16",
  "requests": [
    {"name": "HQ", "hosts": 500},
    {"name": "Branch A", "hosts": 120},
    {"name": "CCTV", "hosts": 50}
  ]
}'
```

#### Test 2: Error Handling (Insufficient Space)
```bash
curl -X POST "http://127.0.0.1:8000/calc.json" \
-H "Content-Type: application/json" \
-d '{
  "parent": "192.168.1.0/28",
  "requests": [
    {"name": "Large Network", "hosts": 100}
  ]
}'
```

**Expected Error Response:**
```json
{
  "detail": "Cannot allocate subnet 'Large Network' requiring 100 hosts in 192.168.1.0/28"
}
```

#### Test 3: Invalid Input Validation
```bash
curl -X POST "http://127.0.0.1:8000/calc.json" \
-H "Content-Type: application/json" \
-d '{
  "parent": "invalid-network",
  "requests": [{"name": "Test", "hosts": 10}]
}'
```

### API Testing with Python

Create a test script `test_api.py`:

```python
import requests
import json

# Test basic functionality
def test_vlsm_calculation():
    url = "http://127.0.0.1:8000/calc.json"
    data = {
        "parent": "10.10.0.0/16",
        "requests": [
            {"name": "HQ", "hosts": 500},
            {"name": "Branch", "hosts": 100},
            {"name": "WiFi", "hosts": 50}
        ]
    }

    response = requests.post(url, json=data)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")

if __name__ == "__main__":
    test_vlsm_calculation()
```

Run the test:
```bash
uv run python test_api.py
```

## 📚 Usage Examples

### Example 1: Corporate Network Design

**Scenario**: Design subnets for a company with multiple departments.

**Input:**
- Parent Network: `172.16.0.0/16`
- Requirements:
  - Sales Department: 200 users
  - Engineering: 150 users
  - Marketing: 75 users
  - IT Department: 30 users
  - Guest WiFi: 50 users

**Steps:**
1. Open the web interface
2. Enter `172.16.0.0/16` as parent network
3. Fill in the subnet requirements
4. Click "Calculate VLSM"

**Expected Allocation:**
- Sales: 172.16.0.0/24 (254 hosts)
- Engineering: 172.16.1.0/24 (254 hosts)
- Marketing: 172.16.2.0/25 (126 hosts)
- Guest WiFi: 172.16.4.0/26 (62 hosts)
- IT: 172.16.8.0/27 (30 hosts)

### Example 2: Small Office Network

**Input via API:**
```json
{
  "parent": "192.168.1.0/24",
  "requests": [
    {"name": "Workstations", "hosts": 100},
    {"name": "Servers", "hosts": 10},
    {"name": "Printers", "hosts": 5},
    {"name": "Management", "hosts": 3}
  ]
}
```

### Example 3: Educational Lab Network

**Scenario**: Network lab with multiple practice subnets.

**Input:**
```json
{
  "parent": "10.0.0.0/16",
  "requests": [
    {"name": "Lab1-Large", "hosts": 1000},
    {"name": "Lab2-Medium", "hosts": 500},
    {"name": "Lab3-Small", "hosts": 100},
    {"name": "Lab4-Tiny", "hosts": 20},
    {"name": "Management", "hosts": 10}
  ]
}
```

## 🔌 API Documentation

### Base URL
```
http://127.0.0.1:8000
```

### Endpoints

#### POST /calc.json
Calculate VLSM subnet allocation.

**Request Body:**
```json
{
  "parent": "string (CIDR notation)",
  "requests": [
    {
      "name": "string (1-50 characters)",
      "hosts": "integer (≥ 1)"
    }
  ]
}
```

**Response (200 OK):**
```json
{
  "parent": "string",
  "allocated": [
    {
      "name": "string",
      "network": "string (CIDR)",
      "mask": "string (dotted decimal)",
      "broadcast": "string (IP address)",
      "first_usable": "string (IP address)",
      "last_usable": "string (IP address)",
      "host_capacity": "integer"
    }
  ],
  "free_blocks": ["string (CIDR)", ...]
}
```

**Error Response (400 Bad Request):**
```json
{
  "detail": "string (error description)"
}
```

#### GET /health
Health check endpoint.

**Response (200 OK):**
```json
{
  "status": "ok"
}
```

#### GET /docs
Interactive API documentation (Swagger UI).

#### GET /redoc
Alternative API documentation (ReDoc).

### Rate Limiting
No rate limiting is currently implemented. For production use, consider adding rate limiting middleware.

### Authentication
No authentication is required for this educational tool.

## 🔧 Troubleshooting

### Common Issues and Solutions

#### Issue: "Address already in use" Error
```
ERROR: [Errno 48] Address already in use
```

**Solution:**
1. Stop any running instance: `Ctrl+C`
2. Wait 5 seconds
3. Try a different port:
   ```bash
   uv run uvicorn main:app --host 127.0.0.1 --port 8001 --reload
   ```

#### Issue: "Command not found: uv"
**Solution:**
1. Restart your terminal
2. Check if uv is in PATH: `which uv`
3. Reinstall uv following Step 2 in Installation Guide

#### Issue: "Module not found" Error
**Solution:**
```bash
# Reinstall dependencies
uv sync --force
```

#### Issue: Browser Shows "This site can't be reached"
**Solutions:**
1. Verify the server is running (check terminal output)
2. Try `http://localhost:8000` instead of `http://127.0.0.1:8000`
3. Check firewall settings
4. Try a different port: `--port 8001`

#### Issue: Invalid Parent Network Error
**Common Mistakes:**
- ❌ `192.168.1.0` (missing /24)
- ❌ `192.168.1.0/33` (invalid prefix)
- ❌ `192.168.1.256/24` (invalid IP)

**Correct Format:**
- ✅ `192.168.1.0/24`
- ✅ `10.0.0.0/16`
- ✅ `172.16.0.0/12`

#### Issue: "Cannot allocate subnet" Error
This means the parent network is too small for the requested subnets.

**Example Problem:**
- Parent: `192.168.1.0/28` (14 usable addresses)
- Request: 50 hosts

**Solution:**
- Use a larger parent network (e.g., `/24` instead of `/28`)
- Reduce the number of requested hosts

### Getting Help

1. **Check Logs**: Look at the terminal output for detailed error messages
2. **Validate Input**: Ensure parent network is valid CIDR notation
3. **Test with Examples**: Use the provided test cases first
4. **Browser Console**: Check browser console (F12) for JavaScript errors

## 📁 Project Structure

```
network-group/
├── 📄 main.py              # FastAPI application and web routes
├── 🧮 vlsm_core.py         # Core VLSM allocation algorithm
├── 📊 models.py            # Pydantic data validation models
├── 🏃 run_dev.py           # Development server launcher
├── 📋 pyproject.toml       # Project configuration and dependencies
├── 🔒 uv.lock              # Locked dependency versions
├── 📚 README.md            # This documentation
├── 📁 templates/
│   └── 🌐 index.html       # Web interface HTML template
└── 📁 static/
    └── 🎨 style.css        # Additional CSS styles
```

### Key Components:

- **`main.py`**: FastAPI application with both web and API endpoints
- **`vlsm_core.py`**: Core VLSM algorithm implementation
- **`models.py`**: Pydantic models for request/response validation
- **`templates/index.html`**: Complete web interface with embedded CSS
- **`pyproject.toml`**: Modern Python project configuration

## ⚙️ Algorithm Details

### Core VLSM Process

1. **Input Validation**: Verify parent network and subnet requests
2. **Sorting**: Order subnets by host count (largest first)
3. **Prefix Calculation**: Determine minimum subnet mask for each request
4. **Block Allocation**: Find suitable free blocks with proper alignment
5. **Free Block Management**: Track and split remaining address space

### Key Functions

#### `required_prefix_for_hosts(hosts: int) -> int`
Calculates the minimum prefix length needed for the specified number of hosts.

```python
# Example: 100 hosts requires /25 (126 usable addresses)
prefix = required_prefix_for_hosts(100)  # Returns 25
```

#### `allocate_vlsm(parent_cidr: str, requests: List[SubnetRequest]) -> AllocationResult`
Main VLSM allocation function that returns complete subnet allocation.

### Alignment Algorithm

Subnets must be aligned to their block size:
- `/24` subnet (256 addresses) → must start at multiples of 256
- `/25` subnet (128 addresses) → must start at multiples of 128
- `/26` subnet (64 addresses) → must start at multiples of 64

### Constraints and Limitations

- **Minimum Subnet**: `/30` (2 usable hosts)
- **No /31 or /32**: Not used for regular host networks
- **IPv4 Only**: IPv6 support not implemented
- **Single Parent**: One parent network per calculation
- **No Aggregation**: Results are not summarized

## 🎓 Educational Use Cases

This VLSM calculator is perfect for:

### Network Engineering Students
- Understanding VLSM concepts
- Practicing subnet design
- Comparing VLSM vs. fixed-length subnetting

### Certification Preparation
- **CCNA**: IPv4 addressing and subnetting
- **CCNP**: Advanced routing and addressing
- **Network+**: Subnetting and VLSM

### Real-World Scenarios
- Corporate network design
- ISP address allocation
- Data center network planning

### Classroom Exercises
- Group projects on network design
- Individual practice problems
- Comparing manual calculations with tool results

---

**Happy Subnetting! 🌐**
