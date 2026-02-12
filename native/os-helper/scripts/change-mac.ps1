# change-mac.ps1 - MAC address modification script
# Requires administrative privileges
#
# Usage: .\change-mac.ps1 -AdapterName "Ethernet" -NewMAC "AA:BB:CC:DD:EE:FF" [-OutputFile "result.json"]

param(
    [Parameter(Mandatory=$true)]
    [string]$AdapterName,

    [Parameter(Mandatory=$true)]
    [ValidatePattern('^([0-9A-Fa-f]{2}[:-]){5}([0-9A-Fa-f]{2})$')]
    [string]$NewMAC,

    [string]$OutputFile
)

$ErrorActionPreference = "Stop"

function Write-Result {
    param(
        [bool]$Success,
        [string]$OriginalMAC = "",
        [string]$NewMAC = "",
        [string]$Error = ""
    )

    $result = @{
        success = $Success
        original_mac = $OriginalMAC
        new_mac = $NewMAC
        adapter_name = $AdapterName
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

    # Get the network adapter
    $adapter = Get-NetAdapter -Name $AdapterName -ErrorAction SilentlyContinue

    if (-not $adapter) {
        Write-Result -Success $false -Error "Network adapter '$AdapterName' not found"
        exit 1
    }

    # Get current MAC address
    $originalMAC = $adapter.MacAddress

    # Normalize MAC address format (remove colons/dashes)
    $normalizedMAC = $NewMAC -replace '[:-]', ''

    # Format for registry (with dashes)
    $registryMAC = ($normalizedMAC -replace '(.{2})', '$1-').TrimEnd('-')

    # Get adapter interface index
    $interfaceIndex = $adapter.InterfaceIndex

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
        Write-Result -Success $false -Error "Could not find registry key for adapter"
        exit 1
    }

    # Disable the adapter
    Write-Host "Disabling adapter $AdapterName..."
    Disable-NetAdapter -Name $AdapterName -Confirm:$false
    Start-Sleep -Seconds 2

    # Set the new MAC address in registry
    Write-Host "Setting MAC address to $registryMAC..."
    Set-ItemProperty -Path $adapterKey -Name "NetworkAddress" -Value $normalizedMAC -Force

    # Enable the adapter
    Write-Host "Enabling adapter $AdapterName..."
    Enable-NetAdapter -Name $AdapterName -Confirm:$false
    Start-Sleep -Seconds 3

    # Verify the change
    $updatedAdapter = Get-NetAdapter -Name $AdapterName
    $currentMAC = $updatedAdapter.MacAddress

    # Output result
    $json = Write-Result -Success $true -OriginalMAC $originalMAC -NewMAC $currentMAC
    Write-Host $json

} catch {
    $json = Write-Result -Success $false -Error $_.Exception.Message
    Write-Host $json
    exit 1
}
