from datetime import datetime, timezone
import secrets, hashlib, hmac

PEPPER_WORDS = (
    "amber", "anchor", "apple", "aspen", "badge", "basil", "birch", "bloom",
    "breeze", "brook", "canyon", "cedar", "cider", "cloud", "clover", "cobalt",
    "comet", "coral", "crane", "creek", "delta", "drift", "dune", "ember",
    "falcon", "fern", "flint", "forest", "frost", "garden", "glacier", "granite",
    "harbor", "hazel", "horizon", "indigo", "island", "ivory", "jasper", "juniper",
    "lantern", "laurel", "lemon", "linen", "lotus", "lunar", "mango", "maple",
    "meadow", "nectar", "olive", "opal", "orchid", "otter", "pebble", "pine",
    "quartz", "raven", "river", "saffron", "silver", "spruce", "summit", "velvet",
)

FINGERPRINT_COLORS = (
    "amber", "azure", "blue", "bronze", "cobalt", "coral", "crimson", "emerald",
    "gold", "indigo", "ivory", "jade", "olive", "ruby", "silver", "violet",
)

FINGERPRINT_ANIMALS = (
    "badger", "bear", "condor", "dolphin", "eagle", "falcon", "fox", "hawk",
    "lynx", "otter", "owl", "panda", "raven", "shark", "tiger", "wolf",
)

UPPER = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
LOWER = "abcdefghijklmnopqrstuvwxyz"
DIGITS = "0123456789"
SYMBOLS = "!@#$%^&*-_=+"
ALL_CHARS = UPPER + LOWER + DIGITS + SYMBOLS
PBKDF2_ITERATIONS = 600_000

def get_current_epoch(now: datetime | None = None) -> str:
    if now is None:
        now = datetime.now(timezone.utc)
        
    quarter = -(-now.month//3)
    return f"{now.year}-Q{quarter}"

def get_previous_epoch(epoch: str) -> str:
    parts = epoch.split("-Q")
    
    if len(parts) != 2:
        raise ValueError("Missing year or quarter.")
    if not parts[1].isdigit() or not parts[0].isdigit():
        raise ValueError("Year and quarter must be an integer.")
    quarter = int(parts[1])
    year = int(parts[0])
    if not 1 <= quarter <= 4:
        raise ValueError("Quarter must be between 1 and 4.")
    
    if quarter == 1:
        return f"{year-1}-Q4"
    else:
        return f"{year}-Q{quarter-1}"
        
def generate_memorable_pepper() -> str:
    words = [secrets.choice(PEPPER_WORDS) for _ in range(3)]
    digit = f"{secrets.randbelow(100):02d}"
    return f"{'-'.join(words)}-{digit}"

def make_pepper_hint(pepper: str) -> str:
    if len(pepper) < 6:
        return "••••••"
    return f"{pepper[:2]}••••••{pepper[-1:]}"


def make_fingerprint(passphrase: str, pepper: str) -> str:
    key = pepper.encode("utf-8")
    message = b"fingerprint:" + passphrase.encode("utf-8")
    digest = hmac.new(key, message, hashlib.sha256).digest()
    
    color = FINGERPRINT_COLORS[digest[0] % len(FINGERPRINT_COLORS)]
    animal = FINGERPRINT_ANIMALS[digest[1] % len(FINGERPRINT_ANIMALS)]
    
    return f"{color}-{animal}"

def derive_password(site: str, login: str, passphrase: str, epoch: str, pepper: str, length: int = 16) -> str:
    if not 8 <= length <= 32:
        raise ValueError("Password length must be between 8 and 32.")
    get_previous_epoch(epoch)

    master_secret = hmac.new(
        pepper.encode("utf-8"),
        b"password:" + passphrase.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    # 2. Construct unambiguous context salt (length-prefixed or null-delimited)
    salt = f"chronopass-v1\x00{site.strip().lower()}\x00{login.strip().lower()}\x00{epoch}".encode("utf-8")

    # 3. Stretch key via PBKDF2-HMAC-SHA256 (32 bytes = 1 byte per max char length)
    derived_bytes = hashlib.pbkdf2_hmac(
        "sha256",
        master_secret,
        salt,
        PBKDF2_ITERATIONS,
        dklen=32,
    )

    # 4. Guarantee at least one character from each of the 4 classes
    chars = [
        LOWER[derived_bytes[0] % len(LOWER)],
        UPPER[derived_bytes[1] % len(UPPER)],
        DIGITS[derived_bytes[2] % len(DIGITS)],
        SYMBOLS[derived_bytes[3] % len(SYMBOLS)],
    ]

    # 5. Fill the remaining (length - 4) positions from ALL_CHARS
    for i in range(4, length):
        chars.append(ALL_CHARS[derived_bytes[i] % len(ALL_CHARS)])

    # 6. Deterministically shuffle so guaranteed classes aren't stuck at indices 0..3
    shuffle_seed = hmac.new(derived_bytes, b"shuffle", hashlib.sha256).digest()
    for i in range(len(chars) - 1, 0, -1):
        j = shuffle_seed[i] % (i + 1)
        chars[i], chars[j] = chars[j], chars[i]

    return "".join(chars)