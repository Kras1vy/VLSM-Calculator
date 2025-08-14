"""
VLSM (Variable Length Subnet Masking) Core Algorithm

This module implements the core VLSM subnet allocation algorithm following
industry best practices for efficient IP address space utilization.

Key Features:
- Optimal subnet allocation by sorting requests (largest first)
- Proper block alignment for subnet boundaries
- Free block tracking and splitting
- Support for various subnet sizes (/30 to /1)
- Comprehensive error handling and validation

Algorithm Principles:
1. Sort subnet requests by host count (descending)
2. For each request, find minimum required prefix length
3. Locate first suitable free block with proper alignment
4. Allocate subnet and split remaining free space
5. Continue until all requests are satisfied or space exhausted

Restrictions:
- Minimum subnet size: /30 (2 usable hosts)
- No /31 or /32 subnets for regular host networks
- All subnets must fit within the parent network
- Proper power-of-two alignment enforced

Author: Network Group
Version: 1.0.0
"""

from __future__ import annotations

import ipaddress
from ipaddress import IPv4Address, IPv4Network
from typing import NamedTuple

# Constants for clarity
MIN_PREFIX = 30  # Minimum prefix length for regular subnets
MAX_PREFIX = 32  # Maximum prefix length
POINT_TO_POINT_PREFIX = 31  # Point-to-point prefix (not used in regular subnets)


class SubnetRequest(NamedTuple):
    """
    Represents a single subnet allocation request

    Immutable data structure containing the requirements for one subnet.
    Used internally by the VLSM algorithm to process allocation requests.

    Attributes:
        name (str): Human-readable subnet identifier
        hosts (int): Number of host addresses required

    Example:
        SubnetRequest(name="HQ", hosts=500)
    """

    name: str  # Subnet identifier (e.g., "HQ", "Branch A", "CCTV")
    hosts: int  # Required number of host addresses (minimum 1)


class AllocatedSubnet(NamedTuple):
    """
    Represents a successfully allocated subnet with complete network information

    Immutable data structure containing all details about an allocated subnet
    after VLSM calculation. Includes both the network parameters and
    usable address ranges.

    Attributes:
        name (str): Original subnet name from the request
        network (IPv4Network): Allocated network object (with prefix)
        mask (str): Subnet mask in dotted decimal notation
        broadcast (str): Broadcast address for this subnet
        first_usable (Optional[str]): First usable host IP (None for /31, /32)
        last_usable (Optional[str]): Last usable host IP (None for /31, /32)
        host_capacity (int): Total number of usable host addresses

    Example:
        AllocatedSubnet(
            name="HQ",
            network=IPv4Network("10.0.0.0/23"),
            mask="255.255.254.0",
            broadcast="10.0.1.255",
            first_usable="10.0.0.1",
            last_usable="10.0.1.254",
            host_capacity=510
        )
    """

    name: str  # Original subnet name from request
    network: IPv4Network  # Allocated IPv4 network with prefix
    mask: str  # Dotted decimal subnet mask
    broadcast: str  # Broadcast address
    first_usable: str | None  # First usable host IP (None for /31+)
    last_usable: str | None  # Last usable host IP (None for /31+)
    host_capacity: int  # Total usable host addresses


class AllocationResult(NamedTuple):
    """
    Complete VLSM allocation result containing all subnets and remaining space

    Immutable data structure representing the final result of VLSM calculation.
    Contains all successfully allocated subnets plus any remaining free blocks
    that could be used for future allocations.

    Attributes:
        parent (str): Original parent network in CIDR notation
        allocated (List[AllocatedSubnet]): All successfully allocated subnets
        free_blocks (List[str]): Remaining free network blocks in CIDR notation

    The allocated list is sorted by the VLSM algorithm (largest subnets first)
    and free_blocks contains optimally summarized address ranges.

    Example:
        AllocationResult(
            parent="10.0.0.0/16",
            allocated=[AllocatedSubnet(...), AllocatedSubnet(...)],
            free_blocks=["10.0.4.0/22", "10.0.8.0/21"]
        )
    """

    parent: str  # Original parent network (unchanged)
    allocated: list[AllocatedSubnet]  # Successfully allocated subnets
    free_blocks: list[str]  # Remaining free address blocks


