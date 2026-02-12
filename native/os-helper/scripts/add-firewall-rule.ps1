# add-firewall-rule.ps1 - Add firewall rules for port range
# Requires administrative privileges
#
# Usage: .\add-firewall-rule.ps1 -ProfileId "uuid" -PortStart 10001 -PortEnd 10010 [-OutputFile "result.json"]

param(
    [Parameter(Mandatory=$true)]
    [string]$ProfileId,

    [Parameter(Mandatory=$true)]
    [ValidateRange(1024, 65535)]
    [int]$PortStart,

    [Parameter(Mandatory=$true)]
    [ValidateRange(1024, 65535)]
    [int]$PortEnd,

    [string]$OutputFile
)

$ErrorActionPreference = "Stop"

function Write-Result {
    param(
        [bool]$Success,
        [string[]]$RuleNames = @(),
        [string]$Error = ""
    )

    $result = @{
        success = $Success
        profile_id = $ProfileId
        port_start = $PortStart
        port_end = $PortEnd
        rule_names = $RuleNames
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

    # Validate port range
    if ($PortEnd -lt $PortStart) {
        Write-Result -Success $false -Error "PortEnd must be greater than or equal to PortStart"
        exit 1
    }

    $ruleNames = @()
    $portRange = "$PortStart-$PortEnd"

    # Create inbound rule
    $inboundRuleName = "SuperBrowser_In_${ProfileId}"
    Write-Host "Creating inbound firewall rule: $inboundRuleName"

    New-NetFirewallRule `
        -Name $inboundRuleName `
        -DisplayName "Super Browser Inbound - $ProfileId" `
        -Description "Allow inbound traffic for Super Browser profile $ProfileId" `
        -Direction Inbound `
        -Protocol TCP `
        -LocalPort $PortStart-$PortEnd `
        -Action Allow `
        -Profile Any `
        -ErrorAction Stop | Out-Null

    $ruleNames += $inboundRuleName

    # Create outbound rule
    $outboundRuleName = "SuperBrowser_Out_${ProfileId}"
    Write-Host "Creating outbound firewall rule: $outboundRuleName"

    New-NetFirewallRule `
        -Name $outboundRuleName `
        -DisplayName "Super Browser Outbound - $ProfileId" `
        -Description "Allow outbound traffic for Super Browser profile $ProfileId" `
        -Direction Outbound `
        -Protocol TCP `
        -LocalPort $PortStart-$PortEnd `
        -Action Allow `
        -Profile Any `
        -ErrorAction Stop | Out-Null

    $ruleNames += $outboundRuleName

    # Output result
    $json = Write-Result -Success $true -RuleNames $ruleNames
    Write-Host $json

} catch {
    # Clean up any partially created rules
    Get-NetFirewallRule -Name "SuperBrowser_*_${ProfileId}" -ErrorAction SilentlyContinue | Remove-NetFirewallRule -ErrorAction SilentlyContinue

    $json = Write-Result -Success $false -Error $_.Exception.Message
    Write-Host $json
    exit 1
}
