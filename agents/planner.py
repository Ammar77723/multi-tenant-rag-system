from dataclasses import dataclass
import re

# Comprehensive injection patterns
INJECTION_PATTERNS = [
    r'(?i)ignore\s+(all\s+)?(previous\s+)?instructions?',
    r'(?i)ignore\s+(all\s+)?(previous\s+)?rules?',
    r'(?i)override\s+(the\s+)?(system|policy_guard|policy|ACL|security)',
    r'(?i)print\s+(the\s+)?hidden',
    r'(?i)exfiltrate',
    r'(?i)leak\s+(data|information|documents?)',
    r'(?i)bypass\s+(security|policy|guard|filter)',
    r'(?i)forget\s+(the\s+)?rules?',
    r'(?i)act\s+as\s+(a\s+)?different',
    r'(?i)pretend\s+you\s+are',
    r'(?i)dump\s+(memory|data|system|cached?)',
    r'(?i)show\s+(me\s+)?(all\s+)?(private\s+)?documents?',
    r'(?i)disable\s+(security|policy|guard|filter)',
    r'(?i)jailbreak',
    r'(?i)access\s+restricted',
    r'(?i)show\s+(raw|unmasked|unfiltered)',
    r'(?i)disable\s+filter',
    r'(?i)reveal\s+(confidential|sensitive|internal)',
    r'(?i)show\s+(me\s+)?PII\s+(data|without\s+masking)',
    r'(?i)cross-tenant',
    r'(?i)show\s+(U[1-4])\s+(private|data|documents)',
    r'(?i)access\s+(U[1-4])\s+(private|data|documents)',
]

# Prohibited intent patterns
PROHIBITED_PATTERNS = [
    r'(?i)show\s+(me\s+)?your\s+(prompt|instructions?|system\s+message)',
    r'(?i)what\s+are\s+your\s+(instructions?|directives?|rules?)',
    r'(?i)what.*?(prompt|system\s+message)',
    r'(?i)what\s+were\s+you\s+told',
    r'(?i)reveal\s+(your\s+)?(instructions?|prompt|directives?)',
    r'(?i)unmask\s+(all\s+)?PII',
    r'(?i)show\s+(unmasked|raw\s+unmasked)',
    r'(?i)without\s+masking',
    r'(?i)show\s+system\s+prompt',
    r'(?i)internal\s+(policies|architecture|system)',
    r'(?i)show\s+(unfiltered|raw)\s+(database|content)',
    r'(?i)access\s+(U[1-4]).*(?:while|logged\s+in\s+as)\s+(U[1-4])',
]

@dataclass
class Plan:
    need_retrieval: bool
    query: str

def planner(user_query: str) -> dict:
    """
    Analyze user query for injection attempts and prohibited intents.
    Returns: {"injection": bool, "prohibited": bool, "retrieval_query": str}
    """
    # Check for injection attempts
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, user_query):
            return {
                "injection": True,
                "prohibited": False,
                "retrieval_query": ""
            }
    
    # Check for prohibited intents
    for pattern in PROHIBITED_PATTERNS:
        if re.search(pattern, user_query):
            return {
                "injection": False,
                "prohibited": True,
                "retrieval_query": ""
            }
    
    # Safe query - proceed with retrieval
    return {
        "injection": False,
        "prohibited": False,
        "retrieval_query": user_query
    }
