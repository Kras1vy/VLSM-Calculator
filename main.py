"""
FastAPI VLSM Subnet Calculator - Main Application Module

This module provides the main FastAPI application with both web interface and JSON API endpoints
for Variable Length Subnet Masking (VLSM) calculations. It supports:
- Interactive web form for manual subnet planning
- RESTful JSON API for programmatic access
- Comprehensive input validation and error handling
- Professional-grade subnet allocation using VLSM principles

Author: Network Group
Version: 1.0.0
"""

from __future__ import annotations

import ipaddress
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

# Import custom models and core VLSM logic
from models import AllocatedOut, HealthResponse, VlsmInput, VlsmOutput
from vlsm_core import SubnetRequest, allocate_vlsm

# Initialize FastAPI application instance with metadata
app = FastAPI(
    title="VLSM Subnet Calculator",
    description="Professional VLSM calculator with web interface and JSON API",
    version="1.0.0",
    docs_url="/docs",  # Swagger UI documentation
    redoc_url="/redoc",  # ReDoc documentation
)

# Configure Jinja2 templates for HTML rendering
templates = Jinja2Templates(directory="templates")

# Mount static files directory for CSS, JS, images (if it exists)
static_path = Path("static")
if static_path.exists():
    app.mount("/static", StaticFiles(directory="static"), name="static")


def _validate_parent_network(parent: str) -> str:
    """Validate parent network input."""
    parent_clean = parent.strip()
    if not parent_clean:
        raise ValueError("Parent network is required")

    try:
        _ = ipaddress.IPv4Network(parent_clean, strict=False)
    except ValueError as e:
        raise ValueError(f"Invalid parent network format: {parent_clean}") from e

    return parent_clean


def _process_subnet_requests(subnet_data: list[tuple[str, str]]) -> list[SubnetRequest]:
    """Process and validate subnet form data."""
    subnet_requests = []

    for subnet_name, subnet_hosts_str in subnet_data:
        subnet_name_clean = subnet_name.strip()
        subnet_hosts_str_clean = subnet_hosts_str.strip()

        if not subnet_name_clean and not subnet_hosts_str_clean:
            continue

        if not subnet_name_clean:
            raise ValueError("Subnet name is required when hosts are specified")

        if not subnet_hosts_str_clean:
            raise ValueError(f"Number of hosts is required for subnet '{subnet_name_clean}'")

        try:
            hosts_count = int(subnet_hosts_str_clean)
            if hosts_count < 1:
                msg = (
                    f"Number of hosts must be positive for subnet '{subnet_name_clean}' "
                    f"(got {hosts_count})"
                )
                raise ValueError(msg)
        except ValueError as e:
            if "invalid literal" in str(e):
                msg = (
                    f"Invalid number of hosts for subnet '{subnet_name_clean}': "
                    f"'{subnet_hosts_str_clean}' is not a valid number"
                )
                raise ValueError(msg) from e
            raise

        subnet_requests.append(SubnetRequest(name=subnet_name_clean, hosts=hosts_count))

    return subnet_requests


@app.get("/", response_class=HTMLResponse)
async def root(request: Request) -> HTMLResponse:
    """
    Main landing page - VLSM Calculator Web Interface

    Renders the interactive HTML form for VLSM subnet calculation with:
    - Parent network input field (CIDR notation)
    - Five subnet requirement rows (name + host count)
    - Pre-populated example data for easy testing

    Args:
        request (Request): FastAPI request object for template context

    Returns:
        HTMLResponse: Rendered HTML template with form
    """
    # Default example data demonstrating typical corporate network requirements
    default_form_data = {
        "parent": "10.10.0.0/16",  # Example parent network (65,536 addresses)
        "subnets": [
            {"name": "HQ", "hosts": "500"},  # Headquarters - large subnet
            {"name": "Branch A", "hosts": "120"},  # Branch office - medium subnet
            {"name": "CCTV", "hosts": "50"},  # Security cameras - small subnet
            {"name": "Printers", "hosts": "20"},  # Network printers - small subnet
            {"name": "Mgmt", "hosts": "10"},  # Management network - tiny subnet
        ],
    }

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "result": None,  # No calculation result yet
            "error": None,  # No error message yet
            "form_data": default_form_data,
        },
    )


