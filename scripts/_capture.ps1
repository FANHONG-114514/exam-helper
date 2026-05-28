# Windows UI Automation capture script
# Captures all visible text/radio/list items from active window
# Output: UTF-8 text file with format: [Type]@(X,Y) WxH: text
param(
    [string]$OutputFile = "C:\Users\17371\Desktop\11\exam_output\_capture.txt",
    [int]$MinY = 50,
    [int]$MaxY = 1050,
    [int]$MinX = 0,
    [int]$MaxX = 1920
)

Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes

$ae = [System.Windows.Automation.AutomationElement]
$root = $ae::RootElement
$desktop = $root.FindFirst([System.Windows.Automation.TreeScope]::Children,
    (New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::Window)))

# Walk UIA tree recursively
function Walk-Element($el, [int]$depth) {
    if ($depth -gt 20) { return }
    try {
        $rect = $el.Current.BoundingRectangle
        if ($rect.Width -eq 0 -or $rect.Height -eq 0) { return }
        $x = [int]$rect.X
        $y = [int]$rect.Y
        $w = [int]$rect.Width
        $h = [int]$rect.Height

        # Filter by visible region
        if ($y -lt $MinY -or $y -gt $MaxY) { return }
        if ($x -lt $MinX -or $x -gt $MaxX) { return }

        $type = $el.Current.ControlType.ProgrammaticName -replace 'ControlType\.', ''
        $name = $el.Current.Name

        if ($name -and $name.Length -gt 0 -and $name.Length -lt 200) {
            $line = "[$type]@($x,$y) $($w)x$($h): $name"
            $script:lines += $line
        }

        $children = $el.FindAll([System.Windows.Automation.TreeScope]::Children,
            [System.Windows.Automation.Condition]::TrueCondition)
        foreach ($child in $children) {
            Walk-Element $child ($depth + 1)
        }
    } catch {}
}

$script:lines = @()
Walk-Element $desktop 0

[System.IO.File]::WriteAllLines($OutputFile, $script:lines, [System.Text.UTF8Encoding]::new($false))
