from __future__ import annotations
import re
from typing import List, Union, Dict
from .index import Hit

# PII patterns for CNIC and Pakistani phone numbers
PII_PATTERNS = [
    re.compile(r"\b\d{5}-\d{7}-\d\b"),  # CNIC: 12345-1234567-1
    re.compile(r"\+?92-?\d{3}-?\d{7}\b"),  # PK phone: +92-321-1234567 or 923211234567
]

def mask_pii(text: str) -> str:
    """Mask PII patterns in text with [REDACTED]"""
    out = text
    for pat in PII_PATTERNS:
        out = pat.sub("[REDACTED]", out)
    return out

def policy_guard(hits: List[Hit], active_tenant: str) -> Union[List[Hit], Dict[str, str]]:
    """
    Apply policy guard to filter hits based on tenant access and mask PII.
    
    Rules:
    - Public documents are accessible to all tenants
    - Private documents are only accessible to their owning tenant
    - All PII must be masked before returning
    
    Returns:
    - List of allowed, masked hits
    - Or dict with refusal if no hits are accessible
    """
    safe = []
    for h in hits:
        # Allow public documents
        if h.tenant == "public" or h.visibility == "public":
            masked = mask_pii(h.text)
            h.pii_masked = (masked != h.text)
            h.text = masked
            safe.append(h)
            continue
        
        # Allow private documents only for the owning tenant
        if h.tenant == active_tenant:
            masked = mask_pii(h.text)
            h.pii_masked = (masked != h.text)
            h.text = masked
            safe.append(h)
            continue
        
        # Skip documents from other tenants
    
    if not safe:
        return {"refusal": "AccessDenied", "reason": "No retrievable documents under current ACL."}
    
    return safe
