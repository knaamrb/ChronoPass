import pytest
import string
from engine import derive_password, make_fingerprint, make_pepper_hint, get_previous_epoch
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)


def _mutate_single_char(value: str) -> str:
    if not value:
        return "x"
    last = value[-1]
    replacement = "z" if last != "z" else "a"
    return f"{value[:-1]}{replacement}"

pytestmark = pytest.mark.parametrize(
    "dp_input",
    [
        ("github.com", "ken@email.com", "my-passphrase", "2026-Q4", "dune-crane-cider-91"),
        ("google.com", "yes@gmail.com", "another-passphrase", "2025-Q3", "spruce-hazel-glacier-72"),
        ("learn.cylabacademy.org", "M4ssbro", "good-passphrase", "2026-Q2", "horizon-saffron-silver-85"),
        ("chatgpt.com", "ai1236@email.com", "secret-passphrase", "2027-Q1", "lantern-aspen-dune-13"),
    ],
)


def test_same_inputs_return_same_password(dp_input):
    length = 16


    pwd1 = derive_password(*dp_input)
    pwd2 = derive_password(*dp_input)

    assert pwd1 == pwd2, "Expected identical passwords for identical inputs"
    assert len(pwd1) == length

    assert any(c.isupper() for c in pwd1), "Password must contain at least one uppercase letter"
    assert any(c.islower() for c in pwd1), "Password must contain at least one lowercase letter"
    assert any(c.isdigit() for c in pwd1), "Password must contain at least one digit"
    assert any(c in string.punctuation for c in pwd1), "Password must contain at least one symbol"


def test_different_epoch_or_site_produces_different_password(dp_input):
    site, login, passphrase, epoch, pepper = dp_input

    # 1. Base password 
    base_pwd = derive_password(site, login, passphrase, epoch, pepper)

    # 2. Changing epoch gives a different pass
        
    target_epoch = get_previous_epoch(epoch)
    diff_epoch_pwd = derive_password(site, login, passphrase, target_epoch, pepper)
    assert diff_epoch_pwd != base_pwd, (
        f"Expected different password when epoch changes from {epoch} to {target_epoch}"
    )

    # 3. Changing site gives a different pass
    modified_site = f"sub.{site}"
    diff_site_pwd = derive_password(modified_site, login, passphrase, epoch, pepper)
    assert diff_site_pwd != base_pwd, (
        f"Expected different password when site changes from {site} to {modified_site}"
    )


def test_fingerprint_changes_on_single_char_change(dp_input):
    _, _, passphrase, _, pepper = dp_input

    base = make_fingerprint(passphrase, pepper)

    mutated_passphrase = _mutate_single_char(passphrase)
    assert mutated_passphrase != passphrase, "Helper failed to mutate passphrase"
    changed_passphrase = make_fingerprint(mutated_passphrase, pepper)
    assert changed_passphrase != base, f"Fingerprint stayed {base!r} after 1-char passphrase change"

    mutated_pepper = _mutate_single_char(pepper)
    assert mutated_pepper != pepper, "Helper failed to mutate pepper"
    changed_pepper = make_fingerprint(passphrase, mutated_pepper)
    assert changed_pepper != base, f"Fingerprint stayed {base!r} after 1-char pepper change"


def test_pepper_hint_masks_middle_and_never_reveals_full_pepper(dp_input):
    _, _, _, _, pepper = dp_input
    hint = make_pepper_hint(pepper)

    assert "••••••" in hint,  f"Expected masked middle in pepper hint, got {hint!r}"
    assert pepper not in hint and hint != pepper, "Pepper hint leaked the full pepper"
    assert make_pepper_hint("abcd") == "••••••", "Short peppers (<6 chars) must be fully masked"


def test_rotate_endpoint_returns_two_different_passwords(dp_input):
    site, login, passphrase, epoch, _ = dp_input
    expected_previous_epoch = get_previous_epoch(epoch)

    payload = {
        "site": site,
        "login": login,
        "passphrase": passphrase,
        "epoch": epoch,
    }
    resp = client.post("/rotate", json=payload)

    data = resp.json()

    assert resp.status_code == 200, f"Expected 200 from /rotate, got {resp.status_code}: {resp.text}"
    assert data["previous_epoch"] == expected_previous_epoch, "Unexpected previous_epoch"
    assert data["current_epoch"] == epoch, "Unexpected current_epoch"
    assert data["previous_password"] != data["current_password"], "/rotate returned identical passwords"
    assert resp.headers.get("cache-control", "").lower() == "no-store", "Missing Cache-Control: no-store"