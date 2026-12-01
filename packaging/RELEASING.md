# Release and code signing

GitHub Actions can build Windows `x64` (unsigned preview until Authenticode signing is configured) and Linux `x86_64` desktop packages at a manually selected ref. The workflow has read-only repository access and uploads short-lived artifacts for owner review. Build, sign, and notarize both macOS Apple Silicon (`arm64`) and macOS Intel (`x86_64`, via Rosetta 2) packages on a trusted local Mac. The repository owner authorizes publication after reviewing the exact candidates and their evidence. [Windows & Linux candidate workflow](../.github/workflows/release.yml)

## Local macOS candidate

Install the Developer ID Application certificate in the trusted Mac's Keychain. Keep Apple signing and notarization credentials there. Build the signed app for manual testing:

```bash
./packaging/build_macos.sh --auto-sign --require-signed --skip-dmg
```

Open `dist/REALM Engine.app` on the target architecture and verify startup, the changed behavior, and any affected security boundaries using disposable test data. Record the source commit, architecture, and result.

### Desktop acceptance on a disposable profile

Launch the exact signed app with a separate `--data-dir`. For upgrade testing, create the fixture with the prior signed version, quit, then point the candidate at that same directory. Use a second fresh directory for the restore test. Keep test profiles separate from everyday vaults and avoid adding provider credentials.

```bash
realm_acceptance_profile="$(mktemp -d -t realm-acceptance)"
open -n -a "$PWD/dist/REALM Engine.app" --args --data-dir "$realm_acceptance_profile"
```

1. Upgrade a fixture containing a workspace, chat, custom agent, named theme, and per-agent voice. Export a backup and restore it into the fresh profile. Verify the restored data, including a social draft and paused automation. Confirm that existing preferences and the destination privacy lock survive.
2. Create a local scheduled workflow with a trigger and no external steps. Turn Workflows off before the next scheduler tick. Leave the window open through one full minute, then confirm there is no new run. Re-enable Workflows and verify exactly one run in History if the schedule is due. Repeat with **Keep running in Menu Bar** enabled and a lock/unlock cycle while the Mac stays awake. Record whether the app responds after idle and after unlock. Source-only tests cover the scheduler rules. This native check covers desktop availability and scheduling together. The menu bar setting lets macOS put the system to sleep when idle.
3. Change a note without saving, open the macOS Quit menu action, and choose Cancel. Confirm the desktop remains responsive and the draft is still present. Save, quit, and reopen the same profile. Verify the saved note and active workspace are restored.
4. Use **Settings → Updates** while Strict Local-Only Lock is enabled, then check with the lock off. Verify the installed version, release notes, and result against the actual public stable feed. Before publication, run the simulated newer-release tests for installer and OS matching. After publication, check the live installer link from a prior app version.

Record the exact commit, macOS version and architecture, launch state, and outcome for each check. Stop the test app before cleaning up its disposable profiles. An unresponsive desktop or a missed check holds the affected release until the native test is reproduced and resolved.

## Prepare a signed and notarized Mac release

From the repository root on a trusted Mac, check the Keychain configuration and tag availability:

```bash
./packaging/release_macos.sh doctor
```

