param(
    [Parameter(Mandatory = $true)][double]$Latitude,
    [Parameter(Mandatory = $true)][double]$Longitude,
    [Parameter(Mandatory = $true)][double]$UserLatitude,
    [Parameter(Mandatory = $true)][double]$UserLongitude,
    [Parameter(Mandatory = $true)][double]$Zoom,
    [Parameter(Mandatory = $true)][ValidateSet('A','B')][string]$Buffer,
    [Parameter(Mandatory = $true)][string]$RequestId,
    [Parameter(Mandatory = $true)][int]$CanvasWidth,
    [Parameter(Mandatory = $true)][int]$CanvasHeight,
    [Parameter(Mandatory = $true)][ValidateRange(1,5)][int]$Frames,
    [Parameter(Mandatory = $true)][ValidateRange(0,4)][int]$PaletteIndex,
    [Parameter(Mandatory = $true)][ValidateRange(0,100)][int]$RadarOpacity,
    [string]$CartoApiKey = '',
    [Parameter(Mandatory = $true)][string]$Root
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Add-Type -AssemblyName System.Drawing

Add-Type -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public static class X2uiMapRaster
{
    public static Bitmap CreateLineOverlay(Bitmap source, int radius, int threshold, int gain)
    {
        int width = source.Width;
        int height = source.Height;
        Bitmap normalized = new Bitmap(width, height, PixelFormat.Format32bppArgb);
        using (Graphics g = Graphics.FromImage(normalized))
        {
            g.DrawImageUnscaled(source, 0, 0);
        }

        Rectangle rect = new Rectangle(0, 0, width, height);
        BitmapData sourceData = normalized.LockBits(rect, ImageLockMode.ReadOnly, PixelFormat.Format32bppArgb);
        int sourceStrideSigned = sourceData.Stride;
        int sourceStride = Math.Abs(sourceStrideSigned);
        byte[] sourceBytes = new byte[sourceStride * height];
        Marshal.Copy(sourceData.Scan0, sourceBytes, 0, sourceBytes.Length);
        normalized.UnlockBits(sourceData);
        normalized.Dispose();

        int pixelCount = width * height;
        byte[] luminance = new byte[pixelCount];

        for (int y = 0; y < height; y++)
        {
            int sourceRow = sourceStrideSigned >= 0 ? y * sourceStride : (height - 1 - y) * sourceStride;
            int pixelRow = y * width;
            for (int x = 0; x < width; x++)
            {
                int offset = sourceRow + (x * 4);
                int blue = sourceBytes[offset];
                int green = sourceBytes[offset + 1];
                int red = sourceBytes[offset + 2];
                luminance[pixelRow + x] = (byte)((54 * red + 183 * green + 19 * blue) >> 8);
            }
        }

        byte[] horizontalMin = new byte[pixelCount];
        for (int y = 0; y < height; y++)
        {
            int row = y * width;
            for (int x = 0; x < width; x++)
            {
                int minimum = 255;
                int start = Math.Max(0, x - radius);
                int end = Math.Min(width - 1, x + radius);
                for (int xx = start; xx <= end; xx++)
                {
                    int value = luminance[row + xx];
                    if (value < minimum) minimum = value;
                }
                horizontalMin[row + x] = (byte)minimum;
            }
        }

        byte[] localMin = new byte[pixelCount];
        for (int y = 0; y < height; y++)
        {
            int start = Math.Max(0, y - radius);
            int end = Math.Min(height - 1, y + radius);
            int row = y * width;
            for (int x = 0; x < width; x++)
            {
                int minimum = 255;
                for (int yy = start; yy <= end; yy++)
                {
                    int value = horizontalMin[(yy * width) + x];
                    if (value < minimum) minimum = value;
                }
                localMin[row + x] = (byte)minimum;
            }
        }

        byte[] alpha = new byte[pixelCount];
        for (int i = 0; i < pixelCount; i++)
        {
            int contrast = luminance[i] - localMin[i] - threshold;
            int value = contrast > 0 ? contrast * gain : 0;
            if (value > 255) value = 255;
            alpha[i] = (byte)value;
        }

        Bitmap output = new Bitmap(width, height, PixelFormat.Format32bppArgb);
        BitmapData outputData = output.LockBits(rect, ImageLockMode.WriteOnly, PixelFormat.Format32bppArgb);
        int outputStrideSigned = outputData.Stride;
        int outputStride = Math.Abs(outputStrideSigned);
        byte[] outputBytes = new byte[outputStride * height];

        for (int y = 0; y < height; y++)
        {
            int outputRow = outputStrideSigned >= 0 ? y * outputStride : (height - 1 - y) * outputStride;
            int pixelRow = y * width;
            for (int x = 0; x < width; x++)
            {
                int offset = outputRow + (x * 4);
                outputBytes[offset] = 255;
                outputBytes[offset + 1] = 255;
                outputBytes[offset + 2] = 255;
                outputBytes[offset + 3] = alpha[pixelRow + x];
            }
        }

        Marshal.Copy(outputBytes, 0, outputData.Scan0, outputBytes.Length);
        output.UnlockBits(outputData);
        return output;
    }
}
"@ -ReferencedAssemblies 'System.Drawing.dll'

$Latitude = [Math]::Max(-85.05112878, [Math]::Min(85.05112878, $Latitude))
while ($Longitude -lt -180.0) { $Longitude += 360.0 }
while ($Longitude -ge 180.0) { $Longitude -= 360.0 }
$UserLatitude = [Math]::Max(-85.05112878, [Math]::Min(85.05112878, $UserLatitude))
while ($UserLongitude -lt -180.0) { $UserLongitude += 360.0 }
while ($UserLongitude -ge 180.0) { $UserLongitude -= 360.0 }
$Zoom = [Math]::Max(2.0, [Math]::Min(18.0, $Zoom))

$generatedRoot = Join-Path $Root 'Generated'
$outputDir = Join-Path $generatedRoot $Buffer
$cacheRoot = Join-Path $Root 'Cache'
$mapCache = Join-Path $cacheRoot 'MapDarkMatter'
$labelCache = Join-Path $cacheRoot 'MapDarkMatterLabels'
$radarCache = Join-Path $cacheRoot 'Radar'
$logDir = Join-Path $Root 'Logs'
$logPath = Join-Path $logDir 'RainViewer.log'

foreach ($path in @($generatedRoot, $outputDir, $cacheRoot, $mapCache, $labelCache, $radarCache, $logDir)) {
    [void][System.IO.Directory]::CreateDirectory($path)
}

# X2ui patch: keep the log from growing forever (rotate at ~1 MB, keep one old copy).
try {
    if ((Test-Path -LiteralPath $logPath) -and ((Get-Item -LiteralPath $logPath).Length -gt 1MB)) {
        Move-Item -LiteralPath $logPath -Destination ($logPath + '.old') -Force
    }
}
catch { }

# X2ui patch: remove temp files left behind when an earlier render was interrupted.
Get-ChildItem -LiteralPath $outputDir -Filter '*.tmp-*' -File -ErrorAction SilentlyContinue |
    Remove-Item -Force -ErrorAction SilentlyContinue

function Write-Log {
    param([string]$Message)
    $line = ('{0:yyyy-MM-dd HH:mm:ss.fff}  {1}' -f (Get-Date), $Message)
    [System.IO.File]::AppendAllText($logPath, $line + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
}

function Normalize-ErrorText {
    param([string]$Text)
    if ([string]::IsNullOrWhiteSpace($Text)) { return 'Unknown error' }
    return (($Text -replace '[\r\n|]+', ' ') -replace '\s{2,}', ' ').Trim()
}

function Get-WorldPixel {
    param([double]$Lat, [double]$Lon, [double]$Z)
    $worldSize = 256.0 * [Math]::Pow(2.0, $Z)
    $x = (($Lon + 180.0) / 360.0) * $worldSize
    $latRad = $Lat * [Math]::PI / 180.0
    $merc = [Math]::Log([Math]::Tan($latRad) + (1.0 / [Math]::Cos($latRad)))
    $y = (1.0 - ($merc / [Math]::PI)) * 0.5 * $worldSize
    return [pscustomobject]@{ X = [double]$x; Y = [double]$y }
}

function Get-CachedFile {
    param(
        [Parameter(Mandatory = $true)][string]$Uri,
        [Parameter(Mandatory = $true)][string]$Path,
        [Parameter(Mandatory = $true)][hashtable]$Headers
    )

    if ((Test-Path -LiteralPath $Path) -and ((Get-Item -LiteralPath $Path).Length -gt 32)) {
        return [string]$Path
    }

    $parent = [System.IO.Path]::GetDirectoryName($Path)
    [void][System.IO.Directory]::CreateDirectory($parent)
    $tmp = $Path + '.tmp-' + [Guid]::NewGuid().ToString('N')

    try {
        $lastError = $null
        for ($attempt = 1; $attempt -le 3; $attempt++) {
            try {
                Invoke-WebRequest -UseBasicParsing -Uri $Uri -OutFile $tmp -Headers $Headers -TimeoutSec 20 | Out-Null
                if (-not (Test-Path -LiteralPath $tmp) -or ((Get-Item -LiteralPath $tmp).Length -le 32)) {
                    throw 'Downloaded file was empty.'
                }
                Move-Item -LiteralPath $tmp -Destination $Path -Force
                return [string]$Path
            }
            catch {
                $lastError = $_.Exception.Message
                if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
                if ($attempt -lt 3) { Start-Sleep -Milliseconds (250 * $attempt) }
            }
        }
        throw $lastError
    }
    finally {
        if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
    }
}

function Save-BitmapAtomic {
    param(
        [Parameter(Mandatory = $true)][System.Drawing.Bitmap]$Bitmap,
        [Parameter(Mandatory = $true)][string]$Path
    )
    $tmp = $Path + '.tmp-' + [Guid]::NewGuid().ToString('N') + '.png'
    try {
        $Bitmap.Save($tmp, [System.Drawing.Imaging.ImageFormat]::Png)
        Move-Item -LiteralPath $tmp -Destination $Path -Force
    }
    finally {
        if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
    }
}

function New-Canvas {
    param([int]$Width, [int]$Height, [bool]$Opaque)
    $pixelFormat = [System.Drawing.Imaging.PixelFormat]::Format32bppArgb
    $bmp = [System.Drawing.Bitmap]::new($Width, $Height, $pixelFormat)
    $graphics = [System.Drawing.Graphics]::FromImage($bmp)
    try {
        $graphics.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
        if ($Opaque) {
            $graphics.Clear([System.Drawing.Color]::FromArgb(255, 0, 0, 0))
        }
        else {
            $graphics.Clear([System.Drawing.Color]::Transparent)
        }
    }
    finally {
        $graphics.Dispose()
    }
    return $bmp
}

function Draw-TileLayer {
    param(
        [Parameter(Mandatory = $true)][System.Drawing.Bitmap]$Canvas,
        [Parameter(Mandatory = $true)][double]$CenterLat,
        [Parameter(Mandatory = $true)][double]$CenterLon,
        [Parameter(Mandatory = $true)][double]$ViewZoom,
        [Parameter(Mandatory = $true)][int]$TileZoom,
        [Parameter(Mandatory = $true)][scriptblock]$GetTilePath,
        [Parameter(Mandatory = $true)][bool]$TransparentLayer
    )

    $scale = [Math]::Pow(2.0, $ViewZoom - [double]$TileZoom)
    $center = Get-WorldPixel -Lat $CenterLat -Lon $CenterLon -Z $TileZoom
    $worldLeft = $center.X - ($Canvas.Width / (2.0 * $scale))
    $worldTop = $center.Y - ($Canvas.Height / (2.0 * $scale))
    $worldRight = $center.X + ($Canvas.Width / (2.0 * $scale))
    $worldBottom = $center.Y + ($Canvas.Height / (2.0 * $scale))

    $minTileX = [int][Math]::Floor($worldLeft / 256.0)
    $maxTileX = [int][Math]::Floor(($worldRight - 0.0001) / 256.0)
    $minTileY = [int][Math]::Floor($worldTop / 256.0)
    $maxTileY = [int][Math]::Floor(($worldBottom - 0.0001) / 256.0)
    $tileCount = [int][Math]::Pow(2.0, $TileZoom)

    $g = [System.Drawing.Graphics]::FromImage($Canvas)
    try {
        if ($TransparentLayer) {
            $g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
        }
        else {
            $g.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceOver
        }
        $g.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
        $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
        $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality

        for ($ty = $minTileY; $ty -le $maxTileY; $ty++) {
            if ($ty -lt 0 -or $ty -ge $tileCount) { continue }
            for ($tx = $minTileX; $tx -le $maxTileX; $tx++) {
                $wrappedX = (($tx % $tileCount) + $tileCount) % $tileCount
                $tilePath = & $GetTilePath $wrappedX $ty $TileZoom
                if ([string]::IsNullOrWhiteSpace([string]$tilePath) -or -not (Test-Path -LiteralPath $tilePath)) { continue }

                $destX = [single](($tx * 256.0 - $worldLeft) * $scale)
                $destY = [single](($ty * 256.0 - $worldTop) * $scale)
                $edgePad = if ($TransparentLayer) { 0.0 } else { 0.5 }
                $destW = [single](256.0 * $scale + $edgePad)
                $destH = [single](256.0 * $scale + $edgePad)
                $dest = [System.Drawing.RectangleF]::new($destX, $destY, $destW, $destH)

                $img = $null
                try {
                    $img = [System.Drawing.Image]::FromFile($tilePath)
                    $g.DrawImage($img, $dest)
                }
                catch {
                    Write-Log ('Tile draw failed ({0}): {1}' -f $tilePath, $_.Exception.Message)
                    Remove-Item -LiteralPath $tilePath -Force -ErrorAction SilentlyContinue
                }
                finally {
                    if ($null -ne $img) { $img.Dispose() }
                }
            }
        }
    }
    finally {
        $g.Dispose()
    }
}


function New-UserLocationCanvas {
    param(
        [Parameter(Mandatory = $true)][int]$Width,
        [Parameter(Mandatory = $true)][int]$Height,
        [Parameter(Mandatory = $true)][double]$CenterLat,
        [Parameter(Mandatory = $true)][double]$CenterLon,
        [Parameter(Mandatory = $true)][double]$UserLat,
        [Parameter(Mandatory = $true)][double]$UserLon,
        [Parameter(Mandatory = $true)][double]$ViewZoom,
        [Parameter(Mandatory = $true)][int]$TileZoom
    )

    $canvas = New-Canvas -Width $Width -Height $Height -Opaque $false
    $scale = [Math]::Pow(2.0, $ViewZoom - [double]$TileZoom)
    $center = Get-WorldPixel -Lat $CenterLat -Lon $CenterLon -Z $TileZoom
    $user = Get-WorldPixel -Lat $UserLat -Lon $UserLon -Z $TileZoom
    $worldSize = 256.0 * [Math]::Pow(2.0, $TileZoom)

    $dx = $user.X - $center.X
    if ($dx -gt ($worldSize / 2.0)) { $dx -= $worldSize }
    if ($dx -lt (-$worldSize / 2.0)) { $dx += $worldSize }

    $x = [single](($Width / 2.0) + ($dx * $scale))
    $y = [single](($Height / 2.0) + (($user.Y - $center.Y) * $scale))

    $graphics = [System.Drawing.Graphics]::FromImage($canvas)
    $haloBrush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(55, 255, 255, 255))
    $centerBrush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(255, 255, 255, 255))
    $ringPen = [System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(255, 255, 255, 255), 3.0)
    $crossPen = [System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(220, 255, 255, 255), 1.5)

    try {
        $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
        $graphics.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
        $graphics.FillEllipse($haloBrush, $x - 15.0, $y - 15.0, 30.0, 30.0)
        $graphics.DrawEllipse($ringPen, $x - 9.0, $y - 9.0, 18.0, 18.0)
        $graphics.DrawLine($crossPen, $x - 13.0, $y, $x - 7.0, $y)
        $graphics.DrawLine($crossPen, $x + 7.0, $y, $x + 13.0, $y)
        $graphics.DrawLine($crossPen, $x, $y - 13.0, $x, $y - 7.0)
        $graphics.DrawLine($crossPen, $x, $y + 7.0, $x, $y + 13.0)
        $graphics.FillEllipse($centerBrush, $x - 3.0, $y - 3.0, 6.0, 6.0)
    }
    finally {
        $crossPen.Dispose()
        $ringPen.Dispose()
        $centerBrush.Dispose()
        $haloBrush.Dispose()
        $graphics.Dispose()
    }

    return $canvas
}