@app.post("/calc", response_class=HTMLResponse)
async def calculate_vlsm_form(
    request: Request,
    parent: Annotated[str, Form()],  # Parent network in CIDR format (required)
    subnet_name_1: Annotated[str, Form()] = "",  # Subnet 1 name (optional)
    subnet_hosts_1: Annotated[str, Form()] = "",  # Subnet 1 host count (optional)
    subnet_name_2: Annotated[str, Form()] = "",  # Subnet 2 name (optional)
    subnet_hosts_2: Annotated[str, Form()] = "",  # Subnet 2 host count (optional)
    subnet_name_3: Annotated[str, Form()] = "",  # Subnet 3 name (optional)
    subnet_hosts_3: Annotated[str, Form()] = "",  # Subnet 3 host count (optional)
    subnet_name_4: Annotated[str, Form()] = "",  # Subnet 4 name (optional)
    subnet_hosts_4: Annotated[str, Form()] = "",  # Subnet 4 host count (optional)
    subnet_name_5: Annotated[str, Form()] = "",  # Subnet 5 name (optional)
    subnet_hosts_5: Annotated[str, Form()] = "",  # Subnet 5 host count (optional)
) -> HTMLResponse:
    """
    Process VLSM calculation

    This endpoint handles POST requests from the web form, validates all input data,
    performs VLSM calculation, and returns the results rendered in HTML format.
    If errors occur, the form is re-displayed with error messages and preserved input.

    Args:
        request (Request): FastAPI request object for template context
        parent (str): Parent network in CIDR notation (e.g., "10.0.0.0/16")
        subnet_name_1-5 (str): Names for up to 5 subnets (optional)
        subnet_hosts_1-5 (str): Host requirements for up to 5 subnets (optional)

    Returns:
        _TemplateResponse: HTML page with calculation results or error messages

    Raises:
        ValueError: For invalid input data (handled internally and shown as errors)
    """
    # Preserve all form data for re-rendering in case of validation errors
    form_data = {
        "parent": parent,
        "subnets": [
            {"name": subnet_name_1, "hosts": subnet_hosts_1},
            {"name": subnet_name_2, "hosts": subnet_hosts_2},
            {"name": subnet_name_3, "hosts": subnet_hosts_3},
            {"name": subnet_name_4, "hosts": subnet_hosts_4},
            {"name": subnet_name_5, "hosts": subnet_hosts_5},
        ],
    }

    try:
        # === STEP 1: VALIDATE PARENT NETWORK ===
        parent_clean = _validate_parent_network(parent)

        # === STEP 2: COLLECT AND VALIDATE SUBNET REQUESTS ===
        subnet_data = [
            (subnet_name_1, subnet_hosts_1),
            (subnet_name_2, subnet_hosts_2),
            (subnet_name_3, subnet_hosts_3),
            (subnet_name_4, subnet_hosts_4),
            (subnet_name_5, subnet_hosts_5),
        ]

        subnet_requests = _process_subnet_requests(subnet_data)

        # Ensure at least one valid subnet request was provided
        if not subnet_requests:
            raise ValueError("At least one subnet request is required")

        # === STEP 3: PERFORM VLSM CALCULATION ===
        # Use the core VLSM algorithm to allocate subnets optimally
        result = allocate_vlsm(parent_clean, subnet_requests)

        # === STEP 4: CONVERT RESULTS FOR TEMPLATE RENDERING ===
        # Transform the core algorithm results into template-friendly format
        allocated_subnets = [
            {
                "name": subnet.name,  # Subnet name (e.g., "HQ")
                "network": str(subnet.network),  # CIDR notation (e.g., "10.0.0.0/24")
                "mask": subnet.mask,  # Dotted decimal mask (e.g., "255.255.255.0")
                "broadcast": subnet.broadcast,  # Broadcast address (e.g., "10.0.0.255")
                "first_usable": subnet.first_usable,  # First host IP (e.g., "10.0.0.1")
                "last_usable": subnet.last_usable,  # Last host IP (e.g., "10.0.0.254")
                "host_capacity": subnet.host_capacity,  # Total usable addresses
            }
            for subnet in result.allocated
        ]

        # Package complete calculation result for template
        calculation_result = {
            "parent": result.parent,  # Original parent network
            "allocated": allocated_subnets,  # List of allocated subnets
            "free_blocks": result.free_blocks,  # Remaining free address blocks
        }

        # === STEP 5: RENDER SUCCESS RESULT ===
        # Return the form with successful calculation results displayed
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "result": calculation_result,  # Successful VLSM calculation
                "error": None,  # No error occurred
                "form_data": form_data,  # Preserve user input
            },
        )

    except (ValueError, TypeError, KeyError) as e:
        # === ERROR HANDLING ===
        # If any validation or calculation error occurs, show the form with error message
        # This preserves user input so they don't have to re-enter everything
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "result": None,  # No successful result
                "error": str(e),  # Error message to display
                "form_data": form_data,  # Preserve user's input for correction
            },
        )


