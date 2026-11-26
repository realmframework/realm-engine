# Release and code signing

GitHub Actions can build a Windows x64 test candidate at a manually selected ref. The workflow has read-only repository access and uploads short-lived, unsigned test artifacts. Build and sign macOS packages on a trusted local Mac. The repository owner authorizes publication after reviewing the exact candidate and its evidence. [Windows candidate workflow](../.github/workflows/release.yml)

## Local macOS candidate

Install the Developer ID Application certificate in the trusted Mac's Keychain. Keep Apple signing and notarization credentials there. Build the signed app for manual testing:

```bash
./packaging/build_macos.sh --auto-sign --require-signed --skip-dmg
```

Open `dist/REALM Engine.app` on the target architecture and verify startup, the changed behavior, and any affected security boundaries using disposable test data. Record the source commit, architecture, and result.

## Prepare a signed and notarized Mac release

From the repository root on a trusted Mac, check the Keychain configuration and tag availability:

```bash
./packaging/release_macos.sh doctor
```

An existing Developer ID Application identity and an authenticated `realm-notary` Keychain profile cover the Apple setup. If the profile needs to be configured on another Mac, run `xcrun notarytool store-credentials realm-notary` interactively. Apple Developer Program membership provides Developer ID for direct Mac distribution. Keep the certificate, private key, and notarization credentials on trusted Macs. [Apple Developer ID](https://developer.apple.com/developer-id/) · [Apple notarization credentials](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow)

After the owner manually tests the local app and explicitly authorizes releasing, set and commit the approved version and refresh
the lockfile. Use a fresh candidate directory outside the checkout:

```bash
./packaging/release_macos.sh prepare "$HOME/Downloads/REALM-Engine-Candidate"
```

The helper builds on the current Mac architecture from the exact Git commit in a temporary worktree. It runs the local verification gate, submits the signed app and disk image to Apple for notarization, verifies the result, and stages the installer, SBOM, and checksums. Install and test the exact final disk image with Gatekeeper active. Record the required platform and security evidence.

Once the owner has approved the tested disk image, run the tag step and enter the displayed confirmation. It checks the installer signature, notarization, manifest, Git revision, and local and remote tag availability.

```bash
./packaging/release_macos.sh tag "$HOME/Downloads/REALM-Engine-Candidate"
```

This creates a local annotated Git tag pointing to the exact source commit, with the approved manifest's SHA-256 in the tag message. The Apple signature is on the app and installer. Publication remains a separate owner-authorized step. The helper supports a Mac release for the current architecture. To ship other platforms in the same release, also verify each final installer and include it in the release evidence.

## Prepare distribution installers

Work from a clean checkout of the release revision with locked dependencies. Run the local verification gate and check that the package version and intended tag agree. Follow the repository owner's version and release authorization rules. [Repository instructions](../AGENTS.md)

- **macOS:** Build on each supported Mac architecture. On the trusted Mac, set up a Keychain notarization profile using `xcrun notarytool store-credentials`. When authorized to prepare distribution installers, run `./packaging/build_macos.sh --auto-sign --require-signed --notarize-profile realm-notary`. The script verifies signing, runs a Hardened Runtime smoke test, and notarizes and staples the resulting app and disk image. Open each final disk image with Gatekeeper active and test the packaged app. [Apple notarization documentation](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)
- **Windows:** Run native tests and use `./packaging/build_windows.ps1 -RequireInstaller` on a trusted Windows system. Verify installation and removal as a standard user, and verify the portable package if offered. Sign the app executable before assembling distributable packages, sign the setup executable, and verify the final delivered binaries with `Get-AuthenticodeSignature`. Require `Valid` and the expected publisher. The current build script produces unsigned candidates. Hold the Windows assets until signing and testing of the final packages are available. [Microsoft Authenticode documentation](https://learn.microsoft.com/powershell/module/microsoft.powershell.security/get-authenticodesignature)

## Verify and publish the approved artifacts

1. Put only the final assets in a fresh staging directory. Run the following from the release checkout, substituting the release version:

   ```bash
   uv export --frozen --no-dev --group desktop --no-hashes --no-emit-project -o release-requirements.txt
   uvx --from 'cyclonedx-bom==9.0.0' cyclonedx-py requirements release-requirements.txt \
     --of JSON -o release-assets/REALM-Engine-VERSION-sbom.cdx.json
   (cd release-assets && shasum -a 256 REALM-Engine-* > SHA256SUMS.txt && shasum -a 256 -c SHA256SUMS.txt)
   ```

   The SBOM describes the locked Python dependencies. Keep the temporary requirements export outside the asset list. [CycloneDX Python tool](https://github.com/CycloneDX/cyclonedx-python)

2. Record the revision, tested operating systems and architectures, signing and notarization results, SBOM, checksums, and any withheld platforms. Hold the affected assets when a required check fails. Retesting and fresh owner approval are required if the approved source or asset bytes change.
3. After explicit release approval, push the approved integration revision and its annotated tag. Substitute the full approved commit for `APPROVED_COMMIT` and the exact approved version tag for `vX.Y.Z`. Verify the remote tag resolves to that commit before creating a draft with `gh release create` and `--verify-tag --draft`. Upload the approved DMG, SBOM, checksum manifest, and the `RELEASE-CANDIDATE.txt` receipt if it is in the manifest. Compare the downloadable draft assets to the approved hashes before publication. Keep credentials, test data, and details of unresolved vulnerabilities out of public assets and notes. [GitHub CLI release documentation](https://cli.github.com/manual/gh_release_create)

   ```bash
   git push --atomic origin APPROVED_COMMIT:refs/heads/main refs/tags/vX.Y.Z
   git ls-remote origin 'refs/tags/vX.Y.Z^{}'
   ```
