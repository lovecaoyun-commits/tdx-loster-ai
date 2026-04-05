#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Copy QR code files from desktop to assets folder"""

import os
import shutil
from pathlib import Path

desktop = Path("E:/360MoveData/Users/CaoYun/Desktop")
assets = Path("C:/Users/CaoYun/lobsterai/project/tdx-loster-ai/assets")

print("=== Copy QR Code Files ===")
print(f"Source: {desktop}")
print(f"Destination: {assets}")
print()

# List all PNG files
print("Source files on desktop:")
png_files = list(desktop.glob("*.png"))
for f in png_files:
    print(f"  - {f.name} ({f.stat().st_size} bytes)")
print()

# Copy Alipay QR
print("Copying Alipay QR...")
alipay_file = next((f for f in png_files if "支付宝" in f.name), None)
if alipay_file:
    print(f"  Found: {alipay_file.name}")
    dest = assets / "alipay_qr.png"
    shutil.copy2(alipay_file, dest)
    print(f"  Copied to: {dest}")
    print(f"  OK! ({dest.stat().st_size} bytes)")
else:
    print("  Not found!")
print()

# Copy WeChat QR
print("Copying WeChat QR...")
wechat_file = next((f for f in png_files if "微信" in f.name), None)
if wechat_file:
    print(f"  Found: {wechat_file.name}")
    dest = assets / "wechat_qr.png"
    shutil.copy2(wechat_file, dest)
    print(f"  Copied to: {dest}")
    print(f"  OK! ({dest.stat().st_size} bytes)")
else:
    print("  Not found!")
print()

# Verify
print("Verification:")
qr_files = list(assets.glob("*_qr.png"))
if qr_files:
    for f in qr_files:
        print(f"  ✓ {f.name} ({f.stat().st_size} bytes)")
else:
    print("  ✗ No QR files found in assets!")
