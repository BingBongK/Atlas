#Requires -Version 5.1
param([switch]$TestOnly)
$ErrorActionPreference='Stop'
$targets=[ordered]@{
 en='malaymail.com thestar.com.my freemalaysiatoday.com theborneopost.com malaysiakini.com bernama.com'
 ms='bharian.com.my hmetro.com.my utusan.com.my kosmo.com.my sinarharian.com.my malaysiagazette.com bernama.com malaysiakini.com'
 zh='orientaldaily.com.my sinchew.com.my chinapress.com.my enanyang.my kwongwah.com.my bernama.com'
 ta='makkalosai.com.my vanakkammalaysia.com.my tamilmalar.my'
}
function Get-Stats($items,$language,$domain,$status){
 $seen=@{};$sizes=@();$hosts=@();$dates=@()
 foreach($a in $items){
  $uri=$a.url -as [uri]
  if(!$uri.IsAbsoluteUri -or $seen[$a.url]){continue}
  if($domain -and $uri.Host -ne $domain -and !$uri.Host.EndsWith(".$domain")){continue}
  $seen[$a.url]=1
  $hosts+=$uri.Host
  $dates+=$a.published
  $fields=foreach($k in 'description','content','text','body','full_text'){
    if($a.$k -is [string]){
      $v=([Net.WebUtility]::HtmlDecode($a.$k) -replace '<[^>]+>',' ' -replace '\s+',' ').Trim()
      if($a.title){$v=$v.Replace([string]$a.title,'').Trim()}
      $v.Length
    }
  }
  $sizes+=[int](($fields|Measure-Object -Maximum).Maximum)
 }
 [pscustomobject]@{Language=$language;Query=$(if($domain){$domain}else{'country=MY'});Status=$status;Matches=$sizes.Count;Over100=@($sizes|Where-Object {$_ -gt 100}).Count;Newest=($dates|Sort-Object -Descending|Select-Object -First 1);Hosts=(($hosts|Sort-Object -Unique) -join ', ')}
}
if($TestOnly){Get-Stats @(@{title='Hello';url='https://www.example.org/1';description='Example'}) en example.org OK;return}
$file=Join-Path $PSScriptRoot 'Malaysia-Currents.csv'
Write-Host 'Atlas | Malaysia coverage test | Up to 27 Currents searches, no other services.'
Write-Host 'The key stays in this process. Only counts, dates and publisher domains go into Malaysia-Currents.csv.'
$secret=Read-Host 'Enter your Currents API key (hidden)' -AsSecureString
$results=@()
try{
 $token=[Net.NetworkCredential]::new('', $secret).Password.Trim()
 if(!$token){return}
 $end=[datetime]::UtcNow
 $start=$end.AddDays(-7).ToString('yyyy-MM-ddTHH:mm:ssZ')
 $api="https://api.currentsapi.services/v1/search?page_size=20&start_date=$start&end_date=$($end.ToString('yyyy-MM-ddTHH:mm:ssZ'))"
 :langs foreach($lang in $targets.Keys){
  foreach($domain in (@('')+($targets[$lang] -split ' '))){
   $filter=if($domain){"domain=$domain"}else{'country=MY'}
   Write-Host "$lang $filter"
   try{
    $r=Invoke-RestMethod -UseBasicParsing -Uri "$api&language=$lang&$filter" -Headers @{Authorization="Bearer $token"} -TimeoutSec 15 -MaximumRedirection 0
    if($r.status -ne 'ok'){throw 'unexpected status'}
    $row=Get-Stats $r.news $lang $domain 'OK'
   }catch{
    $http=[int]$_.Exception.Response.StatusCode
    $row=Get-Stats @() $lang $domain "Error $http"
   }
   $results+=$row
   $results|Export-Csv -NoTypeInformation -Encoding UTF8 -LiteralPath $file
   if($row.Status -match '401|403|429'){break langs}
   if(!$domain -and $row.Status -eq 'Error 400'){break}
   Start-Sleep -Milliseconds 350
  }
 }
 $results|Format-Table Language,Query,Status,Matches,Over100
}finally{$token=$null;$secret.Dispose()}
