# For the checks: it stands where Codex, agy, OpenCode or pi would; the first word is which. What it was started with is in the file
# OUT\NAME-SESSION. Each line that is typed has it do something:
#   working, permission, question, done, idle, error    tells the terminal so (OSC 7501), as the real one does
#   start, prompt, tools, stop                          calls `battle hook` as battle's plugin in pi and OpenCode does
#   wait                                                the same that the plugin has behind it at rest; it says what came
#   quit, crash                                         ends with 0, or with 3
# The real ones are somebody's accounts and are never started by a check. Only ASCII is in here, as PowerShell 5 takes a file without a mark
# for the system's old encoding.
$ErrorActionPreference = 'Stop'
# The words are read as node and other programs in C and Rust do, to which two quotes within quotes are one. PowerShell itself ends the word there.
function Words($line) {
  $all = @(); $word = ''; $has = $false; $in = $false; $slashes = 0
  for ($i = 0; $i -lt $line.Length; $i++) {
    $c = $line[$i]
    if ($c -eq '\') { $slashes++; continue }
    if ($c -eq '"') {
      $word += '\' * [Math]::Floor($slashes / 2); $has = $true
      if ($slashes % 2) { $word += '"' }
      elseif ($in -and $i + 1 -lt $line.Length -and $line[$i + 1] -eq '"') { $word += '"'; $i++ }
      else { $in = -not $in }
      $slashes = 0; continue
    }
    $word += '\' * $slashes; $slashes = 0
    if (-not $in -and ($c -eq ' ' -or $c -eq "`t")) { if ($has) { $all += $word }; $word = ''; $has = $false }
    else { $word += $c; $has = $true }
  }
  $word += '\' * $slashes
  if ($has -or $slashes) { $all += $word }
  return ,$all
}
$line = [Environment]::CommandLine
$name = $args[0]
$words = @((Words $line.Substring($line.IndexOf('agent.ps1"') + 10)) | Select-Object -Skip 1)
if ($words -contains '--version') { Write-Output '2.6.7'; exit 0 }
$utf8 = New-Object Text.UTF8Encoding $false
[Console]::OutputEncoding = $utf8
function Say($what, $text) {
  if ($env:OUT) { [IO.File]::AppendAllText((Join-Path $env:OUT "$name-$env:TARAE_SESSION"), "$what " + (ConvertTo-Json ([string]$text) -Compress) + "`n", $utf8) }
}
Write-Host "stand-in for ${name}: $words"
foreach ($it in $words) { Say 'word' $it }
foreach ($it in 'AGY_CLI_OSC7501', 'PI_PROGRAM_STATUS', 'OPENCODE_CONFIG_CONTENT') { if (Test-Path "env:$it") { Say $it ([Environment]::GetEnvironmentVariable($it)) } }
# agy and pi ask the terminal first, and get no answer through a console of Windows. Then only their variable has them say it.
$says = switch ($name) { 'agy' { $env:AGY_CLI_OSC7501 -eq 'on' } 'pi' { $env:PI_PROGRAM_STATUS -eq '1' } default { $true } }
$at = [Array]::IndexOf($words, '--session')
$id = if ($at -ge 0) { $words[$at + 1] } elseif ($name -eq 'opencode') { 'ses_' + [Guid]::NewGuid().ToString('N').Substring(0, 20) } else { [Guid]::NewGuid().ToString() }
if ($env:BATTLE_HOME) {
  $talk = if ($name -eq 'opencode') { "$env:BATTLE_HOME\opencode.db/$id.jsonl" } else { "$env:BATTLE_HOME\$id.jsonl" }
}
Write-Host "conversation: $id"
$esc = [char]27
$said = @{
  working = 'state=working'; done = 'state=done'; idle = 'state=idle'; error = 'state=error:msg=' + [Convert]::ToBase64String($utf8.GetBytes('overloaded'))
  permission = 'state=blocked:kind=permission:msg=' + [Convert]::ToBase64String($utf8.GetBytes('npm test'))
  question = 'state=blocked:kind=question'
}
$hooks = @{
  start = '"source":"startup"'; prompt = '"prompt":"fix it"'; tools = ''; stop = '"last_assistant_message":"Done.","stop_hook_active":false'
}
function Hook($word, $given) {
  $new = New-Object Diagnostics.ProcessStartInfo (Join-Path $PSScriptRoot '..\battle.exe'), "hook $word"
  $new.UseShellExecute = $false; $new.CreateNoWindow = $true
  $new.RedirectStandardInput = $new.RedirectStandardOutput = $new.RedirectStandardError = $true
  $new.StandardOutputEncoding = $new.StandardErrorEncoding = $utf8
  $child = [Diagnostics.Process]::Start($new)
  $child.StandardInput.Write($given); $child.StandardInput.Close()
  $out = $child.StandardOutput.ReadToEnd(); $err = $child.StandardError.ReadToEnd()
  $child.WaitForExit()
  return @($child.ExitCode, $out, $err)
}
if ($says) { Write-Host -NoNewline "$esc]7501;state=idle:app=$name$esc\" }
while ($null -ne ($word = [Console]::In.ReadLine())) {
  $word = $word.Trim()
  if ($word -eq 'quit') { exit 0 }
  if ($word -eq 'crash') { exit 3 }
  if ($said.ContainsKey($word)) {
    if ($says) { Write-Host -NoNewline "$esc]7501;$($said[$word]):app=$name$esc\" }
  } elseif ($word -eq 'wait') {
    $it = Hook 'wait' ''
    Say 'woken' $it[2]
  } elseif ($hooks.ContainsKey($word)) {
    if ($word -eq 'start') { [IO.File]::WriteAllText($(if ($name -eq 'opencode') { "$env:BATTLE_HOME\opencode.db" } else { $talk }), "{}`n") }
    $more = if ($hooks[$word]) { ',' + $hooks[$word] }
    $it = Hook $word ('{"session_id":"' + $id + '","transcript_path":' + (ConvertTo-Json $talk) + $more + '}')
    $text = if ($it[1]) { ($it[1] | ConvertFrom-Json).hookSpecificOutput.additionalContext }
    Say $word $text
  } else { Say 'typed' $word; continue }
  Write-Host "did ${word}"
}
