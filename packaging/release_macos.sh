#!/usr/bin/env bash
set -euo pipefail

die() { printf '%s\n' "$*" >&2; exit 1; }
usage() {
  printf '%s\n' 'Usage: packaging/release_macos.sh doctor | prepare OUTPUT_DIR | tag OUTPUT_DIR'
  printf '%s\n' 'Prepare signs and submits to Apple. Tag creates an annotated local Git tag after confirmation.'
}

[[ $# -ge 1 ]] || { usage; exit 1; }
if [[ "$1" == "-h" || "$1" == "--help" ]]; then usage; exit 0; fi
[[ "$(uname -s)" == Darwin ]] || die 'Use a trusted Mac for this release helper.'
CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
root="$PWD"
revision="$(git rev-parse --verify HEAD)"
version="$(uv run --no-project python -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die 'Expected a stable X.Y.Z release version.'
tag="v$version"
profile="${REALM_NOTARY_PROFILE:-realm-notary}"

tag_available() {
  local status=0
  git show-ref --verify --quiet "refs/tags/$tag" && die "$tag already exists locally. Choose a new approved version."
  git ls-remote --exit-code --refs origin "refs/tags/$tag" >/dev/null || status=$?
  case "$status" in
    0) die "$tag already exists on origin. Choose a new approved version." ;;
    2) ;;
    *) die 'Could not verify tag availability on origin.' ;;
  esac
}

signing_ready() {
  security find-identity -v -p codesigning | awk '/Developer ID Application:/ { found=1 } END { exit !found }' ||
    die 'No valid Developer ID Application identity was found in Keychain.'
  xcrun notarytool history --keychain-profile "$profile" >/dev/null ||
    die 'The Apple notary Keychain profile could not authenticate.'
}

write_receipt() {
  printf '%s\n' "revision=$revision" "tag=$tag"
  for d in "${dmgs[@]}"; do
    printf 'installer=%s\n' "$d"
  done
}

verify_assets() {
  for asset in "${dmgs[@]}" "$sbom" RELEASE-CANDIDATE.txt SHA256SUMS.txt; do
    [[ -f "$asset" && ! -L "$asset" ]] || die "Missing or invalid release file: $asset"
  done
  write_receipt | cmp -s - RELEASE-CANDIDATE.txt || die 'The candidate was prepared for another source revision or tag.'
  shasum -a 256 "${dmgs[@]}" "$sbom" RELEASE-CANDIDATE.txt | cmp -s - SHA256SUMS.txt ||
    die 'The staged artifacts differ from their recorded hashes.'
  for d in "${dmgs[@]}"; do
    codesign --verify --strict -R '=anchor apple generic and certificate leaf[field.1.2.840.113635.100.6.1.13] exists' "$d" || die "Developer ID signature verification failed: $d"
    xcrun stapler validate "$d" || die "The disk image has no valid stapled notarization ticket: $d"
    spctl --assess --type open --context context:primary-signature "$d" || die "Gatekeeper did not accept the disk image: $d"
  done
}

case "$1" in
  doctor)
    [[ $# -eq 1 ]] || die 'Doctor takes no arguments.'
    printf '%s\n' "Source: $revision" "Configured release tag: $tag"
    signing_ready
    printf '%s\n' 'Developer ID signing and Apple notarization authentication are ready.'
    tag_available
    printf '%s\n' "$tag is available locally and on origin."
    exit 0 ;;
  prepare|tag) [[ $# -eq 2 ]] || die 'Specify a candidate output directory.' ;;
  *) usage; exit 1 ;;
esac

[[ -z "$(git status --porcelain --untracked-files=all)" ]] || die 'Start from a clean release checkout.'
tag_available
arch_mode="${REALM_MACOS_ARCH:-$(uname -m)}"
case "$arch_mode" in
  arm64|apple-silicon) target_arches=(apple-silicon); dmgs=("REALM-Engine-$version-macos-apple-silicon.dmg") ;;
  x86_64|intel) target_arches=(intel); dmgs=("REALM-Engine-$version-macos-intel.dmg") ;;
  all|both) target_arches=(apple-silicon intel); dmgs=("REALM-Engine-$version-macos-apple-silicon.dmg" "REALM-Engine-$version-macos-intel.dmg") ;;
  *) die "Unsupported Mac architecture selection: $arch_mode" ;;
