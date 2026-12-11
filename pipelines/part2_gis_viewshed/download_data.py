"""Step 1: get the raw data for Part 2 into data/raw/part2/.

- DEM: downloaded automatically (public URL).
- Urban Atlas + Sentinel-2: need a login, so they are downloaded by hand.
  This script checks they are in place and says where to get them if not.

Existing files are never re-downloaded or overwritten.
"""
import urllib.request

import config


def download(url, target):
    if target.exists():
        print(f"[ok]   {target.name} already exists, skipping download")
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_suffix(target.suffix + ".part")   # so a broken download never looks complete
    print(f"[get]  {url}")
    urllib.request.urlretrieve(url, tmp)
    tmp.rename(target)
    print(f"[ok]   saved {target}")


def check_manual(name, folder, pattern, source):
    folder.mkdir(parents=True, exist_ok=True)
    found = sorted(folder.rglob(pattern))
    if found:
        print(f"[ok]   {name}: found {found[0].name}")
    else:
        print(f"[todo] {name}: nothing in {folder}. Download by hand from {source}")
    return bool(found)


def main():
    download(config.DEM_URL, config.DEM_TIF)

    check_manual("Urban Atlas", config.URBAN_ATLAS, "*.gpkg", config.URBAN_ATLAS_SOURCE)

    has_b04 = check_manual("Sentinel-2 B04", config.SENTINEL2, "*B04*10m*.jp2", config.SENTINEL2_SOURCE)
    has_b08 = check_manual("Sentinel-2 B08", config.SENTINEL2, "*B08*10m*.jp2", config.SENTINEL2_SOURCE)
    if (has_b04 or has_b08) and not config.SENTINEL2_PRODUCT:
        print("[todo] Sentinel-2: write the product name you used into SENTINEL2_PRODUCT in config.py")


if __name__ == "__main__":
    main()
