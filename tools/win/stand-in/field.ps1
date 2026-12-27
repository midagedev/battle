# For the checks: a program with a field to write in, as an agent without hooks has. It takes pastes, and says each time what was in the field when
# Enter came, in the file OUT\field-SESSION: "took" and the text as JSON. With "ask" as an argument it has no field, so it takes none.
$ErrorActionPreference = 'Stop'
$console = Add-Type -PassThru -Name Own -Namespace Console -MemberDefinition '[DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int n); [DllImport("kernel32.dll")] public static extern bool SetConsoleMode(IntPtr h, uint m); [DllImport("kernel32.dll")] public static extern bool SetConsoleCP(uint n);'
[void]$console::SetConsoleCP(65001)
[void]$console::SetConsoleMode($console::GetStdHandle(-10), 0x200)
[void]$console::SetConsoleMode($console::GetStdHandle(-11), 7)
$esc = [char]27
if ($args -notcontains 'ask') { [Console]::Write("$esc[?2004h") }
[Console]::Write("field is up`r`n> ")
$in = [Console]::OpenStandardInput()
$text = New-Object IO.MemoryStream
$room = New-Object byte[] 4096
$pasted = $false
while (($n = $in.Read($room, 0, $room.Length)) -gt 0) {
  $text.Write($room, 0, $n)
  $all = [Text.Encoding]::UTF8.GetString($text.ToArray())
  # It shows what is in the field, as each of them does.
  [Console]::Write("`r$esc[K> " + ($all -replace "$esc\[20[01]~", '' -replace '\s+', ' ' -replace '^(.{60}).*', '$1'))
  $end = $all.LastIndexOf("$esc[201~")
  $begin = $all.LastIndexOf("$esc[200~")
  # Enter counts only outside of a paste.
  if ($begin -gt $end) { continue }
  $rest = $all.Substring([Math]::Max($end, 0))
  if ($rest.IndexOf("`r") -lt 0) { continue }
  $field = $all.Substring(0, $all.LastIndexOf("`r")).Replace("$esc[200~", '').Replace("$esc[201~", '')
  [IO.File]::AppendAllText((Join-Path $env:OUT "field-$env:TARAE_SESSION"), 'took ' + (ConvertTo-Json $field) + "`n")
  [Console]::Write("took $($field.Length)`r`n> ")
  $text.SetLength(0)
}
