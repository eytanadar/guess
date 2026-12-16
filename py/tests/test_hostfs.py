"""Which paths the desktop app sends to the computer (py/guess/hostfs.py); the
bridge itself needs the app and is checked by hand."""
from guess import hostfs


def test_host_paths():
    for p in ["~/Downloads/a.json", "~", "/Users/x/a.csv", "/Volumes/usb/a", "/home/me/a",
              "C:\\data\\a.net", "e:/foo.net"]:
        assert hostfs.is_host(p), p
    for p in ["a.csv", "/data/a.csv", "/tmp/x", "/home/pyodide/x", "/guess_py/guess/x.py", "/host/Users/x", b"/Users/x", 3]:
        assert not hostfs.is_host(p), p


def test_mirror():
    assert hostfs._mirror("/Users/x/a.csv") == "/host/Users/x/a.csv"
    assert hostfs._mirror("C:\\d\\a.net") == "/host/C:/d/a.net"
