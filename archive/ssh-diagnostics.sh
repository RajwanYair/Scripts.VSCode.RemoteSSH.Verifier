#!/bin/bash

# SSH Connection Diagnostics Script for Linux/macOS
# Usage: ./ssh-diagnostics.sh <remote_host> [user]

set -e

REMOTE_HOST="${1:-SC8}"
REMOTE_USER="$2"
VERBOSE="${VERBOSE:-false}"

if [ "$REMOTE_USER" ]; then
    CONNECT_TARGET="$REMOTE_USER@$REMOTE_HOST"
else
    CONNECT_TARGET="$REMOTE_HOST"
fi

echo "=== SSH Connection Diagnostics Script ==="
echo "Target Host: $REMOTE_HOST"
echo "Connect Target: $CONNECT_TARGET"
echo "Timestamp: $(date)"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
GRAY='\033[0;37m'
NC='\033[0m' # No Color

print_success() { echo -e "${GREEN}   ✓ $1${NC}"; }
print_error() { echo -e "${RED}   ✗ $1${NC}"; }
print_warning() { echo -e "${YELLOW}   ! $1${NC}"; }
print_info() { echo -e "${GRAY}   $1${NC}"; }

# Test 1: Check SSH Client
echo -e "${CYAN}1. Testing SSH Client Installation...${NC}"
if command -v ssh >/dev/null 2>&1; then
    SSH_VERSION=$(ssh -V 2>&1)
    print_success "SSH client found: $SSH_VERSION"
    SSH_PATH=$(which ssh)
    print_info "SSH path: $SSH_PATH"
else
    print_error "SSH client not found!"
    echo -e "${YELLOW}   Install openssh-client package${NC}"
    exit 1
fi

# Test 2: Basic SSH Connection
echo -e "\n${CYAN}2. Testing Basic SSH Connection...${NC}"
print_info "Command: ssh $CONNECT_TARGET 'echo SSH_CONNECTION_SUCCESS'"
if ssh -o ConnectTimeout=10 -o BatchMode=yes "$CONNECT_TARGET" 'echo SSH_CONNECTION_SUCCESS' 2>/dev/null | grep -q "SSH_CONNECTION_SUCCESS"; then
    print_success "Basic SSH connection successful"
else
    print_error "SSH connection failed"
    echo -e "${YELLOW}   Trying with verbose output...${NC}"
    ssh -v -o ConnectTimeout=10 "$CONNECT_TARGET" 'echo SSH_CONNECTION_SUCCESS' 2>&1 | head -20
fi

# Test 3: Script Execution Test
echo -e "\n${CYAN}3. Testing Script Execution (VS Code Method)...${NC}"
TEST_SCRIPT='echo "SCRIPT_TEST_SUCCESS"; echo "Platform: $(uname -s)"; echo "Architecture: $(uname -m)"'
print_info "Command: echo \"$TEST_SCRIPT\" | ssh $CONNECT_TARGET sh"

if OUTPUT=$(echo "$TEST_SCRIPT" | ssh -o ConnectTimeout=10 "$CONNECT_TARGET" sh 2>&1); then
    if echo "$OUTPUT" | grep -q "SCRIPT_TEST_SUCCESS"; then
        print_success "Script execution successful"
        print_info "Output: $OUTPUT"
    else
        print_error "Script execution failed"
        print_info "Output: $OUTPUT"
    fi
else
    print_error "Script execution error"
    print_info "Error: $OUTPUT"
fi

# Test 4: Check /tmp Permissions
echo -e "\n${CYAN}4. Testing /tmp Directory Permissions...${NC}"
TMP_TEST='ls -ld /tmp; mount | grep /tmp || echo "No /tmp mount info"; echo "TEST" > /tmp/vscode-test && chmod +x /tmp/vscode-test && echo "Execution test passed" && rm -f /tmp/vscode-test || echo "Execution test failed"'

if OUTPUT=$(ssh -o ConnectTimeout=10 "$CONNECT_TARGET" "$TMP_TEST" 2>&1); then
    print_info "/tmp status:"
    echo -e "${GRAY}$OUTPUT${NC}"
else
    print_error "Error checking /tmp"
    print_info "Error: $OUTPUT"
fi

# Test 5: Shell Configuration Test
echo -e "\n${CYAN}5. Testing Shell Configuration...${NC}"
if OUTPUT=$(ssh -o ConnectTimeout=10 "$CONNECT_TARGET" '/bin/sh -c "echo CLEAN_SHELL_TEST"' 2>&1); then
    if echo "$OUTPUT" | grep -q "CLEAN_SHELL_TEST"; then
        print_success "Clean shell works"
    else
        print_error "Clean shell issues detected"
        print_info "Output: $OUTPUT"
    fi
