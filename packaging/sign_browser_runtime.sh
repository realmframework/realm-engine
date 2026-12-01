#!/usr/bin/env bash
set -euo pipefail

runtime="$1"
identity="$2"
entitlements="$3"

find "$runtime" -type f \( -name '*.dylib' -o -perm +111 \) -print0 |
  while IFS= read -r -d '' item; do
    if file "$item" | grep -q 'Mach-O'; then
      codesign --force --options runtime --timestamp --sign "$identity" "$item"
    fi
  done

find "$runtime" -depth -type d \( -name '*.app' -o -name '*.framework' \) -print0 |
  while IFS= read -r -d '' bundle; do
    case "$bundle" in
      *.app) codesign --force --options runtime --timestamp --sign "$identity" --entitlements "$entitlements" "$bundle" ;;
      *.framework) codesign --force --options runtime --timestamp --sign "$identity" "$bundle" ;;
    esac
  done

codesign --verify --deep --strict "$runtime"
