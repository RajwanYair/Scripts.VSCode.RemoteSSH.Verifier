<#
    Script: Enable Auto-Recording & Transcription for Teams Meetings
    Scope: Assign to ONE user (your account) OR an AAD group
    Prereqs:
      - Teams Admin or Global Admin role
      - MicrosoftTeams PowerShell module
      - For group assignment: Azure AD group ObjectId
#>

# -----------------------------
# 1) Install & Connect
# -----------------------------
Install-Module MicrosoftTeams -Scope CurrentUser -Force
Import-Module MicrosoftTeams
Connect-MicrosoftTeams

# -----------------------------
# 2) Define policy name & settings
# -----------------------------
$PolicyName = "AutoRecordAndTranscribe"

# Create or update policy
if (-not (Get-CsTeamsMeetingPolicy -Identity $PolicyName -ErrorAction SilentlyContinue)) {
    New-CsTeamsMeetingPolicy `
        -Identity $PolicyName `
        -Description "Auto-records & transcribes meetings for Copilot" `
        -AllowCloudRecording $true `
        -AllowTranscription $true `
        -AutoRecording "Enabled" `
        -AutomaticallyStartCopilot "Enabled" `
        -ExplicitRecordingConsent "Enabled"
} else {
    Set-CsTeamsMeetingPolicy `
        -Identity $PolicyName `
        -AllowCloudRecording $true `
        -AllowTranscription $true `
        -AutoRecording "Enabled" `
        -AutomaticallyStartCopilot "Enabled" `
        -ExplicitRecordingConsent "Enabled"
}

# -----------------------------
# 3) Assign policy
# -----------------------------
# OPTION A: Assign to ONE user (replace with your UPN)
$UserUPN = "yair.rajwan@intel.com"
Grant-CsTeamsMeetingPolicy -Identity $UserUPN -PolicyName $PolicyName

# OPTION B: Assign to an AAD group (uncomment and set GroupId)
$GroupId = "PESG FES IL RTL Solutions "
New-CsGroupPolicyAssignment -GroupId $GroupId -PolicyType TeamsMeetingPolicy -PolicyName $PolicyName -Rank 1

# -----------------------------
# 4) Confirm settings
# -----------------------------
Get-CsTeamsMeetingPolicy -Identity $PolicyName | 
    Select-Object Identity,AllowCloudRecording,AllowTranscription,AutoRecording,AutomaticallyStartCopilot,ExplicitRecordingConsent
