"""Capture a specific Tk window on Windows without capturing other applications."""

import ctypes
import tkinter as tk
from ctypes import wintypes

from PIL import Image


def capture_window(root: tk.Tk) -> Image.Image:
    """Render the window into a bitmap using the Windows window API."""
    user = ctypes.WinDLL("user32", use_last_error=True)
    gdi = ctypes.WinDLL("gdi32", use_last_error=True)
    handle = wintypes.HANDLE
    user.GetParent.argtypes = [handle]
    user.GetParent.restype = handle
    user.GetWindowRect.argtypes = [handle, ctypes.POINTER(wintypes.RECT)]
    user.GetWindowDC.argtypes = [handle]
    user.GetWindowDC.restype = handle
    user.ReleaseDC.argtypes = [handle, handle]
    user.PrintWindow.argtypes = [handle, handle, wintypes.UINT]
    gdi.CreateCompatibleDC.argtypes = [handle]
    gdi.CreateCompatibleDC.restype = handle
    gdi.CreateCompatibleBitmap.argtypes = [handle, ctypes.c_int, ctypes.c_int]
    gdi.CreateCompatibleBitmap.restype = handle
    gdi.SelectObject.argtypes = [handle, handle]
    gdi.SelectObject.restype = handle
    gdi.DeleteObject.argtypes = [handle]
    gdi.DeleteDC.argtypes = [handle]
    gdi.GetDIBits.argtypes = [handle, handle, wintypes.UINT, wintypes.UINT,
                              ctypes.c_void_p, ctypes.c_void_p, wintypes.UINT]
    window = user.GetParent(root.winfo_id()) or root.winfo_id()
    rect = wintypes.RECT()
    if not user.GetWindowRect(window, ctypes.byref(rect)):
        raise OSError("Cannot read window dimensions.")
    width, height = rect.right - rect.left, rect.bottom - rect.top
    dc = user.GetWindowDC(window)
    memory = gdi.CreateCompatibleDC(dc)
    bitmap = gdi.CreateCompatibleBitmap(dc, width, height)
    previous = gdi.SelectObject(memory, bitmap)
    try:
        if not user.PrintWindow(window, memory, 2):
            raise OSError("Window capture failed.")
        gdi.SelectObject(memory, previous)
        # BITMAPINFOHEADER with top-down rows and 32 bits per pixel.
        import struct

        header = struct.pack("<IiiHHIIiiII", 40, width, -height, 1, 32, 0,
                             width * height * 4, 0, 0, 0, 0)
        info = ctypes.create_string_buffer(header + bytes(4))
        pixels = ctypes.create_string_buffer(width * height * 4)
        if not gdi.GetDIBits(dc, bitmap, 0, height, pixels, info, 0):
            raise OSError("Cannot read window bitmap.")
        return Image.frombytes("RGB", (width, height), pixels.raw, "raw", "BGRX", 0, 1)
    finally:
        gdi.SelectObject(memory, previous)
        gdi.DeleteObject(bitmap)
        gdi.DeleteDC(memory)
        user.ReleaseDC(window, dc)
