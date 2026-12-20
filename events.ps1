function Write-Edition($data,$file){
 $json=ConvertTo-Json -InputObject $data -Depth 9 -Compress -EscapeHandling EscapeHtml
 $html=(Get-Content "$PSScriptRoot/layout.txt" -Raw).Replace('__DATA__',$json)
 Set-Content "$file.tmp" $html -Encoding utf8
 Move-Item -LiteralPath "$file.tmp" -Destination $file -Force
}
function Group-Reports($rows){
 $groups=@();$index=@{};$seen=@{}
 foreach($r in ($rows|Sort-Object @{Expression={[bool]$_.desc};Descending=$true}, @{Expression='time';Descending=$true},title)){
 $key=$r.url -replace '[?#].*',''
 if($seen[$key]){continue};$seen[$key]=$true
 $text=$r.title.ToLowerInvariant().Replace('u.s.','us').Replace('romanian','romania').Replace('russian','russia').Replace('three','3').Replace('four','4').Replace('vessels','ships')
 $words=@{}
 foreach($w in [regex]::Matches($text,'[\p{L}\d]{4,}|\b(us|un|eu|war|aid|oil|uk)\b')){
 if($w.Value -notmatch '^(says|said|after|before|from|over|with|that|this|will|news|live|have|more|about|into|than|been|their|what|amid|first|world|report|years|against|could|under|when|which|they|some)$'){$words[($w.Value -replace '(?<![su])s$','')]=$true}
 }
 $counts=@{}
 foreach($w in $words.Keys){foreach($k in $index[$w]){$counts[$k]++}}
 $best=-1;$max=0
 foreach($k in ($counts.Keys|Sort-Object)){
 $sim=2*$counts[$k]/($words.Count+$groups[$k].size)
 if(($counts[$k] -ge 2 -or $groups[$k].title -eq $r.title) -and $sim -ge .44 -and $sim -gt $max){$best=$k;$max=$sim}
 }
 if($best -lt 0){
 $best=$groups.Count
 foreach($w in $words.Keys){$index[$w]+=@($best)}
 $groups+=@{size=$words.Count;reports=@();origins=@{};regions=@{};title=$r.title;summary=''}
 }
 $g=$groups[$best];$origin=$r.name
 if("$($r.name) $($r.credit) $($r.desc)" -match '(?i)\b(Reuters|Associated Press|AP News|AFP|Agence France-Presse)\b|^AP$'){
 $origin=$Matches[0] -replace 'Associated Press|AP News','AP' -replace 'Agence France-Presse','AFP'
 }
 if($max -ge .86 -or ($g.reports.Count -and $r.title -eq $g.title)){$origin=$g.reports[0].origin}
 $r|Add-Member origin $origin -Force
 if(!$g.origins[$origin]){$g.regions[$r.region]=1}
 $g.origins[$origin]=1;$g.reports+=@($r)
 }
 foreach($g in $groups){
 $impact=$g.title -match 'war\b|strike|flood|refugee|sanction|election|ceasefire|earthquake|crisis|peacekeep|attack|killed|missile|outage|famine|drought|inflation|evacuat|deport|nuclear|outbreak|protest'
 $soft=$g.title -match 'test squad|england series|football|league|premiere|cricket|tottenham|golf|soccer|tournament|NBA|NFL|touchdown|playoff|coach|championship|world cup|betting'
 $g.distinct=$g.origins.Count; $g.score=3*[math]::Min(3,$g.origins.Count)+$g.regions.Count+5*[int]$impact-7*[int]$soft-([datetimeoffset]::Now.ToUnixTimeMilliseconds()-$g.reports[0].time)/43200000
 }
 $used=@{};$id=0
 while($groups.Count){
 $top=($groups|Sort-Object { $_.score-2*$used[$_.reports[0].name] } -Descending|Select-Object -First 1)
 $used[$top.reports[0].name]++
 $top.id=$id++;$top.Remove('origins');$top.Remove('regions');$top
 $groups=@($groups|Where-Object {$_ -ne $top})
 if($id -eq 10){foreach($g in ($groups|Sort-Object score -Descending)){$g.id=$id++;$g.Remove('origins');$g.Remove('regions');$g};break}
 }
}


# Process only explicitly enabled publisher domains. No redirects, logins or bypasses.
function Read-Article($report){
 $uri=[uri]$report.url
 if($uri.Scheme -ne 'https' -or !$uri.IsDefaultPort -or $uri.UserInfo -or $uri.Host -notin $allowed -or $report.via -ne 'RSS'){return}
 try{
 $page=Invoke-WebRequest -Uri $uri -MaximumRedirection 0 -TimeoutSec 7 -ErrorAction Stop
 $match=[regex]::Match($page.Content,'"articleBody"\s*:\s*("(?:[^"\\]|\\.)*")',[Text.RegularExpressions.RegexOptions]::None,[timespan]::FromSeconds(1))
 if(!$match.Success){return}
 $body=[Net.WebUtility]::HtmlDecode(($match.Groups[1].Value|ConvertFrom-Json) -replace '<[^>]*>',' ') -replace '\s+',' '
 if($body.Length -le $report.desc.Length){return}
 $report.desc=if($body.Length -gt 420){($body.Substring(0,418) -replace '\s+\S*$','')+'…'}else{$body}
 $report.via='Article excerpt'
 }catch{return}
}