def required_prefix_for_hosts(hosts: int) -> int:
    """
    Calculate the minimum prefix length required for the given number of hosts

    This function determines the smallest subnet (longest prefix) that can
    accommodate the requested number of host addresses. It follows standard
    IPv4 subnetting rules where 2 addresses are reserved (network and broadcast).

    Algorithm:
    - For each possible prefix from /30 to /1:
        - Calculate total addresses: 2^(32-prefix)
        - Calculate usable addresses: total - 2 (network + broadcast)
        - Return prefix if usable >= requested hosts

    Args:
        hosts (int): Number of host addresses required (must be positive)

    Returns:
        int: Minimum prefix length (e.g., 24 for /24 subnet)

    Raises:
        ValueError: If hosts <= 0 or hosts > maximum possible (2^31 - 2)

    Examples:
        required_prefix_for_hosts(100) -> 25  # /25 has 126 usable addresses
        required_prefix_for_hosts(500) -> 23  # /23 has 510 usable addresses
        required_prefix_for_hosts(2) -> 30    # /30 has 2 usable addresses

    Note:
        Never returns /31 or /32 for regular host subnets - minimum is /30.
        This follows RFC standards for regular LAN subnetting.
    """
    if hosts <= 0:
        raise ValueError("Number of hosts must be positive")

    # Check each prefix length from /30 (smallest) to /1 (largest)
    for prefix in range(MIN_PREFIX, 0, -1):  # Start from /30, go up to /1
        total_addresses = 2 ** (32 - prefix)  # Total addresses in this prefix
        usable_addresses = total_addresses - 2  # Subtract network and broadcast

        # If this prefix can accommodate the requested hosts, use it
        if usable_addresses >= hosts:
            return prefix

    # If we reach here, the request is larger than any possible subnet
    max_hosts = 2**31 - 2  # Maximum hosts in a /1 subnet
    raise ValueError(
        f"Cannot accommodate {hosts} hosts in any subnet (maximum possible is {max_hosts})"
    )


def capacity_for_prefix(prefix: int) -> int:
    """
    Calculate the usable host capacity for a given prefix length

    Determines how many usable host addresses are available in a subnet
    of the specified prefix length, following standard IPv4 addressing rules.

    Args:
        prefix (int): Subnet prefix length (0-32)

    Returns:
        int: Number of usable host addresses

    Raises:
        ValueError: If prefix is not in valid range (0-32)

    Examples:
        capacity_for_prefix(24) -> 254   # /24 subnet
        capacity_for_prefix(25) -> 126   # /25 subnet
        capacity_for_prefix(30) -> 2     # /30 subnet
        capacity_for_prefix(31) -> 0     # /31 not used for regular hosts

    Note:
        Returns 0 for /31 and /32 subnets as these are not used for
        regular host networks in this VLSM implementation.
    """
    if prefix < 0 or prefix > MAX_PREFIX:
        raise ValueError(f"Prefix must be between 0 and {MAX_PREFIX}")

    if prefix >= POINT_TO_POINT_PREFIX:
        # /31 and /32 have special handling in RFC 3021, but we avoid them
        # for regular host subnets in this VLSM implementation
        return 0

    total_addresses = 2 ** (32 - prefix)  # Total addresses in subnet
    return total_addresses - 2  # Subtract network and broadcast addresses


