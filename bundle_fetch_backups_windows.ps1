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

$script:FetchFailed = 0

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
        return $true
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
            Write-Host "❌ Download failed — got HTML instead of file. Removing invalid file." -ForegroundColor Red
            Remove-Item -Force -LiteralPath $OutputPath -ErrorAction SilentlyContinue
            $script:FetchFailed = 1
            return $false
        }

        Write-Host "✔ Downloaded $OutputPath"
        return $true
    } catch {
        Write-Host "❌ Download failed: $_" -ForegroundColor Red
        $script:FetchFailed = 1
        return $false
    } finally {
        Remove-Item -Force -ErrorAction SilentlyContinue $tmpPage.FullName,$tmpCookie.FullName
    }
}

# n8n backup -> bundle\n8n-data.tar.gz (Drive id 15jpeU... = n8n-data.tar.gz)
Download-FromGDrive -FileId "15jpeU-q4TmAT6QJkGxd75uNrp9vktkim" -OutputPath (Join-Path $bundleDir "n8n-data.tar.gz") | Out-Null

# OpenSearch backup -> bundle\opensearch-data.tar.gz (Drive id 1VVVi7... = opensearch-data.tar.gz)
Download-FromGDrive -FileId "1VVVi7rvpqzDWAkHmybXmMJM2lRjhlaJd" -OutputPath (Join-Path $bundleDir "opensearch-data.tar.gz") | Out-Null

if ($script:FetchFailed -ne 0) {
    Write-Host ""
    Write-Host "⚠ Some downloads failed. Opening Google Drive so you can download manually." -ForegroundColor Yellow
    $n8nDriveUrl    = "https://drive.google.com/file/d/15jpeU-q4TmAT6QJkGxd75uNrp9vktkim/view"
    $opensearchUrl  = "https://drive.google.com/file/d/1VVVi7rvpqzDWAkHmybXmMJM2lRjhlaJd/view"
    try {
        Start-Process $n8nDriveUrl
        Start-Sleep -Seconds 1
        Start-Process $opensearchUrl
    } catch { Write-Host "  (Could not open browser: $_)" }
    Write-Host ""
    Write-Host "Manual steps:"
    Write-Host "  1. In the opened Drive tabs, download n8n-data.tar.gz and opensearch-data.tar.gz."
    Write-Host "  2. Place both files inside the 'bundle' folder: $bundleDir"
    Write-Host "  3. Re-run bundle_data_setup_windows.ps1 to continue with restore and container startup."
    Write-Host ""
} else {
    Write-Host "✅ All bundle files ready."
}
exit 0

