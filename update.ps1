param([string]$Fixtures, [switch]$Quiet)
# Keep existing launchers and scheduled tasks working at the original path.
& "$PSScriptRoot/src/update.ps1" @PSBoundParameters
