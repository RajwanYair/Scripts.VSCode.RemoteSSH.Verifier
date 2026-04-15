#!/usr/bin/env python3
"""
Web GUI Module - FastAPI-based Web Interface

Provides browser-accessible interface for SSH configuration management.

Features:
- Modern web UI with light/dark themes
- RESTful API backend
- Real-time operation updates via WebSockets
- Responsive design for desktop and mobile
- No client installation required

Following Universal Project Enhancement Specification v11.0.0
"""

import sys
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime

try:
    from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
    from fastapi.responses import HTMLResponse
    import uvicorn
except ImportError:
    print("Error: FastAPI and uvicorn are required for web GUI")
    print("Install with: pip install fastapi uvicorn jinja2 python-multipart")
    sys.exit(1)

# Handle relative imports
try:
    from ..utils.ssh_config_parser import SSHConfigParser
    from ..utils.config_manager import get_config as load_config_manager
    from ..core.ssh_manager import SSHManager
    from ..core.platform_detector import PlatformDetector
    from ..core.vscode_manager import VSCodeServerManager
    from ..core.workspace_manager import WorkspaceManager
    from ..utils.settings_updater import VSCodeSettingsUpdater
except ImportError:
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    from src.utils.ssh_config_parser import SSHConfigParser
    from src.utils.config_manager import get_config as load_config_manager
    from src.core.ssh_manager import SSHManager
    from src.core.platform_detector import PlatformDetector
    from src.core.vscode_manager import VSCodeServerManager
    from src.core.workspace_manager import WorkspaceManager
    from src.utils.settings_updater import VSCodeSettingsUpdater


# Initialize FastAPI app
app = FastAPI(
    title="VSCode Remote SSH Manager",
    description="Web interface for VSCode Remote SSH configuration management",
    version="2.0.0",
)

# Global state
config_manager = load_config_manager()
config = config_manager.config  # Get dict from ConfigManager
ssh_manager = SSHManager(config)
platform_detector = PlatformDetector(ssh_manager)
vscode_manager = VSCodeServerManager(ssh_manager, platform_detector, config)
workspace_manager = WorkspaceManager(ssh_manager, config)
settings_updater = VSCodeSettingsUpdater(config)
ssh_config_path = Path.home() / ".ssh" / "config"

# WebSocket connections for real-time updates
active_connections: List[WebSocket] = []


class ConnectionManager:
    """Manage WebSocket connections for real-time updates."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_log(self, message: str):
        """Send log message to all connected clients."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = {"timestamp": timestamp, "message": message}

        for connection in self.active_connections:
            try:
                await connection.send_json(log_entry)
            except Exception:
                pass


manager = ConnectionManager()


# HTML Template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>VSCode Remote SSH Manager</title>
    <style>
        :root {
            --bg-color: #ffffff;
            --text-color: #000000;
            --border-color: #ccc;
            --button-bg: #0078d4;
            --button-hover: #106ebe;
            --panel-bg: #f5f5f5;
            --input-bg: #ffffff;
            --tree-hover: #e8e8e8;
            --success-color: #107c10;
            --error-color: #e81123;
        }
        
        [data-theme="dark"] {
            --bg-color: #1e1e1e;
            --text-color: #d4d4d4;
            --border-color: #3c3c3c;
            --button-bg: #0e639c;
            --button-hover: #1177bb;
            --panel-bg: #252526;
            --input-bg: #3c3c3c;
            --tree-hover: #2a2d2e;
            --success-color: #89d185;
            --error-color: #f48771;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            height: 100vh;
            display: flex;
            flex-direction: column;
        }
        
        header {
            background-color: var(--button-bg);
            color: white;
            padding: 1rem 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        
        h1 {
            font-size: 1.5rem;
            font-weight: 500;
        }
        
        .theme-toggle {
            background: rgba(255,255,255,0.2);
            border: none;
            color: white;
            padding: 0.5rem 1rem;
            border-radius: 4px;
            cursor: pointer;
            font-size: 0.9rem;
        }
        
        .theme-toggle:hover {
            background: rgba(255,255,255,0.3);
        }
        
        .container {
            display: flex;
            flex: 1;
            overflow: hidden;
        }
        
        .sidebar {
            width: 300px;
            background-color: var(--panel-bg);
            border-right: 1px solid var(--border-color);
            display: flex;
            flex-direction: column;
        }
        
        .sidebar-header {
            padding: 1rem;
            border-bottom: 1px solid var(--border-color);
        }
        
        .sidebar-header button {
            width: 100%;
            padding: 0.75rem;
            background-color: var(--button-bg);
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 1rem;
        }
        
        .sidebar-header button:hover {
            background-color: var(--button-hover);
        }
        
        .host-list {
            flex: 1;
            overflow-y: auto;
        }
        
        .host-item {
            padding: 1rem;
            border-bottom: 1px solid var(--border-color);
            cursor: pointer;
            transition: background-color 0.2s;
        }
        
        .host-item:hover {
            background-color: var(--tree-hover);
        }
        
        .host-item.active {
            background-color: var(--button-bg);
            color: white;
        }
        
        .host-name {
            font-weight: 500;
            margin-bottom: 0.25rem;
        }
        
        .host-info {
            font-size: 0.85rem;
            opacity: 0.8;
        }
        
        .main-content {
            flex: 1;
            display: flex;
            flex-direction: column;
            overflow: hidden;
        }
        
        .tabs {
            display: flex;
            border-bottom: 1px solid var(--border-color);
            background-color: var(--panel-bg);
        }
        
        .tab {
            padding: 1rem 2rem;
            cursor: pointer;
            border-bottom: 2px solid transparent;
            transition: all 0.2s;
        }
        
        .tab:hover {
            background-color: var(--tree-hover);
        }
        
        .tab.active {
            border-bottom-color: var(--button-bg);
            font-weight: 500;
        }
        
        .tab-content {
            display: none;
            flex: 1;
            overflow-y: auto;
            padding: 2rem;
        }
        
        .tab-content.active {
            display: block;
        }
        
        .actions-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }
        
        .action-button {
            padding: 1.5rem;
            background-color: var(--panel-bg);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.2s;
            text-align: left;
        }
        
        .action-button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        }
        
        .action-title {
            font-weight: 500;
            margin-bottom: 0.5rem;
            color: var(--button-bg);
        }
        
        .action-desc {
            font-size: 0.9rem;
            opacity: 0.8;
        }
        
        .log-panel {
            background-color: var(--panel-bg);
            border: 1px solid var(--border-color);
            border-radius: 4px;
            padding: 1rem;
            height: 300px;
            overflow-y: auto;
            font-family: 'Consolas', 'Monaco', monospace;
            font-size: 0.9rem;
        }
        
        .log-entry {
            margin-bottom: 0.5rem;
        }
        
        .log-timestamp {
            color: var(--button-bg);
            margin-right: 0.5rem;
        }
        
        .form-group {
            margin-bottom: 1.5rem;
        }
        
        .form-label {
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 500;
        }
        
        .form-input {
            width: 100%;
            padding: 0.75rem;
            background-color: var(--input-bg);
            border: 1px solid var(--border-color);
            border-radius: 4px;
            color: var(--text-color);
            font-size: 1rem;
        }
        
        .form-button {
            padding: 0.75rem 2rem;
            background-color: var(--button-bg);
            color: white;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 1rem;
        }
        
        .form-button:hover {
            background-color: var(--button-hover);
        }
        
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
            z-index: 1000;
        }
        
        .modal.show {
            display: flex;
            justify-content: center;
            align-items: center;
        }
        
        .modal-content {
            background-color: var(--bg-color);
            padding: 2rem;
            border-radius: 8px;
            max-width: 600px;
            width: 90%;
            max-height: 90vh;
            overflow-y: auto;
        }
        
        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 1.5rem;
        }
        
        .modal-title {
            font-size: 1.5rem;
            font-weight: 500;
        }
        
        .close-button {
            background: none;
            border: none;
            font-size: 1.5rem;
            cursor: pointer;
            color: var(--text-color);
        }
        
        .status-bar {
            background-color: var(--button-bg);
            color: white;
            padding: 0.5rem 2rem;
            text-align: center;
            font-size: 0.9rem;
        }
    </style>
