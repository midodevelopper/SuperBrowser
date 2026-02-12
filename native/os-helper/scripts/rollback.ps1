# rollback.ps1 - Generic rollback script
# Requires administrative privileges
#
# Usage: .\rollback.ps1 -ActionId "uuid" -ActionType "mac_change|device_name|firewall_rule" -OriginalValue "value" [-OutputFile "result.json"]

param(
    [Parameter(Mandatory=$true)]
    [string]$ActionId,

    [Parameter(Mandatory=$true)]
    [ValidateSet("mac_change", "device_name", "firewall_rule")]
    [string]$ActionType,

    [Parameter(Mandatory=$true)]
    [string]$OriginalValue,

    [string]$AdapterName,  # Required for mac_change

    [string]$OutputFile
)

$ErrorActionPreference = "Stop"

function Write-Result {
    param(
        [bool]$Success,
        [string]$ActionId,
        [string]$ActionType,
        [string]$Error = ""
    )

    $result = @{
        success = $Success
        action_id = $ActionId
        action_type = $ActionType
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
        Write-Result -Success $false -ActionId $ActionId -ActionType $ActionType -Error "Administrator privileges required"
        exit 1
    }

    switch ($ActionType) {
        "mac_change" {
            if (-not $AdapterName) {
                Write-Result -Success $false -ActionId $ActionId -ActionType $ActionType -Error "AdapterName required for mac_change rollback"
                exit 1
            }

            Write-Host "Rolling back MAC address change on adapter $AdapterName..."

            # Get the network adapter
            $adapter = Get-NetAdapter -Name $AdapterName -ErrorAction Stop

            # Find the registry key for this adapter
            $regPath = "HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e972-e325-11ce-bfc1-08002be10318}"
            $adapterKey = $null

            Get-ChildItem $regPath | ForEach-Object {
                $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
                if ($props.NetCfgInstanceId -eq $adapter.InterfaceGuid) {
                    $adapterKey = $_.PSPath
                }
            }

            if (-not $adapterKey) {
                throw "Could not find registry key for adapter"
            }

            # Disable the adapter
            Disable-NetAdapter -Name $AdapterName -Confirm:$false
            Start-Sleep -Seconds 2

            # Remove the NetworkAddress registry value to restore original MAC
            Remove-ItemProperty -Path $adapterKey -Name "NetworkAddress" -ErrorAction SilentlyContinue

            # Enable the adapter
            Enable-NetAdapter -Name $AdapterName -Confirm:$false
            Start-Sleep -Seconds 3

            Write-Host "MAC address rollback complete"
        }

        "device_name" {
            Write-Host "Rolling back device name to $OriginalValue..."

            Rename-Computer -NewName $OriginalValue -Force -ErrorAction Stop

            Write-Host "Device name rollback complete (restart required for full effect)"
        }

        "firewall_rule" {
            # OriginalValue contains comma-separated rule names
            $ruleNames = $OriginalValue -split ','

            Write-Host "Rolling back firewall rules..."

            foreach ($ruleName in $ruleNames) {
                $ruleName = $ruleName.Trim()
                if ($ruleName) {
                    Write-Host "Removing rule: $ruleName"
                    Remove-NetFirewallRule -Name $ruleName -ErrorAction SilentlyContinue
                }
            }

            Write-Host "Firewall rules rollback complete"
        }
    }

    # Output result
    $json = Write-Result -Success $true -ActionId $ActionId -ActionType $ActionType
    Write-Host $json

} catch {
    $json = Write-Result -Success $false -ActionId $ActionId -ActionType $ActionType -Error $_.Exception.Message
    Write-Host $json
    exit 1
}
