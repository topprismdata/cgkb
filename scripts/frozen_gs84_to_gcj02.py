"""WGS84 ↔ GCJ-02 变换（标准公开算法，per cyang-kth/xyconvert）。

与冻结基线 `frozen/beijing-baseline-v1/scripts/to_gcj02.py` 的正变换**保持一致**
（同一套常数与公式），另补逆变换（迭代法）。
"""
import numpy as np

A = 6378245.0
EE = 0.006693421883570923


def transformlat(x, y):
    ret = -100.0 + 2.0 * x + 3.0 * y + 0.2 * y * y + 0.1 * x * y + 0.2 * np.sqrt(np.abs(x))
    ret = ret + (20.0 * np.sin(6.0 * x * np.pi) + 20.0 * np.sin(2.0 * x * np.pi)) * 2.0 / 3.0
    ret = ret + (20.0 * np.sin(y * np.pi) + 40.0 * np.sin(y / 3.0 * np.pi)) * 2.0 / 3.0
    ret = ret + (160.0 * np.sin(y / 12.0 * np.pi) + 320.0 * np.sin(y * np.pi / 30.0)) * 2.0 / 3.0
    return ret


def transformlng(x, y):
    ret = 300.0 + x + 2.0 * y + 0.1 * x * x + 0.1 * x * y + 0.1 * np.sqrt(np.abs(x))
    ret = ret + (20.0 * np.sin(6.0 * x * np.pi) + 20.0 * np.sin(2.0 * x * np.pi)) * 2.0 / 3.0
    ret = ret + (20.0 * np.sin(x * np.pi) + 40.0 * np.sin(x / 3.0 * np.pi)) * 2.0 / 3.0
    ret = ret + (150.0 * np.sin(x / 12.0 * np.pi) + 300.0 * np.sin(x * np.pi / 30.0)) * 2.0 / 3.0
    return ret


def wgs84_to_gcj02(lng, lat):
    """lng, lat: numpy arrays (deg). Returns (gcj_lng, gcj_lat)."""
    dlat = transformlat(lng - 105.0, lat - 35.0)
    dlng = transformlng(lng - 105.0, lat - 35.0)
    radlat = lat / 180.0 * np.pi
    magic = np.sin(radlat)
    magic = 1 - EE * magic * magic
    sqrtMagic = np.sqrt(magic)
    dlat = (dlat * 180.0) / (((A * (1 - EE)) / (magic * sqrtMagic)) * np.pi)
    dlng = (dlng * 180.0) / ((A / sqrtMagic * np.cos(radlat)) * np.pi)
    return lng + dlng, lat + dlat


def gcj02_to_wgs84(lng, lat, iterations=4):
    """GCJ-02 → WGS84（迭代法：用正变换求差并回退，收敛到 ~1e-7 度）。"""
    lng = np.asarray(lng, dtype=float)
    lat = np.asarray(lat, dtype=float)
    wlon, wlat = lng.copy(), lat.copy()
    for _ in range(iterations):
        gl, ga = wgs84_to_gcj02(wlon, wlat)
        wlon = wlon - (gl - lng)
        wlat = wlat - (ga - lat)
    return wlon, wlat
