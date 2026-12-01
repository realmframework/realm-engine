function Get-ReleaseSignTool {
    param([string]$Path, [string]$Thumbprint)

    # Inno passes the local executable through its sign command parser.
    if ($Path -notmatch '^[A-Za-z]:\\[A-Za-z0-9_(). \\-]+\\signtool\.exe$' -or $Path -match '(^|\\)\.\.(\\|$)') {
        throw 'Use an absolute local Windows SDK path to signtool.exe.'
    }
    $tool = Get-Item -LiteralPath $Path
    $signature = Get-AuthenticodeSignature -LiteralPath $tool.FullName
    if ($signature.Status -ne 'Valid' -or
        $signature.SignerCertificate.GetNameInfo('SimpleName', $false) -notin @('Microsoft Corporation', 'Microsoft Windows')) {
        throw 'SignTool must have a valid Microsoft Authenticode signature.'
    }
    $certificate = Get-Item -LiteralPath "Cert:\CurrentUser\My\$Thumbprint" -ErrorAction SilentlyContinue
    if (!$certificate -or !$certificate.HasPrivateKey) {
        throw 'The selected code-signing certificate and its private key must be available in the current user certificate store.'
    }
    return $tool.FullName
}

function Assert-ReleaseSignature {
    param([string]$File, [string]$Thumbprint)

    $signature = Get-AuthenticodeSignature -LiteralPath $File
    if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Thumbprint -ne $Thumbprint -or !$signature.TimeStamperCertificate) {
        throw "Expected a trusted, timestamped Authenticode signature from the selected certificate on $File"
    }
}

function Invoke-ReleaseSignTool {
    param([string]$Tool, [string]$Thumbprint, [string]$File)

    & $Tool sign /sha1 $Thumbprint /fd SHA256 /tr https://timestamp.digicert.com /td SHA256 $File | Out-Host
    if ($LASTEXITCODE -ne 0) { throw "Windows signing failed or reported warnings for $File" }
    Assert-ReleaseSignature -File $File -Thumbprint $Thumbprint
}