function Cleanup-Cache {
    param([string]$Path, [int]$Hours)
    if (-not (Test-Path -LiteralPath $Path)) { return }
    $cutoff = (Get-Date).AddHours(-$Hours)
    Get-ChildItem -LiteralPath $Path -File -Recurse -ErrorAction SilentlyContinue |
        Where-Object { $_.LastWriteTime -lt $cutoff } |
        Remove-Item -Force -ErrorAction SilentlyContinue

    # X2ui patch: also remove the folders those files lived in once they are empty
    # (deepest first). Previously every radar frame left its folder tree behind.
    Get-ChildItem -LiteralPath $Path -Directory -Recurse -ErrorAction SilentlyContinue |
        Sort-Object { $_.FullName.Length } -Descending |
        Where-Object { -not (Get-ChildItem -LiteralPath $_.FullName -Force -ErrorAction SilentlyContinue | Select-Object -First 1) } |
        Remove-Item -Force -ErrorAction SilentlyContinue
}

function Remove-ObsoleteRadarFiles {
    # Caches and outputs from earlier versions of this renderer; nothing reads them any more.
    foreach ($name in @('Map', 'WorldTransportation', 'TomTomTrafficFlow')) {
        $old = Join-Path $cacheRoot $name
        if (Test-Path -LiteralPath $old) { Remove-Item -LiteralPath $old -Recurse -Force -ErrorAction SilentlyContinue }
    }
    foreach ($b in @('A', 'B')) {
        $dir = Join-Path $generatedRoot $b
        foreach ($pattern in @('RadarRaw_*.png', 'Traffic.png')) {
            Get-ChildItem -LiteralPath $dir -Filter $pattern -File -ErrorAction SilentlyContinue |
                Remove-Item -Force -ErrorAction SilentlyContinue
        }
    }
}

