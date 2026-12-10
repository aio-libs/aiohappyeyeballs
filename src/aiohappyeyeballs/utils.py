"""Utility functions for aiohappyeyeballs."""

import ipaddress
import socket

from .types import AddrInfoType

_AF_INET = socket.AF_INET
_AF_INET6 = socket.AF_INET6
_SOCK_STREAM = socket.SOCK_STREAM
_IPPROTO_TCP = socket.IPPROTO_TCP


def addr_to_addr_infos(
    addr: tuple[str, int, int, int] | tuple[str, int, int] | tuple[str, int] | None,
) -> list[AddrInfoType] | None:
    """Convert an address tuple to a list of addr_info tuples."""
    if addr is None:
        return None
    host = addr[0]
    port = addr[1]
    if ":" in host:
        addr_len = len(addr)
        if addr_len >= 4:
            sockaddr = (host, port, addr[2], addr[3])  # type: ignore[misc]
        elif addr_len == 3:
            sockaddr = (host, port, addr[2], 0)  # type: ignore[misc]
        else:
            sockaddr = (host, port, 0, 0)
        return [(_AF_INET6, _SOCK_STREAM, _IPPROTO_TCP, "", sockaddr)]
    return [(_AF_INET, _SOCK_STREAM, _IPPROTO_TCP, "", (host, port))]


def pop_addr_infos_interleave(
    addr_infos: list[AddrInfoType], interleave: int | None = None
) -> None:
    """
    Pop addr_info from the list of addr_infos by family up to interleave times.

    The interleave parameter is used to know how many addr_infos for
    each family should be popped of the top of the list.
    """
    if interleave is None:
        interleave = 1
    seen: dict[int, int] = {}
    kept: list[AddrInfoType] = []
    for addr_info in addr_infos:
        family = addr_info[0]
        count = seen.get(family, 0)
        if count >= interleave:
            kept.append(addr_info)
        else:
            seen[family] = count + 1
    addr_infos[:] = kept


def _addr_tuple_to_ip_address(
    addr: tuple[str, int] | tuple[str, int, int, int],
) -> tuple[ipaddress.IPv4Address, int] | tuple[ipaddress.IPv6Address, int, int, int]:
    """Convert an address tuple to an IPv4Address."""
    host = addr[0]
    if isinstance(host, str) and ":" in host:
        # Only an IPv6 address can contain a colon, so skip the
        # IPv4 attempt ip_address() would make first.
        try:
            return (ipaddress.IPv6Address(host), *addr[1:])
        except ValueError:
            pass
    return (ipaddress.ip_address(host), *addr[1:])


def remove_addr_infos(
    addr_infos: list[AddrInfoType],
    addr: tuple[str, int] | tuple[str, int, int, int],
) -> None:
    """
    Remove an address from the list of addr_infos.

    The addr value is typically the return value of
    sock.getpeername().
    """
    kept = [ai for ai in addr_infos if ai[4] != addr]
    if len(kept) == len(addr_infos):
        # Slow path in case addr is formatted differently
        match_addr = _addr_tuple_to_ip_address(addr)
        kept = [
            ai for ai in addr_infos if _addr_tuple_to_ip_address(ai[-1]) != match_addr
        ]
        if len(kept) == len(addr_infos):
            raise ValueError(f"Address {addr} not found in addr_infos")
    addr_infos[:] = kept
