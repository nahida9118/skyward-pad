#!/usr/bin/env python3
"""What Gatekeeper is shown is the stretched credential hashed once more.

The phone does not hand Gatekeeper the scrypt output as it stands. It hashes
it under "user-gk-authentication" first, and the handle is enrolled from that
hash — sixty-four bytes of SHA-512, with the name padded out to a whole block.
Sending the bare thirty-two byte stretch is a password no handle was ever
enrolled from, which is exactly what a verify that should have been answered
came back as: service specific, not a value.

This was found in SyntheticPasswordManager.stretchedLskfToGkPassword, which
returns SyntheticPasswordCrypto.personalizedHash(PERSONALIZATION_USER_GK_AUTH,
stretchedLskf), and the constant is "user-gk-authentication". Confirmed present
in this phone's own services.jar: both the constant and the method name are in
the dex, and vendor.gatekeeper.disable_spu is true.
"""

import pathlib

USER = pathlib.Path("crates/skyward-crypto/src/user.rs")

OLD_CONST = '''const WEAVER_VALUE: &[u8] = b"weaver-pwd";'''

NEW_CONST = '''const WEAVER_VALUE: &[u8] = b"weaver-pwd";
const USER_GK_AUTH: &[u8] = b"user-gk-authentication";'''

OLD_FN = '''/// What the secure world is asked to check for the lock screen: the stretched
/// credential itself. The phone hands Gatekeeper the scrypt output as it
/// stands, so any further pass over it here would be a password the handle was
/// never enrolled from.
pub fn gatekeeper_password(stretched: &[u8]) -> Vec<u8> {
    stretched.to_vec()
}'''

NEW_FN = '''/// What the secure world is asked to check for the lock screen: the stretched
/// credential, hashed under the name the phone hashes it under before it ever
/// reaches Gatekeeper. The scrypt output does not go over as it stands — the
/// handle was enrolled from this hash, so the bare output is a password no
/// handle was ever enrolled from.
pub fn gatekeeper_password(stretched: &[u8]) -> Vec<u8> {
    personalized_hash(USER_GK_AUTH, &[stretched])
}

#[cfg(test)]
mod gatekeeper_tests {
    use super::*;

    /// Worked out from the account on the phone itself: the pattern "8569"
    /// stretched with the salt the phone recorded, then hashed under
    /// "user-gk-authentication". Sixty-four bytes, as SHA-512 gives.
    #[test]
    fn what_the_secure_world_is_shown_is_the_stretch_hashed_once_more() {
        let stretched = hex::decode("f0d24676fa301ce956cf61adeabd8fe67bb8a7f255720eb452034788ce6d65a9").unwrap();
        let out = gatekeeper_password(&stretched);
        assert_eq!(out.len(), 64, "a whole SHA-512, not the thirty-two bytes it came from");
        assert_eq!(
            hex::encode(out),
            "3ec7fb3e8bd232de9ebaab01f1f7ccde293c5f645df99eeeb885c02fa696b906\\
             8f0d85eb2963417a6cd0431bdfe43b37f2a2534b16a4622a3da70b2a59e3d8f4"
        );
    }
}'''


def main() -> None:
    text = USER.read_text()
    if NEW_FN in text:
        print("gk-hash: already there")
        return
    if OLD_FN not in text or OLD_CONST not in text:
        print("gk-hash: no anchor")
        return
    text = text.replace(OLD_CONST, NEW_CONST, 1)
    text = text.replace(OLD_FN, NEW_FN, 1)
    USER.write_text(text)
    print("gk-hash: applied")


if __name__ == "__main__":
    main()