def align_up(addr_int: int, block_size: int) -> int:
    """
    Align an IP address up to the nearest block boundary

    For proper VLSM allocation, subnets must start at addresses that are
    aligned to their block size (power-of-two alignment). This ensures
    efficient address space utilization and prevents overlapping subnets.

    Args:
        addr_int (int): IP address as integer
        block_size (int): Size of the subnet block (must be power of 2)

    Returns:
        int: Next aligned address (>= addr_int)

    Examples:
        align_up(100, 256) -> 256    # Next /24 boundary after address 100
        align_up(500, 128) -> 512    # Next /25 boundary after address 500
        align_up(256, 256) -> 256    # Already aligned

    Algorithm:
        Uses ceiling division: ((addr + size - 1) // size) * size
        This is equivalent to: addr + (size - (addr % size)) % size

    Note:
        Block sizes must be powers of 2 for proper VLSM alignment:
        - /24 subnet -> 256 addresses (block_size = 256)
        - /25 subnet -> 128 addresses (block_size = 128)
        - /26 subnet -> 64 addresses (block_size = 64)
    """
    return ((addr_int + block_size - 1) // block_size) * block_size


def try_place_in_block(free_block: IPv4Network, need_prefix: int) -> IPv4Network | None:
    """
    Attempt to allocate a subnet of specified prefix length within a free block

    This function tries to place a new subnet within an existing free block,
    respecting proper alignment requirements. If the subnet fits with correct
    alignment, it returns the allocated subnet; otherwise returns None.

    Args:
        free_block (IPv4Network): Available address block to allocate from
        need_prefix (int): Required prefix length for the new subnet

    Returns:
        Optional[IPv4Network]: Allocated subnet if successful, None if can't fit

    Algorithm:
        1. Calculate required block size from prefix length
        2. Find first properly aligned position within free block
        3. Check if aligned subnet fits completely within free block
        4. Return allocated subnet or None if doesn't fit

    Examples:
        # Try to place /25 (128 addresses) in 10.0.0.0/24 (256 addresses)
        try_place_in_block(IPv4Network("10.0.0.0/24"), 25)
        -> IPv4Network("10.0.0.0/25")  # Fits at start

        # Try to place /23 (512 addresses) in 10.0.0.0/24 (256 addresses)
        try_place_in_block(IPv4Network("10.0.0.0/24"), 23)
        -> None  # Doesn't fit

    Note:
        Proper alignment is crucial for VLSM - a /24 subnet must start at
        an address divisible by 256, /25 divisible by 128, etc.
    """
    block_size = 2 ** (32 - need_prefix)  # Size of subnet we need to allocate

    # Get the boundaries of the free block
    start_int = int(free_block.network_address)  # Start of free block
    end_int = int(free_block.network_address) + free_block.num_addresses  # End of free block

    # Find the first properly aligned position for our subnet within the free block
    aligned_start = align_up(start_int, block_size)

    # Check if the aligned subnet fits completely within the free block
    if aligned_start + block_size <= end_int:
        # Success! Create and return the allocated subnet
        return IPv4Network(f"{IPv4Address(aligned_start)}/{need_prefix}")

    # Doesn't fit - return None to indicate failure
    return None


def split_free_block(free_block: IPv4Network, allocated: IPv4Network) -> list[IPv4Network]:
    """
    Split a free block after allocating a subnet, returning remaining free space

    After allocating a subnet from a free block, this function calculates
    what address space remains available. The result can be 0, 1, or 2
    new free blocks depending on where the allocation occurred.

    Args:
        free_block (IPv4Network): Original free block that was split
        allocated (IPv4Network): Subnet that was allocated from the free block

    Returns:
        List[IPv4Network]: List of remaining free blocks (0-2 blocks)

    Algorithm:
        1. Check if there's space before the allocated subnet
        2. Check if there's space after the allocated subnet
        3. Use ipaddress.summarize_address_range for optimal representation

    Examples:
        # Allocate 10.0.0.0/25 from 10.0.0.0/24
        split_free_block(
            IPv4Network("10.0.0.0/24"),     # Free: 10.0.0.0-10.0.0.255
            IPv4Network("10.0.0.0/25")      # Allocated: 10.0.0.0-10.0.0.127
        )
        -> [IPv4Network("10.0.0.128/25")]   # Remaining: 10.0.0.128-10.0.0.255

        # Allocate 10.0.1.0/25 from 10.0.0.0/23
        split_free_block(
            IPv4Network("10.0.0.0/23"),     # Free: 10.0.0.0-10.0.1.255
            IPv4Network("10.0.1.0/25")      # Allocated: 10.0.1.0-10.0.1.127
        )
        -> [IPv4Network("10.0.0.0/24"),     # Before: 10.0.0.0-10.0.0.255
            IPv4Network("10.0.1.128/25")]   # After: 10.0.1.128-10.0.1.255

    Note:
        Uses ipaddress.summarize_address_range() to create optimally
        sized CIDR blocks, potentially combining smaller blocks into
        larger ones for efficient representation.
    """
    free_blocks = []

    # Get address boundaries for comparison
    free_start = free_block.network_address  # Start of original free block
    free_end = free_block.broadcast_address  # End of original free block
    alloc_start = allocated.network_address  # Start of allocated subnet
    alloc_end = allocated.broadcast_address  # End of allocated subnet

    # === CHECK FOR FREE SPACE BEFORE THE ALLOCATED SUBNET ===
    if free_start < alloc_start:
        # There's space before the allocation - create free block(s) for it
        before_end = IPv4Address(int(alloc_start) - 1)  # End just before allocation
        before_blocks = list(ipaddress.summarize_address_range(free_start, before_end))
        free_blocks.extend(before_blocks)

    # === CHECK FOR FREE SPACE AFTER THE ALLOCATED SUBNET ===
    if alloc_end < free_end:
        # There's space after the allocation - create free block(s) for it
        after_start = IPv4Address(int(alloc_end) + 1)  # Start just after allocation
        after_blocks = list(ipaddress.summarize_address_range(after_start, free_end))
        free_blocks.extend(after_blocks)

    return free_blocks


def allocate_vlsm(parent_cidr: str, requests: list[SubnetRequest]) -> AllocationResult:
    """
    Main VLSM allocation function - allocates subnets optimally within parent network

    This is the core function that implements the complete VLSM algorithm.
    It processes all subnet requests and allocates them within the parent network
    using optimal placement strategies to minimize address space waste.

    Args:
        parent_cidr (str): Parent network in CIDR notation (e.g., "10.0.0.0/16")
        requests (List[SubnetRequest]): List of subnet allocation requests

    Returns:
        AllocationResult: Complete result with allocated subnets and free blocks

    Raises:
        ValueError: For invalid input or when subnets don't fit in parent network

    Algorithm Steps:
        1. Parse and validate parent network
        2. Sort requests by host count (descending) for optimal allocation
        3. For each request:
           a. Calculate minimum required prefix length
           b. Find first suitable free block with proper alignment
           c. Allocate subnet and split remaining free space
        4. Return complete allocation result with remaining free blocks

    VLSM Principles Applied:
        - Largest subnets allocated first (reduces fragmentation)
        - Proper block alignment enforced (power-of-two boundaries)
        - Efficient free space tracking and splitting
        - No overlapping subnets guaranteed

    Examples:
        # Simple allocation
        result = allocate_vlsm("10.0.0.0/16", [
            SubnetRequest("HQ", 500),
            SubnetRequest("Branch", 100)
        ])

        # Result will contain optimally placed subnets:
        # HQ: 10.0.0.0/23 (510 hosts)
        # Branch: 10.0.4.0/25 (126 hosts)
        # Plus remaining free blocks
    """
    # === STEP 1: PARSE AND VALIDATE PARENT NETWORK ===
    try:
        parent_network = IPv4Network(parent_cidr, strict=False)  # Allow host bits set
    except ValueError as e:
        raise ValueError(f"Invalid parent network '{parent_cidr}': {e}") from e

    # === STEP 2: VALIDATE SUBNET REQUESTS ===
    # Handle edge case: no requests provided
    if not requests:
        return AllocationResult(
            parent=parent_cidr,
            allocated=[],
            free_blocks=[parent_cidr],  # Entire parent remains free
        )

    # Validate each request has positive host count
    for req in requests:
        if req.hosts <= 0:
            raise ValueError(f"Invalid host count {req.hosts} for subnet '{req.name}'")

    # === STEP 3: SORT REQUESTS FOR OPTIMAL ALLOCATION ===
    # Sort by host count (descending) - this is crucial for VLSM efficiency
    # Larger subnets allocated first reduces fragmentation and waste
    sorted_requests = sorted(requests, key=lambda x: x.hosts, reverse=True)

    # === STEP 4: INITIALIZE ALLOCATION STATE ===
    free_blocks = [parent_network]  # Start with entire parent network free
    allocated_subnets = []  # List to store successful allocations

    # === STEP 5: ALLOCATE EACH SUBNET ===
    for request in sorted_requests:
        # Calculate minimum prefix length needed for this request
        required_prefix = required_prefix_for_hosts(request.hosts)
        allocated_subnet = None

        # Try to place subnet in each available free block
        for i, free_block in enumerate(free_blocks):
            potential_subnet = try_place_in_block(free_block, required_prefix)
            if potential_subnet:
                # SUCCESS: Found a suitable placement with proper alignment
                allocated_subnet = potential_subnet

                # Update free blocks: remove used block and add split remainders
                used_block = free_blocks.pop(i)  # Remove the block we used
                new_free_blocks = split_free_block(used_block, allocated_subnet)
                free_blocks.extend(new_free_blocks)  # Add remaining free space
                break  # Stop searching - we found a placement

        # Check if allocation failed (no suitable free block found)
        if not allocated_subnet:
            raise ValueError(
                f"Cannot allocate subnet '{request.name}' requiring {request.hosts} hosts "
                + f"in {parent_cidr}. Insufficient contiguous address space available."
            )

        # === CALCULATE SUBNET DETAILS ===
        # Extract all network information for the allocated subnet
        mask = str(allocated_subnet.netmask)  # e.g., "255.255.255.0"
        broadcast = str(allocated_subnet.broadcast_address)  # e.g., "10.0.0.255"

        # Calculate usable host addresses (standard subnets only)
        if allocated_subnet.prefixlen <= MIN_PREFIX:
            # Regular subnets: first and last addresses are network and broadcast
            first_usable = str(allocated_subnet.network_address + 1)  # First host IP
            last_usable = str(allocated_subnet.broadcast_address - 1)  # Last host IP
        else:
            # /31 and /32 subnets: no usable host addresses in our implementation
            first_usable = None
            last_usable = None

        # Calculate total usable host capacity
        host_capacity = capacity_for_prefix(allocated_subnet.prefixlen)

        # Create complete allocated subnet record
        allocated_subnets.append(
            AllocatedSubnet(
                name=request.name,
                network=allocated_subnet,
                mask=mask,
                broadcast=broadcast,
                first_usable=first_usable,
                last_usable=last_usable,
                host_capacity=host_capacity,
            )
        )

    # === STEP 6: PREPARE FINAL RESULT ===
    # Convert remaining free blocks to sorted CIDR string list
    free_block_cidrs = [
        str(block) for block in sorted(free_blocks, key=lambda x: x.network_address)
    ]

    # Return complete allocation result
    return AllocationResult(
        parent=parent_cidr,  # Original parent network (unchanged)
        allocated=allocated_subnets,  # All successfully allocated subnets
        free_blocks=free_block_cidrs,  # Remaining free address space
    )
