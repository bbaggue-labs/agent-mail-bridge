"""A small reference implementation for human-approved agent proposals."""
from .bridge import Bridge, ProtocolError, encode, decode, make_proposal

__all__ = ["Bridge", "ProtocolError", "encode", "decode", "make_proposal"]
