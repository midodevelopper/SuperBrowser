# remove-firewall-rule.ps1 - Remove firewall rules for a profile
# Requires administrative privileges
#
# Usage: .\remove-firewall-rule.ps1 -ProfileId "uuid" [-OutputFile "result.json"]

param(
    [Parameter(Mandatory=$true)]
    [string]$ProfileId,

    [string]$OutputFile
)

$ErrorActionPreference = "Stop"

function Write-Result {
    param(
        [bool]$Success,
        [int]$RulesRemoved = 0,
        [string]$Error = ""
    )

    $result = @{
        success = $Success
        profile_id = $ProfileId
        rules_removed = $RulesRemoved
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

    # Find and remove rules matching the profile ID
    $rules = Get-NetFirewallRule -Name "SuperBrowser_*_${ProfileId}" -ErrorAction SilentlyContinue

    $removedCount = 0

    if ($rules) {
        $rules | ForEach-Object {
            Write-Host "Removing firewall rule: $($_.Name)"
            $_ | Remove-NetFirewallRule -ErrorAction Stop
            $removedCount++
        }
    }

    # Output result
    $json = Write-Result -Success $true -RulesRemoved $removedCount
    Write-Host $json

} catch {
    $json = Write-Result -Success $false -Error $_.Exception.Message
    Write-Host $json
    exit 1
}