An existing Developer ID Application identity and an authenticated `realm-notary` Keychain profile cover the Apple setup. If the profile needs to be configured on another Mac, run `xcrun notarytool store-credentials realm-notary` interactively. Apple Developer Program membership provides Developer ID for direct Mac distribution. Keep the certificate, private key, and notarization credentials on trusted Macs. [Apple Developer ID](https://developer.apple.com/developer-id/) · [Apple notarization credentials](https://developer.apple.com/documentation/security/customizing-the-notarization-workflow)

After the owner manually tests the local app and explicitly authorizes preparing the release, choose an unused version and refresh the lockfile. Have the changes reviewed and merged through the `main` pull request. Build from the resulting exact `main` commit. Use a fresh candidate directory outside the checkout:

```bash
# Single native Mac architecture:
./packaging/release_macos.sh prepare "$HOME/Downloads/REALM-Engine-Candidate"

# Or build, sign, and Apple-notarize BOTH Apple Silicon and Intel DMGs on an Apple Silicon Mac (requires Rosetta 2):
REALM_MACOS_ARCH=all ./packaging/release_macos.sh prepare "$HOME/Downloads/REALM-Engine-Candidate"
```

The helper builds on the trusted Mac from the exact Git commit in a temporary worktree (`REALM_MACOS_ARCH=all` uses Rosetta 2 + `uv`'s managed `x86_64` Python to also build and notarize the Intel `.dmg` with the same Developer ID certificate). It runs the local verification gate, submits each signed app and disk image to Apple for notarization, verifies the result, and stages the installer(s), SBOM, and checksums. Install and test the exact final disk image(s) with Gatekeeper active. Record the required platform and security evidence.

To include **Linux `x86_64`** (`REALM-Engine-VERSION-linux-x86_64.tar.gz`) and **Windows `x64`** (`REALM-Engine-VERSION-windows-x64-setup.exe` + `portable.zip`, clearly labeled as an unsigned preview when no Authenticode cert is configured) in the same release: trigger [release.yml](../.github/workflows/release.yml) on the exact merged `main` commit, download the verified artifacts into the same staging folder, verify their hashes, and regenerate `SHA256SUMS.txt` covering all staged `REALM-Engine-*` and `RELEASE-CANDIDATE.txt` files before uploading. Note: leave the GitHub asset display label empty on unsigned Windows previews so the in-app updater (`features/ui/update_routes.py`) directs Windows users to the release notes until a signed Windows installer is published.

Once the owner has approved the tested disk image, run the tag step and enter the displayed confirmation. It checks the installer signature, notarization, manifest, Git revision, and local and remote tag availability.

```bash
./packaging/release_macos.sh tag "$HOME/Downloads/REALM-Engine-Candidate"
```

This creates a local annotated Git tag pointing to the exact source commit, with the approved manifest's SHA-256 in the tag message. The Apple signature is on the app and installer. Publication remains a separate owner-authorized step. The helper supports a Mac release for the current architecture. To ship other platforms in the same release, also verify each final installer and include it in the release evidence.

## Prepare distribution installers

Work from a clean checkout of the release revision with locked dependencies. Run the local verification gate and check that the package version and intended tag agree. Follow the repository owner's version and release authorization rules. [Repository instructions](../AGENTS.md)

- **macOS:** Build on each supported Mac architecture. On the trusted Mac, set up a Keychain notarization profile using `xcrun notarytool store-credentials`. When authorized to prepare distribution installers, run `./packaging/build_macos.sh --auto-sign --require-signed --notarize-profile realm-notary`. The script verifies signing, runs a Hardened Runtime smoke test, and notarizes and staples the resulting app and disk image. Open each final disk image with Gatekeeper active and test the packaged app. [Apple notarization documentation](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)
- **Windows:** Run native tests and build on a trusted Windows system. `./packaging/build_windows.ps1 -RequireInstaller` produces an unsigned test candidate. For distribution using a public-trust certificate in the current user certificate store, add `-SigningThumbprint <certificate-thumbprint> -SignToolPath <absolute-Windows-SDK-signtool.exe>`. This signs the app and the modified Electron executable before packaging, and configures Inno Setup to sign setup and uninstall. The build verifies the selected signer and timestamp before reporting success. Keep private keys in the signing token or service. Test the exact signed installer as a standard user, including upgrade, uninstall and vault preservation. Confirm the installed app, Electron and `unins000.exe` have `Valid` Authenticode signatures from the approved publisher. Verify the extracted portable app and Electron the same way if offering the ZIP. [Microsoft SignTool](https://learn.microsoft.com/windows/win32/seccrypto/signtool) · [Inno Setup signing](https://jrsoftware.org/inno-setup/documentation/topic_setup_signtool.htm)

## Verify and publish the approved artifacts

1. Put only the final assets in a fresh staging directory. Run the following from the release checkout, substituting the release version:

   ```bash
   uv export --frozen --no-dev --group desktop --no-hashes --no-emit-project -o release-requirements.txt
   uvx --from 'cyclonedx-bom==9.0.0' cyclonedx-py requirements release-requirements.txt \
     --of JSON -o release-assets/REALM-Engine-VERSION-sbom.cdx.json
   (cd release-assets && shasum -a 256 REALM-Engine-* > SHA256SUMS.txt && shasum -a 256 -c SHA256SUMS.txt)
   ```

   The Mac release helper adds the pinned Electron runtime and its upstream archive hash to the Python SBOM. For other locally assembled assets, run this on the native build host before creating checksums:

   ~~~bash
   uv run --frozen python packaging/stage_browser_runtime.py --sbom release-assets/REALM-Engine-VERSION-sbom.cdx.json
   ~~~

   Keep the temporary requirements export outside the asset list. [CycloneDX Python tool](https://github.com/CycloneDX/cyclonedx-python)

2. Record the revision, tested operating systems and architectures, signing and notarization results, SBOM, checksums, and any withheld platforms. Hold the affected assets when a required check fails. Retesting and fresh owner approval are required if the approved source or asset bytes change.
3. After the owner approves the final files, the release owner pushes only the approved tag. Confirm both remote `main` and the local tag point to the exact approved commit. Verify the remote tag again before creating a draft with `gh release create` and `--verify-tag --draft`. Upload only the approved signed packages, SBOM, checksum manifest and any candidate receipt included in the manifest. Keep credentials, test data, and unresolved vulnerability details private. [GitHub CLI release documentation](https://cli.github.com/manual/gh_release_create)

   ```bash
   git ls-remote origin refs/heads/main
   git rev-parse 'vX.Y.Z^{commit}'
   git push origin refs/tags/vX.Y.Z
   git ls-remote origin 'refs/tags/vX.Y.Z^{}'
   ```

4. Download the draft assets to a fresh directory. Compare its checksum manifest byte-for-byte with the approved local manifest. Verify every asset hash and confirm the draft contains only the approved filenames. Publish only after the release owner authorizes going live. Verify the immutable release and the distributed installer with `gh release verify vX.Y.Z` and `gh release verify-asset vX.Y.Z PATH_TO_INSTALLER`. If a published asset needs a fix, ship a new version. [Verify release integrity](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/verify-release-integrity)

## Advertise an update to installed apps

**Check for Updates** reads the latest public stable release from the project’s GitHub repository. Promote the intended stable release as **Latest** after verifying the final signed files. Put the supported OS versions and architectures in the release notes. A draft or prerelease does not advance installed users.

Before publishing the immutable release, set an asset display label for each installer that has passed native acceptance. Use the exact format `macOS <major>.<minor>.<patch>+` or `Windows <major>.<minor>.<build>+`, with the minimum verified OS version. For example, use `macOS 13.0.0+` only after verifying macOS 13 support on that architecture. The update panel also checks the official asset URL, naming convention and GitHub SHA-256 metadata. When the installer is absent or the platform cannot be matched, users get the release notes. [GitHub release assets](https://docs.github.com/en/rest/releases/assets#update-a-release-asset)

After publication, confirm a previous app version discovers the release and the correct download on each supported architecture. Download through the offered link and independently compare its SHA-256 against the approved manifest. On macOS, confirm Gatekeeper accepts the installer. On Windows, confirm Authenticode is valid and the publisher matches the approved signing identity. Include the equivalent test for a machine below the advertised OS minimum.

### Future native installation and update notifications

Keep the manual download as the recovery path. Prototype Sparkle for macOS on a private two-version test feed with a Developer ID and notarized app, a signed appcast and archive, and a pinned Sparkle public key. Check first-run consent, skip/remind behavior, update with unsaved edits, interruption, rollback from a failed candidate, and signing-key rotation. If background discovery is added, make it a separate opt-in, set a bounded cadence, and honor Local-Only Lock and admin policy at dispatch. Validate Windows distribution and upgrade first, then use a verified WinGet package ID with the signed installer’s hash. [Sparkle documentation](https://sparkle-project.org/documentation/) · [WinGet package manifests](https://learn.microsoft.com/windows/package-manager/package/manifest)

### Modules Hub and future Blueprint Pack catalog

Built-in studios ship in the signed app. Studio activation is a local preference and Home stays usable with every optional studio off. Private AI models are device downloads with their own install, cancel, sleep and removal controls. A desktop upgrade carries new built-in studio code and preserves activation choices and model files.

Extend the existing Blueprint Pack preview and inactive importer for a curated catalog. Use stable pack IDs and an independent semantic version, a manifest schema version, supported app range, size, SHA-256, and an authenticated publisher. Keep studio suggestions visible in preview and keep activation in Modules Hub. Catalog entries should reference bounded, signed, data-only archives. Stage and verify the download before preview, deduplicate by pack version, preserve user edits on a re-import, and retain the previous working version if a download fails. Keep executable code, runtimes and permission changes on their existing signed or explicitly consented paths. Test a wrong signature, incompatible app, interrupted download, duplicate install, and off-module import before surfacing any catalog entry.

## Maintain the Browser Pilot runtime

Native desktop builds stage the Electron version and platform archive pinned in `features/browser_pilot/runtime_manifest.json`. A source checkout can stage it at `build/browser-runtime/Electron.app` on macOS or `build/browser-runtime` on Windows and Linux using `uv run --frozen python packaging/stage_browser_runtime.py DESTINATION`. For a macOS source-only test, sign the staged bundle locally with `codesign --force --deep --sign - build/browser-runtime/Electron.app`. Use the regular Developer ID build for a distributable app.

Browser Pilot starts the companion only when needed. Keep it current by reviewing upstream stable security releases and updating the entire platform manifest in a reviewed change. Follow the existing signing path for the patched app and repeat the browser containment and native installer checks on the new build. Keep separate browser contexts for public browsing, private tabs, and exact-destination development previews. Verify that each compartment continues to use its assigned relay after the network process is recreated. [Electron release support](https://www.electronjs.org/docs/latest/tutorial/electron-timelines)

## GitHub publication checklist

### Owner setup for `realmframework/realm-engine`

1. In GitHub Settings, enable **Private vulnerability reporting**, **Dependabot alerts** and **Dependabot security updates** under **Advanced Security**. Confirm the private reporting form is available. Enable **Release immutability** under **General → Releases** before publishing a release. [Private reporting](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository) · [Release immutability](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/establish-provenance-and-integrity/prevent-release-changes)
2. Import the [release tag ruleset](github-rules/release-tags.json) under **Settings → Rules → Rulesets**. Its only bypass is the `realmframework` owner. Confirm the rule covers `v*` and the old tag-triggered publishing workflow stays disabled. If the Windows test workflow is needed, enable it only after the default branch contains the reviewed, manual, read-only replacement.
3. After the updated CI is on the default branch, verify that the GitHub Actions check `Verify (ubuntu-latest)` reports on a documentation-only PR. Confirm a second trusted reviewer is available. Import the [main branch ruleset](github-rules/main.json) and verify the effective rules on `main`. It requires an independent approval and the GitHub Actions check. Use the same branch rules for changes proposed by people and AI agents. [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository)

Check security alerts and the pinned Electron version between releases. Route reports through the private channel, confirm affected versions, and use a corrected release with plain-language upgrade instructions.

### Release notes for users

- **What changed:** Start with user-visible changes and any action existing users need to take.
- **Downloads:** List only the tested OS versions and architectures. Name each verified signing publisher and link its installer. Include the checksum manifest.
- **Upgrade and recovery:** Explain how to back up before an upgrade or restore an existing vault if the release changes storage. Describe any supported platform or compatibility limits.
- **Help:** Link the [user guide](../docs/USER_GUIDE.md) and [security reporting instructions](../SECURITY.md#reporting-a-vulnerability).
