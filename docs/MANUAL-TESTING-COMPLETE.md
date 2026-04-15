# Manual Testing Guide - VSCode SSH Remote Verifier

Complete manual testing procedures for both Python desktop GUI and web-based GUI interfaces.

---

## Table of Contents

- [Prerequisites](#prerequisites)
- [Desktop GUI Testing](#desktop-gui-testing)
- [Web GUI Testing](#web-gui-testing)
- [Configuration Testing](#configuration-testing)
- [Cross-Platform Testing](#cross-platform-testing)
- [Test Results Template](#test-results-template)

---

## Prerequisites

### Required Setup

1. **Python Environment**
   ```bash
   python --version  # Should be 3.8+
   pip install -r requirements.txt
   ```

2. **Test SSH Hosts**
   - At least 2 configured SSH hosts in ~/.ssh/config
   - Valid SSH keys set up
   - At least one host accessible for connection testing

3. **Configuration Files**
   - Default config at `config/default.yaml`
   - Write access to config directory for profile testing

---

## Desktop GUI Testing

### Launch Desktop GUI

```bash
# Method 1: Direct launch
python vscode-ssh-manager

# Method 2: Explicit GUI mode
python vscode-ssh-manager --gui
```

**Expected Result:**
- Window opens with title "VSCode SSH Remote Manager"
- Window size: approximately 1000x700 pixels
- Theme adapts to system settings (light/dark)

---

### Test Case 1: Theme Detection and Toggle

**Purpose:** Verify light/dark theme support

**Steps:**
1. Launch the GUI
2. Observe current theme matches system theme
3. Click `View > Toggle Theme` (if menu exists) or check color scheme

**Expected Results:**
- [ ] Light theme on light system: white background, dark text
- [ ] Dark theme on dark system: dark background, light text
- [ ] All widgets visible and readable in both themes
- [ ] Treeview, text boxes, buttons properly themed

**Notes:**
_Record theme detection result and any issues_

---

### Test Case 2: SSH Host Management

**Purpose:** Test adding, editing, and deleting SSH hosts

#### Add New Host

**Steps:**
1. Click "Add Host" button
2. Fill in host details:
   - Host (Alias): test-host-1
   - HostName: test.example.com
   - User: testuser
   - Port: 22
   - Identity File: Browse to select SSH key
3. Add additional options (e.g., `ServerAliveInterval 60`)
4. Click "Save"

**Expected Results:**
- [ ] Dialog opens with all fields empty
- [ ] Browse button opens file dialog
- [ ] Host added to host list
- [ ] Status shows "Not Tested"

#### Edit Existing Host

**Steps:**
1. Select a host from the list
2. Click "Edit Host" button (or double-click host)
3. Modify user to "editeduser"
4. Click "Save"

**Expected Results:**
- [ ] Dialog pre-populates with host data
- [ ] Changes saved and visible in list
- [ ] SSH config file updated

#### Delete Host

**Steps:**
1. Select a host
2. Click "Delete Host" button
3. Confirm deletion

**Expected Results:**
- [ ] Confirmation dialog appears
- [ ] Host removed from list
- [ ] SSH config file updated

**Notes:**
_Record any issues with host management_

---

### Test Case 3: SSH Connection Testing

**Purpose:** Test SSH connection verification

**Steps:**
1. Select a valid, accessible host
2. Click "Test Connection" button
3. Wait for test to complete
4. Check status and logs

**Expected Results:**
- [ ] Test progress indicated (spinner/status)
- [ ] Success: Status shows "Connected" with green indicator
- [ ] Failure: Status shows "Failed" with red indicator
- [ ] Log tab shows connection details
- [ ] Test completes within timeout (30 seconds)

**Notes:**
_Record connection test results_

---

### Test Case 4: SSH Key Management

**Purpose:** Test SSH key generation and listing

#### List Keys

**Steps:**
1. Navigate to "SSH Keys" tab (if exists) or click "List Keys" button
2. Observe key list

**Expected Results:**
- [ ] All keys in ~/.ssh/ displayed
- [ ] Public/private key pairs identified
- [ ] Key types shown (RSA, ED25519, etc.)
- [ ] File paths correct

#### Generate New Key

**Steps:**
1. Click "Generate Key" button
2. Enter key name: test-key-manual
3. Select key type: ED25519
4. Leave passphrase empty (or enter one)
5. Click "Generate"

**Expected Results:**
- [ ] Key generation dialog appears
- [ ] Progress indicator during generation
- [ ] New key appears in key list
- [ ] Both public (.pub) and private key created
- [ ] Files have correct permissions (600 for private, 644 for public on Unix)

**Notes:**
_Record key generation results_

---

### Test Case 5: Configuration Profile Management

**Purpose:** Test configuration profile creation, editing, and switching

#### Create New Profile

**Steps:**
1. Navigate to "Configuration" tab
2. Click "New Profile" button
3. Enter profile name: "test-profile"
4. Confirm creation

**Expected Results:**
- [ ] Profile created in config/ directory
- [ ] Profile name appears in profile dropdown
- [ ] Profile loaded in editor

#### Edit Profile

**Steps:**
1. Modify a configuration value (e.g., change log_level to DEBUG)
2. Click "Save Config" button
3. Click "Config > Reload Configuration" menu

**Expected Results:**
- [ ] Changes saved to profile YAML file
- [ ] Backup created (.yaml.bak)
- [ ] Reload confirmation shown
- [ ] Changes applied

#### Duplicate Profile

**Steps:**
1. Select "test-profile" from dropdown
2. Click "Duplicate" button
3. Enter new name: "test-profile-copy"

**Expected Results:**
- [ ] New profile created with same content
- [ ] New profile selectable in dropdown
- [ ] Original profile unchanged

#### Delete Profile

**Steps:**
1. Select "test-profile-copy"
2. Click "Delete" button
3. Confirm deletion

**Expected Results:**
- [ ] Confirmation dialog appears
- [ ] Profile deleted from config/ directory
- [ ] Profile removed from dropdown
- [ ] Current profile switches to default

**Notes:**
_Record profile management results_

---

### Test Case 6: VSCode Server Deployment

**Purpose:** Test VSCode server installation on remote host

**Steps:**
1. Select a host
2. Click "Install Server" button
3. Wait for installation to complete
4. Check logs

**Expected Results:**
- [ ] Installation progress shown
- [ ] Platform detected automatically
- [ ] Correct server version selected (legacy/current based on GLIBC)
- [ ] Server installed to ~/.vscode-server/
- [ ] Log shows success message
- [ ] Installation completes within reasonable time (< 5 minutes)

**Notes:**
_Record installation results and any errors_

---

### Test Case 7: Log Viewing and Filtering

**Purpose:** Test log panel functionality

**Steps:**
1. Perform various operations (test connection, install server, etc.)
2. Navigate to "Log" tab
3. Scroll through logs
4. Check log timestamps and messages

**Expected Results:**
- [ ] All operations logged
- [ ] Timestamps accurate
- [ ] Log levels indicated (INFO, ERROR, etc.)
- [ ] Log autoscrolls to show latest
- [ ] Log readable with proper formatting

**Notes:**
_Record log functionality_

---

### Test Case 8: Multi-Host Operations

**Purpose:** Test bulk operations on multiple hosts

**Steps:**
1. Select multiple hosts (Ctrl+Click)
2. Click "Test Connection" button
3. Observe parallel/sequential testing

**Expected Results:**
- [ ] Multiple hosts selected
- [ ] Status updated for each host
- [ ] Operations complete for all
- [ ] Individual results visible

**Notes:**
_Record multi-host operation results_

---

### Test Case 9: Window Resizing and Layout

**Purpose:** Test UI responsiveness and layout

**Steps:**
1. Resize window to minimum size
2. Resize window to maximum size
3. Check all tabs and panels

**Expected Results:**
- [ ] UI scales properly
- [ ] No overlapping widgets
- [ ] Scrollbars appear when needed
- [ ] Text remains readable
- [ ] Layout maintains usability

**Notes:**
_Record UI layout issues_

---

## Web GUI Testing

### Launch Web GUI

```bash
# Launch on default port (8080)
python vscode-ssh-manager --web

# Launch on custom port
python vscode-ssh-manager --web --port 9000

# Launch for remote access
python vscode-ssh-manager --web --host 0.0.0.0 --port 8080
```

**Expected Result:**
- Server starts successfully
- Browser opens automatically to http://localhost:8080
- Web interface loads completely

---

### Test Case 10: Web UI Initial Load

**Purpose:** Verify web interface loads correctly

**Steps:**
1. Launch web GUI
2. Open browser to http://localhost:8080
3. Check page load

**Expected Results:**
- [ ] Page loads within 2 seconds
- [ ] All tabs visible (Hosts, Actions, SSH Keys, Log, Configuration)
- [ ] Host list populates
- [ ] No JavaScript errors in console (F12)
- [ ] Theme toggle button visible

**Notes:**
_Record initial load results_

---

### Test Case 11: Theme Toggle (Web)

**Purpose:** Test light/dark theme switching in web interface

**Steps:**
1. Click theme toggle button (usually top-right)
2. Switch between light and dark themes
3. Check all pages/tabs

**Expected Results:**
- [ ] Theme switches immediately
- [ ] All elements properly themed
- [ ] No flashing or glitches
- [ ] Theme preference saved (persists on reload)

**Notes:**
_Record theme toggle behavior_

---

### Test Case 12: Host Management (Web)

**Purpose:** Test web-based host management

#### Add Host

**Steps:**
1. Click "Add Host" button
2. Fill in modal form:
   - Host: web-test-host
   - Hostname: web.example.com
   - User: webuser
   - Port: 22
   - Identity File: /home/user/.ssh/id_rsa
3. Click "Add Host" in modal

**Expected Results:**
- [ ] Modal dialog appears
- [ ] Form validation works
- [ ] Host added to list instantly
- [ ] Host appears in left panel

#### Edit Host

**Steps:**
1. Click [edit] button next to host
2. Modify user field
3. Save changes

**Expected Results:**
- [ ] Edit modal pre-populates
- [ ] Changes save and update list
- [ ] No page reload required

#### Delete Host

**Steps:**
1. Click [delete] button next to host
2. Confirm deletion

**Expected Results:**
- [ ] Confirmation dialog appears
- [ ] Host removed from list
- [ ] No page reload required

**Notes:**
_Record web host management results_

---

### Test Case 13: Real-Time Log Streaming

**Purpose:** Test WebSocket log streaming

**Steps:**
1. Navigate to "Log" tab
2. Trigger an operation (test connection, install server)
3. Watch log panel for real-time updates

**Expected Results:**
- [ ] Log messages appear in real-time
- [ ] No delay > 1 second
- [ ] Log autoscrolls
- [ ] Connection status indicator shows "Connected"
- [ ] WebSocket connection stable (check browser network tab)

**Notes:**
_Record log streaming performance_

---

### Test Case 14: Multi-Select Operations (Web)

**Purpose:** Test web-based multi-select

**Steps:**
1. Ctrl+Click to select multiple hosts
2. Check selection indicator
3. Click "Test Connection"
4. Observe results

**Expected Results:**
- [ ] Multiple hosts visually selected
- [ ] Selection count shown
- [ ] Operation applies to all selected
- [ ] Individual results displayed

**Notes:**
_Record multi-select behavior_

---

### Test Case 15: Responsive Design

**Purpose:** Test mobile/tablet responsiveness

**Steps:**
1. Resize browser window to mobile width (375px)
2. Resize to tablet width (768px)
3. Resize to desktop width (1920px)
4. Check all pages

**Expected Results:**
- [ ] Layout adapts to screen size
- [ ] No horizontal scrolling on mobile
- [ ] Touch-friendly buttons (min 44x44px)
- [ ] Readable text at all sizes
- [ ] Hamburger menu on mobile (if implemented)

**Notes:**
_Record responsive behavior_

---

### Test Case 16: Browser Compatibility

**Purpose:** Test cross-browser compatibility

**Browsers to Test:**
- [ ] Chrome/Chromium (latest)
- [ ] Firefox (latest)
- [ ] Edge (latest)
- [ ] Safari (if on macOS)

**Steps:**
1. Open web GUI in each browser
2. Test basic operations (add host, test connection)
3. Check theme toggle
4. Verify log streaming

**Expected Results:**
- [ ] All features work in all browsers
- [ ] UI renders consistently
- [ ] No console errors
- [ ] WebSocket connections work

**Notes:**
_Record browser-specific issues_

---

### Test Case 17: Configuration Editor (Web)

**Purpose:** Test web-based configuration editing

**Steps:**
1. Navigate to "Configuration" tab
2. Click "Edit" button (if exists)
3. Modify configuration
4. Save changes
5. Reload page

**Expected Results:**
- [ ] Configuration loads in editor
- [ ] Syntax highlighting works (if implemented)
- [ ] Changes save successfully
- [ ] Validation catches YAML errors
- [ ] Changes persist after reload

**Notes:**
_Record configuration editor results_

---

### Test Case 18: WebSocket Reconnection

**Purpose:** Test WebSocket resilience

**Steps:**
1. Open web GUI
2. Wait for connection
3. Stop server temporarily
4. Restart server
5. Check reconnection

**Expected Results:**
- [ ] Connection indicator shows "Disconnected"
- [ ] Automatic reconnection attempt
- [ ] Connection restored within 5 seconds
- [ ] No data loss
- [ ] User notified of disconnection/reconnection

**Notes:**
_Record reconnection behavior_

---

## Configuration Testing

### Test Case 19: Config File Validation

**Purpose:** Test configuration validation

**Steps:**
1. Edit default.yaml with invalid YAML syntax
2. Try to save in GUI
3. Reload configuration

**Expected Results:**
- [ ] Validation error shown
- [ ] Save prevented (or warning given)
- [ ] Error message indicates line number
- [ ] Original config not corrupted

**Notes:**
_Record validation behavior_

---

### Test Case 20: Environment Variable Substitution

**Purpose:** Test ${VAR} substitution in config

**Steps:**
1. Add config entry: `test_path: "${HOME}/test"`
2. Load configuration
3. Check resolved value

**Expected Results:**
- [ ] ${HOME} replaced with actual home path
- [ ] ${USER} replaced with username
- [ ] ${VAR:default} syntax works
- [ ] Missing vars use defaults

**Notes:**
_Record substitution results_

---

## Cross-Platform Testing

### Windows-Specific Tests

#### Test Case 21: Windows Path Handling

**Steps:**
1. Add host with Windows-style identity file:
   `C:\Users\Username\.ssh\id_rsa`
2. Test connection
3. Check path resolution

**Expected Results:**
- [ ] Backslashes handled correctly
- [ ] Path resolution works
- [ ] SSH operations succeed

#### Test Case 22: WSL Integration

**Steps:**
1. On Windows, click "Tools > Copy Keys to WSL"
2. Open WSL terminal
3. Check ~/.ssh/ directory

**Expected Results:**
- [ ] Keys copied to WSL home
- [ ] Permissions set correctly (600)
- [ ] Config synced

**Notes:**
_Windows-specific results_

---

### Linux/macOS-Specific Tests

#### Test Case 23: Unix Path Handling

**Steps:**
1. Add host with Unix path: `/home/user/.ssh/id_rsa`
2. Test connection
3. Verify symbolic links work

**Expected Results:**
- [ ] Forward slashes work
- [ ] Symlinks followed correctly
- [ ] Permissions validated

**Notes:**
_Unix-specific results_

---

## Test Results Template

### Test Session Information

```
Date: ___________
Tester: ___________
Version: ___________
Platform: [ ] Windows [ ] Linux [ ] macOS [ ] WSL
Python Version: ___________
```

### Summary

| Test Case | Status | Notes |
|-----------|--------|-------|
| TC1: Theme Detection | [ ] Pass [ ] Fail | |
| TC2: Host Management | [ ] Pass [ ] Fail | |
| TC3: Connection Testing | [ ] Pass [ ] Fail | |
| TC4: Key Management | [ ] Pass [ ] Fail | |
| TC5: Profile Management | [ ] Pass [ ] Fail | |
| TC6: Server Deployment | [ ] Pass [ ] Fail | |
| TC7: Log Viewing | [ ] Pass [ ] Fail | |
| TC8: Multi-Host Ops | [ ] Pass [ ] Fail | |
| TC9: Window Layout | [ ] Pass [ ] Fail | |
| TC10: Web UI Load | [ ] Pass [ ] Fail | |
| TC11: Web Theme Toggle | [ ] Pass [ ] Fail | |
| TC12: Web Host Mgmt | [ ] Pass [ ] Fail | |
| TC13: Log Streaming | [ ] Pass [ ] Fail | |
| TC14: Web Multi-Select | [ ] Pass [ ] Fail | |
| TC15: Responsive Design | [ ] Pass [ ] Fail | |
| TC16: Browser Compat | [ ] Pass [ ] Fail | |
| TC17: Web Config Editor | [ ] Pass [ ] Fail | |
| TC18: WebSocket Reconnect | [ ] Pass [ ] Fail | |
| TC19: Config Validation | [ ] Pass [ ] Fail | |
| TC20: Env Var Substitution | [ ] Pass [ ] Fail | |
| TC21: Windows Paths | [ ] Pass [ ] Fail [ ] N/A | |
| TC22: WSL Integration | [ ] Pass [ ] Fail [ ] N/A | |
| TC23: Unix Paths | [ ] Pass [ ] Fail [ ] N/A | |

### Issues Found

```
1. Issue: ___________
   Severity: [ ] Critical [ ] High [ ] Medium [ ] Low
   Steps to Reproduce: ___________
   Expected: ___________
   Actual: ___________

2. Issue: ___________
   Severity: [ ] Critical [ ] High [ ] Medium [ ] Low
   Steps to Reproduce: ___________
   Expected: ___________
   Actual: ___________
```

### Recommendations

```
___________
___________
___________
```

### Sign-Off

```
Tester Signature: ___________
Date: ___________
Test Status: [ ] Passed [ ] Failed [ ] Passed with Issues
```

---

## Notes

- Take screenshots of any issues
- Record console output for errors
- Test on clean Python environment when possible
- Clear browser cache before web GUI tests
- Document performance issues (slow operations, timeouts)
- Report any security concerns immediately

---

**Document Version:** 1.0.0
**Last Updated:** November 2, 2025
