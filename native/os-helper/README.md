# OSHelper - Windows System Helper

OS-level system modifications helper for Super Browser.

## Overview

OSHelper provides controlled OS-level changes for anti-detection:

- **MAC Address Spoofing**: Temporary MAC changes for network adapters
- **Device Name Spoofing**: Temporary device/computer name changes
- **Firewall Rules**: Opt-in port management for NativeShim

## Architecture

OSHelper is implemented as:
1. PowerShell scripts for system operations
2. Compiled executable wrapper for secure invocation
3. Rollback tracking for automatic cleanup

```
┌─────────────────────────────────────────────────────┐
│                     OSHelper                         │
├─────────────────────────────────────────────────────┤
│                                                     │
│  ┌───────────────┐  ┌───────────────┐              │
│  │  PowerShell   │  │   Rollback    │              │
│  │   Scripts     │  │   Tracker     │              │
│  └───────────────┘  └───────────────┘              │
│                                                     │
│  ┌─────────────────────────────────────────────┐   │
│  │              Executable Wrapper              │   │
│  │         (os-helper.exe)                      │   │
│  └─────────────────────────────────────────────┘   │
│                                                     │
└─────────────────────────────────────────────────────┘
```

## Operations

### MAC Address Change

```powershell
# Apply MAC change (internal script)
.\scripts\Set-MACAddress.ps1 -AdapterName "Ethernet" -NewMAC "00-11-22-33-44-55"

# Rollback
.\scripts\Restore-MACAddress.ps1 -AdapterName "Ethernet"
```

### Device Name Change

```powershell
# Apply device name change (internal script)
.\scripts\Set-DeviceName.ps1 -NewName "DESKTOP-RANDOM"

# Rollback
.\scripts\Restore-DeviceName.ps1
```

### Firewall Rules (Opt-in only)

```powershell
# Apply firewall rules (requires --apply-firewall flag)
.\scripts\Set-FirewallRules.ps1 -PortRange "10000-10100"

# Rollback
.\scripts\Remove-FirewallRules.ps1
```

## Safety Features

1. **Original Value Storage**: Always stores original values before changes
2. **Automatic Rollback**: Rolls back on profile stop or failure
3. **Audit Logging**: All operations logged to audit_events
4. **Opt-in Only**: Firewall changes require explicit `--apply-firewall` flag

## Status

**Implementation: M4 milestone**

This is a placeholder. Full implementation will include:
- PowerShell scripts for each operation
- Rollback tracking database integration
- Executable wrapper for secure invocation
- Engine integration via native_client

## Requirements

- Windows Server with Administrator privileges
- PowerShell 5.1+
- Run only on dedicated VM (not personal machines)