try {
    $CartoApiKey = $CartoApiKey.Trim()
    if ([string]::IsNullOrWhiteSpace($CartoApiKey)) {
        throw 'CARTO API key is missing. Enter it in Weather Settings.'
    }
    $encodedCartoApiKey = [Uri]::EscapeDataString($CartoApiKey)

    Write-Log ('Render start: request={0} lat={1} lon={2} zoom={3} buffer={4} canvas={5}x{6} frames={7} palette={8} opacity={9}' -f $RequestId, $Latitude, $Longitude, $Zoom, $Buffer, $CanvasWidth, $CanvasHeight, $Frames, $PaletteIndex, $RadarOpacity)

    $headers = @{ 'User-Agent' = 'X2ui-RainViewer/3.0 (Rainmeter skin; personal use)' }
    $mapTileZoom = [int][Math]::Ceiling($Zoom - 0.000001)
    $mapTileZoom = [Math]::Max(2, [Math]::Min(19, $mapTileZoom))

    # CARTO Dark Matter without labels is the shared geometry source.
    # A transparent line overlay is derived from this same image, so roads stay
    # perfectly aligned above precipitation without downloading a second map.
    $baseMap = New-Canvas -Width $CanvasWidth -Height $CanvasHeight -Opaque $true
    try {
        $mapGetter = {
            param($x, $y, $z)
            $path = Join-Path $mapCache (Join-Path ([string]$z) (Join-Path ([string]$x) ('{0}.auth.png' -f $y)))
            $subdomain = @('a','b','c','d')[([Math]::Abs([int]($x + $y))) % 4]
            $uri = 'https://{0}.basemaps.cartocdn.com/dark_nolabels/{1}/{2}/{3}.png?key={4}' -f $subdomain, $z, $x, $y, $encodedCartoApiKey
            try { return (Get-CachedFile -Uri $uri -Path $path -Headers $headers) }
            catch { Write-Log ('Base-map tile failed {0}/{1}/{2}: {3}' -f $z, $x, $y, $_.Exception.Message); return $null }
        }
        Draw-TileLayer -Canvas $baseMap -CenterLat $Latitude -CenterLon $Longitude -ViewZoom $Zoom -TileZoom $mapTileZoom -GetTilePath $mapGetter -TransparentLayer $false
        Save-BitmapAtomic -Bitmap $baseMap -Path (Join-Path $outputDir 'BaseMap.png')

        $lineOverlay = $null
        try {
            $lineOverlay = [X2uiMapRaster]::CreateLineOverlay($baseMap, 2, 4, 12)
            Save-BitmapAtomic -Bitmap $lineOverlay -Path (Join-Path $outputDir 'RoadOverlay.png')
        }
        finally {
            if ($null -ne $lineOverlay) { $lineOverlay.Dispose() }
        }
    }
    finally {
        $baseMap.Dispose()
    }

    # Render labels separately so every street name appears once, in white,
    # above both the road geometry and radar.

    $labels = New-Canvas -Width $CanvasWidth -Height $CanvasHeight -Opaque $false
    try {
        $labelGetter = {
            param($x, $y, $z)
            $path = Join-Path $labelCache (Join-Path ([string]$z) (Join-Path ([string]$x) ('{0}.auth.png' -f $y)))
            $subdomain = @('a','b','c','d')[([Math]::Abs([int]($x + $y))) % 4]
            $uri = 'https://{0}.basemaps.cartocdn.com/dark_only_labels/{1}/{2}/{3}.png?key={4}' -f $subdomain, $z, $x, $y, $encodedCartoApiKey
            try { return (Get-CachedFile -Uri $uri -Path $path -Headers $headers) }
            catch { Write-Log ('Label tile failed {0}/{1}/{2}: {3}' -f $z, $x, $y, $_.Exception.Message); return $null }
        }
        Draw-TileLayer -Canvas $labels -CenterLat $Latitude -CenterLon $Longitude -ViewZoom $Zoom -TileZoom $mapTileZoom -GetTilePath $labelGetter -TransparentLayer $true
        Save-BitmapAtomic -Bitmap $labels -Path (Join-Path $outputDir 'Labels.png')
    }
    finally {
        $labels.Dispose()
    }

    $userLocation = $null
    try {
        $userLocation = New-UserLocationCanvas `
            -Width $CanvasWidth `
            -Height $CanvasHeight `
            -CenterLat $Latitude `
            -CenterLon $Longitude `
            -UserLat $UserLatitude `
            -UserLon $UserLongitude `
            -ViewZoom $Zoom `
            -TileZoom $mapTileZoom
        Save-BitmapAtomic -Bitmap $userLocation -Path (Join-Path $outputDir 'UserLocation.png')
    }
    finally {
        if ($null -ne $userLocation) { $userLocation.Dispose() }
    }

    $metadataUri = 'https://api.rainviewer.com/public/weather-maps.json'
    $metadata = Invoke-RestMethod -Uri $metadataUri -Headers $headers -TimeoutSec 20
    $pastFrames = @($metadata.radar.past)
    if ($pastFrames.Count -lt 1) { throw 'RainViewer returned no past radar frames.' }

    $availableFrameCount = [Math]::Min($Frames, $pastFrames.Count)
    $selected = @($pastFrames | Select-Object -Last $availableFrameCount)
    $radarTileZoom = [int][Math]::Ceiling([Math]::Min(7.0, $Zoom) - 0.000001)
    $radarTileZoom = [Math]::Max(2, [Math]::Min(7, $radarTileZoom))
    $timestamps = New-Object System.Collections.Generic.List[string]

    for ($i = 0; $i -lt $Frames; $i++) {
        $frameIndex = [Math]::Min($i, $selected.Count - 1)
        $frame = $selected[$frameIndex]
        $frameTime = [long]$frame.time
        $framePath = [string]$frame.path
        $frameLabel = [DateTimeOffset]::FromUnixTimeSeconds($frameTime).ToLocalTime().ToString('h:mm tt')
        [void]$timestamps.Add($frameLabel)

        $radar = New-Canvas -Width $CanvasWidth -Height $CanvasHeight -Opaque $false
        try {
            $radarGetter = {
                param($x, $y, $z)
                $dir = Join-Path $radarCache (Join-Path ([string]$frameTime) (Join-Path ([string]$z) ([string]$x)))
                $path = Join-Path $dir ('{0}.png' -f $y)
                $uri = '{0}{1}/512/{2}/{3}/{4}/2/1_1.png' -f [string]$metadata.host, $framePath, $z, $x, $y
                try { return (Get-CachedFile -Uri $uri -Path $path -Headers $headers) }
                catch { Write-Log ('Radar tile failed frame={0} {1}/{2}/{3}: {4}' -f $frameTime, $z, $x, $y, $_.Exception.Message); return $null }
            }.GetNewClosure()

            Draw-TileLayer -Canvas $radar -CenterLat $Latitude -CenterLon $Longitude -ViewZoom $Zoom -TileZoom $radarTileZoom -GetTilePath $radarGetter -TransparentLayer $true
            Save-BitmapAtomic -Bitmap $radar -Path (Join-Path $outputDir ('Radar_{0}.png' -f $i))
        }
        finally {
            $radar.Dispose()
        }
    }

    Cleanup-Cache -Path $mapCache -Hours 336
    Cleanup-Cache -Path $labelCache -Hours 336
    Cleanup-Cache -Path $radarCache -Hours 12
    Remove-ObsoleteRadarFiles

    $result = @('OK', $RequestId, $Buffer) + $timestamps.ToArray()
    Write-Log ('Render complete: ' + ($result -join '|'))
    [Console]::Out.Write(($result -join '|'))
}
catch {
    $message = Normalize-ErrorText -Text $_.Exception.Message
    Write-Log ('ERROR: ' + $message)
    [Console]::Out.Write(('ERROR|{0}|{1}' -f $RequestId, $message))
    exit 1
}
