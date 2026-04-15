# VSCode Remote SSH - Team Deployment Guide

**Quick start guide for deploying this solution to your team**

---

## 🎯 Overview

This guide helps you roll out the VSCode Remote SSH Auto-Configuration Tool to your team members. The tool automatically configures VSCode for remote development on Unix/Linux hosts with different platforms and configurations.

---

## 📋 Prerequisites Checklist

Before deploying to team members, ensure they have:

- [ ] **Windows 10/11** with latest updates
- [ ] **PowerShell 5.1+** (built-in) or **PowerShell Core 7+**
- [ ] **OpenSSH Client** installed
  ```powershell
  # Check if installed
  Get-WindowsCapability -Online | Where-Object Name -like 'OpenSSH.Client*'
  
  # Install if missing (Run as Administrator)
  Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0
  ```
- [ ] **VSCode** installed (latest stable version recommended)
- [ ] **SSH keys generated** and added to remote hosts
  ```powershell
  # Generate SSH key if needed
  ssh-keygen -t rsa -b 4096 -C "your.email@company.com"
  
  # Copy key to remote host
  type $env:USERPROFILE\.ssh\id_rsa.pub | ssh user@remotehost "cat >> ~/.ssh/authorized_keys"
  ```
- [ ] **SSH config file** created at `~/.ssh/config`

---

## 🚀 Step-by-Step Deployment

### Step 1: Distribute the Script

**Option A: Shared Network Drive**
```
1. Place the entire Scripts.VSCode.RemoteSSH.Verifier folder on a shared network drive
2. Share the path with team members: \\network\share\Scripts.VSCode.RemoteSSH.Verifier
3. Team members can run directly from the network drive
```

**Option B: Git Repository**
```
1. Create a private Git repository
2. Push the Scripts.VSCode.RemoteSSH.Verifier folder
3. Team members clone:
   git clone https://your-git-server/vscode-remote-ssh-tool.git
```

**Option C: Direct Copy**
```
1. Zip the Scripts.VSCode.RemoteSSH.Verifier folder
2. Email or share via Teams/Slack
3. Team members extract to a local directory
```

### Step 2: Configure SSH for Team Members

Each team member needs to set up their SSH configuration:

1. **Create SSH directory** (if it doesn't exist):
   ```powershell
   mkdir $env:USERPROFILE\.ssh -ErrorAction SilentlyContinue
   ```

2. **Create/Edit SSH config file**:
   ```powershell
   notepad $env:USERPROFILE\.ssh\config
   ```

3. **Add host configurations**:
   ```ssh-config
   # Template for each host
   Host <ShortName>
       HostName <FQDN or IP>
       User <username>
       IdentityFile ~/.ssh/id_rsa
       IdentitiesOnly yes
   
   # Example:
   Host devserver
       HostName dev.company.com
       User jdoe
       IdentityFile ~/.ssh/id_rsa
       IdentitiesOnly yes
   
   Host buildserver
       HostName build01.company.com
       User jdoe
       IdentityFile ~/.ssh/id_rsa
       IdentitiesOnly yes
   ```

4. **Test SSH connectivity**:
   ```powershell
   ssh devserver 'echo "Connection OK"'
   ```

### Step 3: Run the Configuration Tool

1. **Navigate to the script directory**:
   ```powershell
   cd "C:\path\to\Scripts.VSCode.RemoteSSH.Verifier"
   ```

2. **Run the auto-configuration tool**:
   ```powershell
   .\VSCode-SSH-Remote-Verifier.ps1
   ```

3. **Monitor the output**:
   - Script will discover all SSH hosts
   - Process each host automatically
   - Display success/failure for each host
   - Update VSCode settings automatically

4. **Expected output**:
   ```
   ================================================================================
    VSCode Remote SSH Auto-Configuration Tool v2.0
   ================================================================================
   
   ================================================================================
    Step 1: Discovering SSH Hosts
   ================================================================================
   [✓] Discovered 3 SSH hosts
   
   Discovered Hosts:
     - devserver (dev.company.com) as jdoe
     - buildserver (build01.company.com) as jdoe
     - testserver (test.company.com) as jdoe
   
   ================================================================================
    Step 2: Processing Hosts
   ================================================================================
   ...
   [✓] devserver: Status: READY FOR VSCODE
   ...
   
   ================================================================================
    FINAL SUMMARY
   ================================================================================
   
   Total Hosts Processed: 3
   Successful: 3
   Failed: 0
   
   [✓] devserver: READY
       OS: Ubuntu 22.04.3 LTS
       GLIBC: 2.35
       VSCode Server: Ready (0ee08df0...)
   ...
   ```

### Step 4: Verify and Connect

1. **Restart VSCode** (important!):
   - Close all VSCode windows
   - Reopen VSCode

2. **Connect to a remote host**:
   - Press `F1` or `Ctrl+Shift+P`
   - Type: `Remote-SSH: Connect to Host`
   - Select a host from the list
   - Wait for connection to establish
   - A new VSCode window will open connected to the remote host

3. **Verify connection**:
   - Check the bottom-left corner of VSCode
   - Should show: `SSH: hostname`
   - Open a terminal in VSCode: Terminal → New Terminal
   - Should see remote host prompt

---

## 📧 Team Communication Template

Use this template to announce the tool to your team:

```
Subject: New Tool: Automated VSCode Remote SSH Configuration

Hi Team,

We have a new automated tool that simplifies setting up VSCode Remote SSH connections to our development servers!

🎯 What it does:
- Automatically detects your SSH hosts
- Configures the correct VSCode server for each platform
- Manages disk space issues with symlinks
- Updates your VSCode settings for optimal performance

📋 Prerequisites:
1. SSH keys set up for authentication (see guide: <link>)
2. SSH config file with your hosts (see template: <link>)
3. VSCode installed

🚀 Quick Start:
1. Download the tool: <network path or git repo>
2. Open PowerShell
3. Navigate to tool directory
4. Run: .\VSCode-SSH-Remote-Verifier.ps1
5. Restart VSCode
6. Connect to your hosts!

📖 Documentation:
- Full README: <path>/README.md
- Deployment Guide: <path>/DEPLOYMENT-GUIDE.md
- Troubleshooting: See README.md section

🆘 Support:
If you encounter issues:
1. Run with verbose mode: .\VSCode-SSH-Remote-Verifier.ps1 -Verbose
2. Check the troubleshooting section in README.md
3. Contact: <your contact info>

Happy remote developing!
```

---

## 🎓 Training Session Outline

If conducting a live training session for your team:

### 30-Minute Training Agenda

1. **Introduction (5 min)**
   - Problem statement: Why we need this tool
   - Benefits: Automation, consistency, ease of use
   - Demo: Show before/after comparison

2. **Prerequisites Check (5 min)**
   - SSH client verification
   - SSH keys check
   - SSH config review

3. **Live Demo (10 min)**
   - Run the tool
   - Explain output
   - Show VSCode connection
   - Open remote files

4. **Hands-On Practice (5 min)**
   - Team members run the tool on their machines
   - Assist with any issues

5. **Troubleshooting Tips (3 min)**
   - Common issues and fixes
   - Where to find logs
   - How to get help

6. **Q&A (2 min)**
   - Answer specific questions

---

## 🔧 Customization for Your Organization

### Custom Workspace Paths

If your organization uses different NFS paths:

```powershell
# Edit the script or use parameter
.\VSCode-SSH-Remote-Verifier.ps1 -DefaultWorkspaceBasePath "/your/custom/path"
```

Or create a wrapper script:
```powershell
# team-vscode-setup.ps1
param([string]$HostFilter = "")

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$mainScript = Join-Path $scriptDir "VSCode-SSH-Remote-Verifier.ps1"

$params = @{
    DefaultWorkspaceBasePath = "/nfs/yourorg/workspaces"
    MaxRetries = 3
    ServerStartTimeout = 30
}

if ($HostFilter) {
    $params.HostFilter = $HostFilter
}

& $mainScript @params
```

### Organization-Specific SSH Config

Provide a standard SSH config template:

```ssh-config
# Company SSH Config Template
# Place this in: %USERPROFILE%\.ssh\config

# Global settings
Host *
    ServerAliveInterval 60
    ServerAliveCountMax 3
    IdentityFile ~/.ssh/id_rsa
    IdentitiesOnly yes

# Development servers
Host dev-*
    HostName %h.dev.company.com
    User %C

# Build servers  
Host build-*
    HostName %h.build.company.com
    User %C

# Add your specific hosts below:
# Host myserver
#     HostName server.company.com
#     User your-username
```

---

## 📊 Monitoring and Reporting

### Success Metrics

Track deployment success:

```powershell
# Create a reporting script
$results = .\VSCode-SSH-Remote-Verifier.ps1
$successRate = if ($LASTEXITCODE -eq 0) { 100 } else { 
    # Parse output for partial success
    # ... calculate percentage
}

# Log to file or database
Add-Content -Path "deployment-log.txt" -Value "$(Get-Date) - User: $env:USERNAME - Success: $successRate%"
```

### Common Issues Dashboard

Create a shared document tracking:
- Number of successful deployments
- Common error messages encountered
- Resolution time for issues
- User feedback

---

## 🆘 Support Plan

### Tier 1: Self-Service
- README.md documentation
- Troubleshooting section
- FAQ

### Tier 2: Team Support
- Dedicated Slack/Teams channel
- Email support
- Known issues wiki

### Tier 3: Expert Support
- Scheduled office hours
- One-on-one troubleshooting sessions
- Script customization assistance

---

## ✅ Deployment Checklist

Use this checklist for each team member:

**Before Deployment:**
- [ ] OpenSSH client installed
- [ ] SSH keys generated
- [ ] SSH keys added to all target servers
- [ ] SSH config file created with hosts
- [ ] VSCode installed
- [ ] Script package copied/downloaded

**During Deployment:**
- [ ] Script executed successfully
- [ ] All hosts show "READY" status
- [ ] VSCode settings.json updated
- [ ] VSCode restarted

**After Deployment:**
- [ ] Successful connection to at least one host
- [ ] Remote terminal working
- [ ] Can edit remote files
- [ ] Extensions sync to remote host

**Follow-Up (1 week later):**
- [ ] No connection issues reported
- [ ] Performance satisfactory
- [ ] User satisfied with setup

---

## 🔄 Maintenance

### Regular Updates

**Monthly:**
- Check for VSCode updates
- Verify script still works with latest VSCode
- Update documentation if needed

**Quarterly:**
- Review and update host configurations
- Check for new GLIBC requirements
- Optimize workspace paths if needed

**As Needed:**
- When adding new servers
- After infrastructure changes
- When VSCode releases major updates

### Update Process

1. Test script with new VSCode version
2. Update commit IDs if needed
3. Update documentation
4. Announce changes to team
5. Provide update instructions

---

## 📈 Success Stories Template

Document and share success stories:

```
Success Story: [Team Name]

Before:
- Manual configuration took 2-3 hours per person
- Frequent connection failures
- Disk quota issues
- Different settings for each host

After:
- Automated setup in 5 minutes
- Zero connection failures
- No disk quota issues
- Consistent configuration

Impact:
- Saved [X] hours of engineering time
- Reduced support tickets by [Y]%
- Increased developer satisfaction
```

---

## 📝 Feedback Collection

### Survey Questions

After deployment, collect feedback:

1. How long did setup take? (Expected: < 10 minutes)
2. Did you encounter any issues? (Yes/No + Description)
3. Are you able to connect to all your hosts? (Yes/No)
4. How satisfied are you with the tool? (1-5 scale)
5. What could be improved?
6. Would you recommend this to colleagues? (Yes/No)

### Continuous Improvement

- Review feedback monthly
- Prioritize common issues
- Update documentation
- Enhance script features
- Share improvements with team

---

## 🎉 Rollout Timeline

### Recommended Phased Approach

**Week 1: Pilot Group (5-10 users)**
- Select tech-savvy early adopters
- Close monitoring and support
- Gather detailed feedback
- Fix critical issues

**Week 2: Extended Pilot (20-30 users)**
- Broader user base
- Validate fixes from Week 1
- Update documentation
- Prepare for full rollout

**Week 3-4: Full Rollout**
- All team members
- Provide training sessions
- Dedicated support hours
- Monitor success metrics

**Week 5+: Maintenance Mode**
- Ongoing support
- Regular updates
- Documentation improvements
- Feature enhancements

---

## 📞 Contact Information

**Script Maintainer**: [Your Name]  
**Email**: [your.email@company.com]  
**Teams/Slack**: [@yourhandle]  
**Wiki**: [link to internal wiki]  
**Support Channel**: [#vscode-remote-support]

---

**Last Updated**: October 29, 2025  
**Version**: 2.0  
**Status**: Ready for Deployment ✅
