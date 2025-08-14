"""
Pydantic Data Models for VLSM Calculator API

This module defines all input and output data schemas for the FastAPI endpoints
using Pydantic for automatic validation, serialization, and API documentation.

Features:
- Automatic JSON schema generation for OpenAPI/Swagger docs
- Request/response validation with detailed error messages
- Type safety and data conversion
- Custom validation rules for network addressing

Models:
- SubnetIn: Single subnet request (name + host count)
- VlsmInput: Complete VLSM calculation request
- AllocatedOut: Single allocated subnet result
- VlsmOutput: Complete VLSM calculation response
- ErrorResponse: Standardized error format
- HealthResponse: Health check response

Author: Network Group
Version: 1.0.0
"""

from __future__ import annotations

import ipaddress

from pydantic import BaseModel, Field, field_validator


class SubnetIn(BaseModel):
    """
    Input model for a single subnet allocation request

    Represents one subnet requirement submitted via the API, containing
    the subnet name/identifier and the number of host addresses needed.
    Used as part of VlsmInput for bulk subnet allocation requests.

    Attributes:
        name (str): Human-readable subnet identifier (1-50 characters)
        hosts (int): Number of host addresses required (minimum 1)

    Validation:
        - Name cannot be empty or only whitespace
        - Host count must be positive integer
        - Name length limited for practical display purposes
    """

    name: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Subnet name or identifier (e.g., 'HQ', 'Branch A', 'CCTV')",
    )
    hosts: int = Field(..., ge=1, description="Number of required host addresses (minimum 1)")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """
        Custom validation for subnet name field

        Ensures the subnet name is not just whitespace and trims
        leading/trailing spaces for consistent storage.

        Args:
            v (str): Raw subnet name value

        Returns:
            str: Cleaned subnet name

        Raises:
            ValueError: If name is empty or only whitespace
        """
        if not v.strip():
            raise ValueError("Subnet name cannot be empty or just whitespace")
        return v.strip()


class VlsmInput(BaseModel):
    """
    Input model for complete VLSM calculation request

    This is the main request model for the JSON API endpoint. Contains
    the parent network and all subnet requirements that need to be
    allocated using VLSM principles.

    Attributes:
        parent (str): Parent network in CIDR notation (e.g., "10.0.0.0/16")
        requests (List[SubnetIn]): List of subnet allocation requests

    Validation:
        - Parent network must be valid IPv4 CIDR notation
        - At least one subnet request is required
        - Each subnet request is individually validated

    Example:
        {
            "parent": "10.0.0.0/16",
            "requests": [
                {"name": "HQ", "hosts": 500},
                {"name": "Branch", "hosts": 100}
            ]
        }
    """

    parent: str = Field(
        ..., description="Parent network in CIDR notation (e.g., '10.0.0.0/16', '192.168.1.0/24')"
    )
    requests: list[SubnetIn] = Field(
        ..., min_length=1, description="List of subnet allocation requests (minimum 1 required)"
    )

    @field_validator("parent")
    @classmethod
    def validate_parent_cidr(cls, v: str) -> str:
        """
        Custom validation for parent network CIDR notation

        Validates that the parent network string is proper IPv4 CIDR
        notation that can be parsed by the ipaddress module.

        Args:
            v (str): Parent network string (e.g., "10.0.0.0/16")

        Returns:
            str: Validated parent network string

        Raises:
            ValueError: If not valid IPv4 CIDR notation

        Examples:
            Valid: "10.0.0.0/16", "192.168.1.0/24", "172.16.0.0/12"
            Invalid: "10.0.0.0", "300.0.0.0/16", "10.0.0.0/33"
        """
        try:
            # Validate IPv4 network with CIDR notation
            # strict=False allows host bits to be set (e.g., 192.168.1.1/24)
            _ = ipaddress.IPv4Network(v, strict=False)
        except ValueError as e:
            raise ValueError(
                f"Parent must be a valid IPv4 network in CIDR notation (e.g., '10.0.0.0/16'), got: '{v}'"
            ) from e
        return v


