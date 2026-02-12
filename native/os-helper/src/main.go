// OSHelper - Elevated operations wrapper for Super Browser
//
// This executable wraps PowerShell script execution for operations
// that require administrative privileges. It validates script paths,
// captures output, and returns JSON results.
//
// Usage:
//   os-helper.exe <command> [args...]
//
// Commands:
//   mac-change      --adapter <name> --mac <address>
//   device-name     --name <name>
//   firewall-add    --profile-id <id> --port-start <port> --port-end <port>
//   firewall-remove --profile-id <id>
//   rollback        --action-id <id> --type <type> --original <value> [--adapter <name>]
//   adapters        (list network adapters)
//   status          (check OS helper status)

package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"time"
)

// Result represents the JSON output structure
type Result struct {
	Success   bool        `json:"success"`
	Command   string      `json:"command"`
	Output    interface{} `json:"output,omitempty"`
	Error     string      `json:"error,omitempty"`
	Timestamp int64       `json:"timestamp"`
}

// StatusResult for status command
type StatusResult struct {
	Available        bool   `json:"available"`
	RequiresElevation bool   `json:"requires_elevation"`
	Platform         string `json:"platform"`
	ScriptsPath      string `json:"scripts_path"`
}

func main() {
	if len(os.Args) < 2 {
		printUsage()
		os.Exit(1)
	}

	command := os.Args[1]
	args := os.Args[2:]

	var result Result
	result.Command = command
	result.Timestamp = time.Now().Unix()

	switch command {
	case "status":
		result = handleStatus()
	case "mac-change":
		result = handleMACChange(args)
	case "device-name":
		result = handleDeviceName(args)
	case "firewall-add":
		result = handleFirewallAdd(args)
	case "firewall-remove":
		result = handleFirewallRemove(args)
	case "rollback":
		result = handleRollback(args)
	case "adapters":
		result = handleAdapters()
	case "help", "-h", "--help":
		printUsage()
		os.Exit(0)
	default:
		result.Success = false
		result.Error = fmt.Sprintf("Unknown command: %s", command)
	}

	outputJSON(result)

	if !result.Success {
		os.Exit(1)
	}
}

func printUsage() {
	fmt.Println(`OSHelper - Elevated operations wrapper for Super Browser

Usage:
  os-helper.exe <command> [args...]

Commands:
  status                                           Check OS helper status
  adapters                                         List network adapters
  mac-change --adapter <name> --mac <address>      Change MAC address
  device-name --name <name>                        Change device name
  firewall-add --profile-id <id> --port-start <p>  Add firewall rules
               --port-end <p>
  firewall-remove --profile-id <id>                Remove firewall rules
  rollback --action-id <id> --type <type>          Rollback an action
           --original <value> [--adapter <name>]

Examples:
  os-helper.exe status
  os-helper.exe adapters
  os-helper.exe mac-change --adapter "Ethernet" --mac "AA:BB:CC:DD:EE:FF"
  os-helper.exe firewall-add --profile-id "uuid" --port-start 10001 --port-end 10010
`)
}

func outputJSON(result Result) {
	output, _ := json.MarshalIndent(result, "", "  ")
	fmt.Println(string(output))
}

func getScriptsPath() string {
	// Get the directory of the executable
	exePath, err := os.Executable()
	if err != nil {
		return ""
	}

	exeDir := filepath.Dir(exePath)

	// Try scripts subdirectory first
	scriptsPath := filepath.Join(exeDir, "scripts")
	if _, err := os.Stat(scriptsPath); err == nil {
		return scriptsPath
	}

	// Try parent directory's scripts
	scriptsPath = filepath.Join(filepath.Dir(exeDir), "scripts")
	if _, err := os.Stat(scriptsPath); err == nil {
		return scriptsPath
	}

	// Development path
	scriptsPath = filepath.Join(exeDir, "..", "os-helper", "scripts")
	if _, err := os.Stat(scriptsPath); err == nil {
		return scriptsPath
	}

	return ""
}

