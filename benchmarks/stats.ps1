$now=[datetimeoffset]::UtcNow
$stats=foreach($line in Get-Content datasets/my.txt,datasets/extra.txt){
 $l,$n,$d,$u=$line -split '\|'
 $file=if((Get-Content datasets/extra.txt) -contains $line){"datasets/private/my/$n.xml"}else{"datasets/private/my/$d.xml"}
 if(!(Test-Path $file) -or $n -in 'Google Sin Chew','Bernama Malay'){continue}
 try{
 $x=[xml]::new();$x.XmlResolver=$null;$x.LoadXml((Get-Content $file -Raw))
 $items=$x.SelectNodes('//item')
 if(!$items.Count){continue}
 $rows=foreach($i in $items){
 function Get-Field($name){
 $v=$i.SelectSingleNode("*[local-name()='$name']").InnerText
 ([Net.WebUtility]::HtmlDecode($v) -replace '<[^>]*>',' ' -replace '\s+',' ').Trim()
 }
 $time=[datetimeoffset]::MinValue
 $ok=[datetimeoffset]::TryParse((Get-Field pubDate),[ref]$time)
 $age=($now-$time).TotalHours
 $t=Get-Field title
 $desc=Get-Field description
 $body=Get-Field encoded
 [pscustomobject]@{title=$t;url=Get-Field link;age=$age;desc=$desc.Length;body=$body.Length;detail=[math]::Max($desc.Length,$body.Length);time=$time}
 }
 $active=@($rows|Where-Object {$_.age -ge 0 -and $_.age -le 24})
 $sorted=@($rows.detail|Sort-Object)
 $last=$rows|Where-Object {$_.age -ge 0 -and $_.age -lt 100000}|Sort-Object age|Select-Object -First 1
 Write-Host "$n $($rows[0].title.Substring(0,[Math]::Min(40,$rows[0].title.Length))) $($rows[0].url.Substring(0,[math]::Min(65,$rows[0].url.Length)))"
 [pscustomobject]@{Language=$l;Publisher=$n;Items=$rows.Count;Last24h=$active.Count;Future=@($rows|Where-Object age -lt 0).Count;Undated=@($rows|Where-Object age -gt 100000).Count;MedianChars=($sorted[[math]::Floor(($sorted.Count-1)/2)]+$sorted[[math]::Floor($sorted.Count/2)])/2;Over1000=@($rows|Where-Object detail -ge 1000).Count;LatestUTC=if($last){$last.time.UtcDateTime.ToString('s')};Feed=$u;CheckedUTC=$now.UtcDateTime.ToString('s')}
 }catch{continue}
}
$stats|Export-Csv -NoTypeInformation -Encoding utf8BOM reports/private/Malaysia-RSS.csv
$stats|Format-Table Publisher,Items,Last24h,Future,Undated,MedianChars,Over1000,LatestUTC
