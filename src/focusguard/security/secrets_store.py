"""OS-backed local encryption helpers (Windows DPAPI)."""

from __future__ import annotations

import platform
from ctypes import POINTER, Structure, WinDLL, byref, c_byte, c_void_p, cast, create_string_buffer, string_at
from ctypes.wintypes import BOOL, DWORD, LPCWSTR


class _DATA_BLOB(Structure):
    """DATA_BLOB struct for DPAPI calls."""

    _fields_ = [("cbData", DWORD), ("pbData", POINTER(c_byte))]


def encrypt_bytes(plaintext: bytes) -> bytes:
    """Encrypt bytes for local machine/user using OS APIs."""
    if platform.system().lower() == "windows":
        return _dpapi_protect(plaintext)
    raise RuntimeError("encrypt_bytes is only implemented for Windows DPAPI in this build.")


def decrypt_bytes(ciphertext: bytes) -> bytes:
    """Decrypt bytes previously encrypted by encrypt_bytes."""
    if platform.system().lower() == "windows":
        return _dpapi_unprotect(ciphertext)
    raise RuntimeError("decrypt_bytes is only implemented for Windows DPAPI in this build.")


def _dpapi_protect(data: bytes) -> bytes:
    """DPAPI CryptProtectData wrapper."""
    crypt32 = WinDLL("crypt32", use_last_error=True)
    kernel32 = WinDLL("kernel32", use_last_error=True)

    CryptProtectData = crypt32.CryptProtectData
    CryptProtectData.argtypes = [
        POINTER(_DATA_BLOB),
        LPCWSTR,
        POINTER(_DATA_BLOB),
        c_void_p,
        c_void_p,
        DWORD,
        POINTER(_DATA_BLOB),
    ]
    CryptProtectData.restype = BOOL

    LocalFree = kernel32.LocalFree
    LocalFree.argtypes = [c_void_p]
    LocalFree.restype = c_void_p

    in_buf = create_string_buffer(data, len(data))
    in_blob = _DATA_BLOB(cbData=len(data), pbData=cast(in_buf, POINTER(c_byte)))
    out_blob = _DATA_BLOB()
    ok = CryptProtectData(byref(in_blob), "FocusGuard", None, None, None, 0, byref(out_blob))
    if not ok:
        raise OSError("DPAPI encrypt failed.")
    try:
        return string_at(out_blob.pbData, out_blob.cbData)
    finally:
        LocalFree(cast(out_blob.pbData, c_void_p))


def _dpapi_unprotect(data: bytes) -> bytes:
    """DPAPI CryptUnprotectData wrapper."""
    crypt32 = WinDLL("crypt32", use_last_error=True)
    kernel32 = WinDLL("kernel32", use_last_error=True)

    CryptUnprotectData = crypt32.CryptUnprotectData
    CryptUnprotectData.argtypes = [
        POINTER(_DATA_BLOB),
        c_void_p,
        POINTER(_DATA_BLOB),
        c_void_p,
        c_void_p,
        DWORD,
        POINTER(_DATA_BLOB),
    ]
    CryptUnprotectData.restype = BOOL

    LocalFree = kernel32.LocalFree
    LocalFree.argtypes = [c_void_p]
    LocalFree.restype = c_void_p

    in_buf = create_string_buffer(data, len(data))
    in_blob = _DATA_BLOB(cbData=len(data), pbData=cast(in_buf, POINTER(c_byte)))
    out_blob = _DATA_BLOB()
    ok = CryptUnprotectData(byref(in_blob), None, None, None, None, 0, byref(out_blob))
    if not ok:
        raise OSError("DPAPI decrypt failed.")
    try:
        return string_at(out_blob.pbData, out_blob.cbData)
    finally:
        LocalFree(cast(out_blob.pbData, c_void_p))

