# change-device-name.ps1 - Computer name modification script
# Requires administrative privileges
# Note: Full effect requires system restart
#
# Usage: .\change-device-name.ps1 -NewName "COMPUTER-NAME" [-OutputFile "result.json"]

param(
    [Parameter(Mandatory=$true)]
    [ValidateLength(1, 15)]
    [ValidatePattern('^[a-zA-Z0-9\-]+$')]
    [string]$NewName,

    [string]$OutputFile
)

$ErrorActionPreference = "Stop"

function Write-Result {
    param(
        [bool]$Success,
        [string]$OriginalName = "",
        [string]$NewName = "",
        [bool]$RestartRequired = $false,
        [string]$Error = ""
    )

    $result = @{
        success = $Success
        original_name = $OriginalName
        new_name = $NewName
        restart_required = $RestartRequired
        timestamp = [int][double]::Parse((Get-Date -UFormat %s))
    }

    if ($Error) {
        $result.error = $Error
    }

    $json = $result | ConvertTo-Json -Compress

    if ($OutputFile) {
        $json | Out-File -FilePath $OutputFile -Encoding UTF8
    }

    return $json
}

try {
    # Check for admin privileges
    $isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

    if (-not $isAdmin) {
        Write-Result -Success $false -Error "Administrator privileges required"
        exit 1
    }

    # Get current computer name
    $originalName = $env:COMPUTERNAME

    # Change the computer name
    Write-Host "Changing computer name from '$originalName' to '$NewName'..."

    # Use Rename-Computer cmdlet (requires restart for full effect)
    Rename-Computer -NewName $NewName -Force -ErrorAction Stop

    # Also update environment variable for immediate effect in some contexts
    [System.Environment]::SetEnvironmentVariable("COMPUTERNAME", $NewName, "Machine")

    # Output result
    $json = Write-Result -Success $true -OriginalName $originalName -NewName $NewName -RestartRequired $true
    Write-Host $json

} catch {
    $json = Write-Result -Success $false -Error $_.Exception.Message
    Write-Host $json
    exit 1
}
