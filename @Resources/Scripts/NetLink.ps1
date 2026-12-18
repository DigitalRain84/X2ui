# NetLink.ps1 (X2UI 4): the link speed of the adapter that carries the default route (e.g. "2.5 Gbps"), for Network
# Monitoring's header. Nothing is printed when it cannot be read.
try {
    $route = Get-NetRoute -DestinationPrefix '0.0.0.0/0' -ErrorAction Stop | Sort-Object RouteMetric, InterfaceMetric | Select-Object -First 1
    $a = Get-NetAdapter -InterfaceIndex $route.ifIndex -ErrorAction Stop
    if ($a.Status -eq 'Up' -and $a.LinkSpeed) { $a.LinkSpeed }
} catch { }