func runPowerShell(scriptName string, params map[string]string) (string, error) {
	if runtime.GOOS != "windows" {
		return "", fmt.Errorf("PowerShell scripts only run on Windows")
	}

	scriptsPath := getScriptsPath()
	if scriptsPath == "" {
		return "", fmt.Errorf("scripts directory not found")
	}

	scriptPath := filepath.Join(scriptsPath, scriptName)

	// Validate script exists
	if _, err := os.Stat(scriptPath); os.IsNotExist(err) {
		return "", fmt.Errorf("script not found: %s", scriptName)
	}

	// Validate script path to prevent injection
	absPath, err := filepath.Abs(scriptPath)
	if err != nil {
		return "", fmt.Errorf("invalid script path")
	}

	absScriptsPath, _ := filepath.Abs(scriptsPath)
	if !strings.HasPrefix(absPath, absScriptsPath) {
		return "", fmt.Errorf("script path outside allowed directory")
	}

	// Build PowerShell arguments
	psArgs := []string{
		"-NoProfile",
		"-NonInteractive",
		"-ExecutionPolicy", "Bypass",
		"-File", absPath,
	}

	for key, value := range params {
		psArgs = append(psArgs, fmt.Sprintf("-%s", key), value)
	}

	cmd := exec.Command("powershell.exe", psArgs...)
	output, err := cmd.CombinedOutput()

	return string(output), err
}

func handleStatus() Result {
	result := Result{
		Command:   "status",
		Timestamp: time.Now().Unix(),
	}

	status := StatusResult{
		Platform:          runtime.GOOS,
		RequiresElevation: true,
	}

	if runtime.GOOS == "windows" {
		scriptsPath := getScriptsPath()
		status.ScriptsPath = scriptsPath
		status.Available = scriptsPath != ""
	} else {
		status.Available = false
	}

	result.Success = true
	result.Output = status

	return result
}

func handleAdapters() Result {
	result := Result{
		Command:   "adapters",
		Timestamp: time.Now().Unix(),
	}

	output, err := runPowerShell("get-adapter-info.ps1", map[string]string{})
	if err != nil {
		result.Success = false
		result.Error = fmt.Sprintf("Script execution failed: %v\nOutput: %s", err, output)
		return result
	}

	// Parse JSON output from PowerShell
	var psResult map[string]interface{}
	if err := json.Unmarshal([]byte(output), &psResult); err != nil {
		// Return raw output if not JSON
		result.Success = true
		result.Output = output
	} else {
		result.Success = psResult["success"].(bool)
		result.Output = psResult
	}

	return result
}

func handleMACChange(args []string) Result {
	result := Result{
		Command:   "mac-change",
		Timestamp: time.Now().Unix(),
	}

	fs := flag.NewFlagSet("mac-change", flag.ContinueOnError)
	adapter := fs.String("adapter", "", "Network adapter name")
	mac := fs.String("mac", "", "New MAC address")

	if err := fs.Parse(args); err != nil {
		result.Success = false
		result.Error = err.Error()
		return result
	}

	if *adapter == "" || *mac == "" {
		result.Success = false
		result.Error = "Both --adapter and --mac are required"
		return result
	}

	output, err := runPowerShell("change-mac.ps1", map[string]string{
		"AdapterName": *adapter,
		"NewMAC":      *mac,
	})

	if err != nil {
		result.Success = false
		result.Error = fmt.Sprintf("Script execution failed: %v\nOutput: %s", err, output)
		return result
	}

	// Parse JSON output
	var psResult map[string]interface{}
	if err := json.Unmarshal([]byte(output), &psResult); err != nil {
		result.Success = true
		result.Output = output
	} else {
		result.Success = psResult["success"].(bool)
		result.Output = psResult
	}

	return result
}

func handleDeviceName(args []string) Result {
	result := Result{
		Command:   "device-name",
		Timestamp: time.Now().Unix(),
	}

	fs := flag.NewFlagSet("device-name", flag.ContinueOnError)
	name := fs.String("name", "", "New device name")

	if err := fs.Parse(args); err != nil {
		result.Success = false
		result.Error = err.Error()
		return result
	}

	if *name == "" {
		result.Success = false
		result.Error = "--name is required"
		return result
	}

	output, err := runPowerShell("change-device-name.ps1", map[string]string{
		"NewName": *name,
	})

	if err != nil {
		result.Success = false
		result.Error = fmt.Sprintf("Script execution failed: %v\nOutput: %s", err, output)
		return result
	}

	// Parse JSON output
	var psResult map[string]interface{}
	if err := json.Unmarshal([]byte(output), &psResult); err != nil {
		result.Success = true
		result.Output = output
	} else {
		result.Success = psResult["success"].(bool)
		result.Output = psResult
	}

	return result
}