class AllocatedOut(BaseModel):
    """
    Output model for a single allocated subnet result

    Represents one successfully allocated subnet with all relevant
    network information. This is the detailed result that users
    receive for each subnet request after VLSM calculation.

    Attributes:
        name (str): Original subnet name from the request
        network (str): Allocated network in CIDR notation
        mask (str): Subnet mask in dotted decimal notation
        broadcast (str): Broadcast address for this subnet
        first_usable (Optional[str]): First usable host IP (None for /31, /32)
        last_usable (Optional[str]): Last usable host IP (None for /31, /32)
        host_capacity (int): Total number of usable host addresses

    Example:
        {
            "name": "HQ",
            "network": "10.0.0.0/23",
            "mask": "255.255.254.0",
            "broadcast": "10.0.1.255",
            "first_usable": "10.0.0.1",
            "last_usable": "10.0.1.254",
            "host_capacity": 510
        }
    """

    name: str = Field(..., description="Original subnet name from the request")
    network: str = Field(
        ..., description="Allocated network address in CIDR notation (e.g., '10.0.0.0/24')"
    )
    mask: str = Field(
        ..., description="Subnet mask in dotted decimal notation (e.g., '255.255.255.0')"
    )
    broadcast: str = Field(
        ..., description="Broadcast address for this subnet (e.g., '10.0.0.255')"
    )
    first_usable: str | None = Field(
        None, description="First usable host address (null for /31 and /32 subnets)"
    )
    last_usable: str | None = Field(
        None, description="Last usable host address (null for /31 and /32 subnets)"
    )
    host_capacity: int = Field(
        ..., description="Total number of usable host addresses in this subnet"
    )


class VlsmOutput(BaseModel):
    """
    Output model for complete VLSM calculation result

    This is the main response model returned by the JSON API endpoint
    after successful VLSM calculation. Contains all allocated subnets
    and information about remaining free address space.

    Attributes:
        parent (str): Original parent network from the request
        allocated (List[AllocatedOut]): Successfully allocated subnets with details
        free_blocks (List[str]): Remaining unallocated network blocks in CIDR notation

    The allocated subnets are sorted by the VLSM algorithm (largest first)
    and the free blocks represent all remaining address space that could
    be used for future subnet allocation.

    Example:
        {
            "parent": "10.0.0.0/16",
            "allocated": [
                {"name": "HQ", "network": "10.0.0.0/23", ...},
                {"name": "Branch", "network": "10.0.4.0/25", ...}
            ],
            "free_blocks": ["10.0.2.0/24", "10.0.4.128/25", ...]
        }
    """

    parent: str = Field(..., description="Original parent network from the request (unchanged)")
    allocated: list[AllocatedOut] = Field(
        ..., description="List of successfully allocated subnets with full details"
    )
    free_blocks: list[str] = Field(
        ..., description="List of remaining free network blocks in CIDR notation"
    )


class ErrorResponse(BaseModel):
    """
    Standardized error response model

    Used for consistent error reporting across all API endpoints.
    Provides structured error information that clients can parse
    and display appropriately.

    Attributes:
        error (str): Main error message (user-friendly)
        detail (Optional[str]): Additional technical details (optional)

    Note:
        This model is used for documentation purposes. FastAPI
        automatically formats errors using HTTPException details.
    """

    error: str = Field(..., description="Main error message describing what went wrong")
    detail: str | None = Field(
        None, description="Additional technical details about the error (optional)"
    )


class HealthResponse(BaseModel):
    """
    Health check response model

    Simple response model for the health check endpoint.
    Used by monitoring systems, load balancers, and container
    orchestration platforms to verify service availability.

    Attributes:
        status (str): Service status indicator (always "ok" if responding)

    Example:
        {"status": "ok"}
    """

    status: str = Field(
        ..., description="Service status indicator ('ok' means service is healthy)"
    )
