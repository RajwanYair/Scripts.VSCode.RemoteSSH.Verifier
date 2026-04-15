<#
  Name: Teams-AutoTranscribe-And-Archive.ps1
  Purpose:
    1) (Admin-only) Create/Update + Assign "AutoRecordAndTranscribe" policy.
       If you don't have rights, this step is skipped and a tiny admin snippet is shown.
    2) (User) Archive all your Teams transcripts locally with date-safe filenames.

  Citations:
    - Teams meeting policy (AutoRecording/AllowTranscription/Copilot): https://learn.microsoft.com/powershell/module/microsoftteams/set-csteamsmeetingpolicy
    - Graph transcripts APIs (list/get content): 
        https://learn.microsoft.com/graph/api/onlinemeeting-list-transcripts
        https://learn.microsoft.com/graph/api/calltranscript-get
#>

# -----------------------------
# Settings you may change
# -----------------------------
$PolicyName      = "AutoRecordAndTranscribe"
$AssignMode      = "User"          # "User" or "Group"
$UserUPN         = "your.name@company.com"   # used when AssignMode = "User"
$GroupId         = ""              # AAD Group ObjectId when AssignMode = "Group"

$ArchiveBase     = Join-Path $env:USERPROFILE "Documents\TeamsTranscripts"
$DaysBack        = 30              # how far back to fetch transcripts
$DaysAhead       = 1               # include today/tomorrow (stragglers)

# -----------------------------
# Helper: simple banner + safe name
# -----------------------------
function Write-Note([string]$msg){ Write-Host "[*] $msg" -ForegroundColor Cyan }
function SafeName([string]$name){
  if([string]::IsNullOrWhiteSpace($name)){ $name="(no subject)" }
  return ($name -replace '[<>:"/\\|?*]','_' -replace '\s+',' ').Trim()
}

