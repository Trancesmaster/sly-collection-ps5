# Upload a list of local files/folders to the PS5 FTP server (anonymous, port 2121). Resumes by skipping same-size files.
# usage: ps5_ftp_push.ps1 -Remote /mnt/usb1/homebrew/PPSA95472 -Log out.log -Items "local=>rel|local2=>rel2"
# A local folder is uploaded recursively. Writes ONLY under -Remote.
param([string]$Remote, [string]$Log, [string]$Items, [string]$Ps5 = "192.168.4.47", [int]$Port = 2121)
$ErrorActionPreference = "Stop"
$cred = New-Object Net.NetworkCredential("anonymous", "anonymous@")
function Say($m) { $l = "{0} {1}" -f (Get-Date -Format HH:mm:ss), $m; Add-Content -LiteralPath $Log -Value $l }
function Url($p) { "ftp://${Ps5}:$Port" + ($p -replace '\\','/') }
function Ftp($method, $path) { $r = [Net.FtpWebRequest]::Create((Url $path)); $r.Method = $method; $r.Credentials = $cred; $r.UsePassive = $true; $r.KeepAlive = $false; $r.Timeout = 60000; $r.ReadWriteTimeout = 120000; $r }
$madeDirs = @{}
function Ensure-Dir($path) {
    if ($madeDirs[$path]) { return }
    $parent = ($path -replace '/[^/]+$','')
    if ($parent -and $parent -ne $Remote -and $parent.Length -gt $Remote.Length) { Ensure-Dir $parent }
    try { (Ftp ([Net.WebRequestMethods+Ftp]::MakeDirectory) $path).GetResponse().Close() } catch { }
    $madeDirs[$path] = $true
}
function Remote-Size($path) { try { $r = Ftp ([Net.WebRequestMethods+Ftp]::GetFileSize) $path; $s = $r.GetResponse(); $n = $s.ContentLength; $s.Close(); $n } catch { -1 } }
function Push-File($local, $remotePath) {
    $len = (Get-Item -LiteralPath $local).Length
    if ((Remote-Size $remotePath) -eq $len) { Say "skip  $remotePath"; return }
    Ensure-Dir ($remotePath -replace '/[^/]+$','')
    $r = Ftp ([Net.WebRequestMethods+Ftp]::UploadFile) $remotePath
    $in = [IO.File]::OpenRead($local); $out = $r.GetRequestStream()
    $buf = New-Object byte[] (4MB)
    while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) { $out.Write($buf, 0, $n) }
    $out.Close(); $in.Close(); $r.GetResponse().Close()
    $got = Remote-Size $remotePath
    if ($remotePath -like "*/eboot.bin" -or $remotePath -like "*/sly?.bin" -or $remotePath -like "*.prx") { if ($got -lt $len) { throw "signed file short: $got < $len" } }  # PS5 reports signed files larger (expanded headers)
    elseif ($got -ne $len) { Say "MISMATCH $remotePath local=$len remote=$got"; throw "size mismatch $remotePath" }
    Say ("ok    {0}  {1:N0} MB" -f $remotePath, ($len/1MB))
}
if (-not $Remote.StartsWith("/mnt/usb") -or $Remote -match "PPSA99901") { throw "refusing remote path $Remote" }
Ensure-Dir $Remote
foreach ($it in ($Items -split "\|")) {
    $a = $it -split "=>", 2; $local = $a[0]; $rel = $a[1].Trim('/')
    if (Test-Path -LiteralPath $local -PathType Container) {
        $root = (Get-Item -LiteralPath $local).FullName.TrimEnd('\')
        Get-ChildItem -LiteralPath $local -Recurse -File | ForEach-Object {
            $sub = $_.FullName.Substring($root.Length).TrimStart('\') -replace '\\','/'
            Push-File $_.FullName "$Remote/$rel/$sub"
        }
    } else { Push-File $local "$Remote/$rel" }
}
Say "ALL DONE"