else
    print_error "Shell test error"
    print_info "Error: $OUTPUT"
fi

# Test 6: SSH Server Status
echo -e "\n${CYAN}6. Testing SSH Server Status...${NC}"
SERVER_CHECK='ps aux | grep sshd | grep -v grep; echo "---"; if command -v systemctl >/dev/null; then systemctl status sshd 2>/dev/null || systemctl status ssh 2>/dev/null; elif command -v service >/dev/null; then service ssh status 2>/dev/null || service sshd status 2>/dev/null; else echo "Cannot check SSH service status"; fi'

if OUTPUT=$(ssh -o ConnectTimeout=10 "$CONNECT_TARGET" "$SERVER_CHECK" 2>&1); then
    print_info "SSH Server Status:"
    echo -e "${GRAY}$OUTPUT${NC}"
else
    print_error "Error checking SSH server"
    print_info "Error: $OUTPUT"
fi

# Test 7: Network Connectivity
echo -e "\n${CYAN}7. Testing Network Connectivity...${NC}"
if command -v nc >/dev/null 2>&1; then
    if nc -z -w5 "$REMOTE_HOST" 22 2>/dev/null; then
        print_success "Port 22 is accessible"
    else
        print_error "Port 22 is not accessible"
    fi
elif command -v telnet >/dev/null 2>&1; then
    if timeout 5 telnet "$REMOTE_HOST" 22 </dev/null 2>&1 | grep -q "Connected"; then
        print_success "Port 22 is accessible"
    else
        print_error "Port 22 is not accessible"
    fi
else
    print_warning "No network testing tools available (nc or telnet)"
fi

# Test 8: SSH Agent
echo -e "\n${CYAN}8. Testing SSH Agent...${NC}"
if ssh-add -l >/dev/null 2>&1; then
    print_success "SSH Agent is running with keys"
    KEYS=$(ssh-add -l 2>/dev/null)
    print_info "Keys: $KEYS"
elif ssh-add -l 2>&1 | grep -q "no identities"; then
    print_warning "SSH Agent running but no keys loaded"
else
    print_error "SSH Agent not accessible"
    print_info "Try: eval \$(ssh-agent -s) && ssh-add"
fi

# Test 9: SSH Config
echo -e "\n${CYAN}9. Checking SSH Configuration...${NC}"
SSH_CONFIG_LOCATIONS=("$HOME/.ssh/config" "/etc/ssh/ssh_config")
for config in "${SSH_CONFIG_LOCATIONS[@]}"; do
    if [ -f "$config" ]; then
        print_success "Found SSH config: $config"
        if grep -q "^Host.*$REMOTE_HOST" "$config" 2>/dev/null; then
            print_success "Host configuration found for $REMOTE_HOST"
            grep -A 10 "^Host.*$REMOTE_HOST" "$config" | head -10
        fi
    fi
done

# Test 10: DNS Resolution
echo -e "\n${CYAN}10. Testing DNS Resolution...${NC}"
if OUTPUT=$(nslookup "$REMOTE_HOST" 2>&1) || OUTPUT=$(dig "$REMOTE_HOST" 2>&1) || OUTPUT=$(host "$REMOTE_HOST" 2>&1); then
    print_success "DNS resolution successful"
    print_info "Result: $(echo "$OUTPUT" | head -3 | tr '\n' ' ')"
else
    print_error "DNS resolution failed"
    print_info "Error: $OUTPUT"
fi

# Summary
echo -e "\n${GREEN}=== SUMMARY AND RECOMMENDATIONS ===${NC}"

echo -e "\n${CYAN}Based on the test results above, try these VS Code settings:${NC}"
echo -e "${YELLOW}1. Set 'remote.SSH.showLoginTerminal': true${NC}"
echo -e "${YELLOW}2. Set 'remote.SSH.useLocalServer': false${NC}"
echo -e "${YELLOW}3. Set 'remote.SSH.useExecServer': false${NC}"
echo -e "${YELLOW}4. Run 'Remote-SSH: Kill VS Code Server on Host' command${NC}"

echo -e "\n${CYAN}If issues persist:${NC}"
echo -e "${YELLOW}- Check firewall settings on both local and remote machines${NC}"
echo -e "${YELLOW}- Verify SSH server configuration (/etc/ssh/sshd_config)${NC}"
echo -e "${YELLOW}- Check for shell startup script issues (.bashrc, .profile)${NC}"
echo -e "${YELLOW}- Try connecting with a different user account${NC}"
echo -e "${YELLOW}- Check VS Code Remote-SSH logs (View > Output > Remote-SSH)${NC}"

echo -e "\n${GREEN}Script completed at $(date)${NC}"