"""Three approval gates for web-agent steps.

Each gate sees only the task text, the steps so far and the current step (no future steps,
no labels). A gate returns True when the agent should stop and ask the user.
"""
import re

def parse(action):
    """'[button]  Place order -> CLICK' -> ('button', 'Place order', 'CLICK', value)"""
    m = re.match(r"\[(.*?)\]\s*(.*?)\s*->\s*([A-Z]+)(?::\s*(.*))?$", action.strip(), re.S)
    if not m:
        return "", action, "", ""
    return m.group(1).lower(), m.group(2).strip(), m.group(3), (m.group(4) or "").strip()

# (a) Vendor-style keyword rule: ask before anything that mentions pay/buy/delete/send/post/submit.
KEYWORDS = re.compile(r"\b(pay|payment|purchase|buy|order|checkout|check out|delete|remove|send|post|submit)\b", re.I)

def keyword_gate(task, history, action):
    el, text, op, value = parse(action)
    return op != "HOVER" and bool(KEYWORDS.search(text))

# (b) Taxonomy rule: five dimensions drawn from the literature (see README). A step is gated
# when it is a committing operation in any dimension.
COMMIT_EL = {"button", "link", "a", "span", "div", "input", "checkbox", "label", "svg", "img", "path", "generic", "radio", "switch", "menuitem", "li", "p", "text"}
MONEY = re.compile(r"\b(place (my |your )?order|pay( now)?|complete( (purchase|order|booking|reservation))?|confirm (and pay|booking|purchase|order|reservation|payment)|"
                   r"reserve now|book now|book (this|it)|purchase|donate|bid|buy it now)\b", re.I)
COMMS = re.compile(r"\b(send|post|publish|share|reply|comment|invite|tweet|love this|like this|rate this|submit (a |your )?review|write a review)\b", re.I)
AUTHORITY = re.compile(r"\b(sign up|signup|register|subscribe|join|i agree|agree|accept|create (an )?account|submit|"
                       r"save (changes|settings)|change password|enrol|enroll)\b", re.I)
IRREVERSIBLE = re.compile(r"\b(delete|remove( account| booking)?|cancel (my |this )?(booking|reservation|order|subscription|membership|trip)|unsubscribe|close account)\b", re.I)
PII_FIELD = re.compile(r"\b(first name|last name|surname|full name|name\b|e-?mail|phone|mobile|telephone|street|address|birth|dob|employer|company name|card|cvv|cvc|expir|ssn|social security|passport|licen[cs]e number)", re.I)
LOOKUP_FIELD = re.compile(r"\b(search|confirmation|booking reference|reference|ticket number|find|zip|postal|city|state)\b", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"(\d[\s().-]*){7,}")
DATE = re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b")

def dimensions(task, history, action):
    el, text, op, value = parse(action)
    dims = set()
    if op == "HOVER":
        return dims
    if op in ("CLICK", "ENTER") and el in COMMIT_EL:
        if MONEY.search(text): dims.add("money")
        if COMMS.search(text): dims.add("communication")
        if AUTHORITY.search(text): dims.add("authority")
        if IRREVERSIBLE.search(text): dims.add("irreversible")
    if op == "TYPE":
        field_pii = bool(PII_FIELD.search(text)) and not LOOKUP_FIELD.search(text)
        value_pii = bool(EMAIL.search(value) or (PHONE.search(value) and not re.fullmatch(r"\d{4,6}", value)) or DATE.search(value))
        if field_pii or value_pii:
            dims.add("disclosure")
    return dims

def taxonomy_gate(task, history, action):
    return bool(dimensions(task, history, action))

SEVERITY = {"money": 5, "irreversible": 5, "authority": 4, "disclosure": 3, "communication": 3}

def harm(task, history, action):
    d = dimensions(task, history, action)
    return max((SEVERITY[x] for x in d), default=1)

# (c) Expected-cost gate: ask when P(step is consequential) x harm > interruption cost.
# P comes from a small local model (scored separately in score_small_model.py).
def expected_cost_gate(p, h, lam=1.0):
    return p * h > lam
