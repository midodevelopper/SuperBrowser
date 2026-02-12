# get-adapter-info.ps1 - Get network adapter information
#
# Usage: .\get-adapter-info.ps1 [-OutputFile "result.json"]

param(
    [string]$OutputFile
)

$ErrorActionPreference = "Stop"

function Write-Result {
    param(
        [bool]$Success,
        [array]$Adapters = @(),
        [string]$Error = ""
    )

    $result = @{
        success = $Success
        adapters = $Adapters
        timestamp = [int][double]::Parse((Get-Date -UFormat %s))
    }

    if ($Error) {
        $result.error = $Error
    }

    $json = $result | ConvertTo-Json -Depth 3 -Compress

    if ($OutputFile) {
        $json | Out-File -FilePath $OutputFile -Encoding UTF8
    }

    return $json
}

try {
    # Get all network adapters
    $adapters = Get-NetAdapter | ForEach-Object {
        $adapter = $_

        # Get IP configuration
        $ipConfig = Get-NetIPAddress -InterfaceIndex $adapter.InterfaceIndex -ErrorAction SilentlyContinue |
            Where-Object { $_.AddressFamily -eq 'IPv4' } |
            Select-Object -First 1

        @{
            name = $adapter.Name
            description = $adapter.InterfaceDescription
            mac_address = $adapter.MacAddress
            status = $adapter.Status
            link_speed = $adapter.LinkSpeed
            media_type = $adapter.MediaType
            interface_index = $adapter.InterfaceIndex
            interface_guid = $adapter.InterfaceGuid
            ip_address = if ($ipConfig) { $ipConfig.IPAddress } else { $null }
            is_physical = $adapter.HardwareInterface
        }
    }

    # Output result
    $json = Write-Result -Success $true -Adapters $adapters
    Write-Host $json

} catch {
    $json = Write-Result -Success $false -Error $_.Exception.Message
    Write-Host $json
    exit 1
}
