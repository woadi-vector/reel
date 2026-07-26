"""
Byte-level provenance verification through authenticated B2 access.

Downloads each asset referenced in a genblaze manifest and compares its actual
bytes against the sha256 the manifest committed at generation time. Because the
bucket is private by design, this runs the same check as `genblaze verify
--fetch` but through credentialed access.

Run:  python runreel.py examples.verify_assets
"""

import hashlib
import json

from reel import config
from reel.pipeline import _b2_client


def main():
    b2 = _b2_client()

    resp = b2.list_objects_v2(Bucket=config.BUCKET, Prefix="genblaze/")
    manifest_keys = [
        o["Key"] for o in resp.get("Contents", [])
        if o["Key"].endswith("manifest.json")
    ]

    checked = 0
    passed = 0
    for mkey in manifest_keys:
        b2.download_file(config.BUCKET, mkey, "_m.json")
        m = json.load(open("_m.json"))
        for step in m.get("run", {}).get("steps", []):
            for asset in step.get("assets", []):
                declared = asset.get("sha256")
                url = asset.get("url", "")
                if not declared or not url:
                    continue
                key = url.split(f"/{config.BUCKET}/", 1)[-1]
                b2.download_file(config.BUCKET, key, "_asset.tmp")
                actual = hashlib.sha256(open("_asset.tmp", "rb").read()).hexdigest()
                checked += 1
                match = actual == declared
                passed += 1 if match else 0
                print(f"{'OK  ' if match else 'FAIL'}  {key.split('/')[-1]}")
                print(f"      declared {declared[:16]}...  actual {actual[:16]}...")

    print(f"\n{passed}/{checked} assets verified: stored bytes match manifest sha256.")


if __name__ == "__main__":
    main()
