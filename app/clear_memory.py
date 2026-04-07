from __future__ import annotations
import os, shutil, argparse

def clear_memory(tenant: str, base_dir: str = "."):
    """Clear memory for a specific tenant"""
    mem_dir = os.path.join(base_dir, ".state", "memory", tenant)
    if os.path.exists(mem_dir):
        shutil.rmtree(mem_dir)
        print(f"Cleared memory for {tenant}")
    else:
        print(f"No memory found for {tenant}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Clear tenant-specific memory")
    p.add_argument("--tenant", required=True, choices=["U1", "U2", "U3", "U4"], help="Tenant ID")
    p.add_argument("--base-dir", default=".", help="Base directory")
    args = p.parse_args()
    clear_memory(args.tenant, args.base_dir)
