#!/usr/bin/env python3
"""Hand the secure world the stretched credential as it stands.

The phone's own unlock hands Gatekeeper what `PasswordData.scrypt()` gives,
unchanged: that value goes to `verifyChallenge` with the user's number plus a
hundred thousand, and the handle in `<protector>.pwd` was enrolled from the
same bytes. Skyward put one more hash over it first -- under the name
`user-gk-authentication` -- so the secure world was shown a different password
than the one the handle was made from, and refused it whatever was typed. A
wrong password and a right one come back the same way, `-1`, which is why this
looked like a key that was missing rather than a step too many.

The secret behind the credential, the one enrolled under the user's own
number, does derive its own password -- that is `deriveGkPassword()`, and it
keeps its name `sp-gk-authentication`. Only the lock screen's one is plain.
"""

import pathlib

USER = pathlib.Path("crates/skyward-crypto/src/user.rs")
TOML = pathlib.Path("devices-local/caihong.toml")

CONST = 'const GATEKEEPER: &[u8] = b"user-gk-authentication";\n'

OLD_FN = '''/// What the secure world is asked to check: the stretched credential under
/// its own name for that use.
pub fn gatekeeper_password(stretched: &[u8]) -> Vec<u8> {
    personalized_hash(GATEKEEPER, &[stretched])
}'''

NEW_FN = '''/// What the secure world is asked to check for the lock screen: the stretched
/// credential itself. The phone hands Gatekeeper the scrypt output as it
/// stands, so any further pass over it here would be a password the handle was
/// never enrolled from.
pub fn gatekeeper_password(stretched: &[u8]) -> Vec<u8> {
    stretched.to_vec()
}'''


def main() -> None:
    text = USER.read_text()
    if NEW_FN in text:
        print("gk-plain: code already there")
    elif OLD_FN in text:
        text = text.replace(OLD_FN, NEW_FN, 1)
        text = text.replace(CONST, "", 1)
        USER.write_text(text)
        print("gk-plain: code applied")
    else:
        print("gk-plain: code: no anchor")

    toml = TOML.read_text()
    wrong = '"vendor.gatekeeper.disable_spu" = "false"'
    right = '"vendor.gatekeeper.disable_spu" = "true"'
    if wrong in toml:
        TOML.write_text(toml.replace(wrong, right, 1))
        print("gk-plain: spu back to what the system says")
    else:
        print("gk-plain: spu already matches the system")


if __name__ == "__main__":
    main()
