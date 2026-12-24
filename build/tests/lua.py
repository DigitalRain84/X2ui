"""Run Lua from the tests through the system Lua 5.4 library (Ubuntu: apt install liblua5.4-0). Rainmeter runs Lua 5.1;
the tests use only what both share."""
import ctypes, ctypes.util, os

_name = ctypes.util.find_library('lua5.4') or 'liblua5.4.so.0'
L = ctypes.CDLL(_name)
L.luaL_newstate.restype = ctypes.c_void_p
L.luaL_openlibs.argtypes = [ctypes.c_void_p]
L.luaL_loadstring.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
L.lua_pcallk.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p]
L.lua_tolstring.restype = ctypes.c_char_p
L.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
L.lua_close.argtypes = [ctypes.c_void_p]

BUILD = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BUILD, 'out', 'X2ui')


def run(code):
    """Runs a chunk; returns None on success, or the error message (a test 'returns' text by error()-ing with it)."""
    st = ctypes.c_void_p(L.luaL_newstate())
    L.luaL_openlibs(st)
    r = L.luaL_loadstring(st, code.encode()) or L.lua_pcallk(st, 0, 0, 0, None, None)
    msg = L.lua_tolstring(st, -1, None).decode('utf-8', 'replace') if r else None
    L.lua_close(st)
    return msg


def script(name, folder):
    """a UTF-8 copy of a built script, for dofile() from a test; returns its path"""
    b = open(os.path.join(OUT, '@Resources', 'Scripts', name), 'rb').read()
    p = os.path.join(folder, name).replace('\\', '/')
    open(p, 'w', encoding='utf-8', newline='').write(b.decode('utf-16') if b[:2] == b'\xff\xfe' else b.decode('utf-8-sig'))
    return p


def lstr(s):
    """a Lua long-bracket string literal for any text"""
    n = 0
    while (']' + '=' * n + ']') in s:
        n += 1
    return '[' + '=' * n + '[' + s + ']' + '=' * n + ']'