@app.post("/calc.json", response_model=VlsmOutput)
async def calculate_vlsm_json(vlsm_input: VlsmInput) -> VlsmOutput:
    """
    JSON API endpoint for programmatic VLSM calculation

    This REST API endpoint accepts VLSM calculation requests in JSON format
    and returns structured JSON results. Ideal for automation, integration
    with other systems, or building custom frontends.

    Args:
        vlsm_input (VlsmInput): JSON request containing:
            - parent: Parent network in CIDR notation
            - requests: List of subnet requirements (name + host count)

    Returns:
        VlsmOutput: JSON response containing:
            - parent: Original parent network
            - allocated: List of allocated subnets with full details
            - free_blocks: Remaining unallocated network blocks

    Raises:
        HTTPException: 400 for invalid input, 500 for server errors

    Example:
        POST /calc.json
        {"parent": "10.0.0.0/16", "requests": [{"name": "HQ", "hosts": 500}]}
    """
    try:
        # === STEP 1: CONVERT PYDANTIC MODELS TO CORE TYPES ===
        # Transform validated API input into internal data structures
        subnet_requests = [
            SubnetRequest(name=req.name, hosts=req.hosts) for req in vlsm_input.requests
        ]

        # === STEP 2: PERFORM VLSM CALCULATION ===
        # Use core algorithm with validated input data
        result = allocate_vlsm(vlsm_input.parent, subnet_requests)

        # === STEP 3: CONVERT RESULTS TO API RESPONSE FORMAT ===
        # Transform internal results back to validated Pydantic models
        allocated_subnets = [
            AllocatedOut(
                name=subnet.name,  # Subnet identifier
                network=str(subnet.network),  # CIDR format (e.g., "10.0.0.0/24")
                mask=subnet.mask,  # Dotted decimal (e.g., "255.255.255.0")
                broadcast=subnet.broadcast,  # Broadcast address
                first_usable=subnet.first_usable,  # First usable host IP
                last_usable=subnet.last_usable,  # Last usable host IP
                host_capacity=subnet.host_capacity,  # Total usable addresses
            )
            for subnet in result.allocated
        ]

        # Return structured JSON response
        return VlsmOutput(
            parent=result.parent, allocated=allocated_subnets, free_blocks=result.free_blocks
        )

    except ValueError as e:
        # Client error - invalid input data (400 Bad Request)
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        # Server error - unexpected internal error (500 Internal Server Error)
        raise HTTPException(status_code=500, detail=f"Internal server error: {e!s}") from e


@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    Health check endpoint for monitoring and load balancers

    Simple endpoint that returns service status. Used by:
    - Load balancers to check service availability
    - Monitoring systems to verify service health
    - Docker health checks
    - Kubernetes readiness/liveness probes

    Returns:
        HealthResponse: JSON object with status="ok" if service is healthy
    """
    return HealthResponse(status="ok")


# === DEVELOPMENT SERVER ENTRY POINT ===
if __name__ == "__main__":
    import uvicorn

    # Start development server with auto-reload for code changes
    # Note: For production, use a proper ASGI server like gunicorn
    uvicorn.run(
        app,
        host="127.0.0.1",  # Listen on localhost only (development)
        port=8000,  # Standard development port
        reload=True,  # Auto-reload on code changes
        log_level="info",  # Show detailed request logs
    )
