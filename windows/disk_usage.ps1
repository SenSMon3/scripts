[System.IO.DriveInfo]::GetDrives() |
    Where-Object { $_.IsReady -and $_.DriveType -eq 'Fixed' } |
    Select-Object Name, @{Name='SizeGiB'; Expression={[math]::Round($_.TotalSize/1GB,2)}},
    @{Name='FreeGiB'; Expression={[math]::Round($_.AvailableFreeSpace/1GB,2)}}
