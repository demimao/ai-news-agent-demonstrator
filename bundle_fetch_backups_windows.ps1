<#
    Fetch n8n and OpenSearch backup archives from Google Drive into the local
    bundle directory (Windows / PowerShell version).

    Intended usage:
        cd $Env:USERPROFILE\SWP-News-Summary\n8n
        .\bundle_fetch_backups_windows.ps1

    Output filenames are aligned with bundle_data_setup_windows.ps1:
        - bundle\n8n-data.tar.gz
        - bundle\opensearch-data.tar.gz
#>

param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$bundleDir = Join-Path $PSScriptRoot "bundle"
if (-not (Test-Path $bundleDir)) {
    New-Item -ItemType Directory -Force -Path $bundleDir *>$null
}

function Download-FromGDrive {
    param(
        [Parameter(Mandatory=$true)][string] $FileId,
        [Parameter(Mandatory=$true)][string] $OutputPath
    )

    if (Test-Path $OutputPath) {
        Write-Host "✔ $OutputPath already exists — skipping download"
        return
    }

    Write-Host "⬇ Downloading $OutputPath from Google Drive..."

    $tmpPage   = New-TemporaryFile
    $tmpCookie = New-TemporaryFile

    try {
        # First request
        & curl.exe -s -L -c $tmpCookie.FullName `
            "https://drive.google.com/uc?export=download&id=$FileId" `
            -o $tmpPage.FullName

        $content = Get-Content -Raw -LiteralPath $tmpPage.FullName
        $confirm = ($content -match "confirm=([^&\"]+)" | Out-Null; $Matches[1])

        if ($confirm) {
            & curl.exe -L -b $tmpCookie.FullName `
                "https://drive.google.com/uc?export=download&confirm=$confirm&id=$FileId" `
                -o $OutputPath
        } else {
            # No confirm token -> file likely already downloaded
            Move-Item -LiteralPath $tmpPage.FullName -Destination $OutputPath
        }

        # Basic HTML check
        $outHead = Get-Content -LiteralPath $OutputPath -TotalCount 5 -ErrorAction SilentlyContinue
        if ($outHead -and ($outHead -join "`n") -like "*<html*") {
            Write-Host "❌ Download failed — got HTML instead of file." -ForegroundColor Red
            throw "Google Drive returned HTML page instead of archive."
        }

        Write-Host "✔ Downloaded $OutputPath"
    } finally {
        Remove-Item -Force -ErrorAction SilentlyContinue $tmpPage.FullName,$tmpCookie.FullName
    }
}

# n8n backup -> bundle\n8n-data.tar.gz
$n8nOut = Join-Path $bundleDir "n8n-data.tar.gz"
Download-FromGDrive -FileId "1VVVi7rvpqzDWAkHmybXmMJM2lRjhlaJd" -OutputPath $n8nOut

# OpenSearch backup -> bundle\opensearch-data.tar.gz
$osOut = Join-Path $bundleDir "opensearch-data.tar.gz"
Download-FromGDrive -FileId "15jpeU-q4TmAT6QJkGxd75uNrp9vktkim" -OutputPath $osOut

Write-Host "✅ All bundle files ready."