</head>
<body data-theme="light">
    <header>
        <h1>VSCode Remote SSH Manager</h1>
        <button class="theme-toggle" onclick="toggleTheme()">Toggle Theme</button>
    </header>
    
    <div class="container">
        <div class="sidebar">
            <div class="sidebar-header">
                <button onclick="showAddHostModal()">+ Add New Host</button>
                <div style="margin-top: 0.5rem; display: flex; gap: 0.5rem;">
                    <button onclick="selectAllHosts()" style="flex: 1; padding: 0.5rem; background: var(--button-bg); color: white; border: none; border-radius: 4px; cursor: pointer;">Select All</button>
                    <button onclick="clearHostSelection()" style="flex: 1; padding: 0.5rem; background: var(--button-bg); color: white; border: none; border-radius: 4px; cursor: pointer;">Clear</button>
                </div>
                <div id="selectionInfo" style="margin-top: 0.5rem; font-size: 0.9rem; color: var(--text-color); opacity: 0.8; text-align: center;">No hosts selected</div>
            </div>
            <div class="host-list" id="hostList">
                <!-- Hosts will be loaded here -->
            </div>
        </div>
        
        <div class="main-content">
            <div class="tabs">
                <div class="tab active" onclick="switchTab('actions')">Actions</div>
                <div class="tab" onclick="switchTab('ssh-keys')">SSH Keys</div>
                <div class="tab" onclick="switchTab('config')">Configuration</div>
                <div class="tab" onclick="switchTab('settings')">VSCode Settings</div>
                <div class="tab" onclick="switchTab('logs')">Logs</div>
            </div>
            
            <div class="tab-content active" id="actions-tab">
                <h2 style="margin-bottom: 1.5rem;">Quick Actions</h2>
                <div class="actions-grid">
                    <div class="action-button" onclick="testConnection()">
                        <div class="action-title">Test Connection</div>
                        <div class="action-desc">Verify SSH connectivity to selected host</div>
                    </div>
                    <div class="action-button" onclick="detectPlatform()">
                        <div class="action-title">Detect Platform</div>
                        <div class="action-desc">Identify OS and GLIBC version</div>
                    </div>
                    <div class="action-button" onclick="deployServer()">
                        <div class="action-title">Deploy Server</div>
                        <div class="action-desc">Install VSCode server on remote host</div>
                    </div>
                    <div class="action-button" onclick="verifyServer()">
                        <div class="action-title">[OK] Verify Server</div>
                        <div class="action-desc">Check server status and functionality</div>
                    </div>
                    <div class="action-button" onclick="setupWorkspace()">
                        <div class="action-title">[Folder] Setup Workspace</div>
                        <div class="action-desc">Create workspace directories and symlinks</div>
                    </div>
                    <div class="action-button" onclick="updateSettings()">
                        <div class="action-title">[Config] Update Settings</div>
                        <div class="action-desc">Sync VSCode settings.json</div>
                    </div>
                </div>
            </div>
            
            <div class="tab-content" id="ssh-keys-tab">
                <h2 style="margin-bottom: 1.5rem;">SSH Key Management</h2>
                <button class="form-button" onclick="showGenerateKeyModal()" style="margin-bottom: 1.5rem;">[Key] Generate New Key</button>
                <div id="keysList"></div>
            </div>
            
            <div class="tab-content" id="config-tab">
                <h2 style="margin-bottom: 1.5rem;">Project Configuration</h2>
                <div style="margin-bottom: 1rem;">
                    <button class="form-button" onclick="loadConfig()" style="margin-right: 0.5rem;">[Load] Load Config</button>
                    <button class="form-button" onclick="saveConfig()" style="margin-right: 0.5rem;">[Save] Save Config</button>
                    <button class="form-button" onclick="resetConfig()">[Reset] Reset</button>
                </div>
                <p style="opacity: 0.8; margin-bottom: 1rem;">Edit config/default.yaml - Be careful with YAML syntax!</p>
                <textarea id="configEditor" style="width: 100%; height: 400px; font-family: 'Consolas', monospace; padding: 1rem; background-color: var(--input-bg); color: var(--text-color); border: 1px solid var(--border-color); border-radius: 4px;"></textarea>
            </div>
            
            <div class="tab-content" id="settings-tab">
                <h2 style="margin-bottom: 1.5rem;">VSCode Settings</h2>
                <p style="opacity: 0.8; margin-bottom: 1rem;">Manage VSCode Remote SSH settings</p>
                <button class="form-button" onclick="openVSCodeSettings()">[Edit] Edit settings.json</button>
            </div>
            
            <div class="tab-content" id="logs-tab">
                <h2 style="margin-bottom: 1.5rem;">Operation Logs</h2>
                <button class="form-button" onclick="clearLogs()" style="margin-bottom: 1rem;">[Clear] Clear Logs</button>
                <div class="log-panel" id="logPanel">
                    <div class="log-entry">
                        <span class="log-timestamp">[--:--:--]</span>
                        <span>Web GUI started. Select a host to begin.</span>
                    </div>
                </div>
            </div>
        </div>
    </div>
    
    <div class="status-bar" id="statusBar">Ready</div>
    
    <!-- Add Host Modal -->
    <div class="modal" id="addHostModal">
        <div class="modal-content">
            <div class="modal-header">
                <h2 class="modal-title">Add New SSH Host</h2>
                <button class="close-button" onclick="closeModal('addHostModal')">&times;</button>
            </div>
            <form onsubmit="addHost(event)">
                <div class="form-group">
                    <label class="form-label">Host Alias:</label>
                    <input type="text" class="form-input" id="hostName" required placeholder="e.g., production-server">
                </div>
                <div class="form-group">
                    <label class="form-label">Hostname/IP:</label>
                    <input type="text" class="form-input" id="hostAddr" required placeholder="e.g., 192.168.1.100">
                </div>
                <div class="form-group">
                    <label class="form-label">Username:</label>
                    <input type="text" class="form-input" id="hostUser" required placeholder="e.g., admin">
                </div>
                <div class="form-group">
                    <label class="form-label">Port:</label>
                    <input type="number" class="form-input" id="hostPort" value="22">
                </div>
                <div class="form-group">
                    <label class="form-label">Identity File:</label>
                    <input type="text" class="form-input" id="hostKey" placeholder="e.g., ~/.ssh/id_rsa">
                </div>
                <button type="submit" class="form-button">Add Host</button>
            </form>
        </div>
    </div>
    
    <!-- Generate Key Modal -->
    <div class="modal" id="generateKeyModal">
        <div class="modal-content">
            <div class="modal-header">
                <h2 class="modal-title">Generate SSH Key</h2>
                <button class="close-button" onclick="closeModal('generateKeyModal')">&times;</button>
            </div>
            <form onsubmit="generateKey(event)">
                <div class="form-group">
                    <label class="form-label">Key Name:</label>
                    <input type="text" class="form-input" id="keyName" required value="id_ed25519_new">
                </div>
                <div class="form-group">
                    <label class="form-label">Key Type:</label>
                    <select class="form-input" id="keyType">
                        <option value="ed25519">ED25519 (Recommended)</option>
                        <option value="rsa">RSA 4096</option>
                        <option value="ecdsa">ECDSA</option>
                    </select>
                </div>
                <div class="form-group">
                    <label class="form-label">Comment (optional):</label>
                    <input type="text" class="form-input" id="keyComment" placeholder="your.email@example.com">
                </div>
                <button type="submit" class="form-button">Generate Key</button>
            </form>
        </div>
    </div>
    
    <script>
        let ws = null;
        let selectedHosts = [];
        let allHosts = [];
        
        // Initialize WebSocket connection
        function connectWebSocket() {
            ws = new WebSocket(`ws://${window.location.host}/ws`);
            
            ws.onmessage = function(event) {
                const data = JSON.parse(event.data);
                addLog(data.timestamp, data.message);
            };
            
            ws.onclose = function() {
                setTimeout(connectWebSocket, 5000);
            };
        }
        
        // Theme management
        function toggleTheme() {
            const body = document.body;
            const currentTheme = body.getAttribute('data-theme');
            const newTheme = currentTheme === 'light' ? 'dark' : 'light';
            body.setAttribute('data-theme', newTheme);
            localStorage.setItem('theme', newTheme);
        }
        
        // Tab switching
        function switchTab(tabName) {
            document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));
            
            event.target.classList.add('active');
            document.getElementById(tabName + '-tab').classList.add('active');
        }
        
        // Modal management
        function showAddHostModal() {
            document.getElementById('addHostModal').classList.add('show');
        }
        
        function showGenerateKeyModal() {
            document.getElementById('generateKeyModal').classList.add('show');
        }
        
        function closeModal(modalId) {
            document.getElementById(modalId).classList.remove('show');
        }
        
        // Logging
        function addLog(timestamp, message) {
            const logPanel = document.getElementById('logPanel');
            const logEntry = document.createElement('div');
            logEntry.className = 'log-entry';
            logEntry.innerHTML = `<span class="log-timestamp">[${timestamp}]</span><span>${message}</span>`;
            logPanel.appendChild(logEntry);
            logPanel.scrollTop = logPanel.scrollHeight;
        }
        
        function updateStatus(message) {
            document.getElementById('statusBar').textContent = message;
        }
        
        // API calls
        async function loadHosts() {
            try {
                const response = await fetch('/api/hosts');
                const hosts = await response.json();
                allHosts = hosts;
                
                const hostList = document.getElementById('hostList');
                hostList.innerHTML = '';
                
                hosts.forEach(host => {
                    const hostItem = document.createElement('div');
                    hostItem.className = 'host-item';
                    hostItem.dataset.hostName = host.name;
                    hostItem.style.position = 'relative';
                    
                    hostItem.innerHTML = `
                        <div style="display: flex; justify-content: space-between; align-items: center;">
                            <div style="flex: 1;" class="host-content">
                                <div class="host-name">${host.name}</div>
                                <div class="host-info">${host.user}@${host.hostname}</div>
                            </div>
                            <div class="host-actions" style="display: flex; gap: 0.25rem;">
                                <button onclick="event.stopPropagation(); editHost('${host.name}')" style="background: var(--button-bg); color: var(--text-color); border: none; padding: 0.25rem 0.5rem; border-radius: 3px; cursor: pointer; font-size: 0.8rem;" title="Edit host">[Edit]</button>
                                <button onclick="event.stopPropagation(); deleteHost('${host.name}')" style="background: var(--error-color); color: white; border: none; padding: 0.25rem 0.5rem; border-radius: 3px; cursor: pointer; font-size: 0.8rem;" title="Delete host">[Del]</button>
                            </div>
                        </div>
                    `;
                    
                    const hostContent = hostItem.querySelector('.host-content');
                    hostContent.onclick = (e) => {
                        e.stopPropagation();
                        toggleHostSelection(host, hostItem, e);
                    };
                    
                    hostList.appendChild(hostItem);
                });
                
                addLog(new Date().toLocaleTimeString(), `Loaded ${hosts.length} hosts`);
                updateSelectionInfo();
            } catch (error) {
                addLog(new Date().toLocaleTimeString(), `Error loading hosts: ${error.message}`);
            }
        }
        
        function toggleHostSelection(host, element, event) {
            const index = selectedHosts.findIndex(h => h.name === host.name);
            
            if (event.ctrlKey || event.metaKey) {
                // Ctrl/Cmd + Click: Toggle selection
                if (index >= 0) {
                    selectedHosts.splice(index, 1);
                    element.classList.remove('active');
                } else {
                    selectedHosts.push(host);
                    element.classList.add('active');
                }
            } else {
                // Regular click: Select only this host
                document.querySelectorAll('.host-item').forEach(item => item.classList.remove('active'));
                selectedHosts = [host];
                element.classList.add('active');
            }
            
            updateSelectionInfo();
            updateStatus(selectedHosts.length > 0 ? `Selected: ${selectedHosts.map(h => h.name).join(', ')}` : 'No hosts selected');
        }
        
        function selectAllHosts() {
            selectedHosts = [...allHosts];
            document.querySelectorAll('.host-item').forEach(item => item.classList.add('active'));
            updateSelectionInfo();
            addLog(new Date().toLocaleTimeString(), `Selected all ${selectedHosts.length} hosts`);
        }
        
        function clearHostSelection() {
            selectedHosts = [];
            document.querySelectorAll('.host-item').forEach(item => item.classList.remove('active'));
            updateSelectionInfo();
            addLog(new Date().toLocaleTimeString(), 'Cleared host selection');
        }
        
        function updateSelectionInfo() {
            const info = document.getElementById('selectionInfo');
            if (selectedHosts.length === 0) {
                info.textContent = 'No hosts selected';
            } else if (selectedHosts.length === 1) {
                info.textContent = `1 host selected: ${selectedHosts[0].name}`;
            } else {
                info.textContent = `${selectedHosts.length} hosts selected`;
            }
        }
        
        function editHost(hostName) {
            const host = allHosts.find(h => h.name === hostName);
            if (!host) {
                alert('Host not found!');
                return;
            }
            
            // Populate the form with existing values
            document.getElementById('hostName').value = host.name;
            document.getElementById('hostAddr').value = host.hostname;
            document.getElementById('hostUser').value = host.user;
            document.getElementById('hostPort').value = host.port || 22;
            document.getElementById('hostKey').value = host.identity_file || '';
            
            // Change modal title
            document.querySelector('#addHostModal .modal-title').textContent = 'Edit SSH Host';
            
            showAddHostModal();
        }
        
        async function deleteHost(hostName) {
            if (!confirm(`Delete host '${hostName}' from SSH config?`)) {
                return;
            }
            
            try {
                const response = await fetch(`/api/hosts/${hostName}`, {
                    method: 'DELETE'
                });
                
                if (response.ok) {
                    addLog(new Date().toLocaleTimeString(), `Deleted host: ${hostName}`);
                    loadHosts();
                } else {
                    const error = await response.json();
                    alert(`Error: ${error.detail}`);
                }
            } catch (error) {
                alert(`Error: ${error.message}`);
            }
        }
        
        async function addHost(event) {
            event.preventDefault();
            
            const hostData = {
                name: document.getElementById('hostName').value,
                hostname: document.getElementById('hostAddr').value,
                user: document.getElementById('hostUser').value,
                port: document.getElementById('hostPort').value,
                identity_file: document.getElementById('hostKey').value
            };
            
            try {
                const response = await fetch('/api/hosts', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(hostData)
                });
                
                if (response.ok) {
                    closeModal('addHostModal');
                    // Reset modal title for next add
                    document.querySelector('#addHostModal .modal-title').textContent = 'Add New SSH Host';
                    // Clear form
                    document.getElementById('hostName').value = '';
                    document.getElementById('hostAddr').value = '';
                    document.getElementById('hostUser').value = '';
                    document.getElementById('hostPort').value = '22';
                    document.getElementById('hostKey').value = '';
                    
                    loadHosts();
                    addLog(new Date().toLocaleTimeString(), `Added/Updated host: ${hostData.name}`);
                } else {
                    const error = await response.json();
                    alert(`Error: ${error.detail}`);
                }
            } catch (error) {
                alert(`Error: ${error.message}`);
            }
        }
        
        async function testConnection() {
            if (selectedHosts.length === 0) {
                alert('Please select at least one host!');
                return;
            }
            
            updateStatus('Testing connections...');
            
            for (const host of selectedHosts) {
                addLog(new Date().toLocaleTimeString(), `Testing connection to ${host.name}...`);
                
                try {
                    const response = await fetch(`/api/hosts/${host.name}/test`);
                    const result = await response.json();
                    
                    if (result.success) {
                        addLog(new Date().toLocaleTimeString(), `[SUCCESS] Connection successful: ${host.name}`);
                    } else {
                        addLog(new Date().toLocaleTimeString(), `[FAIL] Connection failed: ${host.name} - ${result.error}`);
                    }
                } catch (error) {
                    addLog(new Date().toLocaleTimeString(), `Error testing ${host.name}: ${error.message}`);
                }
            }
            
            updateStatus('Connection tests complete');
        }
        
        async function detectPlatform() {
            if (selectedHosts.length === 0) {
                alert('Please select at least one host!');
                return;
            }
            
            updateStatus('Detecting platforms...');
            
            for (const host of selectedHosts) {
                addLog(new Date().toLocaleTimeString(), `Detecting platform for ${host.name}...`);
                
                try {
                    const response = await fetch(`/api/hosts/${host.name}/detect`);
                    const result = await response.json();
                    
                    if (result.success) {
                        addLog(new Date().toLocaleTimeString(), `[OK] ${host.name}: ${result.os} - GLIBC ${result.glibc}`);
                    } else {
                        addLog(new Date().toLocaleTimeString(), `[ERROR] ${host.name}: ${result.error}`);
                    }
                } catch (error) {
                    addLog(new Date().toLocaleTimeString(), `Error detecting ${host.name}: ${error.message}`);
                }
            }
            
            updateStatus('Platform detection complete');
        }
        
        async function deployServer() {
            if (selectedHosts.length === 0) {
                alert('Please select at least one host!');
                return;
            }
            
            if (!confirm(`Deploy VSCode server to ${selectedHosts.length} host(s)?`)) return;
            
            updateStatus('Deploying servers...');
            
            for (const host of selectedHosts) {
                addLog(new Date().toLocaleTimeString(), `Deploying VSCode server to ${host.name}...`);
                
                try {
                    const response = await fetch(`/api/hosts/${host.name}/deploy`, {
                        method: 'POST'
                    });
                    const result = await response.json();
                    
                    if (result.success) {
                        addLog(new Date().toLocaleTimeString(), `[OK] Server deployed to ${host.name}`);
                    } else {
                        addLog(new Date().toLocaleTimeString(), `[ERROR] Deployment failed: ${result.error}`);
                    }
                } catch (error) {
                    addLog(new Date().toLocaleTimeString(), `[ERROR] ${host.name}: ${error.message}`);
                }
            }
            
            updateStatus('Server deployment complete');
        }
        
        async function verifyServer() {
            if (selectedHosts.length === 0) {
                alert('Please select at least one host!');
                return;
            }
            
            updateStatus('Verifying servers...');
            
            for (const host of selectedHosts) {
                addLog(new Date().toLocaleTimeString(), `Verifying VSCode server on ${host.name}...`);
                
                try {
                    const response = await fetch(`/api/hosts/${host.name}/verify`);
                    const result = await response.json();
                    
                    if (result.success) {
                        addLog(new Date().toLocaleTimeString(), `[OK] Server verified on ${host.name}`);
                    } else {
                        addLog(new Date().toLocaleTimeString(), `[ERROR] Verification failed: ${result.error}`);
                    }
                } catch (error) {
                    addLog(new Date().toLocaleTimeString(), `[ERROR] ${host.name}: ${error.message}`);
                }
            }
            
            updateStatus('Server verification complete');
        }
        
        async function setupWorkspace() {
            if (selectedHosts.length === 0) {
                alert('Please select at least one host!');
                return;
            }
            
            updateStatus('Setting up workspaces...');
            
            for (const host of selectedHosts) {
                addLog(new Date().toLocaleTimeString(), `Setting up workspace on ${host.name}...`);
                
                try {
                    const response = await fetch(`/api/hosts/${host.name}/workspace`, {
                        method: 'POST'
                    });
                    const result = await response.json();
                    
                    if (result.success) {
                        addLog(new Date().toLocaleTimeString(), `[OK] Workspace set up on ${host.name}`);
                    } else {
                        addLog(new Date().toLocaleTimeString(), `[ERROR] Workspace setup failed: ${result.error}`);
                    }
                } catch (error) {
                    addLog(new Date().toLocaleTimeString(), `[ERROR] ${host.name}: ${error.message}`);
                }
            }
            
            updateStatus('Workspace setup complete');
        }
        
        async function updateSettings() {
            if (selectedHosts.length === 0) {
                alert('Please select at least one host!');
                return;
            }
            
            updateStatus('Updating settings...');
            
            for (const host of selectedHosts) {
                addLog(new Date().toLocaleTimeString(), `Updating VSCode settings for ${host.name}...`);
                
                try {
                    const response = await fetch(`/api/hosts/${host.name}/settings`, {
                        method: 'POST'
                    });
                    const result = await response.json();
                    
                    if (result.success) {
                        addLog(new Date().toLocaleTimeString(), `[OK] Settings updated for ${host.name}`);
                    } else {
                        addLog(new Date().toLocaleTimeString(), `[ERROR] Settings update failed: ${result.error}`);
                    }
                } catch (error) {
                    addLog(new Date().toLocaleTimeString(), `[ERROR] ${host.name}: ${error.message}`);
                }
            }
            
            updateStatus('Settings update complete');
        }
        
        async function loadKeys() {
            try {
                const response = await fetch('/api/keys');
                const keys = await response.json();
                
                const keysList = document.getElementById('keysList');
                keysList.innerHTML = '<h3 style="margin-bottom: 1rem;">Available Keys:</h3>';
                
                keys.forEach(key => {
                    const keyItem = document.createElement('div');
                    keyItem.className = 'action-button';
                    keyItem.style.marginBottom = '1rem';
                    keyItem.innerHTML = `
                        <div class="action-title">[Key] ${key}</div>
                        <div class="action-desc">SSH Private Key</div>
                    `;
                    keysList.appendChild(keyItem);
                });
            } catch (error) {
                addLog(new Date().toLocaleTimeString(), `Error loading keys: ${error.message}`);
            }
        }
        
        async function generateKey(event) {
            event.preventDefault();
            
            const keyData = {
                name: document.getElementById('keyName').value,
                type: document.getElementById('keyType').value,
                comment: document.getElementById('keyComment').value
            };
            
            try {
                const response = await fetch('/api/keys/generate', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(keyData)
                });
                
                if (response.ok) {
                    closeModal('generateKeyModal');
                    loadKeys();
                    addLog(new Date().toLocaleTimeString(), `Generated key: ${keyData.name}`);
                } else {
                    const error = await response.json();
                    alert(`Error: ${error.detail}`);
                }
            } catch (error) {
                alert(`Error: ${error.message}`);
            }
        }
        
        function openVSCodeSettings() {
            alert('VSCode settings.json will be opened in external editor.\nBackend API call needed.');
        }
        
        async function loadConfig() {
            try {
                const response = await fetch('/api/config');
                const result = await response.json();
                
                if (result.success) {
                    document.getElementById('configEditor').value = result.content;
                    addLog(new Date().toLocaleTimeString(), 'Loaded project configuration');
                } else {
                    alert(`Error loading config: ${result.error}`);
                }
            } catch (error) {
                alert(`Error: ${error.message}`);
            }
        }
        
        async function saveConfig() {
            const content = document.getElementById('configEditor').value;
            
            if (!content.trim()) {
                alert('Configuration is empty!');
                return;
            }
            
            if (!confirm('Save configuration? This will overwrite config/default.yaml')) {
                return;
            }
            
            try {
                const response = await fetch('/api/config', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({content: content})
                });
                
                const result = await response.json();
                
                if (result.success) {
                    addLog(new Date().toLocaleTimeString(), 'Configuration saved successfully');
                    alert('Configuration saved! Restart the application to apply changes.');
                } else {
                    alert(`Error saving config: ${result.error}`);
                }
            } catch (error) {
                alert(`Error: ${error.message}`);
            }
        }
        
        function resetConfig() {
            if (confirm('Discard changes and reload configuration from file?')) {
                loadConfig();
            }
        }
        
        function clearLogs() {
            document.getElementById('logPanel').innerHTML = '';
            addLog(new Date().toLocaleTimeString(), 'Logs cleared');
        }
        
        // Load config on tab switch
        window.addEventListener('DOMContentLoaded', () => {
            const savedTheme = localStorage.getItem('theme') || 'light';
            document.body.setAttribute('data-theme', savedTheme);
            connectWebSocket();
            loadHosts();
            loadKeys();
            loadConfig();
        });
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def get_index():
    """Serve main web interface."""
    return HTML_TEMPLATE


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time log updates."""
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


@app.get("/api/hosts")
async def get_hosts():
    """Get all SSH hosts from config."""
    try:
        parser = SSHConfigParser(ssh_config_path)
        hosts = parser.get_all_hosts()

        return [
            {
                "name": host.name,
                "hostname": host.hostname,
                "user": host.user,
                "port": host.port,
                "identity_file": host.identity_file,
            }
            for host in hosts
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/hosts")
async def add_host(host_data: Dict[str, Any]):
    """Add new SSH host to config."""
    try:
        ssh_config_path = Path.home() / ".ssh" / "config"

        # Ensure .ssh directory exists
        ssh_config_path.parent.mkdir(mode=0o700, exist_ok=True)

        # Create config if it doesn't exist
        if not ssh_config_path.exists():
            ssh_config_path.touch(mode=0o600)

        # Read existing config
        existing_content = (
            ssh_config_path.read_text() if ssh_config_path.exists() else ""
        )

        # Check if host already exists and remove it
        lines = existing_content.split("\n")
        new_lines = []
        skip = False

        for line in lines:
            stripped = line.strip()
            # Check if this is the host we're adding/updating
            if (
                stripped.startswith("Host ")
                and host_data["name"] in stripped.split()[1:]
            ):
                skip = True
                continue
            # Check if we hit the next Host block
            if skip and stripped.startswith("Host "):
                skip = False
            if not skip:
                new_lines.append(line)

        # Build new host entry
        host_entry = f"\nHost {host_data['name']}\n"
        host_entry += f"    HostName {host_data['hostname']}\n"
        host_entry += f"    User {host_data['user']}\n"

        if host_data.get("port") and host_data["port"] != 22:
            host_entry += f"    Port {host_data['port']}\n"

        if host_data.get("identity_file"):
            host_entry += f"    IdentityFile {host_data['identity_file']}\n"

        # Add common settings
        host_entry += "    StrictHostKeyChecking no\n"
        host_entry += "    UserKnownHostsFile /dev/null\n"

        # Append new host entry
        final_content = "\n".join(new_lines).rstrip() + host_entry

        # Write back to config
        ssh_config_path.write_text(final_content, encoding="utf-8")

        await manager.send_log(f"Added/Updated host: {host_data['name']}")
        return {"success": True}
    except Exception as e:
        await manager.send_log(f"Error adding host: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/hosts/{host_name}")
async def delete_host(host_name: str):
    """Delete SSH host from config."""
    try:
        ssh_config_path = Path.home() / ".ssh" / "config"
        if not ssh_config_path.exists():
            raise HTTPException(status_code=404, detail="SSH config file not found")

        # Read existing config
        with open(ssh_config_path, "r") as f:
            lines = f.readlines()

        # Find and remove the host block
        new_lines = []
        skip = False
        i = 0

        while i < len(lines):
            line = lines[i].strip()

            # Check if this is the host we want to delete
            if line.startswith("Host ") and host_name in line.split()[1:]:
                skip = True
                i += 1
                continue

            # Check if we hit the next Host block
            if skip and line.startswith("Host "):
                skip = False

            if not skip:
                new_lines.append(lines[i])

            i += 1

        # Write back to config
        with open(ssh_config_path, "w") as f:
            f.writelines(new_lines)

        await manager.send_log(f"Deleted host: {host_name}")
        return {"success": True}
    except HTTPException:
        raise
    except Exception as e:
        await manager.send_log(f"Error deleting host: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/hosts/{host_name}/test")
async def test_host(host_name: str):
    """Test SSH connection to host."""
    try:
        result = ssh_manager.test_connection(host_name)

        if result["success"]:
            await manager.send_log(f"[SUCCESS] Connection successful: {host_name}")
        else:
            await manager.send_log(
                f"[FAIL] Connection failed: {result.get('error', 'Unknown error')}"
            )

        return result
    except Exception as e:
        await manager.send_log(f"Error testing {host_name}: {str(e)}")
        return {"success": False, "error": str(e)}


@app.get("/api/hosts/{host_name}/detect")
async def detect_platform(host_name: str):
    """Detect platform information for host."""
    try:
        host_info = platform_detector.detect_host_info(host_name)

        if not host_info:
            await manager.send_log(f"Could not detect platform for {host_name}")
            return {"success": False, "error": "Platform detection failed"}

        await manager.send_log(
            f"Platform: {host_info.os_info} - GLIBC {host_info.glibc_version}"
        )

        return {
            "success": True,
            "os": host_info.os_info,
            "glibc": host_info.glibc_version,
        }
    except Exception as e:
        await manager.send_log(f"Error detecting platform: {str(e)}")
        return {"success": False, "error": str(e)}


@app.post("/api/hosts/{host_name}/deploy")
async def deploy_server(host_name: str):
    """Deploy VSCode server to host."""
    try:
        await manager.send_log(f"Deploying VSCode server to {host_name}...")

        # Detect platform first
        host_info = platform_detector.detect_host_info(host_name)
        if not host_info:
            return {"success": False, "error": "Platform detection failed"}

        # Determine server version
        server_info = vscode_manager.determine_server_version(host_info)
        commit_short = server_info.commit_id[:8]
        await manager.send_log(
            f"Server version: {commit_short}... ({server_info.reason})"
        )

        # Install server
        success = vscode_manager.install_server(host_name, server_info.commit_id)

        if success:
            await manager.send_log(f"[SUCCESS] Server deployed to {host_name}")
            return {"success": True}
        else:
            msg = f"[FAIL] Server deployment failed for {host_name}"
            await manager.send_log(msg)
            return {"success": False, "error": "Installation failed"}

    except Exception as e:
        await manager.send_log(f"Error deploying to {host_name}: {str(e)}")
        return {"success": False, "error": str(e)}


@app.get("/api/hosts/{host_name}/verify")
async def verify_server(host_name: str):
    """Verify VSCode server on host."""
    try:
        await manager.send_log(f"Verifying VSCode server on {host_name}...")

        result = vscode_manager.verify_server(host_name)

        if result.get("success"):
            await manager.send_log(f"[SUCCESS] Server verified on {host_name}")
            return {"success": True, "details": result}
        else:
            error = result.get("error", "Verification failed")
            await manager.send_log(f"[FAIL] {error}")
            return {"success": False, "error": error}

    except Exception as e:
        await manager.send_log(f"Error verifying {host_name}: {str(e)}")
        return {"success": False, "error": str(e)}


@app.post("/api/hosts/{host_name}/workspace")
async def setup_workspace(host_name: str):
    """Setup workspace directories on host."""
    try:
        await manager.send_log(f"Setting up workspace on {host_name}...")

        # Detect platform
        host_info = platform_detector.detect_host_info(host_name)
        if not host_info:
            return {"success": False, "error": "Platform detection failed"}

        # Get workspace path from config or detect
        user = ssh_manager.get_connection_info(host_name).get("user", "unknown")
        workspace_path = f"/nfs/site/disks/{user}_wa"  # Default pattern

        # Create workspace directory
        success_create = workspace_manager.create_workspace_directory(
            host_name, workspace_path
        )

        if success_create:
            # Setup symlinks
            success = workspace_manager.setup_all_symlinks(
                host_name, host_info, workspace_path
            )

            if success:
                msg = f"[SUCCESS] Workspace set up at {workspace_path}"
                await manager.send_log(msg)
                return {"success": True, "workspace_path": workspace_path}
            else:
                await manager.send_log("[FAIL] Failed to create symlinks")
                return {"success": False, "error": "Symlink creation failed"}
        else:
            await manager.send_log("[FAIL] Could not create workspace")
            return {"success": False, "error": "Workspace creation failed"}

    except Exception as e:
        await manager.send_log(f"Error setting up workspace: {str(e)}")
        return {"success": False, "error": str(e)}


@app.post("/api/hosts/{host_name}/settings")
async def update_settings(host_name: str):
    """Update VSCode settings for host."""
    try:
        await manager.send_log(f"Updating VSCode settings for {host_name}...")

        # Detect platform
        host_info = platform_detector.detect_host_info(host_name)
        if not host_info:
            return {"success": False, "error": "Platform detection failed"}

        # Build host results dictionary
        host_results = {
            host_name: {
                "platform": host_info,
                "server_info": vscode_manager.determine_server_version(host_info),
            }
        }

        # Update settings
        success = settings_updater.update_host_settings(host_results)

        if success:
            await manager.send_log(f"[SUCCESS] Settings updated for {host_name}")
            return {"success": True}
        else:
            await manager.send_log("[FAIL] Settings update failed")
            return {"success": False, "error": "Settings update failed"}

    except Exception as e:
        await manager.send_log(f"Error updating settings: {str(e)}")
        return {"success": False, "error": str(e)}


@app.get("/api/keys")
async def get_keys():
    """Get all SSH keys."""
    try:
        ssh_dir = Path.home() / ".ssh"
        keys = []

        if ssh_dir.exists():
            for key_file in ssh_dir.glob("id_*"):
                if not key_file.name.endswith(".pub") and key_file.is_file():
                    keys.append(key_file.name)

        return keys
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/keys/generate")
async def generate_key(key_data: Dict[str, Any]):
    """Generate new SSH key."""
    try:
        import subprocess

        key_name = key_data.get("name", "id_ed25519_new")
        key_type = key_data.get("type", "ed25519")
        comment = key_data.get("comment", "")

        ssh_dir = Path.home() / ".ssh"
        ssh_dir.mkdir(mode=0o700, exist_ok=True)

        key_path = ssh_dir / key_name

        # Check if key already exists
        if key_path.exists():
            return {"success": False, "error": f"Key {key_name} already exists"}

        # Build ssh-keygen command
        cmd = ["ssh-keygen", "-t", key_type, "-f", str(key_path), "-N", ""]

        if comment:
            cmd.extend(["-C", comment])

        # Generate key
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)

        if result.returncode == 0:
            await manager.send_log(f"Generated SSH key: {key_name}")
            return {
                "success": True,
                "key_path": str(key_path),
                "public_key": (key_path.with_suffix(".pub")).read_text().strip(),
            }
        else:
            error_msg = result.stderr or "Unknown error"
            await manager.send_log(f"Key generation failed: {error_msg}")
            return {"success": False, "error": error_msg}

    except subprocess.TimeoutExpired:
        await manager.send_log("Key generation timed out")
        return {"success": False, "error": "Key generation timed out"}
    except Exception as e:
        await manager.send_log(f"Error generating key: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/config")
async def get_project_config():
    """Get project configuration file content."""
    try:
        config_file = Path(__file__).parent.parent.parent / "config" / "default.yaml"

        if config_file.exists():
            content = config_file.read_text(encoding="utf-8")
            return {"success": True, "content": content}
        else:
            return {"success": False, "error": "Config file not found"}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.post("/api/config")
async def save_config(config_data: Dict[str, Any]):
    """Save project configuration file."""
    try:
        config_file = Path(__file__).parent.parent.parent / "config" / "default.yaml"
        content = config_data.get("content", "")

        if not content.strip():
            return {"success": False, "error": "Content is empty"}

        # Validate YAML syntax
        try:
            import yaml

            yaml.safe_load(content)
        except Exception as e:
            return {"success": False, "error": f"Invalid YAML: {str(e)}"}

        # Create backup
        if config_file.exists():
            backup_file = config_file.with_suffix(".yaml.bak")
            config_file.rename(backup_file)
            await manager.send_log(f"Created backup: {backup_file.name}")

        # Save new config
        config_file.write_text(content, encoding="utf-8")
        await manager.send_log("Configuration saved successfully")

        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/api/config/list")
async def list_configs():
    """List all available configuration files."""
    try:
        config_dir = Path(__file__).parent.parent.parent / "config"

        if not config_dir.exists():
            return {"success": False, "error": "Config directory not found"}

        configs = []
        for config_file in config_dir.glob("*.yaml"):
            configs.append(
                {
                    "name": config_file.name,
                    "path": str(config_file),
                    "size": config_file.stat().st_size,
                    "modified": config_file.stat().st_mtime,
                }
            )

        return {"success": True, "configs": configs}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.post("/api/config/create")
async def create_custom_config(config_data: Dict[str, Any]):
    """Create a new custom configuration file."""
    try:
        config_name = config_data.get("name", "").strip()

        if not config_name:
            return {"success": False, "error": "Config name is required"}

        # Sanitize filename
        config_name = config_name.replace(" ", "_")
        if not config_name.endswith(".yaml"):
            config_name += ".yaml"

        config_dir = Path(__file__).parent.parent.parent / "config"
        new_config_file = config_dir / config_name
        default_config_file = config_dir / "default.yaml"

        if new_config_file.exists():
            return {"success": False, "error": f"Config {config_name} already exists"}

        # Copy from default.yaml
        if default_config_file.exists():
            content = default_config_file.read_text(encoding="utf-8")
            # Add header comment
            from datetime import datetime

            header = f"# Custom Configuration: {config_name}\n"
            header += f"# Based on default.yaml\n"
            header += f"# Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            content = header + content
        else:
            content = f"# Custom Configuration: {config_name}\n\n"

        new_config_file.write_text(content, encoding="utf-8")
        await manager.send_log(f"Created custom config: {config_name}")

        return {
            "success": True,
            "message": f"Created {config_name}",
            "content": content,
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.get("/api/config/{config_name}")
async def load_custom_config(config_name: str):
    """Load a specific configuration file."""
    try:
        config_dir = Path(__file__).parent.parent.parent / "config"
        config_file = config_dir / config_name

        if not config_file.exists():
            return {"success": False, "error": f"Config {config_name} not found"}

        content = config_file.read_text(encoding="utf-8")
        await manager.send_log(f"Loaded config: {config_name}")

        return {"success": True, "content": content}
    except Exception as e:
        return {"success": False, "error": str(e)}


def launch_web_gui(host: str = "127.0.0.1", port: int = 8000, debug: bool = False):
    """
    Launch FastAPI web server.

    Args:
        host: Host to bind to
        port: Port to bind to
        debug: Enable debug mode
    """
    uvicorn.run(app, host=host, port=port, log_level="info" if debug else "warning")


if __name__ == "__main__":
    launch_web_gui()
