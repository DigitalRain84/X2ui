<#
X2ui-SensorList.ps1  (used by the CPU and GPU panels through X2uiPanels.lua)

Read-only. Prints:
  TOPO <tab> physical cores <tab> logical processors      (from Windows)
  index <tab> sensor <tab> label <tab> value-with-unit     (one line per HWiNFO Gadget reading)
Changes nothing: no files, no registry, no HWiNFO settings.
#>
$ErrorActionPreference = 'SilentlyContinue'
try { [Console]::OutputEncoding = [System.Text.Encoding]::UTF8 } catch { }

$cpu = @(Get-CimInstance -ClassName Win32_Processor)
if ($cpu.Count -gt 0) {
    $cores   = ($cpu | Measure-Object -Property NumberOfCores -Sum).Sum
    $logical = ($cpu | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum
    "TOPO`t$cores`t$logical"
}

$vsb = Get-ItemProperty -LiteralPath 'HKCU:\Software\HWiNFO64\VSB'
if ($null -ne $vsb) {
    foreach ($p in $vsb.PSObject.Properties) {
        if ($p.Name -match '^Label(\d+)$') {
            $i      = $Matches[1]
            $sensor = ([string]$vsb.('Sensor' + $i)) -replace "[`t`r`n]", ' '
            $label  = ([string]$p.Value) -replace "[`t`r`n]", ' '
            $value  = ([string]$vsb.('Value' + $i)) -replace "[`t`r`n]", ' '
            "$i`t$sensor`t$label`t$value"
        }
    }
}
