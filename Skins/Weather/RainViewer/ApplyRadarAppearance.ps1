param(
    [Parameter(Mandatory = $true)][string]$Root,
    [Parameter(Mandatory = $true)][ValidateSet('A','B')][string]$Buffer,
    [Parameter(Mandatory = $true)][ValidateRange(1,5)][int]$Frames,
    [Parameter(Mandatory = $true)][ValidateRange(0,4)][int]$PaletteIndex,
    [Parameter(Mandatory = $true)][ValidateRange(0,100)][int]$RadarOpacity
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Drawing

function New-ColorMatrix {
    param(
        [Parameter(Mandatory = $true)][int]$Palette,
        [Parameter(Mandatory = $true)][double]$Opacity
    )

    $alpha = [single]([Math]::Max(0.0, [Math]::Min(1.0, $Opacity / 100.0)))

    switch ($Palette) {
        0 {
            $rows = @(
                @(1.0, 0.0, 0.0, 0.0, 0.0),
                @(0.0, 1.0, 0.0, 0.0, 0.0),
                @(0.0, 0.0, 1.0, 0.0, 0.0),
                @(0.0, 0.0, 0.0, $alpha, 0.0),
                @(0.0, 0.0, 0.0, 0.0, 1.0)
            )
        }
        1 {
            $rows = @(
                @(1.35, 0.0, 0.0, 0.0, 0.0),
                @(0.0, 1.35, 0.0, 0.0, 0.0),
                @(0.0, 0.0, 1.35, 0.0, 0.0),
                @(0.0, 0.0, 0.0, $alpha, 0.0),
                @(-0.14, -0.14, -0.14, 0.0, 1.0)
            )
        }
        2 {
            # Luminance mapped to amber. Rows are source-channel contributions;
            # columns are output R, G and B, matching GDI+ ColorMatrix semantics.
            $rows = @(
                @(0.24449, 0.15307, 0.02126, 0.0, 0.0),
                @(0.82248, 0.51494, 0.07152, 0.0, 0.0),
                @(0.08303, 0.05198, 0.00722, 0.0, 0.0),
                @(0.0, 0.0, 0.0, $alpha, 0.0),
                @(0.0, 0.0, 0.0, 0.0, 1.0)
            )
        }
        3 {
            # Luminance mapped to magenta.
            $rows = @(
                @(0.22323, 0.03189, 0.20197, 0.0, 0.0),
                @(0.75096, 0.10728, 0.67944, 0.0, 0.0),
                @(0.07581, 0.01083, 0.06859, 0.0, 0.0),
                @(0.0, 0.0, 0.0, $alpha, 0.0),
                @(0.0, 0.0, 0.0, 0.0, 1.0)
            )
        }
        default {
            # True luminance grayscale.
            $rows = @(
                @(0.2126, 0.2126, 0.2126, 0.0, 0.0),
                @(0.7152, 0.7152, 0.7152, 0.0, 0.0),
                @(0.0722, 0.0722, 0.0722, 0.0, 0.0),
                @(0.0, 0.0, 0.0, $alpha, 0.0),
                @(0.0, 0.0, 0.0, 0.0, 1.0)
            )
        }
    }

    $matrix = New-Object System.Drawing.Imaging.ColorMatrix
    for ($r = 0; $r -lt 5; $r++) {
        for ($c = 0; $c -lt 5; $c++) {
            $property = 'Matrix{0}{1}' -f $r, $c
            $matrix.$property = [single]$rows[$r][$c]
        }
    }
    return $matrix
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
        if (Test-Path -LiteralPath $tmp) {
            Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue
        }
    }
}

$outputDir = Join-Path (Join-Path $Root 'Generated') $Buffer
$matrix = New-ColorMatrix -Palette $PaletteIndex -Opacity $RadarOpacity
$processed = 0

for ($i = 0; $i -lt $Frames; $i++) {
    $sourcePath = Join-Path $outputDir ('RadarRaw_{0}.png' -f $i)
    $outputPath = Join-Path $outputDir ('Radar_{0}.png' -f $i)

    if (-not (Test-Path -LiteralPath $sourcePath)) {
        continue
    }

    $source = $null
    $target = $null
    $graphics = $null
    $attributes = $null

    try {
        $source = [System.Drawing.Image]::FromFile($sourcePath)
        $target = [System.Drawing.Bitmap]::new(
            $source.Width,
            $source.Height,
            [System.Drawing.Imaging.PixelFormat]::Format32bppArgb
        )

        $graphics = [System.Drawing.Graphics]::FromImage($target)
        $graphics.CompositingMode = [System.Drawing.Drawing2D.CompositingMode]::SourceCopy
        $graphics.CompositingQuality = [System.Drawing.Drawing2D.CompositingQuality]::HighQuality
        $graphics.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
        $graphics.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::HighQuality
        $graphics.Clear([System.Drawing.Color]::Transparent)

        $attributes = [System.Drawing.Imaging.ImageAttributes]::new()
        $attributes.SetColorMatrix(
            $matrix,
            [System.Drawing.Imaging.ColorMatrixFlag]::Default,
            [System.Drawing.Imaging.ColorAdjustType]::Bitmap
        )

        $destination = [System.Drawing.Rectangle]::new(0, 0, $source.Width, $source.Height)
        $graphics.DrawImage(
            $source,
            $destination,
            0,
            0,
            $source.Width,
            $source.Height,
            [System.Drawing.GraphicsUnit]::Pixel,
            $attributes
        )

        Save-BitmapAtomic -Bitmap $target -Path $outputPath
        $processed++
    }
    finally {
        if ($null -ne $attributes) { $attributes.Dispose() }
        if ($null -ne $graphics) { $graphics.Dispose() }
        if ($null -ne $target) { $target.Dispose() }
        if ($null -ne $source) { $source.Dispose() }
    }
}

if ($processed -eq 0) {
    [Console]::Out.Write(('NO_RAW|{0}|{1}|{2}' -f $Buffer, $PaletteIndex, $RadarOpacity))
    exit 2
}

[Console]::Out.Write(('OK|{0}|{1}|{2}|{3}' -f $Buffer, $PaletteIndex, $RadarOpacity, $processed))