esac
sbom="REALM-Engine-$version-sbom.cdx.json"

if [[ "$1" == prepare ]]; then
  signing_ready
  [[ ! -e "$2" && ! -L "$2" ]] || die 'Choose a new output directory.'
  mkdir -- "$2"
  output="$(CDPATH='' cd -- "$2" && pwd -P)"
  scratch="$(mktemp -d "${TMPDIR:-/tmp}/realm-release.XXXXXX")"
  cleanup() {
    if [[ -f "$scratch/source/.git" ]]; then git -C "$root" worktree remove --force "$scratch/source" || return; fi
    [[ ! -f "$scratch/requirements.txt" ]] || rm -- "$scratch/requirements.txt"
    rmdir -- "$scratch" 2>/dev/null || true
  }
  trap 'cleanup' EXIT
  git worktree add --detach "$scratch/source" "$revision"
  (
    cd -- "$scratch/source"
    uv lock --check
    uv sync --frozen --group desktop
    uv run ruff check . && uv run pyright && uv run pytest || exit 1
    for target_arch in "${target_arches[@]}"; do
      ./packaging/build_macos.sh --arch "$target_arch" --auto-sign --require-signed --notarize-profile "$profile"
      mv -- "dist/REALM-Engine-$version-macos-$target_arch.dmg" "$output/REALM-Engine-$version-macos-$target_arch.dmg"
    done
    uv export --frozen --no-dev --group desktop --no-hashes --no-emit-project -o "$scratch/requirements.txt"
  )
  cd -- "$output"
  uvx --from 'cyclonedx-bom==9.0.0' cyclonedx-py requirements "$scratch/requirements.txt" --of JSON -o "$sbom"
  for target_arch in "${target_arches[@]}"; do
    if [[ "$target_arch" == "intel" && "$(uname -m)" == "arm64" ]]; then
      UV_PROJECT_ENVIRONMENT="$scratch/source/build/venv-x86_64" uv run --project "$scratch/source" --python cpython-3.12-macos-x86_64-none --frozen python "$scratch/source/packaging/stage_browser_runtime.py" --sbom "$sbom"
    else
      uv run --project "$scratch/source" --frozen python "$scratch/source/packaging/stage_browser_runtime.py" --sbom "$sbom"
    fi
  done
  write_receipt > RELEASE-CANDIDATE.txt
  shasum -a 256 "${dmgs[@]}" "$sbom" RELEASE-CANDIDATE.txt > SHA256SUMS.txt
  verify_assets
  trap - EXIT
  cleanup
  printf '%s\n' "Prepared $output" 'Install and manually test the disk image(s) before approving the tag.'
  exit 0
fi

output="$(CDPATH='' cd -- "$2" && pwd -P)" || die 'The candidate directory does not exist.'
manifest="$(cd -- "$output" && verify_assets >/dev/null && shasum -a 256 SHA256SUMS.txt | cut -d ' ' -f 1)"
[[ -t 0 ]] || die 'Tagging requires an interactive terminal and explicit release approval.'
printf '%s\n' "Candidate manifest SHA-256: $manifest" "After testing the installer for $revision, type 'release $tag $manifest' to approve the local tag."
IFS= read -r approval
[[ "$approval" == "release $tag $manifest" ]] || die 'Release approval did not match.'
[[ "$(git rev-parse --verify HEAD)" == "$revision" ]] || die 'The checkout revision changed during approval.'
tag_available
current_manifest="$(cd -- "$output" && verify_assets >/dev/null && shasum -a 256 SHA256SUMS.txt | cut -d ' ' -f 1)"
[[ "$current_manifest" == "$manifest" ]] || die 'The candidate manifest changed during approval.'
git tag -a "$tag" "$revision" -m "REALM Engine $tag" -m "Candidate manifest SHA-256: $manifest"
printf '%s\n' "Created local tag $tag at $revision. Follow packaging/RELEASING.md to publish after approval."
