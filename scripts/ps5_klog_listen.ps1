# Read-only: connect to the PS5 system log (etaHEN klog, port 3232) and save what it sends for N seconds.
# usage: ps5_klog_listen.ps1 <seconds> <outfile>
param([int]$Seconds = 120, [string]$Out = "klog.txt", [string]$Ps5 = "192.168.4.47", [int]$Port = 3232)
$c = New-Object Net.Sockets.TcpClient
$c.Connect($Ps5, $Port)
$s = $c.GetStream(); $s.ReadTimeout = 1000
$w = [IO.StreamWriter]::new($Out, $false, [Text.Encoding]::UTF8); $w.AutoFlush = $true
$buf = New-Object byte[] 8192
$end = (Get-Date).AddSeconds($Seconds)
$w.WriteLine("# klog listen start " + (Get-Date))
while ((Get-Date) -lt $end) {
    try { $n = $s.Read($buf, 0, $buf.Length); if ($n -le 0) { break }; $w.Write([Text.Encoding]::UTF8.GetString($buf, 0, $n)) }
    catch [IO.IOException] { }
}
$w.WriteLine("# klog listen end " + (Get-Date)); $w.Close(); $c.Close()
