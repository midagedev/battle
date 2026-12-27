# For the checks: it stands where Claude Code would, and calls the hooks of --settings as that does, without a shell and with JSON as input. Each
# line that is typed says what happens to have it do so. The real one is somebody's account and is never started by a check.
# The number of its conversation is its own, or that of --resume, and `start` makes the file that the real one keeps a conversation in.
# A hook that stays behind (asyncRewake) begins a turn when it ends with 2, with what it said as the prompt. What the hooks answer, and such prompts,
# are in the file OUT\claude-SESSION, if there is an OUT. So is what `run COMMAND` said, which runs one from within.
# Only ASCII is in here, as PowerShell 5 takes a file without a mark for the system's old encoding.
$ErrorActionPreference = 'Stop'
$all = @{
  start      = 'SessionStart',       '"source":"startup"'
  clear      = 'SessionStart',       '"source":"clear"'
  prompt     = 'UserPromptSubmit',   '"prompt":"fix it"'
  read       = 'PostToolUse',        '"tool_name":"Read","tool_input":{"file_path":"a.rs"},"tool_response":{}'
  permission = 'PermissionRequest',  '"tool_name":"Bash","tool_input":{"command":"npm test -- --all","description":"Runs the tests"}'
  notice     = 'Notification',       '"notification_type":"permission_prompt","message":"Claude needs your permission to use Bash"'
  ran        = 'PostToolUse',        '"tool_name":"Bash","tool_input":{"command":"npm test -- --all"},"tool_response":{}'
  question   = 'PreToolUse',         '"tool_name":"AskUserQuestion","tool_input":{"questions":[{"question":"\uc5b4\ub290 \ucabd?","options":[]}]}'
  answered   = 'PostToolUse',        '"tool_name":"AskUserQuestion","tool_input":{},"tool_response":{}'
  tools      = 'PostToolBatch',      '"tool_calls":[]'
  belowtools = 'PostToolBatch',      '"agent_id":"a1","agent_type":"Explore","tool_calls":[]'
  below      = 'Stop',               '"agent_id":"a1","agent_type":"Explore","last_assistant_message":"found it"'
  stop       = 'Stop',               '"stop_hook_active":false,"last_assistant_message":"Done."'
  fail       = 'StopFailure',        '"error":"rate_limit","last_assistant_message":"You have hit your limit"'
  escape     = 'Interrupt',          '"reason":"stop"'
  idle       = 'Notification',       '"notification_type":"idle_prompt","message":"Claude is waiting for your input"'
  end        = 'SessionEnd',         '"reason":"prompt_input_exit"'
}
Write-Host "stand-in for claude: $args"
$at = [Array]::IndexOf($args, '--resume')
$id = if ($at -ge 0) { $args[$at + 1] } else { [Guid]::NewGuid().ToString() }
$talk = Join-Path $env:BATTLE_HOME "$id.jsonl"
Write-Host "conversation: $id"
$path = ($args | Where-Object { $_ -like '--settings=*' }) -replace '^--settings=', ''
$settings = if ($path) { [IO.File]::ReadAllText($path) | ConvertFrom-Json }
Write-Host "hooks: $(if ($settings.hooks) { 'there' } else { 'none' })"
Write-Host "inside of another agent: $(@('CLAUDECODE', 'CLAUDE_CODE_SESSION_ID' | Where-Object { Test-Path env:$_ }).Count)"
function Say($what, $text) {
  if ($env:OUT) { [IO.File]::AppendAllText((Join-Path $env:OUT "claude-$env:TARAE_SESSION"), "$what " + (ConvertTo-Json ([string]$text) -Compress) + "`n") }
}
$lines = New-Object IO.StreamReader ([Console]::OpenStandardInput())
$reading = $lines.ReadLineAsync()
$behind = @()
while ($true) {
  $prompt = $null
  while (-not $reading.IsCompleted) {
    $ended = $behind | Where-Object { $_.HasExited } | Select-Object -First 1
    if ($ended) {
      $behind = @($behind | Where-Object { $_ -ne $ended })
      $text = $ended.Said.Result
      if ($ended.ExitCode -eq 2) { $prompt = $text; Say 'woken' $text; break }
    }
    Start-Sleep -Milliseconds 20
  }
  if ($null -ne $prompt) { $word = 'prompt' }
  else {
    $word = $reading.Result
    if ($null -eq $word) { break }
    $word = $word.Trim()
    $reading = $lines.ReadLineAsync()
  }
  if ($word -eq 'quit') { break }
  # A command, as its shell would run it.
  if ($word -like 'run *') {
    $said = cmd.exe /d /c ($word.Substring(4) + ' 2>&1') | Out-String
    Say 'ran' $said
    Write-Host "did run: $LASTEXITCODE"
    continue
  }
  # What Claude Code gives a status line after an answer, through Git Bash where there is one, and else PowerShell. Here both, one after the other.
  if ($word -eq 'limits') {
    $soon = [int64]([DateTime]::UtcNow - [DateTime]'1970-01-01').TotalSeconds + 7200
    $said = ''
    foreach ($used in 41, 42.5) {
      $bash = "$env:ProgramFiles\Git\bin\bash.exe"
      if ($used -eq 41 -or -not (Test-Path $bash)) { $new = New-Object Diagnostics.ProcessStartInfo 'powershell.exe', "-NoProfile -Command $($settings.statusLine.command)" }
      else { $new = New-Object Diagnostics.ProcessStartInfo $bash, "-c `"$($settings.statusLine.command)`"" }
      $new.UseShellExecute = $false; $new.CreateNoWindow = $true
      $new.RedirectStandardInput = $new.RedirectStandardOutput = $new.RedirectStandardError = $true
      $child = [Diagnostics.Process]::Start($new)
      $child.StandardInput.Write('{"rate_limits":{"five_hour":{"used_percentage":' + $used + ',"resets_at":' + $soon + '}}}'); $child.StandardInput.Close()
      $out = $child.StandardOutput.ReadToEnd(); $err = $child.StandardError.ReadToEnd()
      $child.WaitForExit()
      $said += " $($child.ExitCode) out $($out.Length) err $($err.Length)"
    }
    Write-Host "did limits:$said"
    continue
  }
  if (-not $all.ContainsKey($word)) { continue }
  if ($word -eq 'start') { [IO.File]::WriteAllText($talk, "{}`n") }
  if ($word -eq 'stop') {
    $time = [DateTime]::UtcNow.ToString("yyyy-MM-ddTHH:mm:ss.fffZ", [Globalization.CultureInfo]::InvariantCulture)
    [IO.File]::AppendAllText($talk, '{"type":"assistant","timestamp":"' + $time + '","message":{"id":"' + [Guid]::NewGuid() + '","content":[],"usage":{"output_tokens":120}}}' + "`n")
  }
  $event, $more = $all[$word]
  if ($null -ne $prompt) { $more = '"prompt":' + (ConvertTo-Json $prompt -Compress) }
  $about = '{"session_id":"' + $id + '","transcript_path":' + (ConvertTo-Json $talk) + ',"cwd":' + (ConvertTo-Json "$PWD") + ',"permission_mode":"default","hook_event_name":"' + $event + '",' + $more + '}'
  $about = [regex]::Replace($about, '[^\x00-\x7f]', { param($it) '\u{0:x4}' -f [int][char]$it.Value })
  $it = $about | ConvertFrom-Json
  $name = if ($it.tool_name) { $it.tool_name } else { $it.notification_type }
  $said = 'nothing to call'
  foreach ($one in $settings.hooks.$event) {
    if ($one.matcher -and $one.matcher -ne '*' -and ($one.matcher -split '\|') -notcontains $name) { continue }
    foreach ($hook in $one.hooks) {
      $new = New-Object Diagnostics.ProcessStartInfo $hook.command, ($hook.args -join ' ')
      $new.UseShellExecute = $false; $new.CreateNoWindow = $true
      $new.RedirectStandardInput = $new.RedirectStandardOutput = $new.RedirectStandardError = $true
      $new.StandardOutputEncoding = $new.StandardErrorEncoding = [Text.Encoding]::UTF8
      $child = [Diagnostics.Process]::Start($new)
      $child.StandardInput.Write($about); $child.StandardInput.Close()
      if ($hook.asyncRewake) {
        # It is read as it comes, or a long one would never end.
        $child | Add-Member Said $child.StandardError.ReadToEndAsync()
        $behind += $child; continue
      }
      $out = $child.StandardOutput.ReadToEnd(); $err = $child.StandardError.ReadToEnd()
      $child.WaitForExit()
      $said = "$($child.ExitCode) out $($out.Length) err $($err.Length)"
      if ($out) { Say $event ($out | ConvertFrom-Json).hookSpecificOutput.additionalContext }
    }
  }
  Write-Host "did ${word}: $said"
}
