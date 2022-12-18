param([string]$Folder = '.', [ValidateRange(1,1000)][int]$Count=20)
Get-ChildItem -LiteralPath $Folder -File -Recurse -ErrorAction SilentlyContinue |
    Sort-Object Length -Descending | Select-Object -First $Count FullName,Length