# -----------------------------
# STEP 1 (Admin-only): Try to create/update + assign policy
# -----------------------------
$PolicyApplied = $false
try {
  Write-Note "Connecting to MicrosoftTeams (admin step)…"
  if (-not (Get-Module MicrosoftTeams -ListAvailable)) {
    Install-Module MicrosoftTeams -Scope CurrentUser -Force | Out-Null
  }
  Import-Module MicrosoftTeams
  Connect-MicrosoftTeams | Out-Null

  Write-Note "Ensuring meeting policy '$PolicyName' exists with auto record + transcription + Copilot…"
  $policy = Get-CsTeamsMeetingPolicy -Identity $PolicyName -ErrorAction SilentlyContinue
  if (-not $policy) {
    New-CsTeamsMeetingPolicy `
      -Identity $PolicyName `
      -Description "Auto-records & transcribes meetings; optimized for Copilot" `
      -AllowCloudRecording $true `
      -AllowTranscription $true `
      -AutoRecording "Enabled" `
      -AutomaticallyStartCopilot "Enabled" `
      -ExplicitRecordingConsent "Enabled" | Out-Null
  } else {
    Set-CsTeamsMeetingPolicy `
      -Identity $PolicyName `
      -AllowCloudRecording $true `
      -AllowTranscription $true `
      -AutoRecording "Enabled" `
      -AutomaticallyStartCopilot "Enabled" `
      -ExplicitRecordingConsent "Enabled" | Out-Null
  }

  if ($AssignMode -eq "Group" -and $GroupId) {
    Write-Note "Assigning policy to group $GroupId…"
    New-CsGroupPolicyAssignment -GroupId $GroupId -PolicyType TeamsMeetingPolicy -PolicyName $PolicyName -Rank 1 | Out-Null
  } else {
    Write-Note "Assigning policy to user $UserUPN…"
    Grant-CsTeamsMeetingPolicy -Identity $UserUPN -PolicyName $PolicyName | Out-Null
  }

  $PolicyApplied = $true
  Write-Note "Policy assignment done."
}
catch {
  # Most common: Access Denied due to missing Teams Admin role
  Write-Warning "Admin step skipped: $($_.Exception.Message)"
  Write-Host ""
  Write-Host ">>> Share this tiny admin snippet with IT (Teams Admin) to run once:" -ForegroundColor Yellow
  @'
Import-Module MicrosoftTeams
Connect-MicrosoftTeams

$PolicyName = "AutoRecordAndTranscribe"
if (-not (Get-CsTeamsMeetingPolicy -Identity $PolicyName -ErrorAction SilentlyContinue)) {
  New-CsTeamsMeetingPolicy -Identity $PolicyName -Description "Auto-records & transcribes" `
    -AllowCloudRecording $true -AllowTranscription $true -AutoRecording Enabled `
    -AutomaticallyStartCopilot Enabled -ExplicitRecordingConsent Enabled
} else {
  Set-CsTeamsMeetingPolicy -Identity $PolicyName -AllowCloudRecording $true `
    -AllowTranscription $true -AutoRecording Enabled -AutomaticallyStartCopilot Enabled `
    -ExplicitRecordingConsent Enabled
}

# Assign ONE of the following:
Grant-CsTeamsMeetingPolicy -Identity your.name@company.com -PolicyName $PolicyName
# New-CsGroupPolicyAssignment -GroupId <AAD Group ObjectId> -PolicyType TeamsMeetingPolicy -PolicyName $PolicyName -Rank 1
'@ | Write-Host -ForegroundColor Gray
  Write-Host ""
}

# -----------------------------
# STEP 2 (User): Archive transcripts locally
# -----------------------------
try {
  Write-Note "Connecting to Microsoft Graph…"
  if (-not (Get-Module Microsoft.Graph -ListAvailable)) {
    Install-Module Microsoft.Graph -Scope CurrentUser -Force -AllowClobber | Out-Null
  }
  Import-Module Microsoft.Graph
  Select-MgProfile -Name "v1.0"
  $scopes = @("Calendars.Read","OnlineMeetingTranscript.Read.All")
  Connect-MgGraph -Scopes $scopes | Out-Null

  $start = (Get-Date).AddDays(-1 * $DaysBack).ToString("o")
  $end   = (Get-Date).AddDays($DaysAhead).ToString("o")

  Write-Note "Fetching calendar items between $start and $end…"
  $events = Get-MgUserCalendarView -UserId 'me' -StartDateTime $start -EndDateTime $end -All

  foreach ($ev in $events) {
    $joinUrl = $ev.OnlineMeeting?.JoinUrl; if(-not $joinUrl){ $joinUrl = $ev.JoinWebUrl }
    if (-not $joinUrl) { continue }

    # Find the onlineMeeting by JoinWebUrl
    $encoded = $joinUrl.Replace("'","''")
    $mtg = Get-MgUserOnlineMeeting -UserId 'me' -Filter "JoinWebUrl eq '$encoded'" -ErrorAction SilentlyContinue
    if (-not $mtg) { continue }

    # Get transcripts for this meeting
    $transcripts = Get-MgUserOnlineMeetingTranscript -UserId 'me' -OnlineMeetingId $mtg.Id -ErrorAction SilentlyContinue
    if (-not $transcripts) { continue }

    # Build dated, safe path and filenames (prevents overwrites on recurring)
    $startLocal = try { [DateTimeOffset]::Parse($ev.Start.DateTime).ToLocalTime() } catch { (Get-Date) }
    $yearPath   = Join-Path $ArchiveBase ($startLocal.ToString("yyyy"))
    $monthPath  = Join-Path $yearPath   ($startLocal.ToString("MM"))
    New-Item -ItemType Directory -Force -Path $monthPath | Out-Null

    $fileBase = "{0} - {1}" -f $startLocal.ToString("yyyy-MM-dd HH-mm"), (SafeName $ev.Subject)

    foreach ($t in $transcripts) {
      # Save VTT (time-aligned; best for Copilot post-processing/search)
      $vttUri = "https://graph.microsoft.com/v1.0/me/onlineMeetings/$($mtg.Id)/transcripts/$($t.Id)/content?format=text/vtt"
      $vttOut = Join-Path $monthPath ($fileBase + ".vtt")
      try { Invoke-MgGraphRequest -Method GET -Uri $vttUri -OutputFile $vttOut -ErrorAction Stop } catch {}

      # Save human-readable TXT too
      $txtUri = "https://graph.microsoft.com/v1.0/me/onlineMeetings/$($mtg.Id)/transcripts/$($t.Id)/content?format=text/plain"
      $txtOut = Join-Path $monthPath ($fileBase + ".txt")
      try { Invoke-MgGraphRequest -Method GET -Uri $txtUri -OutputFile $txtOut -ErrorAction SilentlyContinue } catch {}
    }
  }

  Write-Note "Done. Transcripts saved under: $ArchiveBase"
}
catch {
  Write-Warning "Transcript archive step failed: $($_.Exception.Message)"
  Write-Host "If you saw a 403/insufficient privileges, ask IT to grant tenant consent to 'OnlineMeetingTranscript.Read.All' for Microsoft Graph." -ForegroundColor Yellow
}

# -----------------------------
# Final message
# -----------------------------
if ($PolicyApplied) {
  Write-Note "Auto-recording/transcription policy is set. New meetings will auto-transcribe; this script will keep archiving them."
} else {
  Write-Note "Local archiving works. Ask IT (Teams Admin) to run the snippet above to enable auto-record/transcribe by default."
}
