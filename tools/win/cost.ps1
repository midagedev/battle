# cost.ps1 [-Seconds N] [-Name PROGRAM]: what each running battle.exe costs while nobody touches it: processor time, memory, and whether it has a window.
# It only looks. Run it on the PC itself with battle's window in sight, as a window that nobody can see measures nothing.
param([int]$Seconds = 60, [string]$Name = 'battle')
$before = @{}
Get-Process $Name -ErrorAction SilentlyContinue | ForEach-Object { $before[$_.Id] = $_.TotalProcessorTime.TotalMilliseconds }
if ($before.Count -eq 0) { "no $Name is running"; exit 1 }
Start-Sleep -Seconds $Seconds
Get-Process $Name -ErrorAction SilentlyContinue | Where-Object { $before.ContainsKey($_.Id) } | ForEach-Object {
    $kind = if ($_.MainWindowHandle -ne 0) { 'window' } else { 'no window' }
    $used = $_.TotalProcessorTime.TotalMilliseconds - $before[$_.Id]
    '{0,6} {1,-9} {2,6:N0} ms of a processor in {3} s, {4,6:N1} MB in use, {5,6:N1} MB its own' -f $_.Id, $kind, $used, $Seconds, ($_.WorkingSet64 / 1MB), ($_.PrivateMemorySize64 / 1MB)
}
