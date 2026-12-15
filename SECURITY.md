# Research scope

RSAM 0.2 has no supported production release. The paper describes a malleability result, an unverified concrete hardness assumption and variable-time software. No release is approved for protecting real messages, credentials, financial information or long-lived keys.

For an error in the paper or a reproducibility discrepancy, report the version, section, public test input and expected result. Never include a private key, account details, personal information or a live target. If a concern would reveal private information, contact the maintainer privately through the contact options at https://mahdi.is-a.dev/ before posting details.

Any future correction should identify affected versions, state which claims change and preserve the original measurements for review.

## Browser experiments

Keep the generator limited to disposable inputs. A private download is a raw unencrypted byte array. Browser memory, downloads and extensions can retain data even after closing the tab. Do not commit generated keys, ciphertext files or personal timing exports. The CI and browser tests generate their own transient synthetic inputs. Discard local files when finished. The browser and Python checks cover arithmetic consistency and data formats only.