func handleFirewallAdd(args []string) Result {
	result := Result{
		Command:   "firewall-add",
		Timestamp: time.Now().Unix(),
	}

	fs := flag.NewFlagSet("firewall-add", flag.ContinueOnError)
	profileID := fs.String("profile-id", "", "Profile ID")
	portStart := fs.Int("port-start", 0, "Start port")
	portEnd := fs.Int("port-end", 0, "End port")

	if err := fs.Parse(args); err != nil {
		result.Success = false
		result.Error = err.Error()
		return result
	}

	if *profileID == "" || *portStart == 0 || *portEnd == 0 {
		result.Success = false
		result.Error = "--profile-id, --port-start, and --port-end are required"
		return result
	}

	output, err := runPowerShell("add-firewall-rule.ps1", map[string]string{
		"ProfileId": *profileID,
		"PortStart": fmt.Sprintf("%d", *portStart),
		"PortEnd":   fmt.Sprintf("%d", *portEnd),
	})

	if err != nil {
		result.Success = false
		result.Error = fmt.Sprintf("Script execution failed: %v\nOutput: %s", err, output)
		return result
	}

	// Parse JSON output
	var psResult map[string]interface{}
	if err := json.Unmarshal([]byte(output), &psResult); err != nil {
		result.Success = true
		result.Output = output
	} else {
		result.Success = psResult["success"].(bool)
		result.Output = psResult
	}

	return result
}

func handleFirewallRemove(args []string) Result {
	result := Result{
		Command:   "firewall-remove",
		Timestamp: time.Now().Unix(),
	}

	fs := flag.NewFlagSet("firewall-remove", flag.ContinueOnError)
	profileID := fs.String("profile-id", "", "Profile ID")

	if err := fs.Parse(args); err != nil {
		result.Success = false
		result.Error = err.Error()
		return result
	}

	if *profileID == "" {
		result.Success = false
		result.Error = "--profile-id is required"
		return result
	}

	output, err := runPowerShell("remove-firewall-rule.ps1", map[string]string{
		"ProfileId": *profileID,
	})

	if err != nil {
		result.Success = false
		result.Error = fmt.Sprintf("Script execution failed: %v\nOutput: %s", err, output)
		return result
	}

	// Parse JSON output
	var psResult map[string]interface{}
	if err := json.Unmarshal([]byte(output), &psResult); err != nil {
		result.Success = true
		result.Output = output
	} else {
		result.Success = psResult["success"].(bool)
		result.Output = psResult
	}

	return result
}

func handleRollback(args []string) Result {
	result := Result{
		Command:   "rollback",
		Timestamp: time.Now().Unix(),
	}

	fs := flag.NewFlagSet("rollback", flag.ContinueOnError)
	actionID := fs.String("action-id", "", "Action ID")
	actionType := fs.String("type", "", "Action type (mac_change, device_name, firewall_rule)")
	originalValue := fs.String("original", "", "Original value")
	adapter := fs.String("adapter", "", "Adapter name (for mac_change)")

	if err := fs.Parse(args); err != nil {
		result.Success = false
		result.Error = err.Error()
		return result
	}

	if *actionID == "" || *actionType == "" || *originalValue == "" {
		result.Success = false
		result.Error = "--action-id, --type, and --original are required"
		return result
	}

	params := map[string]string{
		"ActionId":      *actionID,
		"ActionType":    *actionType,
		"OriginalValue": *originalValue,
	}

	if *adapter != "" {
		params["AdapterName"] = *adapter
	}

	output, err := runPowerShell("rollback.ps1", params)

	if err != nil {
		result.Success = false
		result.Error = fmt.Sprintf("Script execution failed: %v\nOutput: %s", err, output)
		return result
	}

	// Parse JSON output
	var psResult map[string]interface{}
	if err := json.Unmarshal([]byte(output), &psResult); err != nil {
		result.Success = true
		result.Output = output
	} else {
		result.Success = psResult["success"].(bool)
		result.Output = psResult
	}

	return result
}
