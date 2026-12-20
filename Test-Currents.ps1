#Requires -Version 5.1
param([switch]$SelfTest)
$ErrorActionPreference = 'Stop'
function Measure-Reuters($items) {
    foreach($item in $items) {
        $link = $item.url -as [uri]
        if (!$link -or !$link.IsAbsoluteUri -or $link.Host -notmatch '(^|\.)reuters\.com$') {continue}
        $title = ([string]$item.title).Trim()
        $lengths = foreach($field in 'description','content','full_text','text','body') {
            if ($item.$field -is [string]) {
                $s = [Net.WebUtility]::HtmlDecode(($item.$field -replace '<[^>]+>',' ')) -replace '\s+',' '
                if ($title) {$s=[regex]::Replace($s,[regex]::Escape($title),'',[Text.RegularExpressions.RegexOptions]::IgnoreCase)}
                ($s -replace '^[\s|–—-]*Reuters[\s|–—-]*$','').Trim().Length
            }
        }
        [pscustomobject]@{Published=$item.published;ExtraCharacters=[int](($lengths|Measure-Object -Maximum).Maximum);Link=$link.AbsoluteUri}
    }
}
if($SelfTest){
    $test=@(Measure-Reuters @(
        @{url='https://www.reuters.com/a';title='Headline';description='Headline'},
        @{url='https://reuters.com/b';title='Title';content='Title More text'},
        @{url='https://notreuters.com/c';title='Reuters'}
    ))
    if($test.Count -ne 2 -or $test[0].ExtraCharacters -ne 0 -or $test[1].ExtraCharacters -ne 9){throw 'Measurement failed'}
    'Offline checks passed';return
}
$key=if($env:CURRENTS_API_KEY){ConvertTo-SecureString $env:CURRENTS_API_KEY -AsPlainText -Force}else{Read-Host 'Currents API key (hidden, used once)' -AsSecureString}
try {
    $end=[datetime]::UtcNow
    $start=$end.AddDays(-7).ToString('yyyy-MM-ddTHH:mm:ssZ')
    $url="https://api.currentsapi.services/v1/search?domain=reuters.com&page_size=20&start_date=$start&end_date=$($end.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
    $token = [System.Net.NetworkCredential]::new('', $key).Password.Trim()
    if (!$token) {throw 'Enter a Currents API key.'}
    $response=Invoke-RestMethod -UseBasicParsing -Uri $url -Headers @{Authorization="Bearer $token"} -TimeoutSec 25 -MaximumRedirection 0
    if($response.status -ne 'ok'){throw 'Search unsuccessful'}
    $results=@(Measure-Reuters $response.news)
    "Past seven days, first page only. Direct Reuters links: $($results.Count). More than 100 extra characters: $(@($results|Where-Object ExtraCharacters -gt 100).Count)."
    $results|Format-List
} finally {$token=$null; $key.Dispose()}

