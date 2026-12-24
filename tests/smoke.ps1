#Requires -Version 7
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. "$root/src/events.ps1"

$rows = foreach ($n in 'A','B','C') {
    [pscustomobject]@{
        name=$n; title='Severe floods close bridges in southern Brazil'
        url="https://example.org/$n"; desc='Floods'; region=$n
        credit='Reuters'; time=[datetimeoffset]::Now.ToUnixTimeMilliseconds()
    }
}
$groups = @(Group-Reports $rows)
if ($groups.Count -ne 1 -or $groups[0].distinct -ne 1 -or $groups[0].reports.Count -ne 3) {
    throw 'Repeated wire reports should count once and retain all links.'
}

$dir = (New-Item -ItemType Directory -Path (Join-Path ([IO.Path]::GetTempPath()) ("atlas-" + [guid]::NewGuid()))).FullName
try {
    [void](New-Item -ItemType Directory -Path "$dir/src")
    foreach ($name in 'update.ps1','src/update.ps1','src/events.ps1','src/layout.txt','article-domains.txt') {
        Copy-Item -LiteralPath "$root/$name" -Destination "$dir/$name"
    }
    $file = "$dir/Daily Brief.html"
    'Previous edition' | Set-Content $file
    'Missing|Global|https://example.org' | Set-Content "$dir/feeds.txt"
    try {
        & "$dir/update.ps1" -Fixtures $dir -Quiet -WarningAction SilentlyContinue
        throw 'Expected all feeds to fail.'
    } catch {
        if ($_.Exception.Message -notmatch 'No recent reports') { throw }
    }
    if ((Get-Content $file -Raw).Trim() -ne 'Previous edition') { throw 'Lost previous edition.' }
    'Sample|Global|https://example.org' | Add-Content "$dir/feeds.txt"
    $date = [datetime]::UtcNow.ToString('R')
    "<rss><channel><item><title>Sample flood report</title><link>https://example.org/news</link><pubDate>$date</pubDate><description>Test summary</description></item></channel></rss>" | Set-Content "$dir/Sample.xml"
    & "$dir/update.ps1" -Fixtures $dir -Quiet
    $html = Get-Content $file -Raw
    if ($html -notmatch 'Sample flood report' -or $html -match '__DATA__') { throw 'Partial refresh failed.' }
    'Passed wire grouping, failed refresh and partial refresh tests.'
} finally {
    foreach ($name in 'update.ps1','src/update.ps1','src/events.ps1','src/layout.txt','article-domains.txt','Daily Brief.html','feeds.txt','Sample.xml') {
        $path = Join-Path $dir $name
        if (Test-Path -LiteralPath $path) { [IO.File]::Delete($path) }
    }
    if (Test-Path -LiteralPath "$dir/src") { [IO.Directory]::Delete("$dir/src") }
    [IO.Directory]::Delete($dir)
}
